"""Durable leases for parallel work in one project.

Two open assignments may not cover the same path unless they form one joint
group. That serializes overlapping writes across worktrees and workers, or
requires each member to review the others before any of them completes. Each
lease records its task, actor, worktree, base plan revision, allowed scope,
interface contract, budget and expiry. A completed lease keeps its record for
the lead that takes over.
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
  group_id TEXT NOT NULL DEFAULT '', worktree TEXT NOT NULL DEFAULT '');
CREATE INDEX IF NOT EXISTS open_assignments ON assignments(state, expires_at);
CREATE TABLE IF NOT EXISTS reviews(
  assignment_id TEXT NOT NULL, actor TEXT NOT NULL, note TEXT NOT NULL DEFAULT '',
  reviewed_at REAL NOT NULL, PRIMARY KEY(assignment_id, actor));
"""
OPEN = ("issued", "joint")
MAX_MINUTES = 24 * 60


def migrate(db):
    """Add later lease fields to a database created by an earlier version."""
    columns = {item[1] for item in db.execute("PRAGMA table_info(assignments)")}
    for name in ("group_id", "worktree"):
        if name not in columns:
            db.execute(f"ALTER TABLE assignments ADD COLUMN {name} TEXT NOT NULL DEFAULT ''")
            db.commit()


def ledger(root):
    """The folder that holds every worktree's leases: `.eye` in the repository's main worktree."""
    trees = worktrees(root)
    # Git lists the main worktree first. A bare repository has no files to keep it beside.
    return Path(trees[0]["path"] if trees and not trees[0]["bare"] else root) / ".eye"


@contextmanager
def session(root):
    folder = ledger(root)
    if folder.is_symlink():
        raise ValueError("Use a local .eye directory without symlinks")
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


def reviewers(db, item):
    """Actors that must review one assignment before it can complete."""
    rows = db.execute(
        "SELECT DISTINCT actor FROM assignments WHERE group_id=? AND id!=? AND actor!=? "
        "AND (state IN ('issued','joint') OR (state='completed' AND updated_at>=?))",
        (item["group_id"], item["id"], item["actor"], item["issued_at"])).fetchall()
    return {entry[0] for entry in rows}


def sweep(db, now=None):
    """Expire overdue leases inside the caller's transaction."""
    now = time.time() if now is None else now
    db.execute("UPDATE assignments SET state='expired', updated_at=? "
               "WHERE state IN ('issued','joint') AND expires_at<=?", (now, now))


def open_rows(root, now=None):
    path = ledger(root) / "assignments.sqlite"
    if not path.is_file():
        return []
    with session(root) as db:
        sweep(db, now)
        db.commit()
        return [row(item) for item in db.execute(
            "SELECT * FROM assignments WHERE state IN ('issued','joint') ORDER BY issued_at")]


def budget(root):
    """Read the promised budget without creating or migrating the ledger."""
    path = ledger(root) / "assignments.sqlite"
    if not path.is_file():
        return None
    try:
        with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=1)) as db:
            rows = db.execute("SELECT state, budget_micros FROM assignments").fetchall()
    except sqlite3.Error:
        return None
    open_rows_ = [amount for state, amount in rows if state in OPEN]
    return dict(open=sum(open_rows_), total=sum(amount for _, amount in rows),
                leases=len(rows), open_leases=len(open_rows_))


def worktrees(root):
    """The Git worktrees a coordinator may dispatch into, main checkout included."""
    result = project_files.git(root, "worktree", "list", "--porcelain", check=False)
    if result.returncode:
        return []
    trees, current = [], None
    for line in result.stdout.decode(errors="replace").splitlines():
        if line.startswith("worktree "):
            current = dict(path=str(Path(line.removeprefix("worktree ")).resolve()), head="",
                           branch="", bare=False, detached=False)
            trees.append(current)
        elif current is None:
            continue
        elif line.startswith("HEAD "):
            current["head"] = line.removeprefix("HEAD ")
        elif line.startswith("branch "):
            current["branch"] = line.removeprefix("branch ").removeprefix("refs/heads/")
        elif line == "bare":
            current["bare"] = True
        elif line == "detached":
            current["detached"] = True
    return trees


