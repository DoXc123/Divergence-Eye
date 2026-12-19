"""Run the private browser process board for locally supervised projects."""
from argparse import ArgumentTypeError
from contextlib import contextmanager
from hmac import compare_digest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import difflib
import fcntl
import json
import os
from pathlib import Path, PureWindowsPath
import pwd
import re
import secrets
import shlex
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
from uuid import uuid4
from urllib.parse import unquote, urlsplit, urlunsplit
import webbrowser

from . import mission, mission_control, project_acceptance, project_amendment, project_app, project_archive, project_clients, project_files, project_measure, project_repair, project_review, project_settings, project_xray
from . import project_device, project_watch, register, registry
from .mission_plan import with_review_allowance


ASSETS = {
    "/": ("process-board.html", "text/html"),
    "/device": ("device.html", "text/html"),
    "/device.css": ("device.css", "text/css"),
    "/device.js": ("device.js", "text/javascript"),
    "/device/notify.js": ("device-notify.js", "text/javascript"),
    "/process-board.css": ("process-board.css", "text/css"),
    "/uqr.js": ("uqr.js", "text/javascript"),
    "/process-board.js": ("process-board.js", "text/javascript"),
}
TERMINALS: tuple[tuple[str, list[str]], ...] = (("xdg-terminal-exec", []), ("x-terminal-emulator", ["-e"]),
             ("gnome-terminal", ["--"]), ("konsole", ["-e"]), ("xfce4-terminal", ["-x"]),
             ("alacritty", ["-e"]), ("kitty", []), ("xterm", ["-e"]))
LAUNCH_SECONDS = 15


def arguments(commands):
    cockpit = commands.add_parser("cockpit", help="open the local project process board")
    cockpit.add_argument("--project", type=Path, help="select a project on opening the board")
    cockpit.add_argument("--client", choices=project_app.CLIENTS, help="preselect a coding client")
    cockpit.add_argument("--terminal", help="terminal executable and arguments preceding the child command")
    project_app.add_cockpit_port(cockpit)
    cockpit.add_argument("--no-open", action="store_true", help="print the browser URL")


def terminal_title(project):
    name = re.sub(r"[^\w .-]", "_", project.name).strip()[:70]
    return f"{name or 'Project'} · Divergence-Eye"


def terminal_command(command, override, title=None):
    if override:
        return [*override, *command]
    distro = os.getenv("WSL_DISTRO_NAME")
    if distro and (terminal := shutil.which("wt.exe")):
        user = pwd.getpwuid(os.getuid()).pw_name
        tab = ["--title", title, "--suppressApplicationTitle"] if title else []
        return [terminal, "-w", "new", "new-tab", *tab, "wsl.exe", "--distribution", distro, "--user", user,
                "--exec", *command]
    if sys.platform == "darwin":
        script = 'on run argv\n tell application "Terminal"\n activate\n do script (item 1 of argv)\n end tell\nend run'
        return ["osascript", "-e", script, shlex.join(command)]
    for name, options in TERMINALS:
        if terminal := shutil.which(name):
            return [terminal, *options, *command]
    raise ValueError("No supported terminal found. Use Run in your terminal or set --terminal.")


def terminal_env(terminal):
    env = os.environ.copy()
    if Path(terminal[0]).name.lower() == "wt.exe" and "SUBQ_API_KEY" in env:
        # Carry configured values across the Windows Terminal process and back into WSL.
        entries = [item for item in env.get("WSLENV", "").split(":") if item and item.split("/")[0] != "SUBQ_API_KEY"]
        env["WSLENV"] = ":".join([*entries, "SUBQ_API_KEY"])
    return env


class TerminalLaunch:
    def __init__(self, command, override, title=None, *, inline=False):
        self.inline = inline
        if inline:
            # Keep the original terminal's stdin and job control. Reap the supervisor
            # even if the browser stops polling or the session is closed via eye stop.
            self.child = subprocess.Popen(command, cwd=mission.ROOT)
            threading.Thread(target=self.child.wait, daemon=True).start()
            return
        # Pass one script path through the terminal. Workspace paths and settings
        # can contain spaces, quotes or Windows Terminal command delimiters.
        self.directory = tempfile.TemporaryDirectory(prefix="divergence-eye-launch-", dir="/tmp")
        folder = Path(self.directory.name)
        self.result = folder / "result"
        script = folder / "start"
        context = ("PATH", "XDG_STATE_HOME", "XDG_CONFIG_HOME", "CODEX_HOME", "CLAUDE_CONFIG_DIR")
        exports = "".join(f"export {name}={shlex.quote(os.environ[name])}\n" for name in context if name in os.environ)
        script.write_text(
            exports
            + f"printf 'opened\\n' > {shlex.quote(str(self.result))}\n"
            f"{shlex.join(command)}\n"
            "status=$?\n"
            f"if [ -d {shlex.quote(str(folder))} ]; then printf '%s\\n' \"$status\" > {shlex.quote(str(self.result))}; fi\n"
            "if [ \"$status\" -ne 0 ] && [ -t 0 ]; then\n"
            "  printf '\\nDivergence-Eye exited with status %s. Press Enter to close. ' \"$status\"\n"
            "  read -r reply\n"
            "fi\n"
            "exit \"$status\"\n", encoding="utf-8",
        )
        try:
            terminal = terminal_command(["/bin/sh", str(script)], override, title)
            self.child = subprocess.Popen(terminal, cwd=mission.ROOT, env=terminal_env(terminal),
                                          stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                          stderr=subprocess.DEVNULL, start_new_session=True)
        except (ValueError, OSError):
            self.directory.cleanup()
            raise
        self.deadline = time.monotonic() + LAUNCH_SECONDS

    def error(self, preparing):
        if self.inline:
            if self.child.poll() is not None:
                return "The session ended before supervision started. Check the terminal where you ran eye open."
            return None
        try:
            result = self.result.read_text(encoding="utf-8").strip()
        except FileNotFoundError:
            result = ""
        if result == "0":
            return "The terminal session ended before supervision started."
        if result and result != "opened":
            return f"Divergence-Eye exited with status {result}. Check the terminal or run the command below."
        exit_code = self.child.poll()
        if exit_code not in (None, 0):
            return f"The terminal launcher exited with status {exit_code}. Use Run in your terminal to continue."
        if preparing:
            self.deadline = time.monotonic() + LAUNCH_SECONDS
            return None
        if result != "opened" and time.monotonic() >= self.deadline:
            return "The terminal did not report back. Use Run in your terminal to continue."
        if time.monotonic() >= self.deadline:
            return "The terminal opened, but setup is no longer active. Check the terminal or retry."
        return None


