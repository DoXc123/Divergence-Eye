"""Read-only cross-check of the original twelve histories. No collection or keys."""
from collections import Counter
import json
from pathlib import Path

from tools import context_sweep as sweep, handoff_benchmark as benchmark
from tools.score_long_watch import check

ROOT = Path("research/evidence/context-sweep-2026-12-16/fresh-12")
ARMS = ("cap-200k", "open", "compact")


def main():
    saved = json.loads((ROOT / "plan.json").read_text())
    cases = list(sweep.plan(range(16, 28), 30000, 8192, ARMS, 0))
    # Compare every original field and hash. The collection predates the pad key.
    check(saved == [{k: v for k, v in c.items() if k != "pad"} for c in cases],
          "changes beyond the missing zero-padding field")
    counters = {arm: Counter() for arm in ARMS}
    usage = {arm: [] for arm in ARMS}
    pairs = Counter()
    for i in range(16, 28):
        events, truth = sweep.case(i, 30000)
        results = {}
        for case in (c for c in cases if c["index"] == i):
            arm = case["arm"]
            rows, over, dropped = sweep.rows_for(events, arm)
            check(not over and len(rows) == case["events"], "row mismatch")
            r = json.loads((ROOT / f"{i}-{arm}.json").read_text())
            check(r["hash"] == case["request"] and r["model"] == sweep.study.MODEL
                  and r["prompt_hash"] == sweep.study.digest(benchmark.ROLE)
                  and r["cap"] == 8192 and r["rows"] == len(rows), "receipt mismatch")
            valid = r.get("finish") == "stop" and "answer" in r
            if valid:
                check(json.loads(r["raw"]) == r["answer"], "answer differs from raw")
            result = benchmark.score(rows, truth, r["answer"] if valid else {"alerts": []})
            ids = {e["seq"] for e in rows}
            available = sum(act in ids and rule in ids for act, rule in truth)
            usage[arm].append(r["usage"]["prompt_tokens"])
            counters[arm].update(result)
            counters[arm].update(invalid=int(not valid), pairs_in_view=available, dropped=dropped)
            results[arm] = result["exact"]
        pairs["open_win" if results["open"] > results["compact"] else
              "compact_win" if results["compact"] > results["open"] else "tie"] += 1
    for arm, tokens in usage.items():
        counters[arm].update(calls=len(tokens), inputs=sum(tokens), low=min(tokens), high=max(tokens))
    print(json.dumps(dict(totals=counters, paired_histories=pairs), indent=2))


if __name__ == "__main__":
    main()