def place(root, worktree=None):
    """Resolve one lease's worktree, refusing a directory Git does not know."""
    main = str(Path(root).resolve())
    if worktree is None or not str(worktree).strip():
        return main
    name = text(str(worktree), "worktree", 4096)
    path = str(Path(name).expanduser().resolve())
    known = {tree["path"] for tree in worktrees(root)}
    if not known:
        raise ValueError("This project has no Git worktrees to coordinate")
    if path not in known:
        raise ValueError("Choose a Git worktree of this project: " + ", ".join(sorted(known)))
    return path


def coordinate(root, now=None):
    """One read model above the per-worktree watchers: who may write where.

    It joins Git's worktree list with the open leases, so a coordinator can see
    an idle worktree, a lease in a vanished worktree, an overlap outside a joint
    group, pending joint reviews and the budget already promised.
    """
    main = str(Path(root).resolve())
    trees = worktrees(root) or [dict(path=main, head="", branch="", bare=False, detached=False)]
    leases = open_rows(root, now)
    entries = {tree["path"]: dict(tree, assignments=[]) for tree in trees}
    unknown = []
    for item in leases:
        owner = item["worktree"] or main
        summary = {key: item[key] for key in
                   ("id", "task", "actor", "state", "scope", "budget_micros", "expires_at", "group_id")}
        if owner in entries:
            entries[owner]["assignments"].append(summary)
        else:
            unknown.append(dict(summary, worktree=owner))
    conflicts = []
    for index, left in enumerate(leases):
        for right in leases[index + 1:]:
            if (left["task"] != right["task"] and overlaps(left["scope"], right["scope"])
                    and not (left["group_id"] and left["group_id"] == right["group_id"])):
                conflicts.append(dict(left=left["id"], right=right["id"],
                                      left_task=left["task"], right_task=right["task"]))
    pending = {}
    with session(root) as db:
        rows = [dict(item) for item in db.execute("SELECT id, group_id, budget_micros FROM assignments")]
        for item in leases:
            if item["state"] != "joint":
                continue
            reviewed = {entry[0] for entry in db.execute(
                "SELECT DISTINCT actor FROM reviews WHERE assignment_id=?", (item["id"],))}
            missing = sorted(reviewers(db, item) - reviewed)
            if missing:
                pending[item["id"]] = missing
    return dict(worktrees=sorted(entries.values(), key=lambda entry: entry["path"]),
                unknown_worktrees=unknown, conflicts=conflicts, pending_reviews=pending,
                open_leases=len(leases), budget_micros=sum(item["budget_micros"] for item in leases),
                total_budget_micros=sum(item["budget_micros"] for item in rows))


def issue(root, task, actor, paths, contract, *, revision, minutes=60, budget_micros=0, joint=False,
          worktree=None):
    task = text(task, "task ID", 48)
    actor = text(actor, "actor", 80)
    contract = text(contract, "interface contract", 1000)
    revision = text(revision, "plan revision", 64)
    worktree = place(root, worktree)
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
                   "issued_at,expires_at,state,note,updated_at,group_id,worktree) "
                   "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                   (ident, task, actor, revision, json.dumps(wanted), contract, budget_micros,
                    now, now + minutes * 60, state, "", now, group, worktree))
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
        members = db.execute("SELECT DISTINCT actor FROM assignments "
                             "WHERE state IN ('issued','joint','completed') "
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
                reviewed = {entry[0] for entry in db.execute(
                    "SELECT DISTINCT actor FROM reviews WHERE assignment_id=?", (ident,))}
                missing = sorted(reviewers(db, item) - reviewed)
                if missing:
                    raise ValueError("Joint review still required from: " + ", ".join(missing))
        db.execute("UPDATE assignments SET state=?, note=?, updated_at=? WHERE id=?",
                   (state, note, time.time(), ident))
        db.commit()
        return row(db.execute("SELECT * FROM assignments WHERE id=?", (ident,)).fetchone())
