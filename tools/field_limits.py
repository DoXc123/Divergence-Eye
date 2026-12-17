"""Measure request-specific completion limits with an identical, verifiable long answer."""
from concurrent.futures import ThreadPoolExecutor
import fcntl
import json
import os

from eye import mission
from tools import field_budget, field_loop

ROLE = 'Return only a JSON object with one field "numbers". Follow the numeric sequence exactly.'
REQUEST = {"task": "Write every integer from 1 to 1600 inclusive, in ascending order, as a compact JSON array under numbers. No gaps, ellipses, commentary or code."}
LIMITS = (3072, 8192)


def score(result):
    text = result["text"]
    try:
        actual = json.loads(text)
    except ValueError:
        actual = None
    expected = {"numbers": list(range(1, 1601))}
    return {k: v for k, v in result.items() if k != "text"} | dict(
        exact=mission.canonical(actual) == mission.canonical(expected),
        response_hash=mission.digest(text), characters=len(text))


def experiment(ledger):
    def measure(limit):
        result = ledger.call(f"limits/{limit}", ROLE, REQUEST, max_output=limit, probe=True)
        row = score(result)
        field_loop.write(ledger.folder / f"limit-{limit}.json", row)
        return row

    with ThreadPoolExecutor(2) as pool:
        rows = list(pool.map(measure, LIMITS))
    if rows[0]["message_digest"] != rows[1]["message_digest"]:
        raise ValueError("Probe messages differ")
    record = dict(rows=rows, exceeded=rows[1]["output"] > LIMITS[0],
                  completed=rows[1]["finish"] == "stop" and rows[1]["exact"])
    field_loop.write(ledger.folder / "limits.json", record)
    return record


def main():
    os.umask(0o077)
    root = field_loop.ROOT
    with (root / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        plan = field_loop.read(root / "plan.json")
        if mission.digest(plan) != (root / "digest").read_text() or (root / "PAUSE").exists():
            raise SystemExit("Paused or plan changed")
        ledger = field_budget.Ledger(root, plan)
        try:
            field_loop.write(root / "phase.json", dict(phase="paired output limits", at=mission.now()))
            print(json.dumps(experiment(ledger), indent=2))
        finally:
            ledger.close()
        (root / "running").unlink(missing_ok=True)


if __name__ == "__main__":
    main()
