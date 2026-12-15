"""Rebuild the archived cockpit from the reviewed build extract, never a local journal."""
import argparse
import json

from eye.mission import ROOT, atomic, canonical, digest, file_digest, ordered
from eye.mission_plan import read_plan

RECORD = ROOT / "research/evidence/mission-2026-12-15/build.json"
PLAN = ROOT / "examples/mission/plan.json"
OUTPUT = ROOT / "viewer/mission-data.js"


def replay(compare=False):
    data = json.loads(RECORD.read_text(encoding="utf-8"))
    plan = read_plan(PLAN)
    if digest(plan) != data["plan_hash"]:
        raise ValueError("Archived plan changed")
    steps = []
    fingerprints = {}
    events = data["events"]
    for i, event in enumerate(events, 1):
        if event["seq"] != i or (i > 1 and event["at"] < events[i - 2]["at"]):
            raise ValueError("Build record out of order")
    for item in ordered(plan["milestones"]):
        name = item["id"]
        status, reason = data["statuses"][name]
        if status == "verified":
            proof = data["proofs"][name]
            if (proof["plan"] != data["plan_hash"] or
                    set(proof["inputs"]) != set(item["files"] + item["checks"]) or
                    proof["dependencies"] != {dep: fingerprints[dep] for dep in item["requires"]}):
                raise ValueError(f"{name}: inconsistent evidence")
            checks = [e for e in events if e["task"] == name and e["kind"] in ("failed", "verified", "stale")]
            if not checks or checks[-1]["kind"] != "verified" or checks[-1]["message"] != reason:
                raise ValueError(f"{name}: missing verification event")
            fingerprints[name] = digest(proof)
            if compare:
                for path, expected in proof["inputs"].items():
                    if not expected or file_digest(ROOT, path) != expected:
                        raise ValueError(f"Current file differs from the archived build: {path}")
        elif compare:
            raise ValueError(f"{name}: build still open")
        steps.append(dict(item, status=status, reason=reason))
    return dict(plan, plan_hash=data["plan_hash"], at=data["at"], events=events, milestones=steps)


def render():
    return "window.MISSION_REPLAY = " + canonical(replay()) + ";\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare generated data with the archived evidence")
    parser.add_argument("--compare", action="store_true", help="also check current source hashes against the build")
    args = parser.parse_args()
    if args.compare:
        replay(compare=True)
    if args.check or args.compare:
        if OUTPUT.read_text(encoding="utf-8") != render():
            parser.error("Archived mission data is stale")
        print("Mission replay verified" + (" against current files" if args.compare else ""))
    else:
        atomic(OUTPUT, render())


if __name__ == "__main__":
    main()
