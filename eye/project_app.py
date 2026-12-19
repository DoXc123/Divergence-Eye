"""Start and resume a locally supervised Claude Code or Codex project."""
from contextlib import contextmanager
from argparse import ArgumentParser, ArgumentTypeError, BooleanOptionalAction
from decimal import Decimal, InvalidOperation
import fcntl
import json
import os
from pathlib import Path
import shutil
import shlex
import signal
import sqlite3
import subprocess
import sys
import threading
import time
from uuid import uuid4

from . import mission, mission_control, project_clients, project_files, project_live, project_measure, project_planner
from . import project_import, project_review, project_settings, project_xray, register
from . import project_lock, project_watch, watch_feed
from .mission_plan import read_plan, validate, with_review_allowance

CLIENTS = project_clients.EXECUTABLES
MARKETPLACE = "divergence-eye-local"
PLUGIN = f"divergence-eye@{MARKETPLACE}"
START_PROMPT = (
    "Read .eye/assignments.json and begin the first ready assignment using the approved plan. "
    "Keep .eye out of commits. Use eye mission --root . check TASK when verifying an assignment."
)
SOURCE_SUFFIXES = {".c", ".cpp", ".cs", ".css", ".go", ".h", ".html", ".java", ".js", ".jsx", ".md",
                   ".mjs", ".php", ".py", ".rb", ".rs", ".sh", ".sql", ".toml", ".ts", ".tsx", ".txt",
                   ".yaml", ".yml"}
SOURCE_NAMES = {"Dockerfile", "Makefile", "package.json", "tsconfig.json"}
GENERATED_DIRS = {"node_modules", "vendor", "__pycache__", "dist", "build", "target"}


def cockpit_port(value):
    port = int(value)
    if not 1024 <= port <= 65535:
        raise ArgumentTypeError("Choose a loopback port between 1024 and 65535")
    return port


def add_cockpit_port(parser):
    parser.add_argument("--cockpit-port", type=cockpit_port, default=0, metavar="PORT",
                        help="reuse a dedicated loopback port for a private tunnel (default: automatic)")


