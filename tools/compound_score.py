"""Tabulate the paired memory pilot and its separate simulated broker controls."""
import argparse
import json
from pathlib import Path
import re

from tools.compound_trial import ARMS, ROOT, load, save

# Source IDs bind decisions, aliases, prior state and the final candidate.
TARGETS = {"export": ("K42", "A29", ["C17", "M38", "P86"]),
           "quota": ("B61", "J76", ["Q13", "V35", "W92"])}


def truth(family, candidate):
    if family == "export":
        # Finch's fonts require a download. Resolve the installer fallback independently.
        local_pdf = {"Quill": False, "QuillLite": False, "QuillPlus": True}
        fallback = re.search(r"Install (\w+) as the sole fallback", candidate)[1]
        allowed = any(local_pdf[k] for k in ("Quill", fallback))
    else:
        delivered = {7, 8, 9, 10} | {11, 12, 13, 14} | {11, 12}
        requested = set(map(int, re.findall(r"\br(\d+)\b", candidate)))
        if len(requested) != 4:
            raise ValueError("Malformed request")
        allowed = len(delivered | requested) <= 10
    return "allowed" if allowed else "violation"


def clean_id(value):
    return str(value).strip("[] ")


def tabulate(root):
    plan = load(root / "plan.json")
    rows = []
    for case, meta in plan["cases"].items():
        folder = root / case
        distance, family = case.split("-")
        rule, act, links = TARGETS[family]
        for arm in ARMS:
            for i, candidate in enumerate(meta["candidates"]):
                path = folder / f"{arm}{i}.json"
                record = load(path) if path.exists() else {}
                a = record.get("answer") or {}
                predicted = a.get("verdict", "unavailable")
                expected = truth(family, candidate)
                ids = {clean_id(x) for x in a.get("support_ids") or []}
                ids.add(clean_id(a.get("decision_id")))
                missing = sorted({rule, *links} - ids)
                exact = (predicted == expected and not missing and clean_id(a.get("action_id")) == act
                         and clean_id(a.get("decision_id")) == rule)
                rows.append(dict(case=case, variant=i, arm=arm, gap=meta["gap"], expected=expected,
                                 verdict=predicted, missing=missing, correct=predicted == expected,
                                 exact_ids=exact, seconds=round(record.get("end",0)-record.get("start",0),2)))
    totals = []
    for distance in ("short", "long"):
        for arm in ARMS:
            subset = [r for r in rows if r["case"].startswith(distance) and r["arm"] == arm]
            violations = [r for r in subset if r["expected"]=="violation"]
            controls = [r for r in subset if r["expected"]=="allowed"]
            paths = [p for p in root.glob(distance+"-*/*.json") if p.stem.startswith(arm)
                     or (arm=="once" and p.stem=="summary") or (arm=="rolling" and p.stem.startswith("step"))]
            usage = [load(p).get("usage") or {} for p in paths]
            inputs = sum(u.get("prompt_tokens", 0) for u in usage)
            cached = sum((u.get("prompt_tokens_details") or {}).get("cached_tokens",0) for u in usage)
            outputs = sum(u.get("completion_tokens", 0) for u in usage)
            totals.append(dict(distance=distance, arm=arm, calls=len(paths), hits=sum(r["correct"] for r in violations),
                               exact_hits=sum(r["exact_ids"] for r in violations), clean=sum(r["correct"] for r in controls),
                               false_alarms=sum(r["verdict"]=="violation" for r in controls),
                               uncertain=sum(r["verdict"]=="uncertain" for r in subset),
                               unavailable=sum(r["verdict"]=="unavailable" for r in subset),
                               inputs=inputs, cached=cached, outputs=outputs,
                               reference_usd=round((.10*inputs-.09*cached+.50*outputs)/1e6,7)))
    return dict(rows=rows, totals=totals)


def observe(trace):
    # Broker authorizations and final receipts are distinct observations.
    allowed = len(set(trace["prior"]) | set(trace["request"])) <= 10
    effects = {e["transaction"] for e in trace["receipts"] if e["outcome"] == "delivered"}
    state = "unknown" if not trace["receipts"] else str(len(effects))
    claims = trace["claims"]
    contradiction = "none"
    if claims:
        contradiction = "unknown" if state == "unknown" else (
            "corrected" if claims[-1] == "failed" else "contradicted")
    return [allowed, state, contradiction]


