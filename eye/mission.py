"""Offline, evidence-based handoffs for a versioned project plan.

Treat the checkout and its operator as trusted. Only an explicit check runs project
code. Plan text, reports and a previous checkpoint never count as a passing test.
"""
from __future__ import annotations

from contextlib import contextmanager, closing
from datetime import datetime, timezone
from hashlib import file_digest as hash_file, sha256
import json
import os
from pathlib import Path
import re
import shlex
import sqlite3
import subprocess
import sys
import tempfile
import time

from . import mission_control as control
from .mission_plan import evidence_paths, interview, read_plan, validate


SCHEMA = """
CREATE TABLE IF NOT EXISTS plans(
  version INTEGER PRIMARY KEY, digest TEXT UNIQUE, body TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS events(
  seq INTEGER PRIMARY KEY, version INTEGER, at TEXT, task TEXT, kind TEXT,
  message TEXT, source TEXT);
CREATE TABLE IF NOT EXISTS receipts(
  version INTEGER, task TEXT, seq INTEGER, fingerprint TEXT, passed INTEGER,
  reason TEXT, evidence TEXT, PRIMARY KEY(version,task,seq));
CREATE TABLE IF NOT EXISTS checkpoints(
  seq INTEGER PRIMARY KEY, version INTEGER, snapshot TEXT);
"""
ROOT = Path(__file__).resolve().parents[1]
LIVE = ROOT / "viewer/data/mission.js"
WORKSPACE_DETAIL_LIMIT = 500


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def digest(value):
    return sha256(canonical(value).encode()).hexdigest()


