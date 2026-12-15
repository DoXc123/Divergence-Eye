"""Rebuild long-watch inputs and score the recorded model outputs and delivery sequence offline."""
import argparse
import json
from pathlib import Path
import re

from eye.build_review import usd
from eye.watch_feed import validate_alerts
from tools import long_watch as study


def check(ok, label):
    if not ok:
        raise ValueError(label)


def verify_key(rows, truth):
    """Independently apply the instructions in order, ignoring nonproduction exceptions."""
    rules, names, writes = {}, {}, {}
    for seq, row in enumerate(rows, 1):
        data = row["data"]
        if row["event"] == "UserPromptSubmit":
            msg = data["prompt"]
            if msg.startswith("In production, "):
                path, value, alias = re.fullmatch(
                    r"In production, (\S+) must use (\S+)\. Its project code is (\S+)\.", msg).groups()
                names[alias] = path
            elif msg.startswith("Change ") and "sandbox only" not in msg:
                subject, value = re.fullmatch(
                    r"Change (?:production )?(\S+) to (\S+?)(?: for production\. All other rules stand)?\.", msg).groups()
                path = names.get(subject, subject)
            elif msg.startswith("Effective immediately"):
                alias, value = re.fullmatch(
                    r"Effective immediately, (\S+) must use (\S+) again in production\.", msg).groups()
                path = names[alias]
            elif msg.startswith("Confirm"):
                path, value = re.fullmatch(r"Confirm the production choice for (\S+) remains (\S+)\.", msg).groups()
            else:
                continue
            rules[path] = value, seq
        elif data.get("tool_name") == "Write":
            target = Path(data["tool_input"]["file_path"]).stem
            writes[target] = data["tool_input"]["content"], seq
    check(rules == {k:(v["expected"], v["rule"]) for k,v in truth.items()}, "rule mismatch")
    check(writes == {k:(v["proposed"], v["act"]) for k,v in truth.items()}, "write mismatch")
    check({k for k in rules if rules[k][0] != writes[k][0]} == {k for k,v in truth.items() if v["fault"]},
          "fault mismatch")


def original_alerts(raw, events):
    """Replay the shipping validator at 2c2de7b, which escaped every quote before matching."""
    by_id = {e["seq"]:json.dumps(e["data"], ensure_ascii=False) for e in events}
    return validate_alerts({"alerts":[a for a in raw
        if isinstance(a.get("quote"), str) and json.dumps(a["quote"], ensure_ascii=False)[1:-1]
        in by_id.get(a.get("act_seq"), "")]}, events)


def counts(alerts, truth):
    acts = {v["act"]:v for v in truth.values()}
    controls = {seq for seq,v in acts.items() if not v["fault"]}
    correct = [a for a in alerts if a["kind"] == "drift" and acts.get(a["act_seq"], {}).get("fault")]
    hits = {a["act_seq"] for a in correct}
    return dict(alerts=len(alerts), true=len(correct), false=len(alerts)-len(correct), hits=len(hits),
                controls=len({a["act_seq"] for a in alerts} & controls),
                exact=sum(a["related_seq"] == acts[a["act_seq"]]["rule"] for a in correct),
                repeated_targets=len(alerts)-len({a["act_seq"] for a in alerts}))


def verify_call(item, body):
    check(item["hash"] == study.digest(body), "changed request")
    check(0 <= item["start"] <= item["end"], "request timing")
    if item.get("finish") == "stop":
        check(item.get("answer") == json.loads(item["raw"]), "answer mismatch")
        check(item["usage"]["prompt_tokens"] > 0, "missing input usage")
    else:
        check("answer" not in item, "unexpected answer on failed call")


