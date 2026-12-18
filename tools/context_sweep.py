"""Study 1 cap sweep: one Savant reviewer, one case, more raw history.

Freeze the plan first. `--mode send` is an explicit paid action and needs a
SubQ key and an approved budget. `--mode score` recounts saved answers offline.

Each arm keeps complete events only. The candidate tail is never split or
dropped; if it alone exceeds the cap the case is marked over-cap instead of
silently changing the question.
"""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import random
import time

from eye.contract import api_tokens
from tools import handoff_benchmark as handoff
from tools import long_watch as study
from tools.run_long_watch import request
from tools.score_long_watch import check

DATA = Path(".eye/context-sweep")
CAPS = (("cap-32k", 32_000), ("cap-200k", 200_000), ("cap-1m", 1_000_000), ("open", 3_200_000))
ARMS = tuple(name for name, _ in CAPS) + ("compact", "hybrid")
EXTRA_ARMS = ("compact-hybrid", "register-reopen", "register-latest")
# Research-only arms. register-latest scored 44/48 against the register's 45/48, so the product does not use it.
# It stays runnable so the saved result can be reproduced.
CHOICES = ARMS + EXTRA_ARMS
TAIL = 10
REOPEN_BUDGET = 2_000
LATEST_BUDGET = 2_000
# Archived reference rates from research/evidence/review-2026-12-14.
INPUT_USD_PER_TOKEN = 0.10 / 1_000_000
OUTPUT_USD_PER_TOKEN = 0.50 / 1_000_000


def line(event):
    return json.dumps(event, ensure_ascii=False)


def bounded(events, cap):
    """Keep the newest complete events that fit, always retaining the tail."""
    tail, past = events[-TAIL:], events[:-TAIL]
    used = sum(api_tokens(len(line(event)) + 1) for event in tail)
    kept = []
    for event in reversed(past):
        cost = api_tokens(len(line(event)) + 1)
        if used + cost > cap:
            break
        kept.append(event)
        used += cost
    return list(reversed(kept)) + tail, max(0, used - cap), len(past) - len(kept)


def packet(rows, output_cap):
    text = "\n".join(line(event) for event in rows)
    return study.payload(handoff.ROLE, text, handoff.ANSWER_SCHEMA, output_cap)


def rows_for(events, arm):
    if arm == "register-latest":
        base = handoff.select(events, "compact")
        record, tail = base[:-TAIL], base[-TAIL:]
        wanted = []
        for event in tail:
            path = ((event.get("data") or {}).get("tool_input") or {}).get("file_path")
            if path and Path(path).stem not in wanted:
                wanted.append(Path(path).stem)
        latest = {}
        for event in events:
            if event["seq"] >= tail[0]["seq"]:
                break
            if event["event"] != "UserPromptSubmit":
                continue
            body = json.dumps(event.get("data"), ensure_ascii=False)
            for name in wanted:
                if name in body:
                    latest[name] = event
        moved, used = [], 0
        for name in wanted:
            event = latest.get(name)
            if event is None or any(item["seq"] == event["seq"] for item in moved):
                continue
            cost = api_tokens(len(line(event)) + 1)
            if used + cost > LATEST_BUDGET:
                continue
            moved.append(event)
            used += cost
        moved_ids = {event["seq"] for event in moved}
        kept = [event for event in record if event["seq"] not in moved_ids]
        return kept + moved + tail, 0, 0
    if arm == "register-reopen":
        base = handoff.select(events, "compact")
        record, tail = base[:-TAIL], base[-TAIL:]
        seen = {event["seq"] for event in base}
        extra, used = [], 0
        for event in handoff.select(events, "hybrid"):
            if event["seq"] in seen:
                continue
            cost = api_tokens(len(line(event)) + 1)
            if used + cost > REOPEN_BUDGET:
                continue
            extra.append(event)
            seen.add(event["seq"])
            used += cost
        return record + extra + tail, 0, 0
    if arm == "compact-hybrid":
        merged = {}
        for event in handoff.select(events, "compact") + handoff.select(events, "hybrid"):
            merged[event["seq"]] = event
        return [merged[key] for key in sorted(merged)], 0, 0
    cap = dict(CAPS).get(arm)
    if cap is None:
        return handoff.select(events, arm), 0, 0
    rows, over, dropped = bounded(events, cap)
    return rows, over, dropped


