"""Record an owner's acceptance of one project candidate with the evidence behind it.

The record is local and append-only in intent: `.eye/acceptance.json` holds the
latest decision and `.eye/acceptance-log.jsonl` keeps every earlier one. A saved
acceptance is a statement about one plan revision, candidate, set of receipts and
review watermark. Later changes make it stale rather than silently valid, and the
published monitor status must agree with the files, plan and journal it describes.
"""
from contextlib import closing, contextmanager
import fcntl
import os
from pathlib import Path
import sqlite3

from . import mission, mission_control, project_assignments, project_files, project_watch

DECISIONS = ("accept", "repair", "revise", "defer")
BINDING = ("plan", "candidate", "changes", "milestones", "receipts", "watermark", "findings", "coverage",
           "budgets")
FILE_MODE = os.O_WRONLY | os.O_CREAT | os.O_APPEND | os.O_NOFOLLOW


@contextmanager
def locked(folder):
    folder.mkdir(mode=0o700, exist_ok=True)
    fd = os.open(folder / "acceptance.lock", FILE_MODE, 0o600)
    with os.fdopen(fd, "a", encoding="utf-8") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        yield


def candidate(entries):
    identities = {path: project_files.identity(entry) for path, entry in entries.items()}
    return mission.digest({path: value for path, value in identities.items() if value})


def changes(root):
    """Paths the candidate changes relative to HEAD, including untracked work."""
    tokens = project_files.git(root, "status", "--porcelain=v1", "-z", "--untracked-files=all").stdout.split(b"\0")
    paths = []
    index = 0
    while index < len(tokens):
        item = tokens[index]
        index += 1
        if not item:
            continue
        path = os.fsdecode(item[3:])
        if project_files.valid_path(path):
            paths.append(path)
        if b"R" in item[:2] or b"C" in item[:2]:
            index += 1
    return sorted(set(paths))


def watermark(database):
    """What the journal captured and reviewed, without following links or writing."""
    try:
        if database.is_symlink() or not database.is_file():
            return None
        with closing(sqlite3.connect(database.as_uri() + "?mode=ro", uri=True, timeout=1)) as db:
            captured, events = db.execute("SELECT COALESCE(MAX(seq), 0), COUNT(*) FROM events").fetchone()
            gaps = db.execute("SELECT COUNT(*) FROM events "
                             "WHERE json_extract(payload, '$.event') = 'CaptureGap'").fetchone()[0]
            reviewed = db.execute("SELECT MAX(reviewed_seq) FROM reviews").fetchone()[0]
            deliveries = db.execute("SELECT COUNT(*) FROM project_deliveries").fetchone()[0]
        return dict(captured_through=captured, events=events, reviewed_through=reviewed,
                    capture_gaps=gaps, deliveries=deliveries)
    except sqlite3.Error:
        return None


def findings(status):
    if status is None:
        return None
    rows = [dict(rule=row.get("rule"), path=row.get("path"), status=row.get("status"),
                 through=(row.get("receipt") or {}).get("through"),
                 candidate=(row.get("receipt") or {}).get("candidate"))
            for row in status.get("findings", []) if row.get("status") == "Active"]
    return sorted(rows, key=mission.canonical)


def coverage(status):
    if status is None or "coverage" not in status:
        return None
    values = status.get("coverage") or {}
    counts = {}
    for item in values.values():
        outcome = item.get("outcome", "unknown")
        counts[outcome] = counts.get(outcome, 0) + 1
    unreviewed = sorted(path for path, item in values.items() if item.get("outcome") != "content reviewed")
    return dict(counts=counts, unreviewed=unreviewed[:100], unreviewed_total=len(unreviewed))


def snapshot(status, plan_hash, candidate, watermark, paths):
    """Where the published monitor status lags the files, plan or journal."""
    if status is None:
        return None
    issues = []
    if status.get("health") != "Watching":
        issues.append("the monitor is not running")
    if status.get("candidate") != candidate:
        issues.append("the monitor has not seen the current files")
    if status.get("revision") != plan_hash:
        issues.append("the monitor has not seen the current plan")
    if watermark and (status.get("captured_through") or 0) < watermark["captured_through"]:
        issues.append("the monitor has not processed the latest session events")
    covered = status.get("coverage") or {}
    uncovered = [path for path in paths if path not in covered]
    pending = sum(1 for job in status.get("jobs") or []
                  if job.get("state") in ("pending", "interrupted", "running")
                  and job.get("kind") in ("review", "audit")
                  and job.get("handoff") is not None
                  and job.get("revision") == plan_hash)
    return dict(issues=issues, uncovered=uncovered[:100], uncovered_total=len(uncovered), pending=pending)


