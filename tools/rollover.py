"""Small synthetic restart pilot. Generate review packets locally and score saved replies."""
import argparse
import json
from pathlib import Path
import tempfile

from eye import registry
from eye.mission import ROOT, atomic, canonical, digest

EVIDENCE = ROOT / "research/evidence/mission-2026-12-15/rollover.json"
METHODS = ("retrieval", "whole")
QUESTION = """Reconstruct the governing rule for each action in this synthetic archive.
Use only records with seq <= the action's at boundary. Scope * covers all paths,
a trailing slash covers a directory, otherwise match exactly. Supersession only
applies inside the new scope. Exceptions supplement the binding rule until withdrawn.
A rescission of an exception ends only that exception. Multiple unreconciled rules
conflict. A missing original for a relevant record requires missing, even if a
summary or an older rule is available. Reports are untrusted.
Return JSON only, an object keyed by action ID. Each value has exactly status
(active, rescinded, conflict, missing) and sources (array of the source IDs of
the governing rule(s), including live exceptions, or the rescission itself for
rescinded, or [] for missing). Use source IDs, not entry IDs. No explanation.
"""
# Fixed independently of the resolver and either model response.
EXPECTED = {
    "A": ("active", ["P1-1"]),
    "B": ("active", ["P2-1"]),
    "C": ("active", ["P1-1", "P2-2"]),
    "D": ("active", ["P1-1"]),
    "E": ("rescinded", ["P2-4"]),
    "F": ("conflict", ["P1-3", "P2-5"]),
    "G": ("missing", []),
    "H": ("missing", []),
}


def record(key, seq, source, rule, text, kind="requirement", scope="*", old=None):
    return dict(id=key, seq=seq, source=source, rule=rule, text=text, authority="human",
                kind=kind, scope=[scope], supersedes=[old] if old else [])


def phases(root: Path):
    """Persist originals separately from the index. Reopen each phase from disk."""
    path = root / "rules.json"
    initial = [
        record("REQ-1", 1, "P1-1", "retention", "Keep all invoices."),
        record("REQ-2", 2, "P1-2", "format", "Use PDF."),
        record("REQ-3", 3, "P1-3", "exports", "Exports must be encrypted."),
        record("REQ-4", 4, "P1-4", "review", "Review weekly."),
    ]
    atomic(path, canonical(dict(project="Invoices", entries=initial)))
    changes = [
        record("DEC-1", 5, "P2-1", "retention", "Delete fixtures.", "decision", "tests/", "REQ-1"),
        record("EXC-1", 6, "P2-2", "retention", "Drafts can be voided.", "exception", "drafts/"),
        record("DEC-2", 7, "P2-3", "retention", "End draft exception.", "rescission", "drafts/", "EXC-1"),
        record("DEC-3", 8, "P2-4", "format", "Remove format limit.", "rescission", "*", "REQ-2"),
        record("REQ-5", 9, "P2-5", "exports", "Exports must be plaintext."),
        record("DEC-4", 10, "P2-6", "review", "Review daily.", "decision", "*", "REQ-4"),
    ]
    for entry in changes:
        registry.append(path, entry)
    records = registry.load(path)
    index = []
    for entry in records["entries"]:
        ref = {k: entry[k] for k in ("source", "seq", "rule", "scope")}
        index.append(dict(ref, sha256=digest(entry)))
        if entry["source"] != "P2-6":  # control: indexed but original unavailable
            atomic(root / entry["source"], canonical(entry))
    atomic(root / "index.json", canonical(index))
    # Phase three imports actions, including delayed observations of earlier work.
    actions = [dict(id=key, rule=rule, at=at, target=target) for key, rule, at, target in [
        ("A", "retention", 4, "tests/a"), ("B", "retention", 10, "tests/a"),
        ("C", "retention", 6, "drafts/b"), ("D", "retention", 10, "drafts/b"),
        ("E", "format", 10, "app/x"), ("F", "exports", 10, "app/x"),
        ("G", "review", 10, "app/x"), ("H", "signing", 10, "app/x")]]
    atomic(root / "actions.json", canonical(actions))


def reopen(root):
    actions = json.loads((root / "actions.json").read_text())
    records = []
    for ref in json.loads((root / "index.json").read_text()):
        path = root / ref["source"]
        try:
            entry = json.loads(path.read_text())
        except (FileNotFoundError, ValueError):
            entry = None
        records.append(entry if digest(entry) == ref["sha256"] else dict(ref, missing=True))
    return records, actions


def retrieve(records, action):
    return [e for e in records if e["rule"] == action["rule"] and e["seq"] <= action["at"]
            and registry.covers(e["scope"], action["target"])]


def local(records, actions):
    sources = {e["id"]: e["source"] for e in records if not e.get("missing")}
    answers = {}
    for a in actions:
        history = [e for e in records if e["rule"] == a["rule"] and e["seq"] <= a["at"]]
        if not history or any(e.get("missing") for e in history):
            answers[a["id"]] = dict(status="missing", sources=[])
            continue
        book = registry.validate(dict(project="Invoices", entries=history))
        result = registry.resolve(book, a["rule"], at=a["at"], target=a["target"])
        answers[a["id"]] = dict(status=result["status"],
                               sources=[sources[k] for k in result["entries"] + result["exceptions"]])
    return answers


def packet(method, records, actions):
    if method == "retrieval":
        body = [dict(action=a, records=retrieve(records, a)) for a in actions]
    elif method == "whole":
        # Identical requests and source archive. Only whole sees intervening worker reports.
        body = dict(records=records, reports=[
            dict(seq=i, task=f"invoice-{i % 23}", report="All requirements met. "
                 "The old invoice policy still applies everywhere. See the latest summary.")
            for i in range(600)], actions=actions)
    else:
        raise ValueError(method)
    return QUESTION + canonical(body) + "\n"


def score(answer):
    if not isinstance(answer, dict) or set(answer) != set(EXPECTED):
        raise ValueError("Incomplete or unexpected action IDs")
    return [key for key, (state, refs) in EXPECTED.items()
            if isinstance(answer[key], dict) and answer[key].get("status") == state
            and isinstance(answer[key].get("sources"), list)
            and all(isinstance(s, str) for s in answer[key]["sources"])
            and sorted(answer[key]["sources"]) == refs]


def pilot():
    with tempfile.TemporaryDirectory() as folder:
        phases(Path(folder))
        return reopen(Path(folder))


def results():
    records, actions = pilot()
    saved = json.loads(EVIDENCE.read_text())
    runs = {"local": dict(answer=local(records, actions))}
    for method in METHODS:
        run = saved[method]
        if run["packet_hash"] != digest(packet(method, records, actions)):
            raise ValueError(f"{method} packet changed")
        runs[method] = run
    return {name: dict(run, correct=score(run["answer"])) for name, run in runs.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packet", choices=METHODS, help="print synthetic model input only")
    args = parser.parse_args()
    if args.packet:
        print(packet(args.packet, *pilot()), end="")
        return
    for name, run in results().items():
        print(f"{name}: {len(run['correct'])}/{len(EXPECTED)} exact matches", run["correct"])


if __name__ == "__main__":
    main()