def arguments(commands):
    setup = commands.add_parser("setup", help="save a project goal and approved check without a model interview")
    setup.add_argument("--project", type=Path, default=Path.cwd())
    setup.add_argument("--goal", required=True, help="what the coding assistant should accomplish")
    setup.add_argument("--check", required=True, help="one verification command, with its arguments")
    start = commands.add_parser("start", help="plan and supervise a local coding project")
    start.add_argument("--project", type=Path, default=Path.cwd())
    start.add_argument("--client", choices=[*CLIENTS, "local"], default="claude-code")
    start.add_argument("--planning-client", choices=("subq", "codex"), default="subq",
                       help="which service runs the interview and planning (default: subq)")
    start.add_argument("--model", help="model ID for all planning stages unless overridden")
    start.add_argument("--planner-model", help="model ID for drafting and revising the plan")
    start.add_argument("--critic-model", help="model ID for the independent planning review")
    start.add_argument("--plan", type=Path, help="import a v1 Mission proposal in place of the interview")
    start.add_argument("--revise", action="store_true",
                       help="resume the planning interview against the active approved revision")
    start.add_argument("--replan-finding",
                       help="seed the resumed interview with this archived finding and its drift")
    start.add_argument("--approve", metavar="HASH", help="approve this exact imported proposal")
    start.add_argument("--review-budget-usd", type=budget, default=0,
                       help="add this Savant review allowance to a new plan before approval")
    start.add_argument("--remote-review", action="store_true", help="allow Savant to review the plan and project evidence")
    start.add_argument("--review-reasoning", choices=project_review.EFFORTS, default=project_review.REVIEW_EFFORT,
                       help="how much Savant reasons in edit, handoff and audit reviews (default: %(default)s)")
    start.add_argument("--review-history", action="store_true",
                       help="also share bounded prompt and handback excerpts from sessions linked to reviewed edits")
    start.add_argument("--live-review", action="store_true",
                       help="precompute rules from captured project conversations and check completed edits with Snap")
    start.add_argument("--big-check", action="store_true",
                       help="now and then send Savant the whole recorded conversation to find where the register "
                            "differs from what the owner decided. Corrections wait for approval")
    start.add_argument("--share", type=project_files.scope, action="append", default=[],
                       help="file or directory prefix ending in / allowed in remote reviews. Repeat as needed")
    start.add_argument("--protect", type=project_files.scope, action="append", default=[],
                       help="keep this file or directory prefix read-only for the agent, or report changes where that is not possible")
    start.add_argument("--auto-check", action="store_true", help="run approved verification commands on a changed handoff")
    start.add_argument("--audit-sample", action="store_true",
                       help="run a deep audit on every fourth handoff, including apparently clean ones")
    start.add_argument("--monitor-only", action="store_true", help="run the supervisor without launching a client")
    start.add_argument("--begin", action="store_true", help="send the first assignment to the client on launch")
    start.add_argument("--steer", action="store_true", help="offer cited findings to Claude Code or OpenCode")
    start.add_argument("--measure", action=BooleanOptionalAction,
                       help="turn optional local workflow measurements on or off")
    opened = commands.add_parser("open", help="open the guided cockpit and start work in this terminal",
                                 description="Choose a workflow in the cockpit. Keep this terminal open for the session.")
    opened.add_argument("--project", type=Path, default=Path.cwd(), help="project folder (default: current folder)")
    opened.add_argument("--client", choices=CLIENTS, help="coding assistant to start")
    opened.add_argument("--goal", help="first task for a project without a plan (asked for when left out)")
    opened.add_argument("--check", help="command that shows the first task works (asked for when left out)")
    opened.add_argument("--interview", action="store_true",
                        help="plan a new project with the longer planning interview instead")
    opened.add_argument("--no-client", action="store_true", help="watch files locally without a client or saved remote review settings")
    serving = opened.add_mutually_exclusive_group()
    serving.add_argument("--no-cockpit", action="store_true", help="do not serve the cockpit view")
    add_cockpit_port(serving)
    opened.add_argument("--no-browser", action="store_true", help="print the cockpit URL without opening a browser")
    imported = commands.add_parser("import", help="draft the project's rules from earlier sessions")
    imported.add_argument("--project", type=Path, default=Path.cwd(), help="project folder (default: current folder)")
    imported.add_argument("--goal", help="first task for a project without a plan (asked for when left out)")
    imported.add_argument("--check", help="command that shows the first task works (asked for when left out)")
    imported.add_argument("--sessions", type=Path, metavar="FOLDER",
                          help="folder with saved Claude Code or Codex .jsonl sessions")
    imported.add_argument("--from", dest="clients", choices=tuple(project_import.CLIENTS), action="append",
                          help="read only this client's sessions (repeatable, default: all three)")
    imported.add_argument("--share", type=project_files.scope, action="append", default=[],
                          help="send only messages that name no file outside this path (repeatable, default: all)")
    imported.add_argument("--budget-usd", type=budget, default=project_import.ALLOWANCE,
                          help="most that Savant may spend on this project (default: 2)")
    imported.add_argument("--dry-run", action="store_true", help="count the messages and estimate the cost, send nothing")
    imported.add_argument("--yes", action="store_true", help="agree to send the messages without being asked")
    xray = commands.add_parser("xray", help="find files that break an approved rule or contradict each other")
    xray.add_argument("--project", type=Path, default=Path.cwd(), help="project folder (default: current folder)")
    xray.add_argument("--share", type=project_files.scope, action="append", default=[],
                      help="read only this file or folder/ (repeatable, default: all)")
    xray.add_argument("--budget-usd", type=budget, default=project_xray.ALLOWANCE,
                      help="most that Savant may spend on this project (default: 2)")
    xray.add_argument("--dry-run", action="store_true", help="count the files and estimate the cost, send nothing")
    xray.add_argument("--yes", action="store_true", help="agree to send the files without being asked")
    status = commands.add_parser("status", help="read the current project monitor")
    status.add_argument("--project", type=Path, default=Path.cwd())
    status.add_argument("--follow", action="store_true")
    stop = commands.add_parser("stop", help="close the active supervised session")
    stop.add_argument("--project", type=Path, help="only stop when this project is the active one")
    review = commands.add_parser("review", help="queue a deeper repository review in the supervisor")
    review.add_argument("--project", type=Path, default=Path.cwd())
    review.add_argument("--audit", action="store_true", help="queue a deep background audit instead")
    review.add_argument("--register", action="store_true",
                        help="check the register against the whole recorded conversation now")
    measure = commands.add_parser("measure", help="toggle or inspect the local measurement log")
    measure.add_argument("setting", choices=("on", "off", "status"))
    measure.add_argument("--project", type=Path, default=Path.cwd())


def source_file(path):
    name = Path(path)
    if name.name.startswith(".") or any(part.startswith(".") or part.lower() in GENERATED_DIRS for part in name.parts[:-1]):
        return False
    return project_files.shareable(path, ["*"]) and (name.suffix.lower() in SOURCE_SUFFIXES or name.name in SOURCE_NAMES)