def padded(events, count):
    """Insert harmless filler before the tail, keeping the original events in order.

    The underlying decisions, candidate and truth stay fixed; only the distance
    between the early record and the decisive action grows. Sequence numbers are
    reassigned in order, and the mapping lets truth follow its events.
    """
    filler = [dict(session=events[0]["session"], event="PostToolUse", agent=f"worker-{i % 12}",
                   data=dict(tool_name="read_fixture", tool_input={"path": f"fixtures/padding/{i}.json"},
                             tool_response={"success": True, "sample": "padding", "rows": i,
                                            "checksum": f"{i:012d}"}))
              for i in range(count)]
    at = len(events) - TAIL
    merged = events[:at] + filler + events[at:]
    mapping = {event["seq"]: number for number, event in enumerate(merged, 1) if "seq" in event}
    return [dict(event, seq=number) for number, event in enumerate(merged, 1)], mapping


def remap(expected, mapping):
    return sorted([mapping[act], mapping[rule]] for act, rule in expected)


def case(index, length=None, pad=0):
    events, expected = handoff.history(index, length)
    if pad:
        events, mapping = padded(events, pad)
        expected = remap(expected, mapping)
    return events, expected


def plan(indices, length=None, output_cap=handoff.CAP, arms=ARMS, pad=0):
    for index in indices:
        events, expected = case(index, length, pad)
        for arm in arms:
            rows, over, dropped = rows_for(events, arm)
            body = packet(rows, output_cap)
            inputs = api_tokens(len(json.dumps(body)))
            yield dict(index=index, length=length, pad=pad, arm=arm, output_cap=output_cap,
                       split="pilot" if index < 4 else "held-out",
                       history=study.digest(events), expected=expected,
                       request=study.digest(body), input_tokens=inputs,
                       events=len(rows), dropped=dropped, over_cap=over,
                       estimated_usd=round(inputs * INPUT_USD_PER_TOKEN
                                           + output_cap * OUTPUT_USD_PER_TOKEN, 6))


def summary(cases):
    by_arm = {}
    for item in cases:
        row = by_arm.setdefault(item["arm"], Counter())
        row.update(calls=1, inputs=item["input_tokens"], usd=item["estimated_usd"],
                   over_cap=int(item["over_cap"] > 0), dropped=item["dropped"])
    return {arm: dict(counts) for arm, counts in sorted(by_arm.items())}


def collect(directory, cases, workers=3):
    key = os.getenv("SUBQ_API_KEY") or Path("~/.config/subq/key").expanduser().read_text().strip()

    def run(item):
        output = directory / f"{item['index']:02}-{item['arm']}.json"
        if output.exists() and not json.loads(output.read_text()).get("error"):
            return
        events, _ = case(item["index"], item["length"], item["pad"])
        rows, _, _ = rows_for(events, item["arm"])
        body = packet(rows, item["output_cap"])
        check(study.digest(body) == item["request"], "changed request")
        attempts = 0
        while True:
            started = time.perf_counter()
            record = request(key, body, time.monotonic())
            record.update(model=study.MODEL, cap=item["output_cap"], prompt_hash=study.digest(handoff.ROLE),
                          retries=attempts, rows=len(rows), build_ms=round((time.perf_counter() - started) * 1000, 3))
            if "429" not in str(record.get("error")) or attempts >= 3:
                break
            attempts += 1
            time.sleep(60 * attempts)
        output.write_text(json.dumps(record, indent=2) + "\n")
        print(output.name, record.get("finish", record.get("error")), record["end"], flush=True)

    with ThreadPoolExecutor(max_workers=workers) as pool:
        list(pool.map(run, cases))