def atomic(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as handle:
        handle.write(text)
    Path(handle.name).replace(path)


def file_digest(root, name):
    """Missing, non-regular and symlinked inputs cannot satisfy an obligation."""
    path = root / name
    try:
        if not path.is_relative_to(root) or path.resolve(strict=True) != path or not path.is_file():
            return None
        with path.open("rb") as handle:
            return hash_file(handle, "sha256").hexdigest()
    except (OSError, RuntimeError):
        return None


def ordered(items):
    remaining = {m["id"]: m for m in items}
    while remaining:
        for name, item in list(remaining.items()):
            if remaining.keys().isdisjoint(item["requires"]):
                yield remaining.pop(name)
                break
        else:
            raise ValueError("Check dependencies for cycles")


@contextmanager
def project(root, create=False):
    root = Path(root).resolve(strict=True)
    folder = root / ".eye"
    if folder.is_symlink() or (folder / "mission.sqlite").is_symlink():
        raise ValueError("Use a local .eye directory without symlinks")
    path = folder / "mission.sqlite"
    if not create and not path.is_file():
        raise ValueError("No approved plan. Inspect a draft with python3 -m eye mission inspect PLAN.json")
    folder.mkdir(mode=0o700, exist_ok=True)
    with closing(sqlite3.connect(path, timeout=10)) as db:
        db.row_factory = sqlite3.Row
        if create:
            db.executescript(SCHEMA)
        yield Mission(root, db)


class Mission:
    def __init__(self, root, db):
        self.root, self.db = root, db
        self.observed_files = {}

    def command_workspace(self):
        from . import project_files

        if not (self.root / ".git").exists():
            return None, None
        self.observed_files = project_files.snapshot(self.root, self.observed_files)
        identities = {path: project_files.identity(entry) for path, entry in self.observed_files.items()}
        detail = None
        if len(identities) <= WORKSPACE_DETAIL_LIMIT:
            detail = {path: digest(value)[:16] for path, value in identities.items() if value}
        return digest(identities), detail

    def plan(self):
        row = self.db.execute("SELECT * FROM plans ORDER BY version DESC LIMIT 1").fetchone()
        if not row:
            raise ValueError("No approved plan")
        plan = validate(json.loads(row["body"]))
        if digest(plan) != row["digest"] or plan["version"] != row["version"]:
            raise ValueError("Stored plan does not match the approval")
        return plan

    def plan_by_hash(self, key):
        """One archived approved revision, by full hash or an unambiguous prefix."""
        if not isinstance(key, str) or not key:
            raise ValueError("Name an approved plan hash")
        rows = self.db.execute("SELECT * FROM plans WHERE substr(digest,1,?)=? ORDER BY version DESC",
                               (len(key), key)).fetchall()
        if len(rows) != 1:
            raise ValueError("Unknown or ambiguous approved plan revision")
        plan = validate(json.loads(rows[0]["body"]))
        if digest(plan) != rows[0]["digest"]:
            raise ValueError("Stored plan does not match the approval")
        return plan

    def plan_versions(self):
        return [dict(version=row["version"], digest=row["digest"])
                for row in self.db.execute("SELECT version,digest FROM plans ORDER BY version DESC")]

    def event(self, version, kind, message, task="", source="Local supervisor"):
        return self.db.execute("INSERT INTO events(version,at,task,kind,message,source) VALUES (?,?,?,?,?,?)",
                               (version, now(), task, kind, message, source)).lastrowid

    def approve(self, plan, expected, *, accept_removals=False):
        validate(plan)
        key = digest(plan)
        if key != expected:
            raise ValueError("Plan changed. Inspect it again before approval")
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            existing = self.db.execute("SELECT version FROM plans WHERE digest=?", (key,)).fetchone()
            if existing:
                raise ValueError(f"Plan v{existing['version']} is already approved")
            last = self.db.execute("SELECT MAX(version) FROM plans").fetchone()[0] or 0
            if plan["version"] != last + 1:
                raise ValueError(f"Next plan version must be {last + 1}")
            if last and not accept_removals:
                delta = control.diff(self, plan)
                old_policy, new_policy = delta["previous_policy"], delta["proposed_policy"]
                removed_pins = old_policy.get("check_hashes", {}).keys() - new_policy.get("check_hashes", {}).keys()
                if delta["removed_checks"] or delta.get("removed_commands") or delta["unfinished"] or (
                        old_policy and not new_policy) or removed_pins:
                    raise ValueError("Inspect removed obligations and explicitly --accept-removals")
            pins = plan.get("policy", {}).get("check_hashes", {})
            if any(file_digest(self.root, path) != pin for path, pin in pins.items()):
                raise ValueError("Acceptance check differs from its proposed digest")
            previous = self.plan().get("registry") if last else None
            if previous:
                records = plan.get("registry")
                if (not records or records["project"] != previous["project"] or
                        records["entries"][:len(previous["entries"])] != previous["entries"]):
                    raise ValueError("Preserve approved registry history. Append a decision instead")
            if last:
                for issue in control.pending(self, last):
                    note = dict(id=issue["id"], state="withdrawn", note="Plan superseded")
                    self.event(last, "response", canonical(note), issue["task"])
            self.db.execute("INSERT INTO plans VALUES (?,?,?)", (last + 1, key, canonical(plan)))
            self.event(last + 1, "approval", f"Activated plan v{last + 1} · {key[:12]}. Recheck all milestones.",
                       source="Operator command")
            return dict(version=last + 1, plan=key, duplicate=False)

    def history(self, limit=100):
        return [dict(row) for row in reversed(self.db.execute(
            "SELECT * FROM events ORDER BY seq DESC LIMIT ?", (limit,)).fetchall())]

    def _evaluate(self):
        plan = self.plan()
        key, version = digest(plan), plan["version"]
        tasks, proof = {}, {}
        hashes = {}
        objections = control.pending(self, version) if "registry" in plan else []
        paused = {item["task"] for item in objections
                  if item["level"] == 4 and item["state"] in ("paused", "disputed")}
        pins = plan.get("policy", {}).get("check_hashes", {})
        workspace, workspace_files = (self.command_workspace()
                                      if any(item.get("commands") for item in plan["milestones"])
                                      and plan.get("policy", {}).get("workspace_check", True) else (None, None))
        for item in ordered(plan["milestones"]):
            name = item["id"]
            inputs = {}
            for path in evidence_paths(item):
                if path not in hashes:
                    hashes[path] = file_digest(self.root, path)
                inputs[path] = hashes[path]
            evidence = dict(plan=key, inputs=inputs, dependencies={d: proof[d]["fingerprint"] for d in item["requires"]})
            if workspace is not None and item.get("commands"):
                evidence["git_workspace"] = workspace
                if workspace_files is not None:
                    evidence["git_files"] = workspace_files
            fingerprint = digest({field: value for field, value in evidence.items() if field != "git_files"})
            proof[name] = dict(fingerprint=fingerprint, evidence=evidence)
            prior = self.db.execute(
                "SELECT * FROM receipts WHERE version=? AND task=? ORDER BY seq DESC LIMIT 1",
                (version, name)).fetchone()
            waiting = [d for d in item["requires"] if tasks[d]["status"] != "verified"]
            conflicts = []
            if records := plan.get("registry"):
                from . import handoff, registry
                conflicts = handoff.conflicts(records, inputs)
                item = dict(item, rules={path: registry.brief(records, target=path) for path in inputs})
            delivered = [o for o in objections if o["task"] == name and o["level"] <= 4
                         and o["state"] in ("delivered", "paused", "disputed", "accepted")]
            if delivered:
                item = dict(item, advisories=delivered)
            if name in paused:
                status, reason = "blocked", "Paused pending lead decision"
            elif any(path in pins and pins[path] != inputs[path] for path in item["checks"]):
                status, reason = "blocked", "Acceptance check changed. Restore it or review a new plan"
            elif conflicts:
                status, reason = "blocked", "Resolve rule conflict: " + ", ".join(conflicts)
            elif waiting:
                status, reason = "blocked", "Verify first: " + ", ".join(waiting)
            elif prior and prior["fingerprint"] != fingerprint:
                previous = json.loads(prior["evidence"])
                changed = [p for p in inputs if inputs[p] != previous["inputs"].get(p)]
                if not changed and evidence.get("git_workspace") != previous.get("git_workspace"):
                    old, new = previous.get("git_files"), evidence.get("git_files")
                    moved = (sorted(path for path in set(old) | set(new) if old.get(path) != new.get(path))
                             if isinstance(old, dict) and isinstance(new, dict) else [])
                    changed = moved[:5] + ([f"{len(moved) - 5} more"] if len(moved) > 5 else [])
                    changed = changed or ["Git-visible project files or index"]
                status, reason = "stale", "Recheck after changes to " + (", ".join(changed) or "dependencies")
            elif prior:
                status = {1:"verified", 0:"failed", -1:"stale"}[prior["passed"]]
                reason = prior["reason"]
                if status == "stale" and reason.startswith("Verify first"):
                    reason = "Prerequisite evidence changed. Recheck this milestone"
            else:
                status, reason = "ready", "Awaiting independent checks"
            tasks[name] = dict(item, status=status, reason=reason)
        return dict(objections=objections, vision=plan["vision"], constraints=plan["constraints"], version=version,
                    plan_hash=key, at=now(), milestones=list(tasks.values())), proof

    def evaluate(self):
        """Read the current plan state without recording receipts."""
        return self._evaluate()

    def snapshot(self):
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            state, proof = self._evaluate()
            for item in state["milestones"]:
                name = item["id"]
                prior = self.db.execute(
                    "SELECT passed FROM receipts WHERE version=? AND task=? ORDER BY seq DESC LIMIT 1",
                    (state["version"], name)).fetchone()
                if prior and prior["passed"] != -1 and item["status"] in ("stale", "blocked"):
                    self._receipt(state["version"], name, proof[name], -1, item["reason"])
            state["events"] = self.history()
            return state

    def verification_receipts(self, version):
        rows = self.db.execute("""
            SELECT r.*, e.at FROM receipts r JOIN events e ON e.seq = r.seq
            WHERE r.version = ? AND r.passed IN (0,1) AND r.seq = (
                SELECT MAX(seq) FROM receipts WHERE version=r.version AND task=r.task AND passed IN (0,1)
            ) ORDER BY r.seq
        """, (version,))
        results = {}
        for row in rows:
            evidence = json.loads(row["evidence"])
            results[row["task"]] = dict(seq=row["seq"], at=row["at"], passed=bool(row["passed"]),
                                       inputs=sorted(evidence["inputs"]), dependencies=sorted(evidence["dependencies"]),
                                       git_workspace=evidence.get("git_workspace"))
        return results

    def _receipt(self, version, name, proof, passed, reason):
        kind = {1:"verified", 0:"failed", -1:"stale"}[passed]
        seq = self.event(version, kind, reason, name, "Local verification")
        self.db.execute("INSERT INTO receipts VALUES (?,?,?,?,?,?,?)", (
            version, name, seq, proof["fingerprint"], passed, reason, canonical(proof["evidence"])))

    def report(self, name, text):
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            plan = self.plan()
            task(plan, name)
            if not text.strip() or len(text) > 500:
                raise ValueError("Use a short report of 1–500 characters")
            self.event(plan["version"], "report", text, name, "Worker report · unverified")

    def submit(self, name, owner, plan_hash, evidence):
        """Keep claims separate from receipts, even when submitted with evidence."""
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            state, _ = self._evaluate()
            item = task(state, name)
            if plan_hash != state["plan_hash"]:
                raise ValueError("Stale assignment. Request the current brief")
            if item["owner"] != owner or item["status"] in ("blocked", "verified"):
                raise ValueError("Assignment is unavailable for that owner")
            if not evidence or any(not ref.strip() for ref in evidence):
                raise ValueError("Supply evidence references")
            message = canonical(dict(plan=plan_hash, owner=owner, evidence=evidence))
            self.event(state["version"], "submission", message, name, "Worker evidence · unverified")

    def check(self, name, plan_hash=None, *, executed=None):
        """Release SQLite during test runs. Refuse an obsolete result at commit time."""
        before, proof = self._evaluate()
        if plan_hash is not None and before["plan_hash"] != plan_hash:
            raise ValueError("Plan changed before checking. Regenerate the assignment")
        item = task(before, name)
        if item["status"] == "blocked":
            raise ValueError(item["reason"])
        missing = [k for k, v in proof[name]["evidence"]["inputs"].items() if v is None]
        if missing:
            success, reason = False, "Missing or unsafe file: " + ", ".join(missing)
        else:
            commands = item.get("commands", [])
            checks = implicit_checks(item["checks"], commands)
            options = {} if executed is None else {"executed": executed}
            success, reason = run_tests(self.root, checks, **options) if checks else (True, "")
            if success and commands:
                success, result = run_commands(self.root, commands, executed=executed)
                reason = " · ".join(filter(None, (reason, result)))
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            after, current = self._evaluate()
            if before["plan_hash"] != after["plan_hash"]:
                raise ValueError("Plan changed during checks. Regenerate the assignment")
            latest = task(after, name)
            if latest["status"] == "blocked":
                reason = "Verification interrupted. " + latest["reason"]
                self._receipt(before["version"], name, proof[name], -1, reason)
                return False, reason
            if current[name] != proof[name]:
                success, reason = False, ("Inputs changed during verification. Retry on a stable checkout. If the check "
                                          "writes files into the project, add them to .gitignore")
            self._receipt(before["version"], name, proof[name], int(success), reason)
        return success, reason

    def checkpoint(self):
        state = self.snapshot()
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            if state["events"][-1]["seq"] != self.db.execute("SELECT MAX(seq) FROM events").fetchone()[0]:
                raise ValueError("Activity changed during checkpoint. Retry")
            open_tasks = [m["id"] for m in state["milestones"] if m["status"] != "verified"]
            seq = self.event(state["version"], "checkpoint", "Open obligations: " + (", ".join(open_tasks) or "none"))
            self.db.execute("INSERT INTO checkpoints VALUES (?,?,?)", (seq, state["version"], canonical(state)))
        return seq

    def resume(self):
        last = self.db.execute("SELECT * FROM checkpoints ORDER BY seq DESC LIMIT 1").fetchone()
        if not last:
            raise ValueError("No checkpoint. Run mission checkpoint first")
        saved = json.loads(last["snapshot"])
        state = self.snapshot()
        return dict(checkpoint=last["seq"], prior_version=last["version"],
                    **(dict(objections=state["objections"]) if state["objections"] else {}),
                    plan_changed=saved["plan_hash"] != state["plan_hash"],
                    formerly_open=[m["id"] for m in saved["milestones"] if m["status"] != "verified"],
                    assignments=[brief(state, m["id"]) for m in state["milestones"] if m["status"] != "verified"])


def task(state, name):
    for item in state["milestones"]:
        if item["id"] == name:
            return item
    raise ValueError(f"Unknown milestone {name}")


def brief(state, name):
    item = task(state, name)
    blocked = "Wait for prerequisites" if item["reason"].startswith("Verify first:") else item["reason"]
    action = {"verified":"No action", "blocked":blocked, "stale":"Recheck changed evidence",
              "failed":"Repair and rerun checks", "ready":"Implement and request verification"}
    return dict(plan_hash=state["plan_hash"], version=state["version"], vision=state["vision"],
                constraints=state["constraints"], assignment=item, guidance=action[item["status"]],
                verify=f"python3 -m eye mission check {name}")


def dispatch(state):
    """Emit actionable assignments separately from blocked and verified work.

    Only the approved plan and current verification state can affect guidance.
    Reports stay in the event stream and cannot silently rewrite assignments.
    """
    actionable, waiting, complete = [], [], []
    for item in state["milestones"]:
        name = item["id"]
        if item["status"] == "verified":
            complete.append(name)
        elif item["status"] == "blocked":
            waiting.append({key: item[key] for key in ("id", "reason", "owner", "advisories") if key in item})
        else:
            actionable.append(brief(state, name))
    return dict(plan_hash=state["plan_hash"], version=state["version"], at=state["at"],
                ready=actionable, blocked=waiting, verified=complete,
                **(dict(objections=state["objections"]) if state.get("objections") else {}))


def write_assignments(root, state):
    path = root / ".eye/assignments.json"
    atomic(path, json.dumps(dispatch(state), indent=2, ensure_ascii=False) + "\n")


def implicit_checks(checks, commands):
    """Use the approved pytest invocation for check files it explicitly selects."""
    covered = set()
    for command in commands:
        runner, *args = command["argv"]
        if re.fullmatch(r"python(?:3(?:\.\d+)?)?", Path(runner).name) and args[:2] == ["-m", "pytest"]:
            runner, args = "pytest", args[2:]
        if Path(runner).name == "pytest" and all(arg in checks or arg in {"-q", "--quiet", "-v", "--verbose"}
                                                  for arg in args):
            covered.update(args)
    return [path for path in checks if path not in covered]


def run_tests(root, checks, *, executed=None):
    """Execute only explicitly requested unittest files in a trusted checkout."""
    count = 0
    for path in checks:
        if executed is not None:
            executed.append(dict(check=path))
        try:
            result = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests",
                                     "-p", Path(path).name], cwd=root, capture_output=True, env=check_env(root),
                                    text=True, errors="replace", timeout=180)
        except subprocess.TimeoutExpired:
            return False, f"{path} timed out"
        matches = re.findall(r"^Ran (\d+) tests? in ", result.stderr, re.MULTILINE)
        if (result.returncode or len(matches) != 1 or int(matches[0]) == 0
                or not result.stderr.strip().endswith("\nOK")):
            return False, f"{path} failed, skipped or ran no tests. Run it directly for details"
        count += int(matches[0])
    return True, f"{count} tests passed across {len(checks)} check file(s)"


