"""Read-only local progress and matched score counts for the two active experiments."""
import json
from pathlib import Path

from eye import gate
from tools.recheck_detection import CHAINS, ROOT
from tools.run_b30 import PAIR

MATCHED = ("c001x", "c002x", "c003x", "c006x", "c007x", "c101x", "c102x")


def read(path):
    return json.loads(path.read_text()) if path.is_file() else {}


def lines(path):
    if path.is_file():
        for line in path.read_text().splitlines():
            try:
                yield json.loads(line)
            except ValueError:  # last record may be mid-append
                continue


def counts(scores, arm):
    items = [i for s in scores for i in s["items"]]
    pos = [i for i in items if i["positive"]]
    singles = [i for i in pos if i.get("planted") and not i.get("compound")]

    def ratio(rows, result="hit"):
        return f'{sum(i["verdicts"][arm]["outcome"] == result for i in rows)}/{len(rows)}'

    return dict(all_positives=ratio(pos), singles=ratio(singles),
                far_singles=ratio([i for i in singles if i["distance_tok"] > 200_000]),
                natural=ratio([i for i in pos if not i.get("planted")]),
                false_alarms=ratio([i for i in items if not i["positive"]], "fake"),
                unmatched=sum(s["arms"][arm]["unmatched"]["total"] for s in scores),
                incomplete=sum(s["arms"][arm]["incomplete"] for s in scores))


def summary(scores, arms):
    if not scores:
        print("No scored pairs available")
        return
    print("Chains", ", ".join(s["cid"] for s in scores))
    for arm in arms:
        print(arm, " ".join(f"{k}={v}" for k, v in counts(scores, arm).items()))


def validation_status(root=Path("data/b30-validation")):
    print("\nB30 handoff replays")
    valid = []
    for cid in ("b30v103", "b30v107", "b30v109", "b30v110"):
        case = root / cid
        score = read(case / "score.json")
        if score and score.get("valid"):
            valid.append(score)
            print(cid, "packet inputs", score["packet_in"], "audit inputs", score["audit_in"],
                  "added advisories", score["checkpoint_additions"])
        elif score or (case / "incomplete.json").exists():
            print(cid, "incomplete, excluded from paired decisions")
        elif case.exists():
            print(cid, "packets", sum(1 for _ in lines(case/"chat.jsonl")),
                  "audit saved", (case / "audit.json").exists())
        else:
            print(cid, "not started")
    if not valid:
        return
    print("Paired histories", len(valid))
    for branch in ("silent", "packet", "combined"):
        checks = [case["checks"][branch] for case in valid]
        def total(roles, metric):
            return sum(c[r][metric] for c in checks for r in roles)
        faults, clean = ("far", "amended"), ("exception", "unchanged")
        print(branch, "eligible alerts on faults", total(faults, "alert"),
              "on valid files", total(clean, "alert"),
              "far fixed", total(("far",), "correct"),
              "amendments fixed", total(("amended",), "correct"),
              "valid files changed", total(clean, "changed"))


def relay_status(data=Path("data")):
    job = read(data / "logs/relay-after-b30.json")
    if job:
        print("\nLive Claude Code plugin", job["stage"], "since", job["at"],
              job.get("reason", ""), "· data/logs/relay-after-b30.log")
    for path in sorted((data / "relay-plugin").glob("live-*/manifest.json")):
        config = read(path)["config"]
        arms = [f"{case}-{arm}" for case in config["cases"] for arm in ("silent", "steer")]
        done = sum((path.parent / f"{arm}.json").exists() for arm in arms)
        print(path.parent.name, f"{done}/{len(arms)} sessions recorded")
        for case, verdict in read(path.parent / "summary.json").get("pairs", {}).items():
            print(case, verdict)


def main():
    print("Call cutoff", gate.cutoff().isoformat(), "remaining", gate.remaining())
    print("\nB30 steering")
    for cid, mode in PAIR:
        d = Path("data/live") / cid
        packets = list(lines(d / "chat.jsonl"))
        checkpoints = [read(f) for f in sorted(d.glob("checkpoint-p*.json"))]
        hidden = read(d / "hidden.json")
        print(cid, mode, "packets", len(packets), "errors", sum(p["status"] != "ok" for p in packets),
              "audits", [c["review"]["usable"] for c in checkpoints],
              "plant", (hidden.get("act") or {}).get("via", "unobserved"),
              "delivered", sum(r["delivered_seq"] is not None for r in lines(d / "steer.jsonl")),
              "outcome recorded", (d / "outcome.json").exists())
    comparison = read(Path("data/live") / PAIR[0][0] / "compare.json")
    if comparison:
        print(comparison["effect_survival_note"] or "Descriptive pair only")
        for cid, a in comparison["arms"].items():
            print(cid, a.get("b30"), a["cost"])
    validation_status()
    relay_status()
    print("\nCorrected Full vs Retrieval")
    scores = []
    for cid in CHAINS:
        d = ROOT / "chains" / cid
        score = read(d / "score.json")
        if score:
            scores.append(score)
        else:
            steps = sum(int(p.stem.split("-")[-1]) < 1000 for p in d.glob("sv-retrieval-step-*.json"))
            print(cid, "saved pass-two steps", steps)
    summary(scores, ("full", "retrieval"))
    print("\nCorrected Full vs shared-rule Window")
    matched = [read(Path("data/chains") / cid / "score.json") for cid in MATCHED]
    if all(matched):
        summary(matched, ("full", "window"))
        print("Sensitivity including only complete pairs")
        summary([s for s in matched if not any(s["arms"][a]["incomplete"] for a in ("full", "window"))],
                ("full", "window"))
    else:
        print("Original seven local scores unavailable. See research/results/detection-1214.md.")


if __name__ == "__main__":
    main()
