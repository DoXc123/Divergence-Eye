"""Durable leases for parallel work in one project.

Two open assignments may not cover the same path unless they form one joint
group. That serializes overlapping writes across worktrees and workers, or
requires each member to review the others before any of them completes. Each
lease records its task, actor, base plan revision, allowed scope, interface
contract, budget and expiry. A completed lease keeps its record for the lead
that takes over.
"""
from contextlib import closing, contextmanager
import json
from pathlib import Path
import sqlite3
import time
from uuid import uuid4

from . import project_files

SCHEMA = """
CREATE TABLE IF NOT EXISTS assignments(
  id TEXT PRIMARY KEY, task TEXT NOT NULL, actor TEXT NOT NULL, base_revision TEXT NOT NULL,
  scope TEXT NOT NULL, contract TEXT NOT NULL, budget_micros INTEGER NOT NULL,
  issued_at REAL NOT NULL, expires_at REAL NOT NULL, state TEXT NOT NULL,
  note TEXT NOT NULL DEFAULT '', updated_at REAL NOT NULL,
  group_id TEXT NOT NULL DEFAULT '');
CREATE INDEX IF NOT EXISTS open_assignments ON assignments(state, expires_at);
CREATE TABLE IF NOT EXISTS reviews(
  assignment_id TEXT NOT NULL, actor TEXT NOT NULL, note TEXT NOT NULL DEFAULT '',
  reviewed_at REAL NOT NULL, PRIMARY KEY(assignment_id, actor));
"""
OPEN = ("issued", "joint")
MAX_MINUTES = 24 * 60


def migrate(db):
    """Add the joint group to a database created before joint review existed."""
    columns = {item[1] for item in db.execute("PRAGMA table_info(assignments)")}
    if "group_id" not in columns:
        db.execute("ALTER TABLE assignments ADD COLUMN group_id TEXT NOT NULL DEFAULT ''")
        db.commit()


@contextmanager
def session(root):
    folder = Path(root) / ".eye"
    folder.mkdir(mode=0o700, exist_ok=True)
    path = folder / "assignments.sqlite"
    if path.is_symlink():
        raise ValueError("Use a local assignments database without symlinks")
    with closing(sqlite3.connect(path, timeout=10)) as db:
        db.row_factory = sqlite3.Row
        db.executescript(SCHEMA)
        migrate(db)
        yield db


def row(value):
    result = dict(value)
    result["scope"] = json.loads(result["scope"])
    return result


def text(value, label, limit):
    if (not isinstance(value, str) or not value.strip() or not value.strip().isprintable()
            or len(value.strip()) > limit):
        raise ValueError(f"Use a one-line {label} of at most {limit} characters")
    return value.strip()


def scope(values):
    if not isinstance(values, list) or not values:
        raise ValueError("Name at least one file or folder")
    return list(dict.fromkeys(project_files.scope(str(value).strip()) for value in values))


def covers(left, right):
    return left == "*" or left == right or (left.endswith("/") and right.startswith(left))


def overlaps(left, right):
    return any(covers(a, b) or covers(b, a) for a in left for b in right)


def sweep(db, now=None):
    """Expire overdue leases inside the caller's transaction."""
    now = time.time() if now is None else now
    db.execute("UPDATE assignments SET state='expired', updated_at=? "
               "WHERE state IN ('issued','joint') AND expires_at<=?", (now, now))


def open_rows(root, now=None):
    path = Path(root) / ".eye/assignments.sqlite"
    if not path.is_file():
        return []
    with session(root) as db:
        sweep(db, now)
        db.commit()
        return [row(item) for item in db.execute(
            "SELECT * FROM assignments WHERE state IN ('issued','joint') ORDER BY issued_at")]


def issue(root, task, actor, paths, contract, *, revision, minutes=60, budget_micros=0, joint=False):
    task = text(task, "task ID", 48)
    actor = text(actor, "actor", 80)
    contract = text(contract, "interface contract", 1000)
    revision = text(revision, "plan revision", 64)
    if type(minutes) is not int or not 1 <= minutes <= MAX_MINUTES:
        raise ValueError(f"Choose an expiry of 1 to {MAX_MINUTES} minutes")
    if type(budget_micros) is not int or budget_micros < 0:
        raise ValueError("Use a nonnegative budget")
    wanted = scope(paths)
    now = time.time()
    with session(root) as db:
        db.execute("BEGIN IMMEDIATE")
        sweep(db, now)
        current = [row(item) for item in db.execute(
            "SELECT * FROM assignments WHERE state IN ('issued','joint')")]
        clashes = [item for item in current if overlaps(wanted, item["scope"])]
        if clashes and not joint:
            raise ValueError("Overlapping open work: " + ", ".join(
                f"{item['task']} by {item['actor']} (assignment {item['id']})" for item in clashes)
                + ". Issue with joint review to coordinate them.")
        if any(item["task"] == task for item in current):
            raise ValueError(f"Task {task} already has an open assignment")
        ident = uuid4().hex[:12]
        if joint:
            groups = {item["group_id"] for item in clashes if item["group_id"]}
            group = min(groups) if groups else ident
            for old in groups - {group}:
                db.execute("UPDATE assignments SET group_id=? WHERE group_id=?", (group, old))
            for item in clashes:
                db.execute("UPDATE assignments SET state='joint', group_id=?, updated_at=? WHERE id=?",
                           (group, now, item["id"]))
            state = "joint"
        else:
            group, state = "", "issued"
        db.execute("INSERT INTO assignments(id,task,actor,base_revision,scope,contract,budget_micros,"
                   "issued_at,expires_at,state,note,updated_at,group_id) "
                   "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                   (ident, task, actor, revision, json.dumps(wanted), contract, budget_micros,
                    now, now + minutes * 60, state, "", now, group))
        db.commit()
        return row(db.execute("SELECT * FROM assignments WHERE id=?", (ident,)).fetchone())


