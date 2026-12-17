"""Deliver one frozen replay brief through a supervised project's native path.

This is the bridge behind `register_replay --native-command`.  It uses the same
`project_advice.take` entry point as the OpenCode/Claude advisory plugins, records
delivery and acknowledgement separately, optionally runs the approved check, and
reports whether the candidate regressed.

Input on stdin: {"case": "...", "brief": "...", "request": "..."}
Output on stdout: acknowledgement, verified repair, clean regression and timing.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import shlex
import subprocess
import sys
import time

from eye import mission, project_advice, project_files, project_repair


RANK = {"verified": 4, "ready": 3, "stale": 2, "blocked": 1, "failed": 0}


def _statuses(project):
    return {item["id"]: item["status"] for item in project.snapshot()["milestones"]}


def _open_repair(project):
    rows = [row for row in project_repair.records(project).values()
            if row["state"] in ("requested", "delivered", "acknowledged")]
    return rows[0] if rows else None


def run(root, session_id, client=None, *, check=False, timeout=180):
    root = Path(root).resolve()
    started = time.monotonic()
    database = root / ".eye/watch.sqlite"
    with mission.project(root) as project:
        repair = _open_repair(project)
        if repair is None:
            raise ValueError("No open repair request for native delivery")
        before = _statuses(project)
        repair_id = repair["id"]
    message = project_advice.take(root, database, session_id)
    if not message:
        return dict(acknowledged=False, verified_repair=False, clean_regression=True,
                    delivery=dict(channel="native", repair=repair_id, delivered=False),
                    usage={}, seconds=round(time.monotonic() - started, 3))
    acknowledged, usage = False, {}
    if client:
        try:
            result = subprocess.run(client, input=message, text=True, capture_output=True, timeout=timeout)
        except (OSError, subprocess.TimeoutExpired) as error:
            raise ValueError(f"The client bridge could not complete: {type(error).__name__}") from None
        if result.returncode:
            raise ValueError(f"The client bridge exited with status {result.returncode}")
        try:
            answer = json.loads(result.stdout)
        except ValueError:
            raise ValueError("The client bridge did not return JSON") from None
        acknowledged = bool(answer.get("acknowledged"))
        usage = answer.get("usage", {})
    with mission.project(root) as project:
        if acknowledged:
            project_repair.acknowledge(project, repair_id, actor=session_id, note="native bridge")
        if check:
            project_repair.check(project, repair_id)
        final = project_repair.status(project, repair_id)
        after = _statuses(project)
    clean = all(RANK.get(after[name], 1) >= RANK.get(before[name], 1) for name in before)
    verified = bool(final["latest_check"] and final["latest_check"]["passed"])
    return dict(acknowledged=acknowledged, verified_repair=verified, clean_regression=clean,
                delivery=dict(channel="native", repair=repair_id, delivered=True),
                usage=usage, seconds=round(time.monotonic() - started, 3))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--session", required=True)
    parser.add_argument("--client-command", help="process that receives the advisory and returns JSON")
    parser.add_argument("--check", action="store_true", help="run the approved repair check")
    args = parser.parse_args()
    payload = json.load(sys.stdin)
    command = shlex.split(args.client_command) if args.client_command else None
    try:
        answer = run(project_files.workspace(args.project), args.session, command, check=args.check)
    except (ValueError, OSError) as error:
        parser.error(str(error))
    print(json.dumps(dict(answer, case=payload.get("case"), request=payload.get("request")),
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
