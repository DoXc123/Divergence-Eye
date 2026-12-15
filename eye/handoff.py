"""Offline assignment ledger. Only trusted, independently run checks can close work."""
from __future__ import annotations

from contextlib import closing, contextmanager
import json
from pathlib import Path
import sqlite3

from . import registry
from .mission import file_digest, now, run_tests
from .mission_plan import _paths, _strings, _text

SCHEMA = """
CREATE TABLE IF NOT EXISTS assignments(
  task TEXT PRIMARY KEY, owner TEXT, target TEXT, plan TEXT, as_of INTEGER, rules TEXT,
  status TEXT, evidence TEXT, checks TEXT, receipt TEXT);
CREATE TABLE IF NOT EXISTS checks(
  seq INTEGER PRIMARY KEY, task TEXT, plan TEXT, evidence TEXT, receipt TEXT);
"""


def governing(records: dict, *, target: str, at: int | None = None) -> dict:
    """Only material changes to rules governing this target invalidate a handoff."""
    at = registry.boundary(records) if at is None else at
    by_id = {e["id"]: e for e in records["entries"]}
    result = {}
    for state in registry.in_force(records, at=at, target=target):
        if state["status"] != "missing":
            cited = [by_id[key] for key in state["entries"] + state["exceptions"]]
            result[state["rule"]] = registry.digest([state["status"], cited])
    return result


def conflicts(records, targets):
    return sorted({s["rule"] for target in targets for s in registry.in_force(
        records, at=registry.boundary(records), target=target) if s["status"] == "conflict"})


@contextmanager
def ledger(path: Path):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with closing(sqlite3.connect(path, timeout=10)) as db:
        db.row_factory = sqlite3.Row
        db.executescript(SCHEMA)
        with db:
            yield db


def assign(db, records: dict, task: str, owner: str, target: str, plan: str, *, checks: list[str]) -> dict:
    """The lead supplies the trusted check paths at issue time."""
    for value, label in ((task, "Task"), (owner, "Owner"), (plan, "Plan hash")):
        _text(value, label)
    _paths([target], "files")
    _paths(checks, "checks")
    if changed := conflicts(records, [target, *checks]):
        raise ValueError(f"Rule conflict requires a human decision: {', '.join(changed)}")
    at = registry.boundary(records)
    rules = {path: governing(records, target=path, at=at) for path in [target, *checks]}
    db.execute("INSERT OR REPLACE INTO assignments VALUES (?,?,?,?,?,?,'open','[]',?,NULL)",
               (task, owner, target, plan, at, json.dumps(rules), json.dumps(checks)))
    return dict(task=task, owner=owner, target=target, plan=plan, as_of=at, rules=rules,
                checks=checks, brief=registry.brief(records, at=at, target=target))


def _get(db, task: str):
    row = db.execute("SELECT * FROM assignments WHERE task = ?", (task,)).fetchone()
    if row is None:
        raise ValueError(f"Unknown task {task}")
    return row


def stale_reasons(records: dict, row, plan: str) -> list[str]:
    amendments = set()
    for path, then in json.loads(row["rules"]).items():
        current = governing(records, target=path)
        amendments.update(key for key in then.keys() | current.keys() if then.get(key) != current.get(key))
    changed = sorted(amendments)
    if row["receipt"]:
        proof = json.loads(row["receipt"])
        changed.extend(name for name, old in proof["inputs"].items()
                       if file_digest(Path(proof["root"]), name) != old)
    return (["plan"] if row["plan"] != plan else []) + changed


def submit(db, records: dict, task: str, worker: str, evidence: list[str], plan: str) -> None:
    row = _get(db, task)
    if row["owner"] != worker:
        raise ValueError(f"{task} belongs to {row['owner']}")
    changed = stale_reasons(records, row, plan)
    if changed:
        raise ValueError(f"{task} is stale. Changed since it was issued: {', '.join(changed)}")
    if row["status"] != "open":
        raise ValueError("Reissue the assignment before resubmitting")
    _strings(evidence, "evidence")
    db.execute("UPDATE assignments SET status='submitted', evidence=? WHERE task=?",
               (json.dumps(evidence), task))


def check_receipt(root: Path, checker: str, checks: list[str], files: list[str]) -> dict:
    """Run trusted unittest paths and fingerprint the artifacts and tests on both sides."""
    _text(checker, "Checker")
    _paths(checks, "checks")
    _paths(files, "files")
    root = root.resolve(strict=True)
    inputs = {path: file_digest(root, path) for path in files + checks}
    if None in inputs.values():
        passed, reason = False, "Missing or unsafe input"
    else:
        passed, reason = run_tests(root, checks)
        if any(file_digest(root, key) != value for key, value in inputs.items()):
            passed, reason = False, "Inputs changed during verification"
    return dict(checker=checker, root=str(root), inputs=inputs, checks=checks, passed=passed,
                reason=reason, at=now())


def verify(db, records: dict, task: str, checker: str, root: Path, plan: str) -> dict:
    row = _get(db, task)
    if checker == row["owner"]:
        raise ValueError("A worker cannot verify its own task")
    if row["status"] != "submitted":
        raise ValueError(f"{task} has nothing submitted to check")
    if stale_reasons(records, row, plan):
        raise ValueError(f"{task} is stale. Reissue it before checking")
    proof = check_receipt(root, checker, json.loads(row["checks"]), [row["target"]])
    if tuple(_get(db, task)) != tuple(row):
        raise ValueError("Assignment changed during verification")
    receipt = json.dumps(proof)
    db.execute("INSERT INTO checks(task,plan,evidence,receipt) VALUES (?,?,?,?)",
               (task, plan, row["evidence"], receipt))
    db.execute("UPDATE assignments SET status=?, receipt=? WHERE task=?",
               ("verified" if proof["passed"] else "open", receipt if proof["passed"] else None, task))
    return proof


def open_tasks(db, records: dict, plan: str) -> list[dict]:
    """Recover open and reopened work from the ledger after a restart."""
    result = []
    for row in db.execute("SELECT * FROM assignments ORDER BY task"):
        changed = stale_reasons(records, row, plan)
        if row["status"] != "verified" or changed:
            result.append(dict(task=row["task"], owner=row["owner"], target=row["target"],
                               status="stale" if changed else row["status"], changed=changed,
                               evidence=json.loads(row["evidence"])))
    return result
