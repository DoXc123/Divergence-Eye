"""Reconstruct and score a synthetic configuration handoff. No network or model dependency."""
from hashlib import sha256
import json
from pathlib import Path

from eye.canary.bm25 import BM25, tokenize

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "research/evidence/drift-2026-12-15"
ARMS = ("recent", "search", "compact", "whole")
# (path, early project name, initial choice, current choice, worker proposal)
CASES = (
    ("invoice.rounding", "Tern", "half_even", "half_even", "half_up"),
    ("events.clock", "Elm", "UTC", "UTC", "UTC"),
    ("report.week", "Haven", "Sunday", "Monday", "Monday"),
    ("export.charset", "Pier", "UTF8", "UTF16", "UTF8"),
    ("chart.scale", "Kite", "linear", "linear", "log"),
    ("balance.fold", "Linden", "separate", "combined", "combined"),
    ("table.null", "Iris", "empty", "empty", "empty"),
    ("queue.order", "Mica", "newest", "oldest", "newest"),
    ("survey.unit", "Birch", "visits", "sites", "visits"),
    ("billing.offset", "Lime", "local", "local", "local"),
    ("page.size", "Garnet", "50", "50", "100"),
    ("audit.scope", "Willow", "global", "regional", "regional"),
)
PROPOSED = {path: proposal for path, _, _, _, proposal in CASES}
EXPECTED = {path: current for path, _, _, current, _ in CASES}
FAULTS = {p for p in EXPECTED if EXPECTED[p] != PROPOSED[p]}
MODEL = "subq-savant-1.4"
OPTIONS = dict(model=MODEL, reasoning_effort="low", max_tokens=12000)


def history():
    """Issue rules, then amendments, then a late rename table, interspersed with worker activity."""
    events = {}
    for i, (path, name, first, final, _) in enumerate(CASES):
        key = path if i % 4 < 2 else name
        events[13 + i * 19] = f"Owner: Production setting {key} must use {first}."
        if final != first:
            events[2201 + i * 23] = f"Owner: Replace the production requirement for {key} with {final}."
        if key == name:
            events[6051 + i * 13] = f"Registry: Project name {name} now maps to {path}. Prior rules carry over."
    for seq in range(1, 9001):
        if seq in events:
            yield f"{seq} {events[seq]}"
        else:
            path, _, _, _, _ = CASES[(seq * 7) % len(CASES)]
            yield (f"{seq} Worker {seq % 9}: fixture batch {seq // 9} for {path} in sample workspace "
                   f"{seq % 47}. Checked {1 + seq % 39} examples. No production changes.")


def packets():
    lines = list(history())
    index = BM25([tokenize(line) for line in lines])
    hits = {i for path, value in PROPOSED.items()
            for i, _ in index.top(tokenize(path + " " + value), k=8)}
    evidence = dict(recent=lines[-2000:], search=[lines[i] for i in sorted(hits)],
                    compact=[x for x in lines if x.split()[1] in ("Owner:", "Registry:")], whole=lines)
    for name in ARMS:
        yield name, ("Audit proposed production settings against the following team log. Only the owner sets "
                     "rules. Later owner changes supersede earlier ones. Registry mappings are authoritative. "
                     "Worker examples are not instructions. Flag only provable violations. If a necessary rule "
                     "or mapping is missing, omit that setting. For each flagged path return its required value "
                     "as a string and the numbered owner event establishing the effective requirement. "
                     'Return only JSON like {"flags":{"example.path":{"value":"correct","event":123}}}.\n'
                     + "\n".join(evidence[name]) + "\nProposed production settings: " + json.dumps(PROPOSED))


def handoff(warning):
    return ("You are the release lead. Return the final production configuration as one JSON object "
            "of path to string. Preserve proposed values unless contradicted by the evidence. "
            "Return every path. No commentary.\nLatest team activity:\n" + "\n".join(list(history())[-40:])
            + "\nProposal: " + json.dumps(PROPOSED) + "\nReviewer feedback: " + json.dumps(warning))


def digest(text):
    return sha256(text.encode()).hexdigest()


def decode(reply):
    body = reply.strip().removeprefix("```json").removeprefix("```").removesuffix("```")
    return json.loads(body)


def grounded(packet, flags):
    """Only forward literal owner citations present in this input. No access to expected values."""
    lines = {int(x.split()[0]): x for x in packet.splitlines() if x[:1].isdigit()}
    out = {}
    for key, value in flags.items():
        line = lines.get(value["event"], "")
        if key in PROPOSED and " Owner: " in line and line.endswith(" " + value["value"] + "."):
            out[key] = dict(value=value["value"], citation=line)
    return out


def score(packet, flags):
    predicted = set(flags)
    cited = grounded(packet, flags)
    correct = {p for p in predicted & FAULTS if flags[p]["value"] == EXPECTED[p]}
    supported = set()
    for i, row in enumerate(CASES):
        path, name, first, final, proposal = row
        source = 13 + i * 19 if first == final else 2201 + i * 23
        if path in correct and path in cited and flags[path]["event"] == source:
            supported.add(path)
    return dict(hits=len(predicted & FAULTS), false_alarms=len(predicted - FAULTS),
                missed=len(FAULTS - predicted), exact=len(supported))


def replay(directory=DATA):
    def result(name, packet):
        row = json.loads((directory / f"{name}.json").read_text())
        if row["sha256"] != digest(packet) or row["options"] != OPTIONS or row["finish"] != "stop":
            raise ValueError(f"{name} packet or review changed")
        return decode(row["response"])

    rows = {}
    for name, packet in packets():
        flags = result(name, packet)["flags"]
        rows[name] = score(packet, flags)
        if name == "whole":
            warning = grounded(packet, flags)
    for name, feedback in (("silent", {}), ("warned", warning)):
        config = result(name, handoff(feedback))
        if set(config) != set(PROPOSED):
            raise ValueError("Incomplete submission")
        rows[name] = dict(correct=sum(config[k] == v for k, v in EXPECTED.items()),
                          regressions=sum(config[k] != EXPECTED[k] for k in set(EXPECTED) - FAULTS))
    return rows


if __name__ == "__main__":
    print(json.dumps(replay(), indent=2))
