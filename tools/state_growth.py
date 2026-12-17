"""Measure supervisor state as handoffs accumulate. Local and synthetic, no model calls.

    python3 -m tools.state_growth [--counts 10 100 1000 10000]
"""
import argparse
from pathlib import Path
import tempfile
import time

from eye import project_files, project_watch

ADVICE_LIMIT = 16_000_000  # project_advice.take stays silent above this size.


def fill(monitor, count):
    """Add finished handoffs shaped like the ones capture_handoff records."""
    for index in range(count):
        marker = index + 1
        jobs = []
        for kind in ("review", "verification"):
            job = monitor.enqueue(kind, "r" * 64, f"handoff at hook {marker}", paths=["app/main.py"], handoff=marker)
            monitor.transition(job, "running")
            monitor.transition(job, "completed")
            jobs.append(job["id"])
        monitor.handoffs.append(dict(hook=marker, event="Stop", session=f"s{index % 16}", at=float(marker),
                                     revision="r" * 64, paths={"app/main.py": dict(outcome="pending", reason="x")},
                                     review=jobs[0], verification=jobs[1], audit=None, warnings_delivered=[]))


def measure(count):
    with tempfile.TemporaryDirectory() as folder:
        root = project_files.workspace(Path(folder) / "app", init=True)
        (root / ".eye").mkdir(exist_ok=True)
        monitor = project_watch.Supervisor(root)
        monitor.files = {}
        fill(monitor, count)
        monitor.trim()
        started = time.perf_counter()
        monitor.persist()
        seconds = time.perf_counter() - started
        size = monitor.path.stat().st_size
        archive = root / ".eye/supervision-archive.jsonl"
        return dict(handoffs=count, bytes=size, archived=archive.stat().st_size if archive.exists() else 0, persist_ms=round(seconds * 1000, 1),
                    advisory_readable=size <= ADVICE_LIMIT)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--counts", type=int, nargs="+", default=[10, 100, 1000, 10000])
    for count in parser.parse_args().counts:
        print(measure(count), flush=True)


if __name__ == "__main__":
    main()