def review(root, ident, actor, note=""):
    """Record one joint-group member's review of another member's assignment."""
    actor = text(actor, "reviewer", 80)
    note = text(note, "review note", 1000) if note else ""
    with session(root) as db:
        db.execute("BEGIN IMMEDIATE")
        sweep(db)
        item = db.execute("SELECT * FROM assignments WHERE id=?", (ident,)).fetchone()
        if item is None or item["state"] not in OPEN or item["state"] != "joint":
            raise ValueError("No open joint assignment with that ID")
        members = db.execute("SELECT DISTINCT actor FROM assignments WHERE state IN ('issued','joint') "
                             "AND group_id=?", (item["group_id"],)).fetchall()
        if actor not in {member[0] for member in members} or actor == item["actor"]:
            raise ValueError("A joint review comes from another actor in the same group")
        if db.execute("SELECT 1 FROM reviews WHERE assignment_id=? AND actor=?", (ident, actor)).fetchone():
            raise ValueError("That actor already reviewed this assignment")
        now = time.time()
        db.execute("INSERT INTO reviews VALUES(?,?,?,?)", (ident, actor, note, now))
        db.commit()
        return dict(assignment_id=ident, actor=actor, note=note, reviewed_at=now)


def review_rows(root, ident):
    with session(root) as db:
        return [dict(item) for item in db.execute(
            "SELECT * FROM reviews WHERE assignment_id=? ORDER BY reviewed_at", (ident,))]


def renew(root, ident, minutes=60):
    if type(minutes) is not int or not 1 <= minutes <= MAX_MINUTES:
        raise ValueError(f"Choose an expiry of 1 to {MAX_MINUTES} minutes")
    with session(root) as db:
        db.execute("BEGIN IMMEDIATE")
        sweep(db)
        item = db.execute("SELECT * FROM assignments WHERE id=?", (ident,)).fetchone()
        if item is None or item["state"] not in OPEN:
            raise ValueError("No open assignment with that ID")
        now = time.time()
        db.execute("UPDATE assignments SET expires_at=?, updated_at=? WHERE id=?",
                   (now + minutes * 60, now, ident))
        db.commit()
        return row(db.execute("SELECT * FROM assignments WHERE id=?", (ident,)).fetchone())


def close(root, ident, state, note="", revision=None, actor=None):
    if state not in ("completed", "abandoned"):
        raise ValueError("Close an assignment as completed or abandoned")
    note = text(note, "note", 1000) if note else ""
    with session(root) as db:
        db.execute("BEGIN IMMEDIATE")
        sweep(db)
        item = db.execute("SELECT * FROM assignments WHERE id=?", (ident,)).fetchone()
        if item is None or item["state"] not in OPEN:
            raise ValueError("No open assignment with that ID")
        if state == "completed":
            if actor is None:
                raise ValueError("Name the assigned actor to complete this task")
            if text(actor, "actor", 80) != item["actor"]:
                raise ValueError("Only the assigned actor can complete this task")
            if revision is not None and revision != item["base_revision"]:
                raise ValueError("Plan changed since this assignment. Abandon it or reissue before completing.")
            if item["state"] == "joint":
                others = {entry[0] for entry in db.execute(
                    "SELECT DISTINCT actor FROM assignments WHERE group_id=? AND id!=? "
                    "AND state IN ('issued','joint')", (item["group_id"], ident))}
                reviewed = {entry[0] for entry in db.execute(
                    "SELECT DISTINCT actor FROM reviews WHERE assignment_id IN "
                    "(SELECT id FROM assignments WHERE group_id=?)", (item["group_id"],))}
                missing = sorted(others - reviewed)
                if missing:
                    raise ValueError("Joint review still required from: " + ", ".join(missing))
        db.execute("UPDATE assignments SET state=?, note=?, updated_at=? WHERE id=?",
                   (state, note, time.time(), ident))
        db.commit()
        return row(db.execute("SELECT * FROM assignments WHERE id=?", (ident,)).fetchone())
