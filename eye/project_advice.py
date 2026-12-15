"""Offer a project finding on a later Claude hook with current, same-turn evidence."""
import json
import os
import sqlite3
import subprocess
import time

from . import mission, project_files, project_measure, project_watch, watch_feed
from .watch_evidence import edit_state, target


def current_inputs(root, guard):
    if not guard or len(guard) > 24 or not all(project_files.valid_path(path) for path in guard):
        return False
    current_index = {path: [] for path in guard}
    paths = project_files.git(root, "--literal-pathspecs", "ls-files", "--stage", "-z", "--", *guard)
    for row in paths.stdout.split(b"\0"):
        if row:
            meta, name = row.split(b"\t", 1)
            path = os.fsdecode(name)
            if path in current_index:
                current_index[path].append(meta.decode("ascii"))
    for path, expected in guard.items():
        entry = dict(project_files.observe(root, path, {}), index=current_index[path])
        if project_files.identity(entry) != expected:
            return False
    return True


def take(root, database, session):
    try:
        root = root.resolve()
        folder = root / ".eye"
        state = project_watch.monitor_status(folder / "status.json")
        if not state or state["health"] != "Watching":
            return None
        path = folder / "supervision.json"
        if path.is_symlink() or time.time() - path.stat().st_mtime > 12 or path.stat().st_size > 16_000_000:
            return None
        rows = project_watch.read_json(path)["findings"]
        with mission.project(root) as project:
            revision = mission.digest(project.plan())
        with watch_feed.journal(database) as db:
            boundary = db.execute(
                "SELECT seq FROM events WHERE session=? AND json_extract(payload,'$.agent')='parent' "
                "AND json_extract(payload,'$.event') IN ('SessionStart','UserPromptSubmit') "
                "ORDER BY seq DESC LIMIT 1", (session,),
            ).fetchone()
            for row in reversed(rows):
                if row["revision"] != revision or row.get("evidence") not in ("working tree", "diff against previous index"):
                    continue
                linked = [event["id"] for event in row["events"]
                          if event["session"] == session and boundary and event["id"] > boundary["seq"]]
                if not linked:
                    continue
                seq = max(linked)
                evidence = db.execute("SELECT payload FROM events WHERE seq=? AND session=?", (seq, session)).fetchone()
                if not evidence:
                    continue
                event = json.loads(evidence["payload"])
                if edit_state(event) != "completed" or target(event, root) != row["path"]:
                    continue
                identity = [revision, row["rule"], row["path"], row["quote"]]
                key = mission.digest([*identity, seq, row["guard"]])
                previous = mission.digest(identity)
                if db.execute("SELECT 1 FROM project_deliveries WHERE session=? "
                              "AND (finding=? OR (finding=? AND event=?))",
                              (session, key, previous, seq)).fetchone():
                    continue
                if not current_inputs(root, row["guard"]):
                    continue
                inserted = db.execute("INSERT OR IGNORE INTO project_deliveries VALUES (?, ?, ?, ?)",
                                      (session, key, seq, time.time()))
                if inserted.rowcount:
                    received = event.get("received_at")
                    project_measure.record(root / ".eye", "advisory_delivered", revision=revision,
                                           receipt=row.get("receipt"), edit=seq,
                                           hook_to_delivery_s=round(max(0, time.time() - received), 3)
                                           if isinstance(received, (int, float)) else None)
                    cite = json.dumps(dict(path=row["path"], rule=row["rule"], event=seq,
                                           conversation=[item["id"] for item in row.get("history", [])]),
                                      ensure_ascii=True)
                    return ("Divergence-Eye has a project review advisory in .eye/monitor.html. Verify the "
                            "finding against the approved plan and current code before acting. Citation " + cite)
    except (OSError, ValueError, KeyError, TypeError, sqlite3.Error, subprocess.SubprocessError):
        return None
    return None
