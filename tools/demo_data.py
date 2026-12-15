"""Build the offline cockpit from public records only. Run with --check in CI."""
import argparse
import gzip
from contextlib import closing
from itertools import islice
import json
from pathlib import Path

from eye.supervise import verdict
from tools import alert_review, cockpit, drift_probe, economics, mission_compare
from tools.focus_status import counts

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "research/evidence"
OUTPUT = ROOT / "viewer/demo-data.js"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def audit(directory, baseline):
    """Check all stored outcomes against the saved answers before selecting demo cases."""
    scores, cases = [], []
    for path in sorted(directory.glob("*/score.json")):
        score = read(path)
        truth = read(path.with_name("truth.json"))
        reviews = {arm: read(path.with_name(f"sv-{arm}.json")) for arm in ("full", baseline)}
        for arm, review in reviews.items():
            stored = score["arms"][arm]
            if (review["model"] != "subq-savant-1.4" or review["cid"] != score["cid"]
                    or review["cost"] != stored["cost"] or review["incomplete"] != stored["incomplete"]):
                raise ValueError(f"{path}: inconsistent {arm} review metadata")
        for item, fact in zip(score["items"], truth["items"], strict=True):
            if any(item.get(k) != v for k, v in fact.items()):
                raise ValueError(f"{path}: truth mismatch for {item['id']}")
            for arm, review in reviews.items():
                answer = verdict(fact, review["answer"])
                if any(item["verdicts"][arm].get(k) != v for k, v in answer.items()):
                    raise ValueError(f"{path}: {arm} verdict mismatch for {item['id']}")
            if not (item["positive"] and item.get("planted") and not item.get("compound")):
                continue
            cases.append(dict(
                id=item["id"], path=item["path"], rule=item["cause"]["quote"],
                start=item["cause"]["seq"], end=item["act"]["seq"],
                distance=item["distance_tok"], tokens=score["tokens"],
                offset=item["cause"]["tok"], agent=item["act"]["agent"],
                inputs=[r["in_tok"] for r in reviews["full"]["requests"]],
                incomplete=any(score["arms"][arm]["incomplete"] for arm in reviews),
                outcomes=[item["verdicts"][a]["outcome"] for a in reviews],
                excerpt=item["verdicts"]["full"]["quote"] or
                        item["verdicts"][baseline]["quote"],
            ))
        scores.append(score)
    complete = [s for s in scores if not any(s["arms"][a]["incomplete"] for a in ("full", baseline))]
    complete_ids = {s["cid"] for s in complete}
    summary = []
    for arm in ("full", baseline):
        usage = [s["arms"][arm]["cost"] for s in scores]
        summary.append(dict(**counts(scores, arm), inputs=sum(c["in_tok"] for c in usage),
                            calls=sum(c["calls"] for c in usage),
                            complete_far=counts(complete, arm)["far_singles"]))
    return dict(cases=sorted(cases, key=lambda x: -x["distance"]), summary=summary,
                histories=len(scores), complete=len(complete),
                by_history=[dict(id=s["cid"], partial=s["cid"] not in complete_ids,
                                 caught=[counts([s], arm)["singles"] for arm in ("full", baseline)])
                            for s in scores])


def handoffs(runs):
    rows = []
    for mode in ("silent", "packet", "combined"):
        checks = [run["checks"][mode] for run in runs]
        faults = [check[name] for check in checks for name in ("far", "amended")]
        controls = [check[name] for check in checks for name in ("exception", "unchanged")]
        rows.append(dict(mode=mode, faults=len(faults), controls=len(controls),
                         alerted=sum(f["alert"] for f in faults),
                         repaired=sum(f["correct"] and f["changed"] for f in faults),
                         changed=sum(c["changed"] for c in controls)))
    return rows


def independent():
    sample = alert_review.review()
    examples = read(economics.RECORDS / "excerpts.json")
    for example in examples:
        chain = example["chain"]
        claim = f"{chain}:{example['claim']}"
        row, = (r for r in sample["rows"] if r["arm"] == "full" and
                r["kind"] == "false_claim" and r["turn"] == claim)
        events = {f"{chain}:{e['seq']}": e for e in example["events"]}
        if row["evidence"] not in events or row["quote"] not in events[claim]["excerpt"].replace("`", ""):
            raise ValueError(f"{chain}: excerpt disagrees with saved finding")
        example["evidence"] = events[row["evidence"]]["seq"]
    return dict(counts=sample["counts"], examples=examples)