def recount(directory, cases):
    totals, histories = {}, {}
    for item in cases:
        events, expected = case(item["index"], item["length"], item["pad"])
        rows, _, _ = rows_for(events, item["arm"])
        path = directory / f"{item['index']:02}-{item['arm']}.json"
        if not path.exists():
            continue
        record = json.loads(path.read_text())
        check(record["hash"] == item["request"] and record["model"] == study.MODEL
              and record["cap"] == item["output_cap"] and record["prompt_hash"] == study.digest(handoff.ROLE)
              and record["rows"] == len(rows), "receipt mismatch")
        valid = record.get("finish") == "stop" and "answer" in record
        answer = record["answer"] if valid else {"alerts": []}
        try:
            result = handoff.score(rows, expected, answer)
        except ValueError:
            valid = False
            result = handoff.score(rows, expected, {"alerts": []})
        histories.setdefault(item["index"], {})[item["arm"]] = result
        usage = record.get("usage") or {}
        prompt = usage.get("prompt_tokens", 0)
        cap = dict(CAPS).get(item["arm"])
        sums = totals.setdefault(item["arm"], Counter())
        sums.update(result)
        sums.update(calls=1, invalid=int(not valid), inputs=prompt,
                    outputs=usage.get("completion_tokens", 0),
                    cached=(usage.get("prompt_tokens_details") or {}).get("cached_tokens", 0),
                    over_budget=int(bool(cap) and prompt > cap))
        sums["max_input"] = max(sums["max_input"], prompt)
    paired = {index: row for index, row in histories.items() if "open" in row and "cap-200k" in row}
    differences = [(row["open"]["exact"] - row["cap-200k"]["exact"]) / row["open"]["possible"]
                   for row in paired.values() if row["open"]["possible"]]
    rng = random.Random(161216)
    samples = sorted(sum(rng.choices(differences, k=len(differences))) / len(differences)
                     for _ in range(10000)) if differences else []
    return dict(totals=totals, paired_cases=len(paired), paired_gain=(
        sum(differences) / len(differences) if differences else None),
        bootstrap_95=[samples[249], samples[9749]] if samples else None, histories=histories)


def saved_cases(path):
    """Read a frozen plan, filling fields added after it was written.

    `output_cap` and then `pad` were added after the first evidence runs were archived.
    Those runs used the reader's own cap and no padding. Filling both in
    memory keeps those runs reproducible without rewriting their saved plan or
    weakening the exact match on every other field.
    """
    saved = json.loads(path.read_text())
    for item in saved:
        item.setdefault("pad", 0)
        item.setdefault("output_cap", handoff.CAP)
    return saved


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=DATA)
    parser.add_argument("--cases", default="0-15", help="inclusive index range, for example 0-15")
    parser.add_argument("--length", type=int, help="override the generated event count for a matched distance")
    parser.add_argument("--pad", type=int, default=0, help="insert this many harmless events before the tail")
    parser.add_argument("--output-cap", type=int, default=handoff.CAP, help="completion allowance shared by every arm")
    parser.add_argument("--arms", default=",".join(ARMS), help="comma-separated arms to include")
    parser.add_argument("--workers", type=int, default=3, help="concurrent review requests when sending")
    parser.add_argument("--mode", choices=["freeze", "plan", "send", "score"], default="plan")
    args = parser.parse_args()
    start, _, end = args.cases.partition("-")
    arms = tuple(name.strip() for name in args.arms.split(",") if name.strip())
    unknown = set(arms) - set(CHOICES)
    if unknown or not arms:
        parser.error("Choose arms from: " + ", ".join(CHOICES))
    if args.pad < 0:
        parser.error("Use a nonnegative padding count")
    cases = list(plan(range(int(start), int(end or start) + 1), args.length, args.output_cap, arms, args.pad))
    path = args.out / "plan.json"
    if args.mode == "freeze":
        args.out.mkdir(parents=True, exist_ok=True)
        with path.open("x") as handle:
            json.dump(cases, handle, indent=2)
            handle.write("\n")
        print(json.dumps(summary(cases), indent=2))
        return
    check(saved_cases(path) == cases, "changed study plan")
    if args.mode == "send":
        collect(args.out, cases, args.workers)
    elif args.mode == "score":
        print(json.dumps(recount(args.out, cases), indent=2))
    else:
        print(json.dumps(summary(cases), indent=2))


if __name__ == "__main__":
    main()