def open_browser(url):
    if os.getenv("WSL_DISTRO_NAME") and (opener := shutil.which("rundll32.exe")):
        original = urlsplit(url)
        if original.scheme == "file":
            try:
                result = subprocess.run(["wslpath", "-w", unquote(original.path)], check=True,
                                        capture_output=True, text=True, timeout=5)
                windows = urlsplit(PureWindowsPath(result.stdout.strip()).as_uri())
                url = urlunsplit((windows.scheme, windows.netloc, windows.path, original.query, original.fragment))
            except (OSError, subprocess.SubprocessError):
                pass
        subprocess.Popen([opener, "url.dll,FileProtocolHandler", url],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:
        webbrowser.open(url)


def windows_focus_command():
    return shutil.which("powershell.exe") if os.getenv("WSL_DISTRO_NAME") else None


def plan_scope(plan):
    """Use approved implementation, check and check-input files, with no arbitrary directory expansion."""
    paths = {path for step in plan["milestones"]
             for path in step["files"] + step["checks"] + [name for command in step.get("commands", []) for name in command["inputs"]]}
    return sorted(path for path in paths if project_app.source_file(path))


def plan_missing(root, plan):
    """Name plan paths that are absent, with close workspace matches for a rename."""
    paths = {path for step in plan["milestones"]
             for path in step.get("files", []) + step.get("checks", [])
             + [name for command in step.get("commands", []) for name in command.get("inputs", [])]}
    absent = sorted(path for path in paths
                    if (root / path).is_symlink() or not (root / path).is_file())
    if not absent:
        return []
    listed = project_files.git(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard",
                               check=False).stdout  # Outside Git there are no suggestions.
    existing = [os.fsdecode(path) for path in listed.split(b"\0") if path]
    return [dict(path=path, similar=difflib.get_close_matches(path, existing, n=2, cutoff=0.6))
            for path in absent]


def suggested_check(root):
    package = root / "package.json"
    try:
        if not package.is_symlink() and package.stat().st_size <= 64_000:
            scripts = json.loads(package.read_text()).get("scripts", {})
            if isinstance(scripts, dict) and isinstance(scripts.get("test"), str):
                return "npm test"
    except (OSError, ValueError, AttributeError):
        pass
    for path, command in (("pytest.ini", "python3 -m pytest"), ("Cargo.toml", "cargo test"),
                          ("go.mod", "go test ./...")):
        if (root / path).is_file():
            return command
    for path in ("pyproject.toml", "setup.cfg", "tox.ini", "requirements-dev.txt", "requirements.txt"):
        if mentions(root / path, r"\bpytest\b"):
            return "python3 -m pytest"
    if any((root / "tests").glob("test_*.py")):
        return "python3 -m unittest discover -s tests"
    if any(root.glob("test_*.py")):
        return "python3 -m unittest"
    if mentions(root / "Makefile", r"(?m)^test\s*:"):
        return "make test"
    return ""


def mentions(path, pattern):
    try:
        return (not path.is_symlink() and path.stat().st_size <= 64_000
                and re.search(pattern, path.read_text(encoding="utf-8")) is not None)
    except (OSError, ValueError):
        return False


def configuration(data, approved_files=()):
    mode = data.get("review_scope", "custom")
    if mode not in ("plan", "custom"):
        raise ValueError("Choose how Savant can review this project")
    if mode == "plan":
        if data.get("remote") and not approved_files:
            raise ValueError("Approve a project plan with implementation files before turning on AI review")
        data = dict(data, share=list(approved_files))
    config = project_settings.runtime(data)
    config["review_scope"] = mode
    for key, choices in (("client", (*project_app.CLIENTS, "local")), ("planning_client", ("subq", "codex"))):
        value = data.get(key)
        if value not in choices:
            raise ValueError(f"Choose a supported {key.replace('_', ' ')}")
        config[key] = value
    model = data.get("model", "")
    if not isinstance(model, str) or len(model) > 160 or model and not model.isprintable():
        raise ValueError("Enter a model ID on one line")
    config["model"] = model.strip()
    for key in ("measure", "steer", "live_review", "big_check"):
        value = data.get(key, False)
        if type(value) is not bool:
            raise ValueError(f"Invalid {key} setting")
        config[key] = value
    if config["client"] == "local" and (config["remote"] or config["auto_check"] or config["steer"]):
        raise ValueError("Choose a coding assistant for AI review or handoff checks")
    if config["steer"] and not project_clients.supports(config["client"], "steer_flag"):
        raise ValueError("In-session alerts are unavailable for this coding client")
    if config["steer"] and not config["remote"]:
        raise ValueError("In-session alerts require Savant review")
    if config["live_review"] and not (config["remote"] and config["review_history"]):
        raise ValueError("Checking edits during the session requires Savant review and related conversations")
    if config["big_check"] and not (config["remote"] and config["review_history"]):
        raise ValueError("Checking the register against the whole conversation requires Savant review and related "
                         "conversations")
    return config


class Board:
    def __init__(self, path, client, terminal, *, inline=False):
        self.root = None
        self.device = project_device.Device()
        self.inline = inline
        self.installed = [name for name, executable in project_app.CLIENTS.items() if shutil.which(executable)]
        self.client = self.installed[-1] if self.installed else "local"
        # An explicit --client preselects the client for this window. It stays in
        # front of saved preferences until the user saves a choice in the cockpit.
        self.client_override = client
        self.terminal = terminal
        self.launching = None
        self.launch_error = None
        self.lock = threading.Lock()
        self.last_settings = None
        self.planning_client = "subq"
        self.register_view = None
        self.finding_view = None
        self.xray_job = None
        try:
            project_review.model_key()
        except (ValueError, OSError):
            if shutil.which("codex"):
                self.planning_client = "codex"
        if path:
            self.select(path)

    def select(self, path):
        if self.launching:
            raise ValueError("Wait for the terminal launch to finish before changing workspaces")
        if not isinstance(path, (str, Path)) or not str(path).strip() or not str(path).isprintable():
            raise ValueError("Enter a project folder")
        root = Path(path).expanduser().resolve()
        if root in (Path.home().resolve(), Path(root.anchor)):
            raise ValueError("Choose a project folder inside your home directory or another workspace")
        if root.exists() and not root.is_dir():
            raise ValueError("Choose a project folder")
        if root.is_dir() and not project_files.creatable(root):
            raise ValueError("This folder belongs to a larger Git project. Choose its top-level folder.")
        folder = root / ".eye"
        if folder.is_symlink() or folder.exists() and not folder.is_dir():
            raise ValueError("Use a local .eye folder without symlinks")
        self.device.revoke()
        self.root = root
        self.last_settings = None
        self.launch_error = None
        self.register_view = None
        self.finding_view = None
        self.xray_job = None

    def xray(self, data):
        """Count the files first. Only the files that were counted and shown are sent, after a second request."""
        job = self.xray_job
        if job and job["phase"] == "running":
            raise ValueError("An x-ray is already running")
        if data.get("operation") == "estimate":
            self.xray_job = dict(phase="ready", found=project_xray.survey(self.root, ["*"]))
            return
        if data.get("operation") != "run" or not job or job["phase"] != "ready":
            raise ValueError("Count the files before sending them")
        project_review.model_key()  # A missing key is reported now, not from the background.
        job.update(phase="running", started=time.time())
        threading.Thread(target=self.inspect, args=(self.root, job), daemon=True, name="Divergence-Eye x-ray").start()

    @staticmethod
    def inspect(root, job):
        try:
            project_xray.execute(root, job["found"])
            job["phase"] = "done"
        except Exception as error:  # The page must never wait for a read that has ended.
            job.update(phase="failed", error=str(error)[:400] or type(error).__name__)

    def xray_view(self):
        job = self.xray_job or {}
        view = dict(phase=job.get("phase", "idle"), error=job.get("error"),
                    last=project_watch.read_json(self.root / project_xray.REPORT))
        if found := job.get("found"):
            view.update(files=len(found["chosen"]), tokens=found["tokens"], usd=found["usd"], rules=len(found["rules"]),
                        left_out=sum(found["left"].values()), limit=project_xray.ALLOWANCE / 1e6)
        if job.get("phase") == "running":
            view["seconds"] = round(time.time() - job["started"])
        return view

    def browse(self, path=None):
        """List visible subfolders so the cockpit can offer a picker instead of typed paths."""
        if path is not None and (not isinstance(path, str) or not path.strip()
                                 or len(path) > 4096 or not path.isprintable()):
            raise ValueError("Enter a folder path")
        target = (Path(path).expanduser() if path else (self.root or Path.home())).resolve()
        if not target.is_dir():
            raise ValueError("Choose a folder")
        try:
            entries = sorted((entry for entry in target.iterdir()
                              if entry.is_dir() and not entry.is_symlink() and not entry.name.startswith(".")),
                             key=lambda entry: entry.name.lower())
        except OSError as error:
            raise ValueError(f"Cannot open that folder: {error.strerror or error}") from None
        return dict(path=str(target), parent=str(target.parent) if target.parent != target else None,
                    folders=[entry.name for entry in entries[:500]], truncated=len(entries) > 500)

    def plan(self):
        if (self.root / ".eye/mission.sqlite").is_file():
            with mission.project(self.root) as project:
                if project.db.execute("SELECT 1 FROM plans LIMIT 1").fetchone():
                    plan = project.plan()
                    revision = mission.digest(plan)
                    view = register.from_plan(plan, plan_hash=revision)
                    return dict(version=plan["version"], revision=revision, vision=plan["vision"],
                                review_files=len(plan_scope(plan)), outcomes=plan.get("outcomes", []),
                                register=register.summary(view),
                                missing=plan_missing(self.root, plan),
                                **mission_control.accounting(project, plan))
        return None

    def configuration(self, data, proposed=None):
        approved_files = plan_scope(proposed) if proposed else []
        if not proposed and data.get("review_scope") == "plan" and self.plan():
            with mission.project(self.root) as project:
                approved_files = plan_scope(project.plan())
        return configuration(data, approved_files)

    def monitor(self):
        return project_app.monitor_status(self.root / ".eye/status.json")

    def repairs(self):
        if not (self.root / ".eye/mission.sqlite").is_file():
            return []
        with mission.project(self.root) as project:
            return project_repair.statuses(project, limit=12)

    def repair(self, data):
        operation = data.get("operation")
        key = data.get("id")
        with mission.project(self.root) as project:
            if operation == "request":
                return project_repair.request(project, data.get("finding"), recipient=data.get("recipient"))
            if operation == "list":
                return project_repair.statuses(project, limit=25)
            if not key:
                raise ValueError("Choose a repair request")
            if operation == "deliver":
                return project_repair.deliver(project, key, channel=data.get("channel", "manual"),
                                              actor=data.get("actor", "owner"), reference=data.get("note", ""))
            if operation == "ack":
                return project_repair.acknowledge(project, key, actor=data.get("actor", "owner"),
                                                  note=data.get("note", ""))
            if operation == "check":
                return project_repair.check(project, key)
            if operation == "resolve":
                return project_repair.resolve(project, key)
            if operation == "show":
                return project_repair.status(project, key)
            raise ValueError("Unknown repair action")

    def proposals(self):
        if not (self.root / ".eye/mission.sqlite").is_file():
            return []
        with mission.project(self.root) as project:
            return project_amendment.proposals(project)

    def plan_history(self):
        if not (self.root / ".eye/mission.sqlite").is_file():
            return []
        with mission.project(self.root) as project:
            if not project.db.execute("SELECT 1 FROM plans LIMIT 1").fetchone():
                return []
            current = mission.digest(project.plan())
            return [dict(row, current=row["digest"] == current) for row in project.plan_versions()]

    def register(self, data):
        key = data.get("hash")
        with mission.project(self.root) as project:
            archived = project.plan_by_hash(key)
            current = project.plan()
            view = register.compare(archived, current,
                                    archived_hash=mission.digest(archived),
                                    current_hash=mission.digest(current),
                                    at=data.get("at"), targets=data.get("target") or None)
        self.register_view = view
        return view

    def register_archive(self):
        return self.register_view

    def reopen_finding(self, data):
        """Show an archived finding beside the rule that governed it and the rule now."""
        ident = data.get("id")
        row = project_repair.finding(self.root, ident)
        if not row:
            raise ValueError("Unknown archived finding")
        key = row.get("revision")
        if not key:
            raise ValueError("This finding has no approved plan revision")
        with mission.project(self.root) as project:
            archived = project.plan_by_hash(key)
            current = project.plan()
            at = registry.boundary(archived["registry"]) if archived.get("registry") else None
            view = register.compare(archived, current,
                                    archived_hash=mission.digest(archived),
                                    current_hash=mission.digest(current),
                                    at=at, targets=[row["path"]])
            active = (mission.digest(current) == key and project_repair._current(self.root, row))
        view["finding"] = {name: row.get(name) for name in
                           ("id", "rule", "path", "message", "quote", "revision", "at")}
        view["finding"]["status"] = "Active" if active else "Archived"
        self.finding_view = view
        return view

    def finding(self, data):
        operation = data.get("operation", "reopen")
        if operation == "reopen":
            return self.reopen_finding(data)
        if operation not in ("defer", "dispute"):
            raise ValueError("Unknown finding action")
        with mission.project(self.root) as project:
            if operation == "defer":
                return project_repair.defer(project, data.get("id"), actor=data.get("actor", "owner"),
                                            note=data.get("note", ""))
            return project_repair.dispute(project, data.get("id"), actor=data.get("actor", "owner"),
                                          note=data.get("note", ""),
                                          counterevidence=data.get("counterevidence", ""))

    def archive(self):
        if not (self.root / ".eye/mission.sqlite").is_file():
            return []
        with mission.project(self.root) as project:
            return project_archive.rows(project)

    def proposal(self, data):
        operation, key = data.get("operation"), data.get("id")
        if not key:
            raise ValueError("Choose an amendment proposal")
        with mission.project(self.root) as project:
            if operation == "approve":
                proposal = project_amendment.load(project, key)
                receipt = project.approve(proposal, key)
                return dict(proposal=key, version=proposal["version"], state="active",
                            duplicate=bool(receipt and receipt.get("duplicate")))
            if operation == "decline":
                return project_amendment.decline(project, key, note=data.get("note", ""))
            if operation == "defer":
                return project_amendment.defer(project, key, note=data.get("note", ""))
            if operation == "dispute":
                return project_amendment.dispute(project, key, note=data.get("note", ""),
                                                 counterevidence=data.get("counterevidence", ""))
            if operation == "show":
                return next(row for row in project_amendment.proposals(project) if row["proposal"] == key)
            raise ValueError("Unknown proposal action")

    def snapshot(self):
        active = project_app.active_workspace()
        if self.root is None:
            return dict(project=None, active=str(active) if active else None)
        monitor = self.monitor()
        preferences = project_watch.read_json(project_settings.preferences_path(self.root), default={})
        live = bool(active == self.root and monitor and monitor["health"] not in ("Stopped", "Stale"))
        if live:
            settings = monitor.get("settings", {})
            preferences = {**preferences, **{key: settings[key] for key in
                           ("share", "protect", "remote", "auto_check", "review_history") if key in settings}}
            preferences["live_review"] = bool(monitor.get("live_review"))
            preferences["big_check"] = bool((monitor.get("register_check") or {}).get("enabled"))
            preferences["client"] = monitor.get("client") or "local"
        preferences.setdefault("client", self.client)
        if self.client_override and not live:
            preferences["client"] = self.client_override
        elif self.inline and not live and preferences["client"] not in self.installed:
            preferences["client"] = self.client
        preferences.setdefault("planning_client", self.planning_client)
        if live or "measure" not in preferences:
            folder = self.root / ".eye"
            preferences["measure"] = (self.inline and not live and not (folder / "measurement.enabled").exists()
                                      or project_measure.enabled(folder))
        if self.launching:
            self.launch_error = None if live else self.launching.error(active == self.root)
            if live or self.launch_error:
                if not self.launching.inline:
                    self.launching.directory.cleanup()
                self.launching = None
        pending = project_watch.read_json(project_settings.allowance_path(self.root))
        plan = self.plan()
        can_set_up = not plan and project_files.creatable(self.root)
        return dict(project=str(self.root), active=str(active) if active else None,
                    installed=self.installed, inline=self.inline, needs_git=can_set_up and not (self.root / ".git").exists(),
                    device=self.device.info(self.root, monitor if live else None),
                    starting=self.launching is not None, launch_error=self.launch_error,
                    live=live, status=monitor, preferences=preferences, plan=plan, applied=self.last_settings,
                    capabilities=project_clients.table(), repairs=self.repairs(), proposals=self.proposals(),
                    plan_history=self.plan_history(), register_archive=self.register_archive(),
                    finding_archive=self.finding_view, archive=self.archive(),
                    acceptance=project_acceptance.read(self.root, monitor),
                    can_set_up=can_set_up, suggested_check=suggested_check(self.root) if can_set_up else "",
                    pending_allowance=pending, can_focus=bool(live and windows_focus_command()),
                    coverage=project_watch.coverage(monitor, plan) if live else [], xray=self.xray_view())

    def save_preferences(self, config):
        if config["client"] != "local":
            project_watch.save_json(project_settings.preferences_path(self.root), config)
        self.client_override = None

    def launch(self, data, *, manual=False):
        active = project_app.active_workspace()
        if active:
            raise ValueError(f"A supervisor is already active for {active}. Exit that terminal session to start another.")
        if self.launching:
            raise ValueError("A terminal is opening")
        self.launch_error = None
        allowance = project_app.budget(data.get("allowance", "0") or "0")
        plan = self.plan()
        revise = data.get("revise") is True
        if revise and not plan:
            raise ValueError("Approve a plan before revising it")
        proposed = None
        if not plan and self.inline and not (self.root / ".git").exists() and data.get("init_git") is not True:
            raise ValueError("Confirm that Eye can initialize Git here or choose another folder")
        if not plan and data.get("starter") is True:
            self.root = project_files.workspace(self.root, init=True)
            proposed = project_app.starter_plan(self.root, data.get("goal"), data.get("check"))
            if allowance:
                proposed = with_review_allowance(proposed, allowance)
        config = self.configuration(data, proposed)
        local = config["client"] == "local"
        if local and (revise or not (proposed or plan)):
            raise ValueError("Enter a task and check or choose a coding assistant for the interview")
        pending = project_watch.read_json(project_settings.allowance_path(self.root))
        if pending and (not plan or plan["revision"] != pending["revision"]):
            raise ValueError("The plan changed since the queued approval. Approve an allowance for the current plan.")
        if config["remote"] and not manual and plan and not pending and not plan["limit"] and allowance:
            # The owner pressed start with this amount beside the switch for AI review.
            self.approve_allowance(allowance, plan["revision"])
            plan = self.plan()
        limit = pending["micros"] if pending else plan["limit"] if plan else allowance
        if config["remote"]:
            if not limit:
                raise ValueError("Set a review budget above $0 under AI review with Savant")
        if not manual:
            self.check_installation(config, plan or proposed)
        if self.root.is_dir() and any(self.root.iterdir()):
            project_files.workspace(self.root, init=data.get("init_git") is True and not plan)
        command = ["/usr/bin/env", f"DIVERGENCE_EYE_PYTHON={sys.executable}", "/bin/sh", str(mission.ROOT / "bin/eye"),
                   "start", "--project", str(self.root),
                   "--client", config["client"], "--planning-client", config["planning_client"],
                   "--measure" if config["measure"] else "--no-measure"]
        if revise:
            command.append("--revise")
            if data.get("replan_finding"):
                if not isinstance(data["replan_finding"], str) or not data["replan_finding"].strip():
                    raise ValueError("Choose a finding to replan from")
                command.append(f"--replan-finding={data['replan_finding']}")
        for enabled, flag in ((config["remote"], "--remote-review"), (config["auto_check"], "--auto-check"),
                              (config["review_history"], "--review-history"),
                              (config["live_review"], "--live-review"), (config["big_check"], "--big-check"),
                              (config["steer"], "--steer")):
            if enabled:
                command.append(flag)
        for path in config["protect"]:
            command.append(f"--protect={path}")
        if config["remote"]:
            for path in config["share"]:
                command.append(f"--share={path}")
        if config["model"]:
            command.append(f"--model={config['model']}")
        if proposed is not None:
            project_app.save_starter_plan(self.root, proposed)
            command.append("--begin")
        elif not revise and plan is not None and not (self.root / ".eye/status.json").exists():
            # A saved plan with no session yet, for example after a failed launch,
            # still needs its first assignment sent rather than only printed.
            command.append("--begin")
        elif plan is None and allowance:
            command.extend(("--review-budget-usd", str(data["allowance"])))
        if pending and not revise and not local:
            self.approve_allowance(pending["micros"], pending["revision"])
        self.save_preferences(config)
        if manual:
            return shlex.join(command)
        self.launching = TerminalLaunch(command, self.terminal, terminal_title(self.root), inline=self.inline)

    def stop(self, data=None):
        active = project_app.stop_supervisor(self.root)
        if active is None:
            raise ValueError("No supervised session is running")
        return active

    def focus(self):
        executable = windows_focus_command()
        if not executable or project_app.active_workspace() != self.root:
            raise ValueError("No active Windows Terminal session for this project")
        title = terminal_title(self.root)
        workspace_name = title.removesuffix(" · Divergence-Eye")
        # Windows Terminal windows can share a process. Select the matching
        # window and tab by name instead of activating that process ID.
        script = f"""
            $ErrorActionPreference = 'Stop'
            Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes
            Add-Type -Name Foreground -Namespace EyeWindows -MemberDefinition '
                [System.Runtime.InteropServices.DllImport("user32.dll")]
                public static extern System.IntPtr GetForegroundWindow();'
            $type = [System.Windows.Automation.AutomationElement]
            $scope = [System.Windows.Automation.TreeScope]
            $any = [System.Windows.Automation.Condition]::TrueCondition
            $tabs = New-Object System.Windows.Automation.PropertyCondition(
                $type::ControlTypeProperty,[System.Windows.Automation.ControlType]::TabItem)
            $candidates = @()
            foreach ($window in $type::RootElement.FindAll($scope::Children,$any)) {{
                if ($window.Current.ClassName -notmatch 'CASCADIA|Terminal') {{ continue }}
                foreach ($tab in $window.FindAll($scope::Descendants,$tabs)) {{
                    $name = $tab.Current.Name
                    if ($name -eq '{title}' -or $name.EndsWith(' | {workspace_name}')) {{
                        $candidates += @{{Window=$window; Tab=$tab}}
                    }}
                }}
            }}
            if ($candidates.Count -ne 1) {{ exit 2 }}
            $target = $candidates[0]
            $window = $target.Window
            $tab = $target.Tab
            $selection = $null
            if ($tab.TryGetCurrentPattern([System.Windows.Automation.SelectionItemPattern]::Pattern,[ref]$selection)) {{
                if (-not $selection.Current.IsSelected) {{ $selection.Select() }}
            }} elseif ($window.Current.Name -ne $tab.Current.Name) {{ exit 3 }}
            $shell = New-Object -ComObject WScript.Shell
            if (-not $shell.AppActivate($window.Current.Name)) {{ exit 4 }}
            $handle = $window.Current.NativeWindowHandle
            for ($i=0; $i -lt 10; $i++) {{
                if ([EyeWindows.Foreground]::GetForegroundWindow().ToInt64() -eq $handle) {{ exit 0 }}
                Start-Sleep -Milliseconds 100
            }}
            exit 5
        """
        result = subprocess.run([executable, "-STA", "-NoProfile", "-NonInteractive", "-Command", script],
                                capture_output=True, timeout=8)
        if result.returncode:
            raise ValueError(f"Windows could not identify one coding tab for {self.root.name}. Check the terminal tab titles.")

    def check_installation(self, config, plan):
        if config["client"] == "local":
            return
        if config["remote"]:
            project_review.model_key()
        elif plan is None and config["planning_client"] == "subq":
            try:
                project_review.model_key()
            except ValueError as error:
                raise ValueError(f"{error}. You can also choose Codex for planning.") from None
        if plan is None and config["planning_client"] == "codex" and not shutil.which("codex"):
            raise ValueError("Install Codex for planning or choose SubQ Savant")
        if not shutil.which(project_app.CLIENTS[config["client"]]):
            raise ValueError(f"Install {project_app.CLIENTS[config['client']]} before launching")

    def apply(self, data):
        config = self.configuration(data)
        monitor = self.monitor()
        if project_app.active_workspace() != self.root or not monitor or monitor["health"] != "Watching":
            raise ValueError("Start a supervisor before applying live settings")
        runtime = project_settings.runtime(config)
        if runtime["remote"]:
            if not (self.plan() or {}).get("limit"):
                raise ValueError("Approve a review budget above $0 under AI review with Savant first")
            project_review.model_key()
        folder = self.root / ".eye"
        if "settings" not in monitor:
            if any(runtime.values()):
                raise ValueError("Reopen the terminal from this cockpit to apply supervision settings")
        else:
            request_id = uuid4().hex
            project_watch.save_json(project_settings.session_path(monitor["run"]),
                                    dict(id=request_id, settings=runtime))
            self.last_settings = request_id
        project_measure.set_enabled(folder, config["measure"])
        self.save_preferences(config)

    def dismiss(self, data):
        finding = data.get("finding")
        if not isinstance(finding, str) or not re.fullmatch(r"F-[0-9a-f]{12}", finding):
            raise ValueError("Choose a review note to dismiss")
        path = self.root / ".eye/dismiss-request.json"
        current = project_watch.read_json(path, default={}) or {}
        findings = list(dict.fromkeys([*(current.get("findings") or []), finding]))
        project_watch.save_json(path, dict(id=uuid4().hex, findings=findings))

    def acceptance(self, data):
        if not self.plan():
            raise ValueError("Approve a plan before recording acceptance")
        row = project_acceptance.record(self.root, data.get("decision"), data.get("reason", ""),
                                        override=data.get("override", False))
        issues = project_acceptance.blockers(row["evidence"])
        project_measure.record(self.root / ".eye", "acceptance", decision=row["decision"],
                               override=row["override"], plan=row["evidence"]["plan"],
                               candidate=row["evidence"]["candidate"], blockers=len(issues),
                               open_evidence=issues)
        return row

    def allowance(self, data):
        micros = project_app.budget(data.get("allowance", ""))
        revision = data.get("revision")
        if project_app.active_workspace() == self.root and "settings" not in (self.monitor() or {}):
            plan = self.plan()
            if not plan or plan["revision"] != revision:
                raise ValueError("The plan changed. Review the current allowance and try again.")
            project_watch.save_json(project_settings.allowance_path(self.root), dict(revision=revision, micros=micros))
            return
        self.approve_allowance(micros, revision)

    def approve_allowance(self, micros, revision):
        with mission.project(self.root) as project:
            plan = project.plan()
            if mission.digest(plan) != revision:
                raise ValueError("The plan changed. Review the current allowance and try again.")
            if plan.get("policy", {}).get("review_microusd", 0) != micros:
                updated = with_review_allowance(dict(plan, version=plan["version"] + 1), micros)
                key = mission.digest(updated)
                project.approve(updated, key)
                project_measure.record(self.root / ".eye", "plan_approved", revision=key,
                                       milestones=len(updated["milestones"]))
        project_settings.allowance_path(self.root).unlink(missing_ok=True)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def send_body(self, status, body, media):
        self.send_response(status)
        self.send_header("Content-Type", media + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'; form-action 'none'")
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            # The browser tab or poll closed while the response was in flight.
            self.close_connection = True

    def send_json(self, status, body):
        self.send_body(status, json.dumps(body, ensure_ascii=True).encode(), "application/json")

    def local(self):
        expected = f"127.0.0.1:{self.server.server_port}"
        return self.headers.get("Host") == expected

    def authorized(self):
        token = self.headers.get("X-Eye-Token", "").encode("utf-8")
        return self.local() and compare_digest(token, self.server.token)

    def do_GET(self):
        if not self.local():
            return self.send_json(403, dict(error="Open the loopback URL printed by the launcher"))
        if self.path in ASSETS:
            name, media = ASSETS[self.path]
            return self.send_body(200, (mission.ROOT / "viewer" / name).read_bytes(), media)
        if self.path == "/api/state":
            return self.api()
        self.send_json(404, dict(error="Page not found"))

    def do_POST(self):
        if self.path.startswith("/device/"):
            return self.device()
        if urlsplit(self.path).path == "/api/browse":
            return self.browse()
        self.api()

    def device(self):
        if not self.local() or self.headers.get("Origin") != self.server.origin:
            return self.send_json(403, dict(error="Use the private device address"))
        try:
            data = self.read_request()
            board = self.server.board
            result = board.device.handle(board, self.path.removeprefix("/device/"), data,
                                         self.headers.get("X-Eye-Device", "").encode())
        except PermissionError:
            return self.send_json(403, dict(error="Pair again from the development computer."))
        except (ValueError, KeyError, TypeError, OSError, sqlite3.Error, subprocess.SubprocessError):
            return self.send_json(409, dict(error="Action unavailable. Refresh and check the running session."))
        self.send_json(200, result)

    def browse(self):
        if not self.authorized() or self.headers.get("Origin") != self.server.origin:
            return self.send_json(403, dict(error="Reopen the cockpit using the URL printed by the launcher"))
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 32_768 or self.headers.get_content_type() != "application/json":
                raise ValueError("Invalid settings request")
            data = json.loads(self.rfile.read(length))
            if not isinstance(data, dict):
                raise ValueError("Invalid settings request")
            result = self.server.board.browse(data.get("path"))
        except (ValueError, OSError, TypeError) as error:
            return self.send_json(400, dict(error=str(error)))
        self.send_json(200, result)

    def api(self):
        if not self.authorized() or (self.command == "POST" and self.headers.get("Origin") != self.server.origin):
            return self.send_json(403, dict(error="Reopen the cockpit using the URL printed by the launcher"))
        board = self.server.board
        try:
            with board.lock:
                command = None
                if self.command == "POST":
                    command = self.update_board(board)
                state = board.snapshot()
                if self.path == "/api/device" and command:
                    state["pair_code"] = command
                elif command:
                    state["launch_command"] = command
        except (ValueError, OSError, TypeError, ArgumentTypeError, sqlite3.Error, subprocess.SubprocessError) as error:
            return self.send_json(400, dict(error=str(error)))
        self.send_json(200, state)

    def read_request(self):
        length = int(self.headers.get("Content-Length", "0"))
        if not 0 < length <= 32_768 or self.headers.get_content_type() != "application/json":
            raise ValueError("Invalid settings request")
        data = json.loads(self.rfile.read(length))
        if not isinstance(data, dict):
            raise ValueError("Invalid settings request")
        return data

    def update_board(self, board):
        data = self.read_request()
        if self.path == "/api/project":
            return board.select(data.get("project"))
        if board.root is None or str(board.root) != data.get("project"):
            raise ValueError("Select the workspace again before making changes")
        if self.path == "/api/device":
            if data.get("operation") == "revoke":
                return board.device.revoke()
            if data.get("operation") in ("approve", "reject"):
                return board.device.decide(board, data)
            if data.get("operation") in ("issue", "invite"):
                return board.device.issue(board, data)
            raise ValueError("Unknown device action")
        actions = {"/api/launch": board.launch, "/api/stop": board.stop, "/api/settings": board.apply,
                   "/api/allowance": board.allowance, "/api/acceptance": board.acceptance,
                   "/api/repair": board.repair, "/api/proposal": board.proposal,
                   "/api/register": board.register, "/api/finding": board.finding,
                   "/api/dismiss": board.dismiss, "/api/xray": board.xray}
        if self.path == "/api/review":
            return project_app.queue_review(board.root, audit=bool(data.get("audit")), register=bool(data.get("register")))
        if self.path == "/api/focus":
            return board.focus()
        if self.path == "/api/command":
            return board.launch(data, manual=True)
        if self.path not in actions:
            raise ValueError("Unknown cockpit action")
        actions[self.path](data)


def cockpit_guard(root, *, reopen=False):
    """Hold one cockpit per project, or print the URL of the one already running."""
    folder = project_settings.home() / "cockpit"
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    key = mission.digest(str(root))
    path = folder / f"{key}.cockpit.lock"
    handle = os.fdopen(os.open(path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600), "r+", encoding="utf-8")
    try:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        handle.close()
        try:
            existing = (folder / f"{key}.cockpit.url").read_text(encoding="utf-8").strip()
        except OSError:
            existing = ""
        if existing:
            print(f"Divergence-Eye cockpit {existing} (already running)", flush=True)
            if reopen and re.fullmatch(r"http://127\.0\.0\.1:[0-9]+/#[A-Za-z0-9_-]+", existing):
                open_browser(existing)
            return None
        raise ValueError(f"A cockpit for {root} is already running. Close it before starting another.") from None
    handle.seek(0)
    handle.truncate()
    handle.write(f"{os.getpid()}\n")
    handle.flush()
    return handle


@contextmanager
def serving(board, *, open=True, port=0):
    """Serve the cockpit on a loopback port until the caller leaves the block."""
    guard = url_path = None
    if board.root:
        guard = cockpit_guard(board.root, reopen=open)
        if guard is None:
            yield None
            return
    server = thread = None
    try:
        server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
        server.board = board
        token = secrets.token_urlsafe(32)
        server.token = token.encode()
        server.origin = f"http://127.0.0.1:{server.server_port}"
        url = f"{server.origin}/#{token}"
        if board.root:
            url_path = project_settings.home() / "cockpit" / f"{mission.digest(str(board.root))}.cockpit.url"
            mission.atomic(url_path, url + "\n")
        thread = threading.Thread(target=server.serve_forever, daemon=True, name="Divergence-Eye cockpit")
        thread.start()
        print(f"Divergence-Eye cockpit {url}", flush=True)
        if open:
            threading.Thread(target=open_browser, args=(url,), daemon=True).start()
        yield url
    finally:
        if thread:
            server.shutdown()
        if server:
            server.server_close()
            with board.lock:
                board.device.revoke()
        if thread:
            thread.join(timeout=5)
        if url_path:
            url_path.unlink(missing_ok=True)
        if guard:
            guard.close()


def run(args, parser):
    try:
        board = Board(args.project or project_app.active_workspace(), args.client,
                      shlex.split(args.terminal) if args.terminal else None)
        with serving(board, open=not args.no_open, port=args.cockpit_port) as url:
            if url is None:
                return 0
            while True:
                time.sleep(3600)
    except KeyboardInterrupt:
        return 0
    except (ValueError, OSError) as error:
        parser.exit(2, f"{parser.prog}: error: {error}\n")
