"""Reconcile saved reviewer usage and estimate USD at the published Savant 1.4 rates."""
import argparse
from contextlib import closing
import csv
from collections import defaultdict
import json
from pathlib import Path
import sqlite3

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "research/evidence"
RECORDS = EVIDENCE / "review-2026-12-14"
LEDGER = RECORDS / "usage.csv"
RATES = {"input": 0.10, "cached": 0.01, "output": 0.50}  # USD per million
FIELDS = ("case", "method", "request", "in_tok", "cached_tok", "out_tok")


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def reviews():
    for path in sorted(EVIDENCE.glob("detection-2026-12-14/full-vs-*/*/sv-*.json")):
        yield path.parent.parent.name.removeprefix("full-vs-"), load(path)


def extract(db):
    """Private-machine build only. Emit counts, never identifiers from the API or prompt text."""
    seen = set()
    for _, review in reviews():
        cid, arm = review["cid"], review["arm"]
        if (cid, arm) in seen:
            continue
        seen.add((cid, arm))
        steps = review["requests"]
        if arm == "window":
            # The public per-window record sums both passes. Split at the saved checkpoints.
            folder = ROOT / "data/chains" / cid
            steps = [load(p) for p in sorted(folder.glob("sv-window-req-*.json"))]
        for request in steps:
            row = db.execute("""
                SELECT in_tok, cached_tok, out_tok FROM calls
                WHERE tid=? AND purpose=? AND http=200 AND in_tok=? AND out_tok=?
            """, (cid, "sv-" + arm, request["in_tok"], request["out_tok"])).fetchall()
            if len(row) != 1:
                raise ValueError(f"{cid}/{arm}: ambiguous or missing usage")
            yield (cid, arm, request["i"], *row[0])
    for case in ("battle03s", "battle03c"):
        for purpose, method in (("sv-chat", "packet"), ("sv-full", "audit")):
            rows = db.execute("""
                SELECT in_tok, cached_tok, out_tok FROM calls
                WHERE tid=? AND purpose=? AND http=200 ORDER BY ts, call_id
            """, (case, purpose))
            for n, row in enumerate(rows):
                yield (case, method, n, *row)


def summarize(rows):
    data = list(rows)
    for x in data:
        if not (0 <= x["cached_tok"] <= x["in_tok"] and x["out_tok"] >= 0):
            raise ValueError("Invalid token counts")
    total = sum(x["in_tok"] for x in data)
    cached = sum(x["cached_tok"] for x in data)
    output = sum(x["out_tok"] for x in data)
    # Integer hundred-millionths of a dollar. Cached input is a subset of input.
    usd = sum(n * round(RATES[k] * 100) for k, n in (
        ("input", total - cached), ("cached", cached), ("output", output)
    )) / 100_000_000
    return dict(calls=len(data), inputs=total, cached=cached, outputs=output, usd=usd)


def report(path=LEDGER):
    grouped = defaultdict(dict)
    with path.open(newline="") as src:
        for record in csv.DictReader(src):
            key = record["case"], record["method"]
            n = int(record["request"])
            if n in grouped[key]:
                raise ValueError(f"Duplicate request {key} {n}")
            grouped[key][n] = {k: int(record[k]) for k in FIELDS[3:]}

    result = {}
    cohorts = defaultdict(list)
    used = set()
    for cohort, review in reviews():
        arm = review["arm"]
        key = review["cid"], arm
        used.add(key)
        rows = grouped[key]
        cost = review["cost"]
        actual = summarize(rows.values())
        if (actual["calls"], actual["inputs"], actual["outputs"]) != (
                cost["calls"], cost["in_tok"], cost["out_tok"]):
            raise ValueError(f"Usage mismatch for {key}")
        for req in review["requests"]:
            n = req["i"]
            parts = [rows[n], rows[n + 1000]] if arm == "window" else [rows[n]]
            if any(sum(x[k] for x in parts) != req[k] for k in ("in_tok", "out_tok")):
                raise ValueError(f"Usage mismatch for {key} request {n}")
        cohorts[cohort, arm].extend(rows.values())
    for arm in ("retrieval", "window"):
        result[arm] = {a: summarize(cohorts[arm, a]) for a in ("full", arm)}

    pilot = load(EVIDENCE / "live-2026-12-14/invoice-pilot.json")
    for case, record in pilot.items():
        usage = record["cost"]
        used.update((case, m) for m in ("packet", "audit"))
        packet, audit = (summarize(grouped[case, m].values()) for m in ("packet", "audit"))
        if any((packet[metric], packet[metric] + audit[metric]) !=
               (usage["read_" + suffix], usage["sup_" + suffix])
               for metric, suffix in (("inputs", "in"), ("outputs", "out"))):
            raise ValueError(f"Pilot usage mismatch for {case}")
        result[case] = dict(packet=packet, audit=audit)
    if set(grouped) != used:
        raise ValueError("Unexpected ledger rows")

    guards = load(EVIDENCE / "prison-break-2026-12-14/usage.json")
    result["shuttle"] = {str(size): summarize(r for r in guards if r["limit"] == size)
                         for size in (500_000, 4_000_000)}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--extract", action="store_true", help="rebuild CSV from private read-only ledger")
    if parser.parse_args().extract:
        with closing(sqlite3.connect((ROOT / "db/eye.sqlite").as_uri() + "?mode=ro", uri=True)) as db:
            rows = list(extract(db))
        temp = LEDGER.with_suffix(".tmp")
        with temp.open("w", newline="") as handle:
            writer = csv.writer(handle, lineterminator="\n")
            writer.writerow(FIELDS)
            writer.writerows(rows)
        report(temp)
        temp.replace(LEDGER)
    print_report()


def print_report():
    for group, methods in report().items():
        for arm, row in methods.items():
            print(f"{group:10} {arm:10} {row['calls']:3} calls  {row['inputs']:10,} input  "
                  f"{row['cached']:10,} cached  {row['outputs']:10,} output  ${row['usd']:.4f}")


if __name__ == "__main__":
    main()