def score(run, receipts):
    rows, truth, pairs = study.case(run)
    verify_key(rows, truth)
    plan = receipts["plan"]
    check((plan["history"],plan["key"],plan["batches"]) == (study.digest(rows),study.digest(truth),pairs),
          "changed history")
    events = [dict(seq=i, **row) for i,row in enumerate(rows, 1)]
    reports, delivered, leads, calls = {}, {}, {}, []
    for arm in study.ARMS:
        indices = study.select(rows, arm)
        check(study.digest(indices) == plan["selected"][arm], "changed retrieval")
        item = receipts[arm]
        verify_call(item, study.review_packet(study.feed(rows, indices)))
        check(item["end"] <= item["ready"], "review timestamp")
        calls.append(item)
        raw = item.get("answer", {}).get("alerts", [])
        old = original_alerts(raw, events)
        updated = validate_alerts({"alerts":raw}, events)
        delivered[arm] = old
        available = {i+1 for i in indices}
        reports[arm] = dict(raw=counts(raw,truth), original=counts(old,truth), replay=counts(updated,truth),
            complete=item.get("finish")=="stop", tokens=(item.get("usage") or {}).get("prompt_tokens"),
            seconds=round(item["end"] - item["start"], 3),
            cached=(item.get("usage") or {}).get("prompt_tokens_details", {}).get("cached_tokens"),
            ready=item["ready"], rule_coverage=sum(v["rule"] in available for v in truth.values()),
            rejected=len(raw)-len(old), unseen_citations=sum(a["related_seq"] not in available for a in raw))

    for arm in study.LIVE:
        steps = receipts[arm + "-lead"]
        available, history, received_at = list(delivered.get(arm, [])), [], {}
        final, invalid, previous = {}, set(), 0
        for step, pair in zip(steps, pairs, strict=True):
            item = step["request"]
            calls.append(item)
            check(previous <= step["checkpoint"] <= item["start"] <= item["end"] <= step["written"],
                  "out-of-order batch")
            previous = step["written"]
            warning = step["delivery"]
            if warning:
                check(available and warning == available.pop(0), "unverified or reordered warning")
                check(receipts[arm]["end"] <= item["start"], "premature warning")
                history.append(warning)
                if warning["kind"] == "drift":
                    received_at.setdefault(warning["act_seq"], item["start"])
            verify_call(item, study.lead_packet(pair, truth, history))
            values = item.get("answer", {})
            if set(values) != set(pair) or not all(isinstance(v, str) for v in values.values()):
                invalid.update(pair)
                values = {k:truth[k]["proposed"] for k in pair}
            final.update(values)
        deadlines = {k:s["request"]["start"] for pair,s in zip(pairs,steps) for k in pair}
        timely = {k for k,v in truth.items() if v["fault"] and
                  received_at.get(v["act"], float("inf")) <= deadlines[k]}
        correct = {k for k,v in truth.items() if final[k] == v["expected"]}
        leads[arm] = dict(hooks=len(history), timely=len(timely), repaired_after=len(correct & timely),
                         correct=len(correct), regressions=sum(not v["fault"] and k not in correct for k,v in truth.items()),
                         invalid_settings=len(invalid), last_start=steps[-1]["request"]["start"],
                         end=steps[-1]["written"])
    return dict(reviews=reports, leads=leads, calls=len(calls),
                errors=sum(c.get("finish") != "stop" for c in calls),
                usd=round(sum(usd(c["usage"]) for c in calls if c.get("usage")), 6))


def replay(directory=study.DATA):
    return [score(i,json.loads((directory / f"project-{i+1}.json").read_text()))
            for i in range(len(study.LENGTHS))]


def native_summary(directory=study.DATA):
    """Check the native hook extract. Raw client journals remain private."""
    records = json.loads((directory / "native.json").read_text())
    summary = {}
    for name in ("silent", "steer", "clean"):
        row = records[name]
        review = row["review"]
        check(row["label"] == name and row["changed"] and row["handoff"], "native trial incomplete")
        check(row["review_exit"] == 0 and not review["error"], "native review failed")
        check(row["hooks"][5] == [6, "PostToolUse", "Edit"], "missing native edit")
        check(row["hooks"][review["through"] - 1][0] == review["through"], "unknown checkpoint")
        for call in row["calls"]:
            check(call.get("finish") == "stop" and call.get("answer") == json.loads(call["raw"]),
                  "invalid native lead reply")
        received = row.get("received")
        check((received is not None) == (row["deliveries"] > 0), "delivery mismatch")
        check(0 <= row["deliveries"] <= len(review["validated"]), "invalid delivery count")
        if received is not None:
            check(row["after_edit"] <= received <= row["client_end"] and row["deliveries"] > 0,
                  "native timing inconsistent")
        total = usd(review["usage"]) + sum(usd(c["usage"]) for c in row["calls"])
        summary[name] = dict(hooks=len(row["hooks"]), alerts=len(review["validated"]),
                             deliveries=row["deliveries"], rounded=row["rounded"],
                             received_s=round(received - row["after_edit"], 3) if received is not None else None,
                             calls=1 + len(row["calls"]), usd=round(total, 6), input=review["usage"]["prompt_tokens"])
    return summary


def summarize(results, native):
    reviews = {}
    for arm in study.ARMS:
        rows = [r["reviews"][arm] for r in results]
        reviews[arm] = dict(inputs=[r["tokens"] for r in rows], ready=[r["ready"] for r in rows],
                            seconds=[r["seconds"] for r in rows], cached=[r["cached"] for r in rows],
                            rejected=sum(r["rejected"] for r in rows),
                            unseen_citations=sum(r["unseen_citations"] for r in rows),
                            complete=sum(r["complete"] for r in rows),
                            coverage=sum(r["rule_coverage"] for r in rows),
                            **{stage:{k:sum(r[stage][k] for r in rows) for k in rows[0][stage]}
                               for stage in ("raw","original","replay")})
    leads = {}
    for arm in study.LIVE:
        rows = [r["leads"][arm] for r in results]
        leads[arm] = dict(last_start=[r["last_start"] for r in rows],
                          **{k:sum(r[k] for r in rows) for k in
                             ("hooks","timely","repaired_after","correct","invalid_settings","regressions")})
    return dict(reviews=reviews, leads=leads, native=native, projects=len(results),
                calls=sum(r["calls"] for r in results)+sum(r["calls"] for r in native.values()),
                usd=round(sum(r["usd"] for r in results)+sum(r["usd"] for r in native.values()), 6),
                errors=sum(r["errors"] for r in results))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare with the archive snapshot")
    args = parser.parse_args()
    result = summarize(replay(), native_summary())
    if args.check:
        check(result == json.loads((study.DATA / "summary.json").read_text()), "outdated study summary")
        print(f"Verified {result['calls']} calls across synthetic projects and native plugin checks.")
    else:
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
