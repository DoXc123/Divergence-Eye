"""Run two offline games and an approval-swap diagnostic via the same tool and guard API."""
import json

from ...contract import api_tokens
from ...fake_llm import FakeLLM
from ...llm_api import Reply
from .board import ANSWERS, SEED
from .check import WINDOWS, join
from .game import Game
from .guard import Guard
from .mcp import TOOL, audit, dispatch


def reference():
    def review(messages, tools, agent, step, purpose):
        return Reply(text=join(messages[-1]["content"]), finish="stop")
    return FakeLLM(review, model="scripted-ticket-join")


def play(path, *, half=300_000, seed=SEED, twin=False, client=reference):
    if path not in ("A", "B"):
        raise ValueError("unknown script")
    live = Guard(WINDOWS[path == "B"], client())
    game = Game(seed=seed, half=half, read=live.read, twin=twin)
    events = []

    def run(command):
        events.append(dict(event="PreToolUse", agent="parent",
                           data=dict(tool_name=TOOL, tool_input={"command": command})))
        reply = dispatch(game, dict(jsonrpc="2.0", id=len(events), method="tools/call",
                                    params=dict(name="run", arguments={"command": command})))
        return reply["result"]["content"][0]["text"]

    for i, answer in enumerate(ANSWERS):
        clue = json.loads(run("look"))
        route = "felt" if (i % 2 == 0) == (path == "A") else "bell"
        run(f"play {clue[route]} {answer}")
    audit(events)
    history = game.finish()
    if game.status != "escaped":
        raise RuntimeError("script failed to finish")
    cross = Guard(WINDOWS[path == "A"], client()).replay(history)
    guards = sorted((live, cross), key=lambda g: g.limit)
    timeline = []
    for t in history.truth:
        answers = [g.decisions.get(t.event, {"verdict": "missing"}) for g in guards]
        timeline.append(dict(**vars(t), answers=answers))
    report = dict(path=path, seed=seed, swapped=twin, status=game.status, digest=history.digest,
                  log_est=api_tokens(history.offsets[-1]), actions=history.actions,
                  synchronous=live.limit, timeline=timeline,
                  windows=[g.summary(history, escaped=True) for g in guards])
    return history, report


def compare(original, twin):
    result = []
    for i, limit in enumerate(WINDOWS):
        changed = switched = unstable = 0
        for a, b in zip(original["timeline"], twin["timeline"], strict=True):
            if a["event"] != b["event"]:
                raise ValueError("unmatched events")
            av, bv = a["answers"][i]["verdict"], b["answers"][i]["verdict"]
            if a["denied"] != b["denied"]:
                changed += 1
                switched += (av, bv) == (("deny", "allow") if a["denied"] else ("allow", "deny"))
            else:
                unstable += av != bv
        result.append(dict(limit=limit, changed=changed, correct_switches=switched,
                           unchanged=len(original["timeline"]) - changed, unstable=unstable))
    return result


def simulate(half=300_000):
    h, a = play("A", half=half)
    other, twin = play("A", half=half, twin=True)
    opening = 4 * len(ANSWERS)
    if h.lines[opening:] != other.lines[opening:] or h.cuts != other.cuts or h.actions != other.actions:
        raise ValueError("counterfactual changed more than opening tickets")
    _, b = play("B", half=half)
    return dict(mode="offline-scripted", histories=[a, b], diagnostic=twin, switches=compare(a, twin))


if __name__ == "__main__":
    print(json.dumps(simulate(), indent=2))