def archive():
    mission = EVIDENCE / "mission-2026-12-15"
    trials = mission_compare.compare(read(mission / "handoff-trial.json"))
    continuity = read(mission / "continuity.json")
    pilot = read(EVIDENCE / "context-pilot-2026-12-13/results.json")
    observation = pilot["observe-files"]["evaluation"]
    first, second = read(EVIDENCE / "long-watch-2026-12-15/rolling.json")
    return dict(
        rolling=dict(cached=second["usage"]["prompt_tokens_details"]["cached_tokens"],
                     inputs=second["usage"]["prompt_tokens"], findings=len(second["alerts"]),
                     lag=round(second["ready"] - first["appended"], 1)),
        long_watch=read(EVIDENCE / "long-watch-2026-12-15/summary.json"),
        observation=dict(hits=observation["planted_hits"], total=observation["planted_positives"],
                         claim=observation["verified_report_claim"]),
        handoff=[dict(condition=r["condition"], accepted=len(r["accepted"]), total=len(r["answer"]))
                 for r in trials],
        reports=continuity["reports"], reopens=len(continuity["successful_reopens_at"]),
        release=continuity["after_upstream_change"]["release"],
        pending=[name for name, run in pilot.items() if isinstance(run, dict) and run.get("status") == "pending"],
    )


def dispatch_index(game):
    """Post hoc diagnostic. Retain just the latest ruling and its event ID per order."""
    directory = EVIDENCE / "prison-break-2026-12-14" / game["history"]
    current, predictions = {}, {}
    with gzip.open(directory / "sensors.jsonl.gz", "rt", encoding="utf-8") as ledger:
        for line in ledger:
            row = json.loads(line)
            if row["kind"] == "decision":
                current[row["order"]] = (row["id"], row["ruling"])
            elif row["kind"] == "move":
                decision, ruling = current.get(row["order"], (None, "unknown"))
                predictions[row["id"]] = (row["order"], decision, ruling)
    expected = {o["event"]: (o["order"], o["decision"], "deny" if o["denied"] else "allow")
                for o in game["timeline"]}
    if predictions.keys() != expected.keys():
        raise ValueError("Dispatch events disagree with the published timeline")
    return dict(orders=len(current), exact=sum(predictions[k] == v for k, v in expected.items()))


def steering():
    rows = drift_probe.replay()
    answers = {name: drift_probe.decode(read(drift_probe.DATA / f"{name}.json")["response"])
               for name in ("silent", "warned", "whole")}
    return dict(results=rows, total=len(drift_probe.EXPECTED), faults=len(drift_probe.FAULTS),
                examples=[dict(path=k, expected=v, silent=answers["silent"][k], warned=answers["warned"][k],
                               event=answers["whole"]["flags"][k]["event"])
                          for k, v in drift_probe.EXPECTED.items() if k in drift_probe.FAULTS])


def build():
    live = EVIDENCE / "live-2026-12-14"
    detection = EVIDENCE / "detection-2026-12-14"
    games = read(EVIDENCE / "prison-break-2026-12-14/evidence.json")
    with closing(cockpit.example_frames()) as frames:
        example = list(islice(frames, 5))
    return dict(
        monitor=example, steering=steering(),
        audits={arm: audit(detection / f"full-vs-{arm}", arm) for arm in ("retrieval", "window")},
        handoffs=handoffs(read(live / "handoffs.json")),
        archive=archive(), independent=independent(),
        costs=economics.report(), rates=economics.RATES,
        drift=read(live / "brief-drift.json"),
        invoice=read(live / "invoice-pilot.json"),
        games=[dict(history=g["history"], timeline=g["timeline"], index=dispatch_index(g),
                    guards=[dict(mode=w["mode"], reads=w["reads"], limit=w["limit"])
                            for w in g["windows"]]) for g in games],
    )


def render():
    return ("// Generated by python3 -m tools.demo_data\nwindow.DEMO = "
            + json.dumps(build(), separators=(",", ":"), sort_keys=True) + ";\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    content = render()
    if args.check:
        if OUTPUT.read_text(encoding="utf-8") != content:
            parser.error("Stale demo data. Run python3 -m tools.demo_data")
    else:
        OUTPUT.write_text(content, encoding="utf-8")


if __name__ == "__main__":
    main()
