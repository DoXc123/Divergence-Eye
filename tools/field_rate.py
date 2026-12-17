"""Persistent rate control. All updates run under the study's ledger lock."""
import fcntl
import json
import os
from pathlib import Path
import shutil
import time

from eye import mission, project_settings

SLOTS = 10
INPUT = 5_000_000
OUTPUT = 500_000
RPM = 250
HOUR = 3600


def busy():
    # Probe the existing supervisor lock without reading project names or state.
    try:
        fd = os.open(project_settings.home() / "supervisor.lock", os.O_RDONLY | os.O_NOFOLLOW)
    except FileNotFoundError:
        return False
    except OSError:
        return True
    with os.fdopen(fd) as handle:
        try:
            fcntl.flock(handle, fcntl.LOCK_SH | fcntl.LOCK_NB)
        except BlockingIOError:
            return True
    return False


def capacity(folder):
    available = int(Path("/proc/meminfo").read_text().split("MemAvailable:")[1].split()[0])
    if available < 550_000 or shutil.disk_usage(folder).free < 512*1024**2:
        return 0, "memory or disk low"
    if available < 1_200_000 or os.getloadavg()[0] > (os.cpu_count() or 1)*0.85:
        return 2, "host pressure"
    return (8, "supervisor active") if busy() else (SLOTS, "normal")


class Rate:
    def __init__(self, folder, restart):
        self.folder = folder
        self.path = folder / "rate.json"
        now = time.time()
        self.state = json.loads(self.path.read_text()) if self.path.exists() else dict(
            slots=SLOTS, next_hour=now+HOUR, retry_at=0, reduced=0)
        self.sampled = 0
        self.refresh(now)
        if restart:
            self.reduce(now, "process restart", force=True)
        else:
            self.log(now, "start")

    def refresh(self, now):
        if now-self.sampled > 10:
            self.sampled = now
            host, why = capacity(self.folder)
            if (self.state.get("host"), self.state.get("reason")) != (host, why):
                self.state.update(host=host, reason=why)
                self.log(now, "host")

    def log(self, now, action, **metrics):
        slots = min(self.state["slots"], self.state["host"])
        self.state.update(effective=slots, input_per_minute=slots*INPUT//SLOTS, at=now)
        mission.atomic(self.path, mission.canonical(self.state))
        with (self.folder / "rate.jsonl").open("a") as out:
            print(mission.canonical(dict(self.state, action=action, **metrics)), file=out)

    def reduce(self, now, reason, force=False):
        if force or now-self.state["reduced"] >= 60:
            self.state.update(slots=max(1, self.state["effective"]//2), reduced=now)
        self.state["retry_at"] = max(self.state["retry_at"], now+(60 if reason == "429" else 10))
        self.log(now, reason)

    def tick(self, db, now):
        self.refresh(now)
        if now < self.state["next_hour"]:
            return
        n, bad, tokens, cost = db.execute("""SELECT count(*),coalesce(sum(state IN ('429','transient','interrupted')),0),
            coalesce(sum(input+output),0),coalesce(sum(cost),0) FROM calls
            WHERE sent>=? AND state!='reserved'""", (now-HOUR,)).fetchone()
        self.state["next_hour"] = now+HOUR
        if bad >= 2 and bad/max(1,n) >= 0.05:
            self.state["slots"] = max(1, self.state["slots"]-1)
        elif n and not bad and now-self.state["reduced"] >= HOUR:
            self.state["slots"] = min(SLOTS, self.state["slots"]+1)
        self.log(now, "hourly", attempts=n, failed=bad, tokens=tokens, estimated_nanousd=cost)