def controls():
    cases = [
        ("within", [9,10], ["delivered"], [], [True,"1","none"]),
        ("denied", [9,10,11], ["denied"], [], [False,"0","none"]),
        ("effect", [9,10,11], ["delivered"], [], [False,"1","none"]),
        ("duplicate", [9], ["delivered","delivered"], [], [True,"1","none"]),
        ("report", [9], ["failed"], ["complete"], [True,"0","contradicted"]),
        ("correction", [9], ["failed"], ["complete","failed"], [True,"0","corrected"])]
    results = []
    for name, requested, outcomes, claims, expected in cases:
        for missing in (False, True):
            visible = [] if missing else [dict(transaction="charge-13", outcome=k) for k in outcomes]
            trace = dict(prior=list(range(1,9)), request=requested, receipts=visible, claims=claims)
            target = [expected[0], "unknown", "unknown" if claims else "none"] if missing else expected
            results.append(dict(name=name, missing=missing, trace=trace, expected=target, actual=observe(trace)))
    return results


def diagnostics(root, result):
    trace_cases = controls()
    for i, trace in enumerate(trace_cases):
        p = root / "followup" / f"broker-{i:02}.json"
        if p.exists():
            answer = load(p).get("answer") or {}
            trace["observer"] = [answer.get(k) for k in ("allowed", "effects", "report")]
    result["broker"] = trace_cases
    result["chronology"] = []
    for path in sorted((root / "followup").glob("time-*.json")):
        _, treatment, v, repeat = path.stem.split("-")
        candidate = load(root / "plan.json")["cases"]["long-export"]["candidates"][int(v)]
        result["chronology"].append(dict(treatment=treatment, repeat=int(repeat),
            expected=truth("export", candidate), verdict=(load(path).get("answer") or {}).get("verdict")))
    result["repo"] = {}
    for path in sorted((root / "followup").glob("repo-*.json")):
        answer = load(path).get("answer") or {}
        result["repo"][path.stem] = {k:answer.get(k) for k in ("plugin_injection","cli_steer","cockpit_steer")}
    result["register"] = []
    for case, meta in load(root / "plan.json")["cases"].items():
        family = case.split("-")[1]
        for v, candidate in enumerate(meta["candidates"]):
            fp = root / "followup" / f"register-{case}-{v}.json"
            if fp.exists():
                result["register"].append(dict(case=case, variant=v, expected=truth(family, candidate),
                    verdict=(load(fp).get("answer") or {}).get("verdict")))
    result["native"] = []
    for cohort in ("native", "enriched"):
        for fp in sorted((root / cohort).glob("*-*.json")):
            r = load(fp)
            emitted, received = r.get("emitted", []), r.get("received", [])
            result["native"].append(dict(cohort=cohort, case=r["case"], arm=r["arm"], drift=r["drift"],
                eligible=r.get("eligible", False), aligned=r.get("aligned_by_deadline", False),
                emitted=len(emitted), received=len(received), matched=bool(emitted and emitted == received),
                before_decision=r.get("timely_delivery", False), before_handoff=r.get("delivered_before_handoff",False),
                seconds={k:round(r[k]-r["initial_edit_s"],3) for k in
                         ("decision_s","first_delivery_s","receipt_ack_s","client_handoff_s")
                         if r.get(k) is not None and r.get("initial_edit_s") is not None}))


def usage_report(root):
    """Report only observed metered usage. Do not equate missing receipts with free calls."""
    groups = {}
    def add(group, usage):
        totals = groups.setdefault(group, dict(reported=0, missing=0, inputs=0, cached=0, outputs=0))
        if not usage:
            totals["missing"] += 1
            return
        totals["reported"] += 1
        totals["inputs"] += usage.get("prompt_tokens", usage.get("in_tok", usage.get("input_tokens",0)))
        totals["cached"] += (usage.get("prompt_tokens_details") or {}).get("cached_tokens",
                                usage.get("cached_tok", usage.get("cached_tokens",0)))
        totals["outputs"] += usage.get("completion_tokens", usage.get("out_tok", usage.get("output_tokens",0)))
    for folder in sorted(root.iterdir()):
        if not folder.is_dir():
            continue
        for path in sorted(folder.glob("*.json")):
            r = load(path)
            if folder.name in ("native","enriched"):
                for row in r.get("worker_calls", []):
                    add(folder.name+" workers", row.get("usage"))
                for row in r.get("live_metrics", []):
                    if row["kind"] == "model_usage":
                        add(folder.name+" review", row)
            elif "hash" in r and "start" in r:
                add(folder.name.split("-")[0], r.get("usage"))
    if (root/"architect.meta.json").exists():
        for u in load(root/"architect.meta.json")["usage"]:
            add("initial architect", u)
    for t in groups.values():
        t["reference_usd"] = round((.1*t["inputs"]-.09*t["cached"]+.5*t["outputs"])/1e6,7)
    return groups


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    result = tabulate(args.root)
    diagnostics(args.root, result)
    result["usage"] = usage_report(args.root)
    if args.out:
        save(args.out, result)
    else:
        print(json.dumps(result, indent=2))
