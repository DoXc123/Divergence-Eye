"""One-shot Linux handoff from the existing B30 validation process to live plugin testing."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import select

from eye import gate
from tools import b30_validation, relay_plugin as relay


def wait_for_validation(pid, log):
    # A pidfd stays bound to this specific process, even if its PID is reused.
    fd = os.pidfd_open(pid)
    try:
        proc = Path("/proc") / str(pid)
        args = (proc / "cmdline").read_bytes().split(b"\0")
        if (b"tools.b30_validation" not in args or b"--run" not in args
                or not (proc / "fd/1").samefile(log)):
            raise RuntimeError("PID does not match the B30 validation launcher and log")
        poller = select.poll()
        poller.register(fd, select.POLLIN)
        print(gate.now().isoformat(), "waiting for B30 validation", pid, flush=True)
        while gate.run_allowed():
            if poller.poll(15000):
                return
        raise RuntimeError("relay start window closed while B30 was running")
    finally:
        os.close(fd)


def results(root):
    states = {}
    for cid, _ in b30_validation.CASES:
        case = root / ("b30v" + cid[1:])
        if (case / "score.json").is_file():
            score = json.loads((case / "score.json").read_text())
            states[cid] = "scored" if score.get("valid") else "invalid"
        elif (case / "incomplete.json").is_file():
            states[cid] = "incomplete"
        else:
            states[cid] = "unfinished"
    return states


def run(pid, data):
    logs = data / "logs"
    status = logs / "relay-after-b30.json"
    claimed = logs / "relay-after-b30.started"
    log = logs / "b30-validation.log"
    config = dict(fixture=False, cases=list(relay.CASES), paced=True)

    def update(stage, **fields):
        record = dict(stage=stage, at=gate.now().isoformat(), watcher=os.getpid(), validation=pid, **fields)
        temp = status.with_suffix(".tmp")
        temp.write_text(json.dumps(record, indent=2))
        temp.replace(status)
        print(json.dumps(record), flush=True)

    with (logs / "relay-after-b30.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if claimed.exists():
            raise RuntimeError("this relay handoff has already been claimed")
        try:
            relay.checked_window()
            update("waiting")
            wait_for_validation(pid, log)
            states = results(data / "b30-validation")
            if "unfinished" in states.values() and "No time for another complete history" not in log.read_text():
                update("interrupted", histories=states)
                raise RuntimeError("B30 exited without finishing its queue")
            relay.checked_window()
            if any((data / "relay-plugin").glob("live-*/manifest.json")):
                raise RuntimeError("live run already present, avoiding duplicate calls")
            key = os.environ.get("SUBQ_API_KEY", "").strip() or Path("~/.config/subq/key").expanduser().read_text().strip()
            if not key:
                raise RuntimeError("local SubQ key unavailable")
            with claimed.open("x") as marker:
                marker.write(gate.now().isoformat() + "\n")
            update("running", histories=states)
            relay.launch(config, key)
            update("finished", histories=states)
        except Exception as exc:
            update("stopped", reason=type(exc).__name__)
            raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pid", type=int, required=True)
    run(parser.parse_args().pid, Path("data"))
