"""One expiring companion per cockpit. The board lock protects pairing and authorization."""
from hmac import compare_digest
import os
import secrets
import signal
import time

from . import mission, project_app, project_files, project_repair


PAIR_SECONDS = 120
ACCESS_SECONDS = 8 * 3600
ATTEMPTS = 5


def _active(monitor):
    return [f for f in monitor.get("findings", []) if f.get("status") == "Active" and f.get("id")]


def _pick(row, *fields):
    return {key: row.get(key) for key in fields}


def _checkable(row):
    # A check changes the repair state. Keep an outstanding native delivery queued.
    return (bool(row.get("milestones")) and not row["stale"]
            and row["state"] not in ("resolved", "deferred", "disputed")
            and not (row["state"] == "requested" and row["finding_present"]))


def _stop(root, run):
    # No process search, escalation or waiting for our own server to shut down.
    # Only interrupt the exact supervisor recorded for this paired run.
    def owner():
        lines = project_app.lock_path().read_text(encoding="utf-8").splitlines()
        if len(lines) != 3 or lines[:2] != [run, str(root)] or not lines[2].isdigit():
            raise ValueError("The supervisor changed")
        return int(lines[2])

    pid = owner()
    if pid <= 1 or not project_app.supervisor_command(pid, root):
        raise ValueError("Stop from the development computer")
    if project_app.active_workspace() != root or owner() != pid:
        raise ValueError("The supervisor changed")
    os.kill(pid, signal.SIGINT)


class Device:
    def __init__(self):
        self.checking = False
        self.revoke()

    def revoke(self):
        self.run = self.root = self.code = self.token = None
        self.mode = "off"
        self.deadline = 0.0
        self.remaining = 0

    def info(self, root, monitor):
        if (time.monotonic() >= self.deadline or self.root != root or not monitor
                or self.run != monitor.get("run") or monitor.get("health") in ("Stale", "Stopped")):
            self.revoke()
        return dict(state="waiting" if self.code else "paired" if self.token else "off", mode=self.mode,
                    seconds=max(0, int(self.deadline - time.monotonic())))

    def issue(self, board, data):
        monitor = board.monitor()
        mode = data.get("mode")
        if (mode not in ("view", "control") or not monitor or monitor.get("health") != "Watching"
                or not monitor.get("run") or monitor["run"] != data.get("run")
                or project_app.active_workspace() != board.root):
            raise ValueError("Choose a live session and an access level")
        self.revoke()
        self.root, self.run, self.mode = board.root, monitor["run"], mode
        self.code = f"{secrets.randbelow(10**12):012d}"
        self.remaining = ATTEMPTS
        self.deadline = time.monotonic() + PAIR_SECONDS
        return self.code

    def handle(self, board, action, data, token):
        with board.lock:
            result = self._dispatch(board, action, data, token)
            if action != "check":
                return result
            if self.checking:
                raise ValueError("A check is already running")
            self.checking = True
            root = self.root
        # Checks may take minutes. Keep desktop revocation available throughout.
        try:
            with mission.project(root) as project:
                checked = project_repair.check(project, result["id"])
            with board.lock:
                if not self.token or not compare_digest(self.token, token):
                    raise PermissionError
                return _pick(checked, "id", "state")
        finally:
            with board.lock:
                self.checking = False

    def _dispatch(self, board, action, data, token):
        if not (self.code or self.token):
            raise PermissionError
        if action != "pair" and (not self.token or not compare_digest(self.token, token)):
            raise PermissionError
        if action == "pair" and not self.code:
            raise PermissionError
        monitor = board.monitor() if board.root else None
        info = self.info(board.root, monitor)
        if info["state"] == "off" or project_app.active_workspace() != self.root:
            self.revoke()
            raise PermissionError
        if action == "pair":
            code = data.get("code")
            if not isinstance(code, str) or not compare_digest(self.code.encode(), code.encode()):
                self.remaining -= 1
                if not self.remaining:
                    self.revoke()
                raise PermissionError
            self.code = None
            self.token = secrets.token_urlsafe(32).encode()
            self.deadline = time.monotonic() + ACCESS_SECONDS
            return dict(token=self.token.decode())
        if action == "disconnect":
            self.revoke()
            return dict(disconnected=True)
        if action == "state":
            return self.snapshot(board, monitor, info)
        if self.mode != "control" or action not in ("repair", "check", "stop"):
            raise PermissionError
        if monitor["health"] != "Watching" or data.get("confirmed") is not True:
            raise ValueError("Confirm the action on a healthy session")
        if action == "stop":
            _stop(self.root, self.run)
            self.revoke()
            return dict(interrupted=True)
        if not monitor.get("candidate") or data.get("candidate") != monitor["candidate"]:
            raise ValueError("The files changed")
        # The watcher may not have published a file edit yet.
        files = project_files.snapshot(self.root, {})
        current = {path: value for path, entry in files.items() if (value := project_files.identity(entry))}
        if mission.digest(current) != monitor["candidate"]:
            raise ValueError("The files changed")
        with mission.project(self.root) as project:
            revision = mission.digest(project.plan())
            if revision != monitor.get("revision") or revision != data.get("revision"):
                raise ValueError("The plan changed")
            key = data.get("id")
            if not isinstance(key, str):
                raise ValueError("Select an item")
            if action == "repair":
                shown = next((row for row in _active(monitor) if row["id"] == key), None)
                if not shown or shown.get("revision") != revision or data.get("evidence") != mission.digest(shown):
                    raise ValueError("The finding changed")
                item = project_repair.request(project, key, requested_run=self.run, evidence=data["evidence"])
            else:
                item = project_repair.status(project, key)
                if item.get("requested_run") != self.run:
                    raise PermissionError
                if not _checkable(item):
                    raise ValueError("This request is not ready for checks")
            return _pick(item, "id", "state")

    def snapshot(self, board, monitor, info):
        # Do not send the root path, client logs, transcripts, scripts, command lines or desktop token.
        findings = _active(monitor)
        repairs = []
        for row in board.repairs():
            if row.get("requested_run") != self.run:
                continue
            repairs.append(dict(**_pick(row, "id", "state", "finding", "path", "stale", "reasons"),
                                evidence=row.get("requested_evidence"),
                                can_check=not self.checking and _checkable(row),
                                passed=(row.get("latest_check") or {}).get("passed"),
                                verified=bool(row.get("latest_check") and row["latest_check"]["passed"]
                                              and row["resolvable"] and not row["finding_present"]
                                              and row["obligation"]["status"] != "rescinded")))
        return dict(**_pick(monitor, "health", "updated", "candidate", "revision", "client", "steering"),
                    project=self.root.name, access=info, count=len(findings),
                    findings=[dict(**_pick(f, "id", "path", "rule", "message"), evidence=mission.digest(f))
                              for f in findings[:20]],
                    changes=[_pick(c, "path", "summary", "at") for c in monitor.get("changes", [])[:8]],
                    milestones=[_pick(m, "title", "status") for m in monitor.get("milestones", [])],
                    repairs=repairs)
