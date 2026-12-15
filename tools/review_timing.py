"""Measure recorded watcher reviews and steering hooks without exporting session text."""
import argparse
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import time
from collections import Counter
from statistics import median

from eye.build_review import usd
from eye.watch_feed import checkpoint_status, state_path


def times(values):
    valid = [v for v in values if v >= 0]
    return {"count": len(valid), "median_s": round(median(valid), 3) if valid else None,
            "max_s": round(max(valid), 3) if valid else None}


def report(path, session):
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.execute("BEGIN")
        captured = dict(db.execute(
            "SELECT seq, json_extract(payload, '$.received_at') FROM events WHERE session=?", (session,)))
        if not captured:
            raise ValueError("No matching events. Choose a session from eye.watch_feed status.")
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name='review_log'").fetchone():
            raise ValueError("This journal predates review logging. Review timing is unavailable.")
        durations, usage, failures = [], [], 0
        detected, steering = {}, set()
        for start, finish, steer, raw, findings, error in db.execute(
                "SELECT started_at, finished_at, steer, usage, findings, error FROM review_log "
                "WHERE session=? ORDER BY finished_at", (session,)):
            durations.append(finish - start)
            if raw:
                usage.append(json.loads(raw))
            if error:
                failures += 1
                continue
            for alert in json.loads(findings):
                key = (alert["kind"], alert["act_seq"], alert["related_seq"])
                detected.setdefault(key, finish)
                if steer:
                    steering.add(key)
        deliveries = {(kind, act, related): at for kind, act, related, at in db.execute(
            "SELECT kind, act_seq, related_seq, delivered_at FROM steering_deliveries WHERE session=?",
            (session,))}

        checkpoints = []
        if db.execute("SELECT 1 FROM sqlite_master WHERE name='checkpoints'").fetchone():
            db.row_factory = sqlite3.Row
            checkpoints = db.execute("SELECT * FROM checkpoints WHERE session=? ORDER BY through_seq", (session,)).fetchall()

    if checkpoints:
        eligible = {(a["kind"], a["act_seq"], a["related_seq"]) for row in checkpoints
                    for a in json.loads(row["findings"] or "[]") if a["status"] == "eligible"}
        steering.intersection_update(eligible)
    now = time.time()
    statuses = Counter(checkpoint_status(c, now) for c in checkpoints)
    missed = timely = 0
    for row in checkpoints:
        limits = [row[k] for k in ("deadline", "next_edit", "decision") if row[k] is not None]
        if limits and min(limits) <= now:
            if row["delivered"] is not None and row["delivered"] < min(limits):
                timely += 1
            else:
                missed += 1

    def lag(records):
        return times(at - captured[act] for (_, act, _), at in records.items()
                     if captured.get(act) is not None)

    return dict(checkpoints=dict(statuses=dict(statuses), missed=missed, delivered_before_decision=timely,
                                 acknowledged=sum(c["acknowledged"] is not None for c in checkpoints)),
                events=len(captured), attempts=len(durations), failed=failures,
                request_duration=times(durations), attempts_with_usage=len(usage),
                estimated_usd_for_known_usage=round(sum(map(usd, usage)), 6) if usage else None,
                unique_findings=len(detected), act_to_first_finding=lag(detected),
                unique_steering_findings=len(steering), hook_records=len(deliveries),
                steering_findings_with_hook=len(steering.intersection(deliveries)),
                act_to_hook=lag(deliveries))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=state_path())
    parser.add_argument("--session", required=True, help="exact session ID from eye.watch_feed status")
    args = parser.parse_args()
    try:
        print(json.dumps(report(args.db, args.session), indent=2))
    except (ValueError, sqlite3.Error) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
