"""Offline, deterministic register scheduling replay. Run with python3.12 -B -m tools.drift_trigger_replay."""
import argparse
from collections import Counter
from functools import lru_cache
import math
from statistics import median

from eye import register_build, register_drift as drift
from eye.project_watch import REGISTER_HANDOFFS, REGISTER_PROMPTS
from tools import register_lifecycle_trial as trial

TRAIN = ("library", "clinic", "shop", "rides")
HELD = ("meters", "tickets", "backups", "payroll")
THRESHOLDS = (1, 2, 3, 4, 8)
DECOYS = {"decline", "muse", "quote"}


class Stream:
    """An oracle updates the register only at a check, through the deciding owner message."""

    def __init__(self, case):
        messages = case["messages"]
        self.rows = []
        self.tokens = case["tokens_y"]
        self.books = [drift.Index(trial.empty(case))]
        records = trial.empty(case)
        marks = {}
        for event in case["events"]:
            owner = next(row for row in messages[event["first"]:event["first"] + event["lines"]]
                         if row["who"] == "owner")
            kind = event["kind"]
            if kind == "set" and case["rules"][event["rule"]]["pattern"] == "new-late":
                kind = "new-late"
            marks[owner["id"]] = kind
        # The oracle supplies text only for the simulated check. No label enters the scorer.
        decisions = {item["message"]: item for item in trial.oracle(case, messages)}
        context = []
        tokens = 0
        for row in messages:
            tokens += trial.size(row)
            kind = marks.get(row["id"])
            self.rows.append((row["seq"], tokens, row["text"] if row["who"] == "owner" else None, kind))
            if row["id"] in decisions:
                decision = decisions[row["id"]]
                if decision["context"]:
                    context.append(messages[int(decision["context"][1:]) - 1])
                context.append(row)
                records = register_build.add(records, decision, context)
                self.books.append(drift.Index(records))
        assert tokens == self.tokens and len(self.books) == 1 + sum(k not in DECOYS for k in marks.values())
        self.hits = lru_cache(maxsize=8192)(self._hits)

    def _hits(self, book, text):
        return tuple(self.books[book].signals(text))

    def replay(self, k, threshold=None, backstop=True, match=drift.MATCH):
        agents = owners = handoffs = checks = false = decoys = book = 0
        signals = Counter()
        pending, delays = [], []
        for seq, tokens, text, kind in self.rows:
            if text is None:
                agents += 1
                handoffs += agents % k == 0
            else:
                owners += 1
                if threshold is not None:
                    signals.update(self.hits(book, text))
                if kind and kind not in DECOYS:
                    pending.append((seq, tokens, kind))
            due = backstop and (handoffs >= REGISTER_HANDOFFS or owners >= REGISTER_PROMPTS)
            if not due and (threshold is None or drift.points(signals, match) < threshold):
                continue
            checks += 1
            false += not pending
            decoys += kind in DECOYS
            delays.extend((seq - start, tokens - at, event) for start, at, event in pending)
            book += len(pending)
            pending.clear()
            signals.clear()
            owners = handoffs = 0
        return dict(checks=checks, false=false, decoys=decoys, tokens=self.tokens, delays=delays,
                    missed=len(pending))


def summarize(rows):
    totals = {key: sum(row[key] for row in rows) for key in ("checks", "false", "decoys", "tokens", "missed")}
    delays = [delay for row in rows for delay in row["delays"]]
    totals["rate"] = round(totals["checks"] * 100_000 / totals["tokens"], 4)
    for i, key in enumerate(("messages", "tokens")):
        values = sorted(delay[i] for delay in delays)
        totals[key + "_median"] = median(values) if values else None
        totals[key + "_p90"] = values[math.ceil(0.9 * len(values)) - 1] if values else None
    changes = [delay for delay in delays if delay[2] != "set"]
    totals["changes_median"] = median(d[0] for d in changes) if changes else None
    totals["changes_tokens"] = median(d[1] for d in changes) if changes else None
    return totals


def compare(families, sizes, handoffs, weights):
    policies = [(k, "counts", None, drift.MATCH) for k in handoffs]
    policies += [(k, mode, threshold, weight) for weight in weights for k in handoffs
                 for mode in ("drift", "both") for threshold in THRESHOLDS]
    results = {policy: [] for policy in policies}
    for family in families:
        for size in sizes:
            stream = Stream(trial.scenario(family, size))
            for policy in policies:
                k, mode, threshold, weight = policy
                results[policy].append(stream.replay(k, threshold, mode != "drift", weight))
            stream.hits.cache_clear()
    return {policy: summarize(rows) for policy, rows in results.items()}


def table(results):
    print("| K | Policy | Match | Threshold | Msg med | p90 | Token med | p90 | Checks | /100k | Empty | Decoy | Missed | Change med | Tokens |")
    print("|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for (k, mode, threshold, weight), row in results.items():
        values = [k, mode, weight if threshold else "–", threshold or "–"]
        values.extend(row[key] for key in ("messages_median", "messages_p90", "tokens_median", "tokens_p90",
                                            "checks", "rate", "false", "decoys", "missed", "changes_median", "changes_tokens"))
        print("| " + " | ".join("–" if value is None else str(value) for value in values) + " |")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--handoffs", type=int, nargs="+", default=[10, 20], help="agent messages per handoff")
    parser.add_argument("--split", choices=["train", "held", "both"], default="both")
    args = parser.parse_args()
    if min(args.handoffs) < 1:
        parser.error("handoff intervals must be positive")
    for label, families, weights in (("train", TRAIN, (drift.MATCH, 0.1)), ("held", HELD, (drift.MATCH,))):
        if args.split in (label, "both"):
            print(f"\n## {label.title()}\n")
            table(compare(families, trial.SIZES.values(), args.handoffs, weights))


if __name__ == "__main__":
    main()
