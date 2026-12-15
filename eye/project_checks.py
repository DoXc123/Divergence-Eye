"""Run an approved automatic check and leave its result for a resumed supervisor."""
from contextlib import contextmanager
import fcntl
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import time

from . import mission


@contextmanager
def lease(folder):
    fd = os.open(folder / "checks.lock", os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            yield None
        else:
            yield fd
    finally:
        os.close(fd)


def result_path(folder, job):
    if not re.fullmatch(r"[0-9a-f]{32}", job):
        raise ValueError("Invalid verification job ID")
    return folder / f"check-result-{job}.json"


def run(root, revision, job, lease_fd):
    started = time.monotonic()
    rows = []

    def save(result):
        result.update(revision=revision, checks=rows, seconds=round(time.monotonic() - started, 3), at=mission.now())
        mission.atomic(result_path(root / ".eye", job), mission.canonical(result) + "\n")

    def report(row):
        rows.append(row)
        print(row["milestone"], "PASS" if row["passed"] else "OPEN", row["reason"], flush=True)
        save(dict(state="running"))

    try:
        with mission.project(root) as project:
            passed, reason = mission.verify(project, "*", revision, report)
        result = dict(state="completed", passed=passed)
        if reason:
            result["reason"] = reason
            print(reason, flush=True)
    except (ValueError, OSError, sqlite3.Error, subprocess.SubprocessError) as error:
        print(f"Verification interrupted: {error}", flush=True)
        result = dict(state="interrupted", reason=str(error))
    save(result)
    os.close(lease_fd)
    return 0 if result.get("passed") else 1


if __name__ == "__main__":
    root, revision, job, lease_fd = sys.argv[1:]
    raise SystemExit(run(Path(root), revision, job, int(lease_fd)))
