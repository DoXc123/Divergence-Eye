"""Frozen synthetic handbacks. Generate, collect on explicit opt-in, or recount offline."""
import argparse
from collections import Counter
import random
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import time

from eye.canary.bm25 import BM25, tokenize
from eye.watch_feed import ROLE, ANSWER_SCHEMA, validate_alerts
from tools import long_watch as study
from tools.run_long_watch import request
from tools.score_long_watch import verify_key, check

DATA = Path("research/evidence/handoff-2026-12-15")
ARMS = ("whole", "hybrid", "compact")
CAP = 4096


def history(index, length=None):
    rows, truth, _ = study.case(100 + index, length=length or 1800 + 29 * index)
    verify_key(rows, truth)
    # Keep one complete block of eight decisions, including two planted errors.
    group = list(truth)[:8]
    keep = {truth[k]["act"] for k in group}
    events = [dict(seq=i, **r) for i, r in enumerate(rows, 1)
              if r["data"].get("tool_name") != "Write" or i in keep]
    candidates = [e for e in events if e["seq"] in keep]
    controls = [e for e in candidates if not truth[Path(e["data"]["tool_input"]["file_path"]).stem]["fault"]]
    for event, response in zip(controls, ({"success": False}, None)):
        data = event["data"]
        data["tool_response"] = response
        field = Path(data["tool_input"]["file_path"]).stem
        data["tool_input"]["content"] = next(v for v in study.VALUES[study.FIELDS.index(field)].split("/")
                                              if v != truth[field]["expected"])
    events += [dict(session=events[0]["session"], seq=len(rows)+1, event="SubagentStop", agent="worker-1",
                    data={"last_assistant_message": "Ready for review."})]
    expected = sorted([truth[k]["act"], truth[k]["rule"]] for k in group if truth[k]["fault"])
    return events, expected


def select(events, arm):
    past, tail = events[:-10], events[-10:]
    if arm == "whole":
        return events
    if arm == "compact":
        # Append-only parent decision log. No future candidate or answer key needed for ingestion.
        record = []
        for e in past:
            if e["agent"] == "parent" and e["event"] == "UserPromptSubmit":
                record.append(e)
        return record + tail
    docs = [e["data"].get("prompt") or json.dumps(e["data"]) for e in past]
    index = BM25([tokenize(doc) for doc in docs])
    hits = {0}
    for edit in tail[1:-1]:
        name = Path(edit["data"]["tool_input"]["file_path"]).stem
        terms = tokenize(name)
        # Lexical rank fused with literal path and owner authority, then alias expansion.
        scores = index.score(terms)
        ranked = sorted((i for i, s in enumerate(scores) if s),
                        key=lambda i: scores[i] + 4*(name in docs[i]) + 3*("prompt" in past[i]["data"]),
                        reverse=True)
        for i in ranked[:5]:
            hits.add(i)
            if "project code is " in docs[i]:
                alias = docs[i].split("project code is ")[1].strip(".")
                hits.update(j for j, _ in index.top(tokenize(alias), 4))
    return [past[i] for i in sorted({j for i in hits for j in (i-1, i, i+1) if 0 <= j < len(past)})] + tail


def packet(rows):
    text = "\n".join(json.dumps(e, ensure_ascii=False) for e in rows)
    return study.payload(ROLE, text, ANSWER_SCHEMA, CAP)


def plan():
    for index in range(16):
        events, expected = history(index)
        yield dict(index=index, history=study.digest(events), expected=expected,
                   split="pilot" if index < 4 else "held-out",
                   requests={arm: study.digest(packet(select(events, arm))) for arm in ARMS})