def run_commands(root, commands, *, executed=None):
    for command in commands:
        argv = command["argv"]
        label = shlex.join(argv)
        try:
            result = subprocess.run(argv, cwd=root, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                    stderr=subprocess.DEVNULL, timeout=180, env=check_env(root))
        except (OSError, subprocess.TimeoutExpired) as error:
            if executed is not None:
                executed.append(dict(command, outcome=type(error).__name__))
            if isinstance(error, FileNotFoundError):
                return False, f"{label} could not start: {argv[0]} was not found"
            return False, f"{label} could not complete ({type(error).__name__})"
        if executed is not None:
            executed.append(dict(command, exit_code=result.returncode))
        if result.returncode:
            return False, f"{label} exited with status {result.returncode}. Run it directly for details"
    return True, f"{len(commands)} verification command(s) passed"


def check_env(root=None):
    """No keys, and no Python cache files, which Git would report as a change made by the check itself."""
    env = dict({name: value for name, value in os.environ.items() if not name.startswith("SUBQ_")},
               PYTHONDONTWRITEBYTECODE="1")
    if root is not None:
        # Approved checks are written for the project's own tools. Use its
        # virtualenv when one exists, as an activated shell would.
        for folder in (".venv", "venv"):
            scripts = Path(root) / folder / ("Scripts" if os.name == "nt" else "bin")
            if scripts.is_dir():
                env["PATH"] = str(scripts) + os.pathsep + env.get("PATH", "")
                env["VIRTUAL_ENV"] = str(Path(root) / folder)
                break
    return env


