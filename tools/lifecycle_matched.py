"""Recount the matched comparison of the register lifecycle trial from its saved runs. Needs no model key.

It also lists stray entries: text in force that states none of the project's rules.

A project counts at a size only when both the whole-history reader (big-big) and the windowed reader with search
(small-small) returned a register. The trial's own scorer, `tools.register_lifecycle_trial score`, applies the preset
marks, where a failed run counts as zero.

    python3 -m tools.lifecycle_matched
"""
from collections import Counter
import json
from pathlib import Path
import sys

from eye import registry
from tools.register_lifecycle_trial import CELLS, FAMILIES, PATTERNS, SIZES, has, scenario

DATA = Path(__file__).resolve().parents[1] / "research/evidence/register-lifecycle-2026-12-18"


def pairs(folder, first="big-big", second="small-small"):
    def load(family, size, cell):
        path = folder / "runs" / f"{family}-{size}-{cell}.json"
        row = json.loads(path.read_text()) if path.exists() else {"error": "missing"}
        return None if row.get("error") else row

    for size in SIZES:
        for family in FAMILIES:
            whole, search = load(family, size, first), load(family, size, second)
            if whole and search:
                yield size, family, whole, search


def recount(folder):
    sizes, kinds = {}, {name: [0, 0, 0] for name in PATTERNS}
    record, misses = Counter(), Counter()
    for size, family, whole, search in pairs(folder):
        row = sizes.setdefault(size, [0, 0, 0])
        row[:] = [row[0] + whole["right"], row[1] + search["right"], row[2] + whole["rules"]]
        record["ahead" if whole["right"] > search["right"] else
               "tied" if whole["right"] == search["right"] else "behind"] += 1
        for name in PATTERNS:
            found = whole["outcome"][name] == "right", search["outcome"][name] == "right"
            kinds[name] = [kinds[name][0] + found[0], kinds[name][1] + found[1], kinds[name][2] + 1]
        if search["outcome"]["reverted-late"] != "right":
            case = scenario(family, SIZES[size])
            revert = next(event for event in case["events"] if event["kind"] == "revert")
            number = int(revert["ids"][0][1:])
            asked = any(item["event"] == number for item in search["stats"]["questions"])
            misses["asked the owner" if asked else "did not ask"] += 1
    return dict(sizes=sizes, kinds=kinds, projects=dict(record), reverts_search_missed=dict(misses))


def updates(folder):
    """Both readers update the same register, written by one whole-history read. Only the update differs."""
    sizes, reverts, others = {}, [0, 0, 0], [0, 0, 0]
    record: Counter = Counter()
    for size, _, whole, search in pairs(folder, "big-big", "big-small"):
        row = sizes.setdefault(size, [0, 0, 0])
        row[:] = [row[0] + whole["right"], row[1] + search["right"], row[2] + whole["rules"]]
        record["ahead" if whole["right"] > search["right"] else
               "tied" if whole["right"] == search["right"] else "behind"] += 1
        for name in PATTERNS:
            into = reverts if name == "reverted-late" else others
            into[:] = [into[0] + (whole["outcome"][name] == "right"), into[1] + (search["outcome"][name] == "right"),
                       into[2] + 1]
    return dict(sizes=sizes, projects=dict(record), late_reverts=reverts, other_rules=others)


def strays(folder):
    """Entries in force that state no rule of the project, by the reader that last changed the register."""
    result = {reader: dict(registers=0, with_strays=0, tasks=[], overwritten=[]) for reader in ("whole", "windowed")}
    for size in SIZES:
        for family in FAMILIES:
            case = scenario(family, SIZES[size])
            known = lambda text: any(has(text, rule["marker"]) or any(stem.lower() in text.lower() for stem in rule["stems"])
                                     for rule in case["rules"])
            reverts = {item for event in case["events"] if event["kind"] == "revert" for item in event["ids"]}
            for cell in CELLS:
                path = folder / "runs" / f"{family}-{size}-{cell}.json"
                row = json.loads(path.read_text()) if path.exists() else dict(error="missing")
                if row.get("error"):
                    continue
                book, found = row["register"], []
                by_id = {item["id"]: item for item in book["entries"]}
                for state in registry.in_force(book, at=registry.boundary(book)) if by_id else []:
                    if state["status"] == "active":
                        found += [by_id[key] for key in state["entries"] + state["exceptions"] if not known(by_id[key]["text"])]
                item = result["whole" if cell.endswith("big") else "windowed"]
                item["registers"] += 1
                item["with_strays"] += bool(found)
                for entry in found:  # A placeholder after a late revert hides a real rule. The rest came from one-off tasks.
                    number = entry["source"].split(" ", 1)[0].removeprefix("event:")
                    item["overwritten" if f"M{number}" in reverts else "tasks"].append(
                        f"{family}-{size}-{cell}: {entry['text']}")
    return result


if __name__ == "__main__":
    chosen = Path(sys.argv[1]) if len(sys.argv) > 1 else DATA
    print(json.dumps(dict(recount(chosen), updates=updates(chosen), strays=strays(chosen)), indent=1))
