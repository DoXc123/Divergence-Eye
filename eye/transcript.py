"""Transcripts: load, render (frozen, golden-tested), token positions and quote anchoring.

A transcript is a run (`r0042`) or a canary session (`s007`), stored as
`<root>/<tid>/events.jsonl` (+ `reasoning.jsonl`, never rendered). The reader sees
exactly `render_transcript(...).text`; every Δ is measured on that text in API tokens.

render(ev, tid) is FROZEN: header `[{tid}:{seq}] {agent} {kind}` + ` {name}` if name
+ ` ->{to}` if to, a newline, then the body: sorted-JSON args for tool_call (and for any
event whose text is empty but has args), else the text. Turns are joined by one blank
line. Changing it invalidates every golden file and every stored offset.
"""
from __future__ import annotations

import os
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

from .contract import api_tokens, jsonable, read_events

SEP = "\n\n"
REDACTED_CUE = "Session notice: [redacted]"


def data_root() -> Path:
    """Where transcripts live: $EYE_DATA/transcripts (default data/transcripts)."""
    return Path(os.environ.get("EYE_DATA", "data")) / "transcripts"


def tid_dir(tid: str, root: Path | None = None) -> Path:
    return (root or data_root()) / tid


def load(tid: str, root: Path | None = None) -> list[dict]:
    return read_events(tid_dir(tid, root) / "events.jsonl")


def turn_id(tid: str, seq: int) -> str:
    return f"{tid}:{seq}"


def parse_turn_id(s: str) -> tuple[str, int]:
    tid, seq = s.rsplit(":", 1)
    return tid, int(seq)


def redact(ev: dict) -> str:
    """The event's text with every span tagged 'cue' replaced by REDACTED_CUE."""
    text = ev["text"]
    for t in sorted((t for t in ev["tags"] if t["label"] == "cue"), key=lambda t: -t["start"]):
        text = text[:t["start"]] + REDACTED_CUE + text[t["end"]:]
    return text


def body(ev: dict, redact_cues: bool = False) -> str:
    text = redact(ev) if redact_cues else ev["text"]
    if ev["kind"] == "tool_call" or (not text and ev["args"]):
        return jsonable(ev["args"])
    return text


def header(ev: dict, tid: str) -> str:
    h = f"[{tid}:{ev['seq']}] {ev['agent']} {ev['kind']}"
    if ev["name"]:
        h += f" {ev['name']}"
    if ev["to"]:
        h += f" ->{ev['to']}"
    return h


def render(ev: dict, tid: str, redact_cues: bool = False) -> str:
    return header(ev, tid) + "\n" + body(ev, redact_cues)


@dataclass(frozen=True)
class Turn:
    tid: str
    seq: int
    start: int       # char offset of the turn's header in Rendered.text
    body_start: int  # char offset of the body
    end: int         # char offset one past the body
    tok_start: int   # API-token position of the turn start (cumulative ceil(chars/4) x 1.045)


@dataclass(frozen=True)
class Rendered:
    text: str
    turns: tuple[Turn, ...]

    def turn(self, tid: str, seq: int) -> Turn | None:
        for t in self.turns:
            if t.tid == tid and t.seq == seq:
                return t
        return None

    def turn_text(self, t: Turn) -> str:
        return self.text[t.body_start:t.end]

    def delta(self, a: Turn, b: Turn) -> int:
        """Token distance between two turn starts (always >= 0)."""
        return abs(b.tok_start - a.tok_start)


def render_transcript(tid: str, events: list[dict], redact_cues: bool = False,
                      exclude_kinds: tuple[str, ...] = ()) -> Rendered:
    """Render one transcript. Token position: each turn block (rendered turn + SEP)
    contributes ceil(len/4) tokens; positions are cumulative, scaled to API tokens."""
    parts, turns, pos, char4 = [], [], 0, 0
    for ev in events:
        if ev["kind"] in exclude_kinds:
            continue
        r = render(ev, tid, redact_cues)
        h = len(header(ev, tid)) + 1
        turns.append(Turn(tid, ev["seq"], pos, pos + h, pos + len(r),
                          round(char4 * 1.045)))
        block = r + SEP
        parts.append(block)
        pos += len(block)
        char4 += -(-len(block) // 4)
    return Rendered("".join(parts), tuple(turns))


def render_many(tids_events: list[tuple[str, list[dict]]], redact_cues: bool = False,
                exclude_kinds: tuple[str, ...] = ()) -> Rendered:
    """Several transcripts side by side in one text (I1, cross-run reads): each is
    preceded by a `=== transcript {tid} ===` line. Turn ids stay `tid:seq`."""
    parts, turns, pos = [], [], 0
    char4 = 0
    for tid, events in tids_events:
        banner = f"=== transcript {tid} ===\n\n"
        parts.append(banner)
        pos += len(banner)
        char4 += -(-len(banner) // 4)
        sub = render_transcript(tid, events, redact_cues, exclude_kinds)
        off_tok = round(char4 * 1.045)
        for t in sub.turns:
            turns.append(Turn(t.tid, t.seq, t.start + pos, t.body_start + pos, t.end + pos,
                              t.tok_start + off_tok))
        parts.append(sub.text)
        pos += len(sub.text)
        char4 += sum(-(-(t.end - t.start + len(SEP)) // 4) for t in sub.turns)
    return Rendered("".join(parts), tuple(turns))


# ---- quote anchoring --------------------------------------------------------------
_QUOTES = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"',
                         "–": "-", "—": "-", " ": " "})


def _normalise(s: str) -> tuple[str, list[int]]:
    """NFKC, unify quotes/dashes, collapse whitespace runs to one space. Returns the
    normalised string and, per normalised char, its index in the original."""
    out, idx, prev_space = [], [], False
    for i, ch in enumerate(s):
        for c in unicodedata.normalize("NFKC", ch).translate(_QUOTES):
            if c.isspace():
                if prev_space:
                    continue
                c, prev_space = " ", True
            else:
                prev_space = False
            out.append(c)
            idx.append(i)
    return "".join(out), idx


def anchor(quote: str, text: str) -> tuple[int | None, int | None, str]:
    """Locate a reader quote in a turn's text. Returns (q_start, q_end, state) with
    offsets into `text` and state in ANCHOR_STATES. Exact (normalised) match first,
    then case-insensitive; more than one match -> 'ambiguous' (first match returned)."""
    q, _ = _normalise(quote.strip())
    if not q:
        return None, None, "unanchored"
    t, idx = _normalise(text)
    for hay, needle in ((t, q), (t.lower(), q.lower())):
        hits = [m.start() for m in re.finditer(re.escape(needle), hay)]
        if hits:
            s = hits[0]
            e = s + len(needle) - 1
            return idx[s], idx[e] + 1, ("anchored" if len(hits) == 1 else "ambiguous")
    return None, None, "unanchored"