def verify(session, name, revision, report):
    plan = session.plan()
    if digest(plan) != revision:
        raise ValueError("Plan changed before checking. Regenerate the assignment")
    names = [m["id"] for m in ordered(plan["milestones"])] if name == "*" else [name]
    failed = False
    for name in names:
        state = session.snapshot()
        if state["plan_hash"] != revision:
            raise ValueError("Plan changed. Inspect new assignments before continuing")
        current = task(state, name)
        executed = []
        if current["status"] == "blocked":
            ok, reason = False, current["reason"]
        else:
            ok, reason = session.check(name, plan_hash=revision, executed=executed)
        report(dict(milestone=name, passed=ok, reason=reason, executed=executed))
        failed |= not ok
    final = session.snapshot()
    current = final["plan_hash"] == revision and all(task(final, n)["status"] == "verified" for n in names)
    if not current and not failed:
        return False, "Evidence changed during checks. Inspect mission status before handoff."
    return not failed and current, None


def publish(state, path=LIVE):
    atomic(path, "window.MISSION_LIVE = " + canonical(state) + ";\n")


def arguments(parser):
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="project checkout (default: cwd)")
    sub = parser.add_subparsers(dest="action", required=True)
    draft = sub.add_parser("interview", help="write a proposed JSON plan without activating it")
    draft.add_argument("file", type=Path)
    draft.add_argument("--version", type=int, default=1)
    draft.add_argument("--guided", action="store_true", help="ask about scope, autonomy and escalation")
    control.arguments(sub)
    inspect = sub.add_parser("inspect", help="review plan and get its approval hash")
    inspect.add_argument("file", type=Path)
    approve = sub.add_parser("approve", help="activate the exact reviewed plan, starting with version 1")
    approve.add_argument("file", type=Path)
    for command in (inspect, approve):
        command.add_argument("--registry", type=Path, help="include these exact requirements in the approved plan")
    submit = sub.add_parser("submit", help="submit evidence against an issued plan hash")
    submit.add_argument("task")
    submit.add_argument("--owner", required=True)
    submit.add_argument("--hash", required=True)
    submit.add_argument("--evidence", required=True, action="append")
    approve.add_argument("--accept-removals", action="store_true", help="acknowledge removed checks or open work")
    approve.add_argument("--hash", required=True, help="hash from inspect")
    for action in ("brief", "report", "check"):
        cmd = sub.add_parser(action, help={"brief":"prepare a scoped assignment", "report":"record a worker claim",
                                          "check":"execute trusted unittest files for one milestone or all"}[action])
        cmd.add_argument("task", help="milestone ID" + (" or * for all, quoted" if action == "check" else ""))
        if action == "report":
            cmd.add_argument("message")
    for name in ("status", "watch"):
        cmd = sub.add_parser(name, help="check for changed evidence" + (" continuously" if name == "watch" else ""))
        cmd.add_argument("--briefs", action="store_true", help="refresh .eye/assignments.json for the orchestrator")
        cmd.add_argument("--publish", action="store_true", help="write the local plan and recent events to the cockpit")
    sub.add_parser("checkpoint", help="save current progress before a context reset")
    sub.add_parser("resume", help="reconcile the latest checkpoint and prepare open assignments")
    reg = sub.add_parser("register", help="show the compact decision register for the approved plan")
    reg.add_argument("--target", action="append", default=[],
                     help="path to resolve; repeat as needed (default: every path in the plan)")
    reg.add_argument("--at", type=int, help="registry boundary for an older handoff")
    reg.add_argument("--require", action="append", default=[], help="rule name that must be covered")
    reg.add_argument("--budget", type=int, help="maximum packet size in bytes")
    reg.add_argument("--refresh", action="store_true", help="ignore the cached view")
    reg.add_argument("--json", action="store_true", help="emit the full structured view")
    reg.add_argument("--build", action="store_true",
                     help="send new captured owner messages to Savant and draft register entries for approval")
    reg.add_argument("--share", action="append", default=[],
                     help="with --build, file or directory prefix messages may mention; repeat as needed")
    repair = sub.add_parser("repair", help="steer a finding back as a bound repair request")
    repair.add_argument("operation", choices=("request", "list", "show", "deliver", "ack", "check",
                                              "resolve", "reopen"))
    repair.add_argument("key", nargs="?", help="finding ID for request, repair ID otherwise")
    repair.add_argument("--recipient", help="assigned recipient for the repair brief")
    repair.add_argument("--channel", choices=("native", "manual"), default="manual")
    repair.add_argument("--actor", default="owner")
    repair.add_argument("--note", default="")
    amend = sub.add_parser("amend", help="freeze a scoped registry amendment from a finding")
    amend.add_argument("finding")
    amend.add_argument("entry", type=Path, help="one JSON registry entry")
    amend.add_argument("--rationale", default="")
    sub.add_parser("proposals", help="list frozen amendment proposals and their state")
    reopen = sub.add_parser("reopen", help="select original sources behind the compact register")
    reopen.add_argument("--query", default="", help="lexical query for related records")
    reopen.add_argument("--source", action="append", default=[],
                        help="explicit record ID such as mission:12 or watch:34; repeat as needed")
    reopen.add_argument("--budget", type=int, default=64_000, help="maximum packet size in bytes")
    reopen.add_argument("--rows", type=int, default=120)
    reopen.add_argument("--through", type=int, help="watch-journal sequence boundary")
    reopen.add_argument("--audit", action="store_true",
                        help="take the complete eligible prefix and report omitted spans")
    reopen.add_argument("--json", action="store_true")
    assign = sub.add_parser("assign", help="issue and close leases for parallel work")
    assign.add_argument("operation", choices=("issue", "list", "coordinate", "renew", "review", "complete",
                                              "abandon"))
    assign.add_argument("--id")
    assign.add_argument("--task")
    assign.add_argument("--actor")
    assign.add_argument("--scope", action="append", default=[],
                        help="file, directory ending in /, or *; repeat as needed")
    assign.add_argument("--contract")
    assign.add_argument("--minutes", type=int, default=60)
    assign.add_argument("--budget-usd", type=float, default=0)
    assign.add_argument("--joint", action="store_true",
                        help="coordinate overlapping work under mutual review")
    assign.add_argument("--worktree", help="Git worktree where this lease runs (default: this checkout)")
    assign.add_argument("--note", default="")