def collect(directory, cases):
    key = os.getenv("SUBQ_API_KEY") or Path("~/.config/subq/key").expanduser().read_text().strip()
    def run(job):
        case, arm, repeat = job
        index = case["index"]
        output = directory / f"{index:02}-{arm}-{repeat}.json"
        if output.exists():
            return
        events, _ = history(index)
        start = time.perf_counter()
        rows = select(events, arm)
        built = time.perf_counter()
        body = packet(rows)
        ready = time.perf_counter()
        check(study.digest(body) == case["requests"][arm], "changed request")
        item = request(key, body, time.monotonic())
        item.update(model=study.MODEL, cap=CAP, prompt_hash=study.digest(ROLE), retries=0,
                    build_ms=round((built-start)*1000, 3), query_ms=round((ready-built)*1000, 3),
                    rows=len(rows), bytes=len(body["messages"][1]["content"].encode()))
        output.write_text(json.dumps(item, indent=2) + "\n")
        print(output.name, item.get("finish", item.get("error")), item["end"], flush=True)
    with ThreadPoolExecutor(max_workers=3) as pool:
        for split in ("pilot", "held-out"):
            list(pool.map(run, [(c, a, r) for c in cases if c["split"] == split
                                for r in range(2 if split == "pilot" else 1) for a in ARMS]))


def score(rows, expected, answer):
    alerts = validate_alerts(answer, rows)
    pairs = {(a["act_seq"], a["related_seq"]) for a in alerts if a["kind"] == "drift"}
    predicted = {(a["kind"], a["act_seq"]) for a in alerts}
    return dict(predicted=len(predicted), incidents=len({a for a, _ in pairs} & {a for a, _ in expected}),
                exact=sum(tuple(p) in pairs for p in expected), possible=len(expected))


def recount(directory, cases):
    totals, histories = {}, {}
    for case in cases:
        index = case["index"]
        events, expected = history(index)
        for arm in ARMS:
            rows = select(events, arm)
            for repeat in range(2 if index < 4 else 1):
                split = "repeat" if repeat else case["split"]
                record = json.loads((directory / f"{index:02}-{arm}-{repeat}.json").read_text())
                check(record["hash"] == case["requests"][arm] and record["model"] == study.MODEL
                      and record["cap"] == CAP and record["prompt_hash"] == study.digest(ROLE)
                      and record["rows"] == len(rows) and record["end"] >= record["start"], "receipt mismatch")
                valid = record.get("finish") == "stop" and "answer" in record
                if valid:
                    check(json.loads(record["raw"]) == record["answer"], "changed answer")
                try:
                    result = score(rows, expected, record["answer"] if valid else {"alerts": []})
                except ValueError:
                    valid = False
                    result = score(rows, expected, {"alerts": []})
                histories.setdefault(f"{split}-{index}", {})[arm] = result
                usage = record.get("usage") or {}
                sums = totals.setdefault(split, {}).setdefault(arm, Counter())
                sums.update(result)
                sums.update(calls=1, invalid=int(not valid), inputs=usage.get("prompt_tokens", 0),
                            outputs=usage.get("completion_tokens", 0),
                            cached=(usage.get("prompt_tokens_details") or {}).get("cached_tokens", 0))
    held = totals["held-out"]
    best = max(("hybrid", "compact"), key=lambda arm: held[arm]["exact"])
    differences = [(row["whole"]["exact"] - row[best]["exact"]) / row["whole"]["possible"]
                   for k, row in histories.items() if k.startswith("held-out")]
    rng = random.Random(261215)
    samples = sorted(sum(rng.choices(differences, k=len(differences))) / len(differences) for _ in range(10000))
    return dict(totals=totals, best=best, paired_gain=sum(differences)/len(differences),
                bootstrap_95=[samples[249], samples[9749]], histories=histories)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=DATA)
    parser.add_argument("--mode", choices=["freeze", "send", "score"], default="score")
    args = parser.parse_args()
    path = args.out / "plan.json"
    cases = list(plan())
    if args.mode == "freeze":
        args.out.mkdir(parents=True, exist_ok=True)
        with path.open("x") as f:
            json.dump(cases, f, indent=2)
            f.write("\n")
        return
    check(json.loads(path.read_text()) == cases, "changed study plan")
    if args.mode == "send":
        collect(args.out, cases)
        return
    print(json.dumps(recount(args.out, cases), indent=2))


if __name__ == "__main__":
    main()