def starter_files(root):
    indexed = project_files.git(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard")
    paths = sorted({os.fsdecode(raw) for raw in indexed.stdout.split(b"\0") if raw})
    files = [path for path in paths if source_file(path) and not (root / path).is_symlink() and (root / path).is_file()
             and (root / path).resolve().is_relative_to(root)][:256]
    if not files:
        raise ValueError("Add a source, documentation, or test file before setting up this project")
    return files


def starter_plan(root, goal, check):
    if not isinstance(goal, str) or not goal.strip() or len(goal) > 500 or not goal.isprintable():
        raise ValueError("Enter the project goal in one line")
    if not isinstance(check, str) or len(check) > 1000:
        raise ValueError("Enter one check command")
    argv = shlex.split(check)
    if not argv or any(arg in {"&&", "||", ";", "|", ">", ">>", "<", "&"} for arg in argv):
        raise ValueError("Enter one check command, without shell pipes or redirection")
    files = starter_files(root)
    # Commands fingerprint the Git-visible workspace as well as their explicit inputs.
    return validate(dict(version=1, vision=goal.strip(), constraints=[], milestones=[
        dict(id="first-assignment", title="First assignment", owner="Coding assistant", goal=goal.strip(),
             requires=[], files=files, checks=[], commands=[dict(argv=argv, inputs=files)])]))


def save_starter_plan(root, plan):
    project_files.exclude_state(root)
    revision = mission.digest(plan)
    with mission.project(root, create=True) as project:
        if project.db.execute("SELECT 1 FROM plans LIMIT 1").fetchone():
            raise ValueError("This project already has an approved plan. Resume it with eye start.")
        project.approve(plan, revision)
    project_measure.record(root / ".eye", "plan_approved", revision=revision, milestones=1)
    return revision


def budget(value):
    try:
        micros = Decimal(value) * 1_000_000
        if not micros.is_finite() or not 0 <= micros <= 10**12 or micros != micros.to_integral_value():
            raise ValueError
        return int(micros)
    except (InvalidOperation, ValueError):
        raise ArgumentTypeError("Use a nonnegative amount in USD with up to six decimal places") from None


def lock_path():
    return project_settings.home() / "supervisor.lock"


def active_workspace(*, run=None):
    try:
        fd = os.open(lock_path(), os.O_RDONLY | os.O_NOFOLLOW)
    except FileNotFoundError:
        return None
    with os.fdopen(fd, "r", encoding="utf-8") as handle:
        try:
            fcntl.flock(handle, fcntl.LOCK_SH | fcntl.LOCK_NB)
        except BlockingIOError:
            current = handle.readline().rstrip("\n")
            if run is not None and run != current:
                return None
            root = handle.readline().rstrip("\n")
            return Path(root) if root else None
    return None


@contextmanager
def local_supervisor(root):
    path = lock_path()
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd = os.open(path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "r+", encoding="utf-8") as handle:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError("A local Divergence-Eye supervisor is already active") from None
        handle.seek(0)
        handle.truncate()
        run = uuid4().hex
        handle.write(f"{run}\n{root}\n{os.getpid()}\n")
        handle.flush()
        yield run


def command_line(pid):
    try:
        raw = Path(f"/proc/{pid}/cmdline").read_bytes()
    except OSError:
        return []
    return [os.fsdecode(part) for part in raw.split(b"\0") if part]


def supervisor_command(pid, root):
    """True when pid is a running `eye start` or `eye open` for root, so a stop never signals a reused PID."""
    args = command_line(pid)
    if "eye" not in args or not {"start", "open"} & set(args):
        return False
    named = [value for flag, value in zip(args, args[1:]) if flag == "--project"]
    named += [arg.removeprefix("--project=") for arg in args if arg.startswith("--project=")]
    try:
        # A relative folder is relative to that process, not to this one.
        project = Path(named[0]) if named else Path()
        if not project.is_absolute():
            project = Path(os.readlink(f"/proc/{pid}/cwd")) / project
        project, root = project.resolve(), Path(root).resolve()
    except OSError:
        return False
    # `eye open` may be run from a folder inside the project.
    return project == root or "open" in args and root in project.parents


def supervisor_pid(root):
    """The process holding the supervisor lock for root, from the lock record or the process list."""
    try:
        lines = lock_path().read_text(encoding="utf-8").splitlines()
    except (FileNotFoundError, UnicodeDecodeError):
        lines = []
    if len(lines) > 2 and lines[2].strip().isdigit():
        pid = int(lines[2])
        if supervisor_command(pid, root):
            return pid
    try:
        entries = Path("/proc").iterdir()
    except OSError:
        return None
    for entry in entries:
        if entry.name.isdigit() and supervisor_command(int(entry.name), root):
            return int(entry.name)
    return None


def process_alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    try:
        return Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[0] != "Z"
    except (OSError, IndexError):
        return True


def stop_supervisor(root=None, seconds=20):
    """Close the active session like Ctrl+C: interrupt it, then terminate or kill if it will not exit."""
    active = active_workspace()
    if active is None:
        return None
    if root is not None and Path(root).resolve() != active.resolve():
        raise ValueError(f"A supervisor is active for {active}, not {root}")
    pid = supervisor_pid(active)
    if pid is None:
        raise ValueError(f"A supervisor is active for {active}, but its process was not found. Close its terminal.")
    if pid == os.getpid():
        # A direct CLI launch can serve the cockpit in the supervisor itself.
        # Its HTTP thread must release the board lock before shutdown can finish.
        os.kill(pid, signal.SIGINT)
        return active
    for number, wait in ((signal.SIGINT, seconds), (signal.SIGTERM, 5), (signal.SIGKILL, 5)):
        if not process_alive(pid):
            break
        try:
            os.kill(pid, number)
        except ProcessLookupError:
            break
        deadline = time.monotonic() + wait
        while time.monotonic() < deadline and process_alive(pid):
            time.sleep(0.1)
    if process_alive(pid):
        raise ValueError(f"The supervisor for {active} did not exit. Close its terminal.")
    return active


def monitor_status(path):
    state = project_watch.monitor_status(path)
    if not state or state["health"] in ("Stopped", "Stale") or not state.get("run"):
        return state
    try:
        fd = os.open(lock_path(), os.O_RDONLY | os.O_NOFOLLOW)
        with os.fdopen(fd, "r", encoding="utf-8") as handle:
            try:
                fcntl.flock(handle, fcntl.LOCK_SH | fcntl.LOCK_NB)
            except BlockingIOError:
                if handle.readline().strip() == state["run"]:
                    return state
    except FileNotFoundError:
        pass
    state["health"] = "Stale"
    return state


def codex_json(executable, *args):
    result = subprocess.run([executable, "plugin", *args, "--json"],
                            env=mission.check_env(), capture_output=True, text=True, timeout=30)
    if result.returncode:
        raise ValueError(f"Codex plugin {' '.join(args)} failed. Check your Codex installation and permissions.")
    return json.loads(result.stdout)


def codex_setup(executable):
    expected = mission.ROOT / "plugins"
    marketplaces = codex_json(executable, "marketplace", "list")["marketplaces"]
    market = next((item for item in marketplaces if item["name"] == MARKETPLACE), None)
    if market and Path(market["root"]).resolve() != expected:
        raise ValueError(f"Codex uses another copy of Divergence-Eye at {Path(market['root']).parent}. Run eye from there, or run "
                         f"codex plugin marketplace remove {MARKETPLACE} and start again to use this copy.")
    if not market:
        subprocess.run([executable, "plugin", "marketplace", "add", str(expected)], timeout=30, check=True,
                       env=mission.check_env())
    installed = codex_json(executable, "list", "--marketplace", MARKETPLACE)["installed"]
    entry = next((item for item in installed if item["pluginId"] == PLUGIN), None)
    if entry and not entry.get("enabled"):
        raise ValueError("Enable the Divergence-Eye plugin in Codex before starting")
    if entry:
        return False
    codex_json(executable, "add", PLUGIN)
    return True


def opencode_setup(root, steer=False):
    """Install the capture plugin and its settings in the project OpenCode loads."""
    source = mission.ROOT / "plugins/opencode/divergence-eye.js"
    target = root / ".opencode/plugins/divergence-eye.js"
    if target.is_symlink() or (target.exists() and not target.is_file()):
        raise ValueError(f"Move {target} out of the way before starting OpenCode")
    for folder in (root / ".opencode", target.parent):
        if folder.is_symlink():
            raise ValueError(f"Move {folder} out of the way before starting OpenCode")
    text = source.read_text(encoding="utf-8")
    if target.exists():
        current = target.read_text(encoding="utf-8")
        if current != text:
            relative = target.relative_to(root).as_posix()
            if project_files.git(root, "ls-files", "--error-unmatch", "--", relative,
                                 check=False).returncode == 0:
                raise ValueError(f"Move {target} out of the way before starting OpenCode. It is tracked by Git")
            first = current.splitlines()[0] if current else ""
            if not first.startswith("// Generated by Divergence-Eye"):
                raise ValueError(f"Move {target} out of the way before starting OpenCode. "
                                 "It was not generated by Divergence-Eye")
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists() or target.read_text(encoding="utf-8") != text:
        target.write_text(text, encoding="utf-8")
    # A shared OpenCode server may predate this launch, so it cannot receive the
    # cockpit environment. The plugin reads these paths from its own folder.
    project_watch.save_json(root / ".eye/opencode.json", dict(
        workspace=str(root), state=str(root / ".eye/watch.sqlite"),
        repo=str(mission.ROOT), python=sys.executable, steer=steer))
    project_files.exclude_local(root, "/.opencode/plugins/divergence-eye.js")


def client_command(client, executable, begin):
    if client == "claude-code":
        command = [executable, "--plugin-dir", str(mission.ROOT / "plugins" / client)]
    elif client == "opencode":
        command = [executable]
    else:
        command = [executable, "--no-daemon"]
    if begin and client != "opencode":
        command.append(START_PROMPT)
    return command


def plan_interactively(folder, args, base=None, seed=None):
    if not sys.stdin.isatty():
        raise ValueError("Provide --plan and --approve in a noninteractive terminal")
    codex = args.planning_client == "codex"
    consent = ("Send your interview answers to OpenAI through Codex for planning?" if codex
               else "Use Subquadratic Savant for the interview and planning?")
    if input(f"{consent} [y/N] ").strip().lower() != "y":
        print("You can start with an imported Mission proposal using --plan.")
        return None
    models = (args.model, args.planner_model or args.model, args.critic_model or args.model)
    clients: list[project_planner.CodexPlanner | project_review.Savant]
    if codex:
        executable = shutil.which(CLIENTS["codex"])
        if not executable:
            raise ValueError("Install Codex to use --planning-client codex")
        clients = [project_planner.CodexPlanner(executable, model) for model in models]
    else:
        key = project_review.model_key()
        options = dict(timeout=project_planner.REQUEST_TIMEOUT, socket_timeout=project_planner.SOCKET_TIMEOUT)
        clients = [project_review.Savant(key, model or project_review.MODEL, **options) for model in models]
    folder.mkdir(mode=0o700, exist_ok=True)
    return project_planner.interview(folder, *clients, base=base, seed=seed,
                                     write=lambda message: print(message, flush=True))


def approve_plan(root, args):
    folder = root / ".eye"
    base = None
    seed = None
    if (folder / "mission.sqlite").exists():
        with mission.project(root) as project:
            if project.db.execute("SELECT 1 FROM plans LIMIT 1").fetchone():
                if args.revise:
                    if args.plan or args.approve or args.review_budget_usd:
                        raise ValueError("--revise cannot be combined with an imported plan, --approve or a new allowance")
                    base = project.plan()
                    if getattr(args, "replan_finding", None):
                        from . import project_repair

                        seed = project_repair.replan_seed(project, args.replan_finding)
                elif args.plan or args.review_budget_usd:
                    raise ValueError("This project has an approved plan. Use mission inspect and approve to revise it.")
                else:
                    return project.plan()
    if args.approve and not args.plan:
        raise ValueError("--approve requires --plan")
    if args.plan:
        plan = read_plan(args.plan.expanduser())
    else:
        plan = plan_interactively(folder, args, base, seed)
        if plan is None:
            return None
    if args.review_budget_usd:
        if "policy" not in plan:
            pins = {path: mission.file_digest(root, path) for step in plan["milestones"] for path in step["checks"]}
            if all(pins.values()):
                plan = dict(plan, policy=dict(pause_tasks=[], check_hashes=pins))
        plan = with_review_allowance(plan, args.review_budget_usd)
    key = mission.digest(plan)
    if args.approve is not None and args.approve != key:
        raise ValueError(f"Approval hash does not match the proposal. Current hash is {key}.")
    if args.approve is None:
        print(json.dumps(plan, indent=2, ensure_ascii=True))
        print(f"Approval hash {key}")
        if not sys.stdin.isatty() or input("Approve this plan and its listed verification commands? [y/N] ").strip().lower() != "y":
            folder.mkdir(mode=0o700, exist_ok=True)
            proposal = folder / "proposal.json"
            project_watch.save_json(proposal, plan)
            print(f"Proposal saved to {proposal}")
            return None
    with mission.project(root, create=True) as project:
        project.approve(plan, args.approve or key)
    project_measure.record(folder, "plan_approved", revision=key, milestones=len(plan["milestones"]))
    return plan


def run_client(root, args, supervisor, executable):
    env = mission.check_env() | {
        watch_feed.WORKSPACE_ENV: str(root), watch_feed.STATE_ENV: str(root / ".eye" / "watch.sqlite"),
        "DIVERGENCE_EYE_REPO": str(mission.ROOT), "DIVERGENCE_EYE_PYTHON": sys.executable,
        "PATH": os.pathsep.join((str(mission.ROOT / "bin"), os.environ.get("PATH") or os.defpath)),
    }
    env.pop("DIVERGENCE_EYE_STEER", None)
    if args.steer:
        env["DIVERGENCE_EYE_PROJECT_STEER"] = "1"
    if args.client == "codex" and not args.monitor_only:
        installed = codex_setup(executable)
        print("In Codex, open /hooks to review and trust the Divergence-Eye hooks.", flush=True)
        if installed and args.begin:
            print("Send the first assignment after reviewing the newly installed hooks.", flush=True)
            args.begin = False
    if args.client == "opencode" and not args.monitor_only:
        opencode_setup(root, args.steer)
        if args.begin:
            print(START_PROMPT, flush=True)
    supervisor.steering = bool(args.steer and not args.monitor_only)
    supervisor.scan()
    print(banner(root, supervisor.latest), flush=True)
    print(f"Project monitor {(supervisor.folder / 'monitor.html').as_uri()}", flush=True)
    if not args.monitor_only and not args.begin:
        print(START_PROMPT, flush=True)
    stop = threading.Event()
    watcher = threading.Thread(target=supervisor.loop, args=(stop,), daemon=True, name="Divergence-Eye supervisor")
    watcher.start()
    try:
        if args.monitor_only:
            while watcher.is_alive():
                watcher.join(timeout=1)
            raise ValueError("The supervisor stopped unexpectedly")
        command, notes = project_lock.wrap(client_command(args.client, executable, args.begin), root, args.protect)
        for note in notes:
            print(note, flush=True)
        return subprocess.run(command, cwd=root, env=env).returncode
    finally:
        stop.set()
        watcher.join()
        supervisor.close()
        if args.client == "opencode" and not args.monitor_only:
            (root / ".eye/opencode.json").unlink(missing_ok=True)


def choose_client(root, requested):
    preferences = project_watch.read_json(project_settings.preferences_path(root), default={}) or {}
    installed = [name for name in CLIENTS if shutil.which(CLIENTS[name])]
    if requested:
        if requested not in installed:
            raise ValueError(f"Install {CLIENTS[requested]} before opening {root.name}, or run eye open --no-client")
        return requested
    if not installed:
        return None
    saved = preferences.get("client")
    default = saved if saved in installed else installed[0]
    if len(installed) == 1 or not sys.stdin.isatty():
        return default
    print("Coding assistant:", flush=True)
    for number, name in enumerate(installed, 1):
        print(f"  {number}. {name}" + (" (last used)" if name == default else ""), flush=True)
    answer = input(f"Choose 1-{len(installed)} (default {installed.index(default) + 1}): ").strip()
    if not answer:
        return default
    if not answer.isdigit() or not 1 <= int(answer) <= len(installed):
        raise ValueError("Choose one of the listed coding assistants")
    return installed[int(answer) - 1]


def engine_label(args):
    """The client shown as live. A monitoring-only session starts none."""
    return None if args.monitor_only else args.client


def banner(root, status):
    """What is live and what it covers, in the terminal at launch."""
    with mission.project(root) as session:
        plan = session.plan()
        summary = dict(version=plan["version"], **mission_control.accounting(session, plan),
                       register=register.summary(register.from_plan(plan, plan_hash=mission.digest(plan))))
    client = (status or {}).get("client")
    lines = [f"Divergence-Eye is live · {client or 'no coding client'} · {root}"]
    lines += [f"  {'on ' if item['on'] else 'off'}  {item['name']:<14}{item['detail']}"
              for item in project_watch.coverage(status, summary)]
    if not client:
        lines.append("  Local monitoring and approved checks still run. Savant review needs a review allowance.")
    return "\n".join(lines)


def open_root(path, *, browse=False):
    """The project to open: the repository around path, or path itself once the person agrees to start one there."""
    root = Path(path).expanduser().resolve()
    if not root.is_dir():
        raise ValueError(f"Project folder does not exist: {root}")
    home = Path.home().resolve()
    if browse and root in (home, Path(root.anchor)):
        return None
    result = project_files.git(root, "rev-parse", "--show-toplevel", check=False)
    if not result.returncode:
        top = Path(os.fsdecode(result.stdout).rstrip("\n")).resolve()
        if top != root:
            if top == home:
                if browse:
                    return None
                raise ValueError(f"{root} belongs to the Git repository of your home folder. Run git init in {root} first")
            print(f"Using the project at {top}", flush=True)
        return project_files.workspace(top)
    if browse:
        return root  # The cockpit asks before initializing Git.
    if root == home or root == Path(root.anchor):
        raise ValueError("Go to your project folder first, then run eye open")
    if not sys.stdin.isatty():
        raise ValueError(f"{root} is not a Git project. Run git init there first")
    if input(f"{root} is not a Git project yet. Start one here? [Y/n] ").strip().lower() not in ("", "y", "yes"):
        raise ValueError("Go to your project folder first, then run eye open")
    return project_files.workspace(root, init=True)


def has_plan(root):
    if not (root / ".eye" / "mission.sqlite").exists():
        return False
    with mission.project(root) as project:
        return project.db.execute("SELECT 1 FROM plans LIMIT 1").fetchone() is not None


def first_plan(root, goal, check):
    """Save the first task and its check, asking for whatever was not passed. No model is involved."""
    from .project_board import suggested_check

    starter_files(root)
    if goal is not None and check is not None:
        return save_starter_plan(root, starter_plan(root, goal, check))
    if not sys.stdin.isatty():
        raise ValueError("This project has no plan yet. Pass --goal and --check, or run eye open in a terminal")
    print(f"First time in {root.name}. Set a goal and a check for this project.", flush=True)
    suggestion = suggested_check(root)
    while True:
        task = goal if goal is not None else input("What should it do first? ").strip()
        if check is not None:
            command = check
        elif suggestion:
            command = input(f"Which command shows that it works? [{suggestion}] ").strip() or suggestion
        else:
            command = input("Which command shows that it works? For example npm test: ").strip()
        try:
            plan = starter_plan(root, task, command)
        except ValueError as error:
            if goal is not None or check is not None:
                raise
            print(f"{error}.", flush=True)
            continue
        return save_starter_plan(root, plan)


def open_start_argv(root, client, preferences, *, monitor_only=False, begin=False):
    """Build the start command from the same saved settings the cockpit shows."""
    saved = preferences or {}
    planning = saved.get("planning_client")
    argv = ["start", "--project", str(root)]
    if client:
        argv.extend(["--client", client])
    argv.extend(["--planning-client", planning if planning in ("subq", "codex") else "subq"])
    argv.append("--measure" if saved.get("measure", True) else "--no-measure")
    share = [path for path in saved.get("share", []) if isinstance(path, str) and path]
    if saved.get("remote") and share:
        argv.append("--remote-review")
        argv.extend(f"--share={path}" for path in share)
        if saved.get("review_history"):
            argv.append("--review-history")
            if saved.get("live_review"):
                argv.append("--live-review")
            if saved.get("big_check"):
                argv.append("--big-check")
    if saved.get("auto_check"):
        argv.append("--auto-check")
    if saved.get("steer") and saved.get("remote") and project_clients.supports(client, "steer_flag"):
        argv.append("--steer")
    argv.extend(f"--protect={path}" for path in saved.get("protect", []) if isinstance(path, str) and path)
    if monitor_only:
        argv.append("--monitor-only")
    elif begin:
        argv.append("--begin")
    return argv


def open_project(args):
    if not (args.no_cockpit or args.no_client or args.interview or args.goal is not None or args.check is not None):
        from . import project_board

        root = open_root(args.project, browse=True)
        board = project_board.Board(root or active_workspace(), args.client, None, inline=True)
        with project_board.serving(board, open=not args.no_browser, port=args.cockpit_port) as url:
            if url:
                print("Choose a workflow in the cockpit. Keep this terminal open. Ctrl-C closes the cockpit.", flush=True)
                try:
                    threading.Event().wait()
                except KeyboardInterrupt:
                    pass
        return 0
    root = open_root(args.project)
    active = active_workspace()
    if active and active != root:
        raise ValueError(f"A supervisor is already active for {active}. Exit it first, or run eye stop.")
    client = None if args.no_client else choose_client(root, args.client)
    local = client is None
    if local and args.interview:
        raise ValueError("The interview needs a planning service. For local monitoring use --goal and --check")
    if local and not active:
        print("Watching files locally. No coding assistant will start. Saved remote review settings are off for this run.",
              flush=True)
    new = active is None and not has_plan(root)
    if not new and (args.goal is not None or args.check is not None):
        raise ValueError("This project already has an approved plan. Run eye open without --goal and --check")
    if new and not args.interview:
        first_plan(root, args.goal, args.check)
    preferences = project_watch.read_json(project_settings.preferences_path(root), default={}) or {}
    parser = ArgumentParser()
    arguments(parser.add_subparsers(dest="command", required=True))
    if local:
        preferences = dict(preferences, remote=False)
    parsed = parser.parse_args(open_start_argv(root, client, preferences, monitor_only=local,
                                               begin=new and not args.interview))
    if local:
        parsed.client = None
    if args.no_cockpit:
        return start(parsed)
    from . import project_board

    board = project_board.Board(root, client, None)
    with project_board.serving(board, open=not args.no_browser, port=args.cockpit_port) as url:
        if active == root:
            if url is None:
                return 0
            print(f"A supervised session is already running for {root}. Press Ctrl-C to close the cockpit.", flush=True)
            try:
                threading.Event().wait()
            except KeyboardInterrupt:
                pass
            return 0
        return start(parsed)


def import_sessions(args):
    """Draft rules from past sessions, after the same first plan that eye open would save."""
    root = open_root(args.project)
    if active_workspace() == root:
        raise ValueError("Exit the supervised session first, or run eye stop")
    if not args.dry_run and not has_plan(root):
        first_plan(root, args.goal, args.check)
    elif not args.dry_run and (args.goal is not None or args.check is not None):
        raise ValueError("This project already has an approved plan. Run eye import without --goal and --check")
    return project_import.run(root, folder=args.sessions, clients=args.clients or project_import.CLIENTS,
                              share=args.share, yes=args.yes, dry_run=args.dry_run, micros=args.budget_usd)


def inspect_repository(args):
    """Look for broken rules and contradictions in the current files."""
    root = open_root(args.project)
    if not has_plan(root):
        raise ValueError("This project has no plan yet. Run eye import to draft rules from old sessions, or eye setup")
    return project_xray.run(root, share=args.share, yes=args.yes, dry_run=args.dry_run, micros=args.budget_usd)


def start(args):
    if args.client == "local":
        args.monitor_only = True
        args.client = None
        if args.remote_review or args.steer or args.revise or not has_plan(project_files.workspace(args.project)):
            raise ValueError("Local monitoring needs a saved plan and remote review turned off")
    if args.remote_review != bool(args.share):
        raise ValueError("Use --remote-review together with at least one --share scope")
    if args.steer and not project_clients.supports(args.client, "steer_flag"):
        raise ValueError("--steer requires a coding client with in-session advisory delivery")
    if args.steer and not args.remote_review:
        raise ValueError("--steer requires remote review to be enabled")
    if args.review_history and not args.remote_review:
        raise ValueError("--review-history requires --remote-review")
    if args.live_review and not args.review_history:
        raise ValueError("--live-review requires --review-history and --remote-review")
    if args.big_check and not args.review_history:
        raise ValueError("--big-check requires --review-history and --remote-review")
    executable = None if args.monitor_only else shutil.which(CLIENTS[args.client])
    if not args.monitor_only and not executable:
        raise ValueError(f"Install {CLIENTS[args.client]} or run with --monitor-only")
    root = project_files.workspace(args.project, init=True)
    with local_supervisor(root) as run:
        project_files.exclude_state(root)
        if args.measure is not None:
            project_measure.set_enabled(root / ".eye", args.measure)
        plan = approve_plan(root, args)
        if plan is None:
            return 0
        client = live_clients = register_client = None
        if args.remote_review:
            if not plan.get("policy", {}).get("review_microusd"):
                raise ValueError("Approve a plan with a positive review allowance to enable Savant")
            key = project_review.model_key()
            client = project_review.reviewer(key, args.review_reasoning)
            if args.live_review:
                context = project_review.Savant(key, timeout=300, socket_timeout=90,
                                                request_bytes=project_live.REQUEST_BYTES)
                live_clients = (context, project_live.Snap(key))
            if args.big_check:
                from . import register_check

                register_client = register_check.client(key)
        supervisor = project_watch.Supervisor(root, protected=args.protect, allowed=args.share,
                                              client=client, auto_check=args.auto_check, run=run,
                                              engine=engine_label(args), review_history=args.review_history,
                                              live_clients=live_clients, audit_sample=args.audit_sample,
                                              reasoning=args.review_reasoning, register_client=register_client)
        try:
            return run_client(root, args, supervisor, executable)
        finally:
            project_settings.session_path(run).unlink(missing_ok=True)


def queue_review(root, *, audit=False, register=False):
    path = root / ".eye" / "status.json"
    state = monitor_status(path)
    if state is None or not state["remote"] or state["health"] != "Watching":
        raise ValueError("Enable Savant review in a running supervisor before requesting a review")
    if register and not (state.get("register_check") or {}).get("enabled"):
        raise ValueError("Turn on the whole-record register check before requesting one")
    request: dict[str, str | bool] = {"id": uuid4().hex[:12]}
    if audit:
        request["audit"] = True
    if register:
        request["register"] = True
    project_watch.save_json(path.with_name("review-request.json"), request)


def run(args, parser):
    try:
        if args.command == "open":
            return open_project(args)
        if args.command == "import":
            return import_sessions(args)
        if args.command == "xray":
            return inspect_repository(args)
        if args.command == "start":
            return start(args)
        if args.command == "stop":
            active = stop_supervisor(args.project)
            print(f"Closed the supervised session for {active}." if active else "No supervised session is running.")
            return 0
        if args.command == "setup":
            root = project_files.workspace(args.project, init=True)
            revision = save_starter_plan(root, starter_plan(root, args.goal, args.check))
            print(f"Project plan saved · {revision[:12]}")
            return 0
        root = project_files.workspace(args.project)
        if args.command == "measure":
            folder = root / ".eye"
            if args.setting != "status":
                project_files.exclude_state(root)
                project_measure.set_enabled(folder, args.setting == "on")
            state = "on" if project_measure.enabled(folder) else "off"
            print(f"Measurements {state} · {folder / 'measurements.jsonl'}")
            return 0
        path = root / ".eye" / "status.json"
        if args.command == "review":
            queue_review(root, audit=args.audit, register=args.register)
            print("Register check queued. Corrections will wait for your approval." if args.register else
                  "Background audit queued." if args.audit else "Repository review queued.")
            return 0
        previous = None
        while True:
            state = monitor_status(path)
            if state is None:
                raise ValueError("No supervised session has run for this project yet. Start one with eye open. "
                                 f"For the saved plan, run eye mission --root {root} status")
            if state != previous:
                print(json.dumps(state, ensure_ascii=True), flush=True)
                previous = state
            if not args.follow or state["health"] in ("Stopped", "Stale"):
                return 0
            time.sleep(1)
    except (KeyboardInterrupt, EOFError):
        return 130
    except (project_planner.PlanningTimeout, project_planner.PlanningResponseError) as error:
        print(error, file=sys.stderr)
        return 1
    except (OSError, ValueError, sqlite3.Error, subprocess.SubprocessError) as error:
        parser.exit(2, f"{parser.prog}: error: {error}\n")