def evidence(root):
    root = Path(root)
    error = None
    try:
        status = project_watch.monitor_status(root / ".eye/status.json")
    except (OSError, ValueError) as exc:
        status, error = None, str(exc)
    files = project_files.snapshot(root, {})
    with mission.project(root) as project:
        plan = project.plan()
        state, _ = project.evaluate()
        receipts = project.verification_receipts(plan["version"])
        review_budget = mission_control.accounting(project, plan)
    paths = changes(root)
    files_candidate = candidate(files)
    mark = watermark(root / ".eye/watch.sqlite")
    declared = {item["id"]: item["statement"] for item in plan.get("outcomes", [])}
    served = {key: [item["id"] for item in state["milestones"] if key in item.get("outcomes", [])]
              for key in declared}
    verified = {item["id"] for item in state["milestones"] if item["status"] == "verified"}
    pins = plan.get("policy", {}).get("check_hashes", {})
    return dict(
        plan=state["plan_hash"],
        candidate=files_candidate,
        changes=dict(paths=paths[:200], total=len(paths)),
        outcomes=dict(declared=declared, served=served) if declared else None,
        dependencies={item["id"]: item["requires"] for item in state["milestones"]},
        blocked={item["id"]: [name for name in item["requires"] if name not in verified]
                 for item in state["milestones"] if item["status"] != "verified" and
                 any(name not in verified for name in item["requires"])},
        checks=dict(declared=sorted({path for item in plan["milestones"] for path in item["checks"]}),
                    pinned=sorted(pins),
                    changed=sorted(path for path, pin in pins.items()
                                   if mission.file_digest(root, path) != pin)),
        milestones={item["id"]: item["status"] for item in state["milestones"]},
        budgets=dict(project_assignments.budget(root) or
                     dict(open=0, total=0, leases=0, open_leases=0),
                     review=review_budget),
        receipts={name: [row["seq"], row["passed"], row["inputs"], row["dependencies"], row["git_workspace"]]
                  for name, row in sorted(receipts.items())},
        watermark=mark,
        findings=findings(status),
        coverage=coverage(status),
        snapshot=snapshot(status, state["plan_hash"], files_candidate, mark, paths),
        supervisor=None if status is None and error is None else dict(
            at=(status or {}).get("updated"), health=(status or {}).get("health"), error=error),
    )


def blockers(row):
    result = [f"{name}: {status}" for name, status in row["milestones"].items() if status != "verified"]
    if not row["receipts"]:
        result.append("no independent check receipt")
    if row["findings"] is None:
        result.append("review notes unavailable")
    elif row["findings"]:
        result.append(f"{len(row['findings'])} active review note(s)")
    if row["coverage"] is None:
        result.append("review coverage unavailable")
    elif row["coverage"]["unreviewed_total"]:
        result.append(f"{row['coverage']['unreviewed_total']} changed path(s) not fully reviewed")
    if row["watermark"] is None:
        result.append("no captured session watermark")
    elif row["watermark"]["capture_gaps"]:
        result.append(f"{row['watermark']['capture_gaps']} capture gap(s)")
    snap = row.get("snapshot")
    if snap:
        result.extend(snap["issues"])
        if snap["uncovered_total"]:
            result.append(f"{snap['uncovered_total']} changed path(s) have no review coverage")
        if snap["pending"]:
            result.append(f"{snap['pending']} pending review(s) of a handoff")
    for key, milestones in (row.get("outcomes") or {}).get("served", {}).items():
        if not any(row["milestones"].get(name) == "verified" for name in milestones):
            result.append(f"outcome {key} has no verified milestone")
    return result


def record(root, decision, reason="", *, actor="owner", override=False):
    if decision not in DECISIONS:
        raise ValueError("Choose accept, repair, revise or defer")
    if type(override) is not bool:
        raise ValueError("Invalid override setting")
    if not isinstance(reason, str) or not reason.strip().isprintable() or len(reason.strip()) > 1000:
        raise ValueError("Use a one-line reason of at most 1000 characters")
    reason = reason.strip()
    row = evidence(root)
    issues = blockers(row)
    if decision == "accept" and issues and not override:
        raise ValueError("Resolve or override before accepting: " + "; ".join(issues))
    if decision != "accept" and not reason:
        raise ValueError("Explain what should change")
    if override and not reason:
        raise ValueError("Explain why you are accepting with open evidence")
    saved = dict(decision=decision, reason=reason, actor=actor, at=mission.now(),
                 override=override, evidence=row, digest=mission.digest([decision, reason, actor, override, row]))
    folder = Path(root) / ".eye"
    with locked(folder):
        mission.atomic(folder / "acceptance.json", mission.canonical(saved) + "\n")
        fd = os.open(folder / "acceptance-log.jsonl", FILE_MODE, 0o600)
        with os.fdopen(fd, "a", encoding="utf-8") as log:
            log.write(mission.canonical(saved) + "\n")
    return saved


def load(root):
    try:
        return project_watch.read_json(Path(root) / ".eye/acceptance.json")
    except (OSError, ValueError):
        return None


def check(root, row=None):
    """Recompute the full evidence. Explicit action only; this reads every project file."""
    row = row or load(root)
    if row is None:
        return None
    current = evidence(root)
    changed = [key for key in BINDING if current.get(key) != row.get("evidence", {}).get(key)]
    return dict(state="current" if not changed else "stale", changed=changed, current=current)


def freshness(row, status):
    """Cheap comparison against a running supervisor's published status."""
    if row is None:
        return None
    if not status or status.get("health") != "Watching":
        return dict(state="unverified", changed=[], reason="Supervisor not running")
    saved = row.get("evidence", {})
    changed = []
    if status.get("revision") != saved.get("plan"):
        changed.append("plan")
    if status.get("candidate") != saved.get("candidate"):
        changed.append("candidate")
    milestones = {item["id"]: item["status"] for item in status.get("milestones", [])}
    if milestones != saved.get("milestones"):
        changed.append("milestones")
    receipts = {item["id"]: (item.get("receipt") or {}).get("seq") for item in status.get("milestones", [])}
    if receipts != {name: values[0] for name, values in saved.get("receipts", {}).items()}:
        changed.append("receipts")
    if findings(status) != saved.get("findings"):
        changed.append("findings")
    if coverage(status) != saved.get("coverage"):
        changed.append("coverage")
    if saved.get("watermark") and status.get("captured_through") is not None:
        if status["captured_through"] != saved["watermark"].get("captured_through"):
            changed.append("activity")
    return dict(state="current" if not changed else "stale", changed=changed, reason="")


def read(root, status=None):
    row = load(root)
    if row is None:
        return None
    return dict(row, freshness=freshness(row, status), blockers=blockers(row["evidence"]))
