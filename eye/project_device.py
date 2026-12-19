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
WORDS = """apple arrow atlas bamboo beach bell berry bird
boat book bridge brush cabin camel candle chair
cloud comet coral crane daisy drum eagle earth
fern field flame flute forest fox garden globe
grape harbor hill honey island kite lake leaf
lemon lion maple moon ocean olive orchid otter
panda peach pear pine river rose sail shell
snow star stone sun tiger tulip whale zebra""".split()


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
        self.state = self.mode = "off"
        self.claim = self.phrase = self.invitation = self.pairing = None
        self.deadline = 0.0
        self.remaining = 0

    def info(self, root, monitor):
        if (time.monotonic() >= self.deadline or self.root != root or not monitor
                or self.run != monitor.get("run") or monitor.get("health") in ("Stale", "Stopped")
                or project_app.active_workspace(run=self.run) != self.root):
            self.revoke()
        info = dict(state=self.state, mode=self.mode, seconds=max(0, int(self.deadline - time.monotonic())))
        if self.state == "comparing":
            info.update(phrase=self.phrase, invitation=self.invitation)
        if self.state == "paired":
            # Correlate an alert destination with exactly one grant. Never accepted as a credential.
            info["pairing"] = self.pairing
        return info

    @staticmethod
    def live(board, monitor):
        return bool(board.root and monitor and monitor.get("health") == "Watching" and monitor.get("run")
                    and project_app.active_workspace(run=monitor["run"]) == board.root)

    def issue(self, board, data):
        monitor = board.monitor()
        mode = data.get("mode")
        if (mode not in ("view", "control") or not self.live(board, monitor)
                or monitor["run"] != data.get("run")):
            raise ValueError("Choose a live session and an access level")
        if self.info(board.root, monitor)["state"] != "off":
            raise ValueError("Revoke the current invitation or device first")
        self.root, self.run, self.mode = board.root, monitor["run"], mode
        self.remaining = ATTEMPTS
        self.deadline = time.monotonic() + PAIR_SECONDS
        if data.get("operation") == "invite":
            self.state = "invited"
            return
        self.state = "waiting"
        self.code = f"{secrets.randbelow(10**12):012d}"
        return self.code

    def decide(self, board, data):
        # A stale desktop tab must never approve a different request.
        monitor = board.monitor()
        if (self.info(board.root, monitor)["state"] != "comparing" or not self.live(board, monitor)
                or data.get("run") != self.run or data.get("invitation") != self.invitation
                or data.get("mode") != self.mode):
            raise ValueError("Pairing request changed or expired. Compare both screens again.")
        if data["operation"] == "reject":
            self.revoke()
        else:
            self.state = "approved"
            self.phrase = self.invitation = None

    def failed_attempt(self):
        self.remaining -= 1
        if not self.remaining:
            self.revoke()
        raise PermissionError

    def connect(self):
        self.state = "paired"
        self.pairing = secrets.token_urlsafe(16)
        self.code = self.claim = None
        self.token = secrets.token_urlsafe(32).encode()
        self.deadline = time.monotonic() + ACCESS_SECONDS
        return dict(token=self.token.decode())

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
                self.info(board.root, board.monitor() if board.root else None)
                if not self.token or not compare_digest(self.token, token):
                    raise PermissionError
                return _pick(checked, "id", "state")
        finally:
            with board.lock:
                self.checking = False

    def _dispatch(self, board, action, data, token):
        if action == "probe":
            monitor = board.monitor() if board.root else None
            self.info(board.root, monitor)
            return dict(ready=self.live(board, monitor), invited=self.state == "invited")
        if action == "pair":
            if not self.code:
                raise PermissionError
            code = data.get("code")
            if not isinstance(code, str) or not code.isascii() or not compare_digest(self.code, code):
                self.failed_attempt()
        elif action == "compare":
            if self.state != "invited":
                raise PermissionError
        elif action == "claim":
            if not self.claim:
                raise PermissionError
            if not compare_digest(self.claim, token):
                self.failed_attempt()
        elif not self.token or not compare_digest(self.token, token):
            raise PermissionError
        monitor = board.monitor() if board.root else None
        info = self.info(board.root, monitor)
        if info["state"] == "off":
            raise PermissionError
        if action == "compare":
            self.state = "comparing"
            self.invitation = secrets.token_urlsafe(16)
            self.claim = secrets.token_urlsafe(32).encode()
            self.phrase = " ".join(secrets.choice(WORDS) for _ in range(3))
            return dict(phrase=self.phrase, claim=self.claim.decode())
        if action == "claim" and self.state != "approved":
            return dict(pending=True)
        if action in ("pair", "claim"):
            if monitor["health"] != "Watching":
                self.revoke()
                raise PermissionError
            return self.connect()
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
                    milestones=[_pick(m, "id", "title", "status") for m in monitor.get("milestones", [])],
                    repairs=repairs)