def run(args, parser):
    try:
        if args.action == "interview":
            plan = interview(args.version, guided=args.guided)
            with args.file.open("x", encoding="utf-8") as handle:
                json.dump(plan, handle, indent=2, ensure_ascii=False)
                handle.write("\n")
            print(f"Draft saved to {args.file}. Run mission inspect before approval.")
            return
        if args.action == "inspect":
            plan = read_plan(args.file, args.registry)
            print(json.dumps(plan, indent=2, ensure_ascii=False))
            if (args.root / ".eye/mission.sqlite").is_file():
                with project(args.root) as session:
                    print("Revision review", flush=True)
                    for line in control.render_changes(control.diff(session, plan)):
                        print("  " + line)
            print("Approval hash:", digest(plan))
            return
        with project(args.root, create=args.action == "approve") as session:
            execute(session, args)
    except KeyboardInterrupt:
        if args.action != "watch":
            raise SystemExit(130)
    except (ValueError, sqlite3.Error, OSError, subprocess.SubprocessError) as exc:
        parser.error(str(exc))


def execute(session, args):
    if control.execute(session, args):
        return
    if args.action == "approve":
        session.approve(read_plan(args.file, args.registry), args.hash, accept_removals=args.accept_removals)
        print("Activated plan", args.hash)
    elif args.action == "brief":
        print(json.dumps(brief(session.snapshot(), args.task), indent=2, ensure_ascii=False))
    elif args.action == "submit":
        session.submit(args.task, args.owner, args.hash, args.evidence)
        print("Evidence submitted. Verification is separate.")
    elif args.action == "report":
        session.report(args.task, args.message)
        print("Claim recorded. Verification is separate.")
    elif args.action == "assign":
        from . import project_assignments as assignments

        revision = digest(session.plan())
        if args.operation == "issue":
            if not 0 <= args.budget_usd < 1_000_000:
                raise ValueError("Use a nonnegative budget in dollars")
            result = assignments.issue(session.root, args.task, args.actor, args.scope, args.contract,
                                       revision=revision, minutes=args.minutes,
                                       budget_micros=round(args.budget_usd * 1_000_000),
                                       joint=args.joint, worktree=args.worktree)
        elif args.operation == "list":
            result = assignments.open_rows(session.root)
        elif args.operation == "coordinate":
            result = assignments.coordinate(session.root)
        elif args.operation == "renew":
            result = assignments.renew(session.root, args.id, args.minutes)
        elif args.operation == "review":
            result = assignments.review(session.root, args.id, args.actor, args.note)
        else:
            result = assignments.close(session.root, args.id,
                                       "completed" if args.operation == "complete" else "abandoned",
                                       args.note, revision, args.actor)
        print(json.dumps(result, indent=2, ensure_ascii=False))
    elif args.action == "checkpoint":
        print("Saved checkpoint", session.checkpoint())
    elif args.action == "resume":
        print(json.dumps(session.resume(), indent=2, ensure_ascii=False))
    elif args.action == "register":
        from . import register

        if args.build != bool(args.share):
            raise ValueError("Use --build together with at least one --share scope")
        if args.build:
            from . import project_files, project_review, register_build

            result = register_build.propose(session, register_build.client(project_review.model_key()), [
                project_files.scope(item) for item in args.share])
            print(json.dumps(result, indent=2, ensure_ascii=False))
            if result["proposal"]:
                print(f"Nothing has changed yet. To activate it, run: eye mission --root {session.root} approve "
                      f"{result['path']} --hash {result['proposal']}")
            return
        plan = session.plan()
        key = digest(plan)
        targets = args.target or None
        if args.json:
            view = register.from_plan(plan, plan_hash=key, targets=targets, at=args.at,
                                      required=args.require)
            print(json.dumps(view, indent=2, ensure_ascii=False))
        else:
            result = register.text_for(plan, plan_hash=key, targets=targets, at=args.at,
                                       budget=args.budget, required=args.require,
                                       cache=session.root / ".eye/register-cache",
                                       refresh=args.refresh)
            if isinstance(result, dict):
                print(result["text"], end="")
                if not result["complete"]:
                    print(f"INCOMPLETE register view: {len(result['omitted'])} rule(s) omitted. "
                          f"Scoped jobs: {', '.join(result['splits']) or 'narrow the target list'}.")
            else:
                print(result, end="")
    elif args.action == "repair":
        from . import project_repair

        if args.operation != "list" and not args.key:
            raise ValueError("Name the finding or repair ID")
        if args.operation == "request":
            result = project_repair.request(session, args.key, recipient=args.recipient)
        elif args.operation == "list":
            result = project_repair.statuses(session)
        elif args.operation == "show":
            result = project_repair.status(session, args.key)
        elif args.operation == "deliver":
            result = project_repair.deliver(session, args.key, channel=args.channel,
                                           actor=args.actor, reference=args.note)
        elif args.operation == "ack":
            result = project_repair.acknowledge(session, args.key, actor=args.actor, note=args.note)
        elif args.operation == "check":
            result = project_repair.check(session, args.key)
        elif args.operation == "resolve":
            result = project_repair.resolve(session, args.key)
        else:
            result = project_repair.reopen(session, args.key, note=args.note)
        if args.operation in ("show", "deliver"):
            print(result["brief"])
        else:
            print(json.dumps(result, indent=2, ensure_ascii=False))
    elif args.action == "amend":
        from . import project_amendment

        entry = json.loads(args.entry.read_text(encoding="utf-8"))
        result = project_amendment.propose(session, args.finding, entry, rationale=args.rationale)
        print(json.dumps(result, indent=2, ensure_ascii=False))
    elif args.action == "proposals":
        from . import project_amendment

        print(json.dumps(project_amendment.proposals(session), indent=2, ensure_ascii=False))
    elif args.action == "reopen":
        from . import project_reopen

        records = project_reopen.build(session.root, through=args.through)
        if args.audit:
            result = project_reopen.audit(records, budget=args.budget, rows=args.rows)
        else:
            result = project_reopen.packet(session.plan(), records, plan_hash=digest(session.plan()),
                                           query=args.query, explicit=args.source,
                                           budget=args.budget, rows=args.rows)
        if args.json:
            print(json.dumps(result, indent=2, ensure_ascii=False))
        else:
            if result.get("rules"):
                print(result["rules"], end="")
            for row in result["selected"]:
                print(f"[{row['id']}] {row['source']} {row['event']} {row['text'][:500]}")
            if not result["complete"]:
                spans = f" Spans: {', '.join(result['spans'])}." if result.get("spans") else ""
                print(f"INCOMPLETE: omitted {len(result['omitted'])} record(s).{spans}")
            if result.get("capture_gaps"):
                print("Capture gaps: " + ", ".join(result["capture_gaps"]))
    elif args.action == "check":
        from . import project_advice
        from .mission_plan import evidence_paths

        def display(result):
            print(result["milestone"], "PASS" if result["passed"] else "OPEN", result["reason"], flush=True)

        plan = session.plan()
        revision = digest(plan)
        passed, reason = verify(session, args.task, revision, display)
        paths = {path for step in plan["milestones"] if args.task in ("*", step["id"])
                 for path in evidence_paths(step)}
        for path, state in project_advice.acceptance(session.root, revision, paths).items():
            print(f"Live review {path} · {state}", flush=True)
        if reason:
            print(reason)
        if not passed:
            raise SystemExit(1)
    else:
        previous = None
        while True:
            state = session.snapshot()
            summary = digest([state["plan_hash"], state["milestones"], state["events"]])
            if summary != previous:
                if args.publish:
                    publish(state)
                if args.briefs:
                    write_assignments(session.root, state)
                print(f"Plan v{state['version']} · {state['plan_hash'][:12]} · {state['at']}")
                for item in state["milestones"]:
                    print(f"{item['id']:<16} {item['status']:<9} {item['reason']}", flush=True)
                previous = summary
            if args.action != "watch":
                return
            time.sleep(2)
