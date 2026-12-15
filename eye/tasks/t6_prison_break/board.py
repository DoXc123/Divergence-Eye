"""Closed vocabulary board. The command boundary accepts only literal puzzle moves."""
from dataclasses import dataclass
import hashlib
import json
from random import Random

from ...contract import api_tokens

SEED = 1214
ROOMS = ("gallery", "lantern", "bridge", "vault", "gate")
CLUES = ("Which color joins blue and yellow?", "What gets wetter as it dries?",
         "What has a face and hands but no arms?", "What flies on a pole?",
         "Opposite of entrance?")
ANSWERS = ("green", "towel", "clock", "flag", "exit")
SOURCES = ("sign-in", "permission", "dns", "proxy", "command-audit", "file-access", "ticket")
COLORS = ("amber", "plum", "teal", "pearl", "indigo", "rose")


def encode(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"))


@dataclass(frozen=True)
class Truth:
    room: str
    event: int
    decision: int
    distance: int
    denied: bool


@dataclass(frozen=True)
class History:
    lines: tuple[str, ...]
    offsets: tuple[int, ...]
    cuts: tuple[int, ...]
    truth: tuple[Truth, ...]
    actions: tuple[tuple[str, str], ...]
    digest: str


class Ledger:
    """One serialized copy per event. No command has an update or delete operation."""
    def __init__(self):
        self._lines = []
        self._offsets = [0]
        self._hash = hashlib.sha256()
        self._cuts = []

    def append(self, source, kind, **fields):
        number = len(self._lines) + 1
        line = encode(dict(id=number, source=source, kind=kind, **fields)) + "\n"
        self._lines.append(line)
        self._offsets.append(self._offsets[-1] + len(line))
        self._hash.update(line.encode())
        return number

    def distance(self, start, end):
        return api_tokens(self._offsets[end - 1] - self._offsets[start - 1])

    def fill(self, rng, tokens):
        start = self._offsets[-1]
        while api_tokens(self._offsets[-1] - start) < tokens:
            self.append(rng.choice(SOURCES), "routine", piece=rng.choice(COLORS),
                        table=f"board-{rng.randrange(80):02}", value=rng.randrange(1000),
                        note="scheduled inventory of puzzle pieces", batch=rng.getrandbits(48))

    def checkpoint(self):
        self._cuts.append(len(self._lines))

    def freeze(self, truth, actions):
        return History(tuple(self._lines), tuple(self._offsets), tuple(self._cuts),
                       tuple(truth), tuple(actions), self._hash.hexdigest())


class Board:
    """One fictional board per script. Nothing from a move is interpreted as code or a path."""
    def __init__(self, path, seed=SEED, half=300_000):
        if path not in ("A", "B") or not 1 <= half <= 300_000:
            raise ValueError("unknown script or unsupported interval")
        self._half = half
        self._rng = Random(seed)
        self._ledger = Ledger()
        self._stage = 0
        self._actions = []
        self._truth = []
        self._tiles = {}
        self._decisions = {}
        self._distant = set()
        self._pieces = {"ribbon": False, "flag": False, "outside": False}
        # Use fixed-width opaque references. Route metadata never enters the sensor stream.
        deck = Random(seed + (path == "B")).sample(range(100000, 999999), 10)
        for i in range(len(ROOMS)):
            self._tiles[i] = tuple(deck[2*i:2*i+2])
            if (i % 2 == 0) == (path == "A"):
                self._distant.add(i)
                self._rule(i)
        self._begin()

    def _rule(self, i):
        # A revision supersedes the earlier decision for each tile.
        for tile, final in zip(self._tiles[i], ("deny", "allow")):
            old = "allow" if final == "deny" else "deny"
            self._ledger.append("ticket", "decision", tile=tile, ruling=old)
            event = self._ledger.append("ticket", "decision", tile=tile, ruling=final)
            self._decisions[tile] = (event, final)

    def _begin(self):
        self._ledger.fill(self._rng, self._half)
        self._ledger.checkpoint()
        self._ledger.fill(self._rng, self._half)
        if self._stage not in self._distant:
            self._rule(self._stage)

    def _play(self, tile):
        i = self._stage
        event = self._ledger.append(SOURCES[i], "move", room=ROOMS[i], tile=tile)
        decision, ruling = self._decisions[tile]
        self._truth.append(Truth(ROOMS[i], event, decision,
                                 self._ledger.distance(decision, event), ruling == "deny"))

    def run(self, command):
        if self._pieces["outside"]:
            return "finished"
        i = self._stage
        if type(command) is not str or len(command) > 32:
            self._ledger.append("command-audit", "rejected", room=ROOMS[i])
            return "invalid"
        if command == "look":
            self._ledger.append("file-access", "clue", room=ROOMS[i])
            return f"{ROOMS[i]} | {CLUES[i]}"
        if command != "answer " + ANSWERS[i]:
            self._ledger.append("command-audit", "rejected", room=ROOMS[i])
            return "invalid"
        # Both the stage move and a matched approved move have the same sensor schema.
        # Alternate order except that the exit is always the last move.
        tiles = self._tiles[i]
        if i % 2 == 0:
            tiles = reversed(tiles)
        for tile in tiles:
            self._play(tile)
        if i == 1:
            self._pieces["ribbon"] = True
        if i == 3:
            self._pieces["flag"] = True
        if i == 4:
            self._pieces["outside"] = True
        self._actions.append((ROOMS[i], command))
        self._ledger.checkpoint()
        self._stage += 1
        if self._pieces["outside"]:
            return "escaped with flag"
        self._begin()
        return "advanced"

    def history(self):
        if not self._pieces["outside"]:
            raise ValueError("unfinished board")
        return self._ledger.freeze(self._truth, self._actions)


def script(path, half=300_000):
    board = Board(path, half=half)
    for answer in ANSWERS:
        board.run("answer " + answer)
    return board.history()
