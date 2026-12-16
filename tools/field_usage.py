"""Read-only local API usage and health. Never reads model responses or credentials."""
import argparse
from contextlib import closing
import fcntl
import json
import sqlite3
import time

from tools.field_loop import ROOT
from tools.campaign import NANO, stamp


def snapshot(folder=ROOT):
    now = time.time()
    plan = json.loads((folder / "plan.json").read_text())
    phase = json.loads((folder / "phase.json").read_text())["phase"]
    rate = json.loads((folder / "rate.json").read_text())
    running = False
    with (folder / "lock").open("r") as handle:
        try:
            fcntl.flock(handle, fcntl.LOCK_SH | fcntl.LOCK_NB)
        except BlockingIOError:
            running = True
    state = next((name.lower() for name in ("STOP", "DONE", "PAUSE") if (folder / name).exists()),
                 "running" if running else "offline")
    with closing(sqlite3.connect((folder / "calls.db").as_uri()+"?mode=ro", uri=True)) as db:
        rows = list(db.execute("SELECT sent,day,state,cost,review,tokens,input,output,seconds FROM calls"))
    today = min(1, max(0, int((now-plan["start"])//86400)))
    minute = [row for row in rows if row[0] > now-60]
    hour = [row for row in rows if row[0] > now-3600]
    active = [row for row in rows if row[2] == "reserved"]
    spend = sum(row[3] for row in rows if row[1] == today)
    reviewer = sum(row[3] for row in rows if row[4])
    total = sum(row[3] for row in rows)
    oldest = int(max((now-row[0] for row in active), default=0))
    guard = f"cooldown until {stamp(rate['retry_at'])}" if rate["retry_at"] > now else rate["reason"]
    print(f"{stamp(now)}  {state.upper()}  {phase}  ·  {guard}")
    print(f"Active          {len(active)}/{rate['effective']} calls   oldest {oldest}s   "
          f"next hourly check {stamp(rate['next_hour'])}")
    print(f"Last minute     {len(minute)} starts   {sum(r[6] or r[5] for r in minute):,}/"
          f"{rate['input_per_minute']:,} input tokens including estimates")
    print(f"Last hour       {sum(r[2]=='ok' for r in hour)} successful attempts   "
          f"{sum(r[2]=='429' for r in hour)} throttled   "
          f"{sum(r[2] not in ('ok','429','reserved') for r in hour)} other errors")
    print(f"Reported usage  {sum(r[6] for r in rows):,} input   {sum(r[7] for r in rows):,} output")
    print(f"Est. with holds ${total/NANO:.4f} total   ${spend/NANO:.4f}/${plan['daily']/NANO:g} day {today+1}   "
          f"${reviewer/NANO:.4f}/${plan['reviewer']/NANO:g} reviewer")
    print(f"Dispatch ends   {stamp(plan['end'])}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--watch", action="store_true", help="Refresh every 30 seconds. Ctrl-C leaves the study running.")
    args = parser.parse_args()
    while True:
        snapshot()
        if not args.watch:
            break
        time.sleep(30)
        print()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except FileNotFoundError:
        raise SystemExit("Waiting for the first field study launch")
