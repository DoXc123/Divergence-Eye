"""Opt-in project metrics. Toggle and append serialize on the same local lock."""
from contextlib import contextmanager
import fcntl
import json
import os

from . import mission

FLAGS = os.O_WRONLY | os.O_CREAT | os.O_APPEND | os.O_NOFOLLOW


@contextmanager
def locked(folder):
    folder.mkdir(mode=0o700, exist_ok=True)
    fd = os.open(folder / "measurement.lock", FLAGS, 0o600)
    with os.fdopen(fd, "a", encoding="utf-8") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        yield


def enabled(folder):
    try:
        fd = os.open(folder / "measurement.enabled", os.O_RDONLY | os.O_NOFOLLOW)
        with os.fdopen(fd, "r", encoding="utf-8") as handle:
            return handle.read(8) == "on\n"
    except FileNotFoundError:
        return False


def set_enabled(folder, value):
    with locked(folder):
        mission.atomic(folder / "measurement.enabled", "on\n" if value else "off\n")


def record(folder, kind, **metrics):
    try:
        if not enabled(folder):
            return
        with locked(folder):
            if not enabled(folder):
                return
            fd = os.open(folder / "measurements.jsonl", FLAGS, 0o600)
            with os.fdopen(fd, "a", encoding="utf-8") as handle:
                handle.write(json.dumps(dict(at=mission.now(), kind=kind, **metrics), ensure_ascii=True) + "\n")
    except OSError:
        # Optional measurement must not interrupt capture, approval or delivery.
        return
