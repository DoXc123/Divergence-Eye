"""Measure one growing synthetic journal through the shipped review path."""
import argparse
import io
import json
from pathlib import Path
import tempfile
import time
from threading import Timer

from eye import watch_feed
from tools import long_watch


def run(key, out):
    rows, _, _ = long_watch.case(0)
    session = rows[0]["session"]
    split = len(rows) - len(long_watch.FIELDS) - 1
    reviewer = watch_feed.SavantReview(key, session)
    start = time.monotonic()
    def elapsed():
        return round(time.monotonic() - start, 3)

    records = []
    with tempfile.TemporaryDirectory() as tmp:
        db = Path(tmp) / "watch.sqlite"
        def append(batch):
            watch_feed.record_many(db, ((event, None) for event in batch))

        def evaluate(feed):
            record = {"through": len(feed.splitlines()), "digest": long_watch.digest(feed)}
            def review_and_append():
                if not records:
                    # An independent hook writer can commit after snapshot selection.
                    # Append the checkpoint and writes while the first request is in flight.
                    append(rows[split:])
                    record["appended"] = elapsed()
            writer = None if records else Timer(1, review_and_append)
            if writer:
                writer.start()
            record["start"] = elapsed()
            try:
                reply = reviewer(feed)
                record["end"] = elapsed()
                record["answer"] = reply
                record["usage"] = evaluate.usage = reviewer.usage
                return reply
            finally:
                if writer:
                    writer.join()
                records.append(record)

        append(rows[:split])
        for i in range(2):
            if i:
                time.sleep(1)  # Normal watcher poll interval.
            watch_feed.review_session(db, session, evaluate, every=30, out=io.StringIO(), steer=True)
            with watch_feed.journal(db) as con:
                row = con.execute("SELECT reviewed_seq, alerts FROM reviews WHERE session=?", (session,)).fetchone()
                if not row or len(records) != i + 1 or row["reviewed_seq"] != (split, len(rows))[i]:
                    raise RuntimeError("The watcher did not complete the expected checkpoint")
                records[i].update(ready=elapsed(), reviewed=row["reviewed_seq"],
                                  captured=con.execute("SELECT COUNT(*) FROM events").fetchone()[0],
                                  alerts=json.loads(row["alerts"]))
            out.write_text(json.dumps(records, indent=2) + "\n")
            print(i, records[i]["ready"], records[i]["usage"], flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--send", action="store_true", help="send two synthetic histories to Savant")
    args = parser.parse_args()
    if not args.send or args.out.exists():
        parser.error("Use --send and a new output file for this metered test.")
    run(Path("~/.config/subq/key").expanduser().read_text().strip(), args.out)


if __name__ == "__main__":
    main()
