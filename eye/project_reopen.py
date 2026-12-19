"""Reopen original project sources behind a compact register view.

The register says what governs.  This module finds the earlier records that
justify or contradict a finding: explicit source IDs first, then lexical hits,
their chronological neighbours, path aliases and related receipts, all inside a
byte budget.  It builds a disposable index and leaves the journals untouched.
A share scope admits a record only when every project path it names is shared.
"""
from __future__ import annotations

from contextlib import closing
from datetime import datetime
import json
import os
from pathlib import Path
import re
import sqlite3

from . import mission, project_files, register, registry
from .canary.bm25 import BM25, tokenize
from .mission_plan import evidence_paths
from .watch_capture import redact

BUDGET = 64_000
ROWS = 120
HITS = 12
PATH_KEYS = ("file_path", "path", "notebook_path", "filePath", "old_path", "new_path", "previous_path")
SHARED_FIELDS = ("tool_name", "tool_input", "tool_response", "error", "file_path", "path", "prompt",
                 "last_assistant_message")
RECEIPT_KINDS = ("verified", "failed", "stale", "repair", "proposal", "proposal-response")


def _paths(value, out=None):
    out = [] if out is None else out
    if isinstance(value, dict):
        for key, item in value.items():
            if key in PATH_KEYS and isinstance(item, str):
                out.append(item)
            else:
                _paths(item, out)
    elif isinstance(value, list):
        for item in value:
            _paths(item, out)
    return sorted(set(out))


class Records(list):
    """Indexed records, what a share scope withheld, and whether the row limit cut the scan."""

    def __init__(self, rows=(), *, withheld=(), partial=False):
        super().__init__(rows)
        self.withheld, self.partial = list(withheld), partial


_NAME = re.compile(r"[\w./@+-]+")


def _relative(root, name):
    """Absolute paths inside the project become project paths. Others stay as written."""
    if name.startswith("/"):
        try:
            return Path(os.path.normpath(name)).relative_to(root).as_posix()
        except ValueError:
            return name
    return os.path.normpath(name) if name else name


def _mentions(root, text, private):
    return any(_relative(root, token.rstrip(".,:;")) in private for token in _NAME.findall(text))


def _withhold(root, row, data, scope, private):
    """Why a share scope keeps this record local. The reason never repeats the path."""
    if row["event"] == "CaptureGap":
        return None
    if any(not project_files.shareable(path, scope) for path in row["paths"]):
        return "names a path outside the share scope"
    if row["source"] == "watch" and not row["paths"] and row["event"].startswith(("PreToolUse", "PostToolUse")):
        return "has no attributable path"
    # Unescaped strings, so a newline or quote beside a path cannot hide it.
    if any(_mentions(root, text, private) for text in _strings(data)):
        return "mentions a path outside the share scope"
    return None


def _strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for key, item in value.items():
            yield from _strings(key)
            yield from _strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from _strings(item)


def build(root, database=None, *, through=None, scope=None, include_conversation=False, limit=20_000,
          explicit=()):
    """Index the permitted mission and watcher records with their existing IDs.

    No scope means local use. A list, even an empty one, is what the owner shares.
    The limit counts admitted rows, and IDs in `explicit` are admitted beyond it.
    """
    root = Path(root).resolve()
    explicit = set(explicit)
    records, withheld, partial = [], [], False
    through = through if through is not None else 2 ** 63 - 1
    watch_path = Path(database) if database else root / ".eye/watch.sqlite"
    watching = watch_path.is_file() and not watch_path.is_symlink()

    def journal():
        with closing(sqlite3.connect(watch_path.resolve().as_uri() + "?mode=ro", uri=True, timeout=1)) as db:
            for seq, payload in db.execute("SELECT seq,payload FROM events WHERE seq<=? ORDER BY seq", (through,)):
                try:
                    yield seq, json.loads(payload)
                except ValueError:
                    continue

    private = set()
    if scope is not None:
        listed = project_files.git(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard",
                                   check=False).stdout.split(b"\0")
        names = {os.fsdecode(name) for name in listed if name}
        if watching:
            names.update(_relative(root, path) for _, event in journal() for path in _paths(event.get("data") or {}))
        private = {name for name in names
                   if not name.startswith(".eye/") and not project_files.shareable(name, scope)}

    def admit(row, data, count):
        nonlocal partial
        if scope is not None and (reason := _withhold(root, row, data, scope, private)):
            withheld.append(dict(id=row["id"], reason=reason))
            return count
        if count >= limit and row["id"] not in explicit:
            partial = True
            return count
        records.append(row)
        return count + 1

    if (root / ".eye/mission.sqlite").is_file():
        count = 0
        with mission.project(root) as project:
            for row in project.db.execute("SELECT seq,version,at,task,kind,message,source FROM events ORDER BY seq"):
                fields = [str(row[key] or "") for key in ("kind", "task", "message", "source")]
                count = admit(dict(id=f"mission:{row['seq']}", source="mission", seq=row["seq"], at=row["at"],
                                   session="", event=row["kind"], task=row["task"], paths=[],
                                   text=redact(" ".join(fields))), fields, count)
    if watching:
        count = 0
        for seq, event in journal():
            data = event.get("data") or {}
            paths = sorted({_relative(root, path) for path in _paths(data)})
            if not paths and not include_conversation and event.get("event") != "CaptureGap":
                continue
            if scope is not None:
                data = {key: data[key] for key in SHARED_FIELDS if key in data}
            count = admit(dict(id=f"watch:{seq}", source="watch", seq=seq, at=event.get("received_at"),
                               session=event.get("session", ""), event=event.get("event", ""), task="",
                               paths=paths, # Redacting the encoded record could remove a closing quote and lose the message.
                               text=json.dumps(redact(data), ensure_ascii=False, sort_keys=True)),
                          data, count)
    return Records(records, withheld=withheld, partial=partial)


def _document(row):
    return tokenize(" ".join([row["id"], row["source"], str(row["seq"]), row.get("session", ""),
                             row["event"], row["task"], *row["paths"], row["text"]]))


def _time(value):
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()
        except ValueError:
            return None
    return None


_REFERENCE = re.compile(r"\b(mission|watch):(\d+)\b")
_PATH_TOKEN = re.compile(r"[\w.-]+(?:/[\w.-]+)+\.[A-Za-z0-9]+")


def link(records, plan=None):
    """Add rename, cross-journal and rule-to-milestone edges to indexed records."""
    scan = dict(withheld=getattr(records, "withheld", ()), partial=getattr(records, "partial", False))
    rows = [dict(row) for row in records]
    by_id = {row["id"]: row for row in rows}
    edges = {row["id"]: set(row.get("links", [])) for row in rows}

    def add(left, right):
        if left != right and left in by_id and right in by_id:
            edges[left].add(right)
            edges[right].add(left)

    parent = {}

    def find(name):
        parent.setdefault(name, name)
        while parent[name] != name:
            parent[name] = parent[parent[name]]
            name = parent[name]
        return name

    def union(left, right):
        left, right = find(left), find(right)
        if left != right:
            parent[right] = left

    for row in rows:
        text = row.get("text", "")
        lowered = text.lower()
        if any(word in lowered for word in ("rename", "renamed", "moved", "move")) or \
                any(key in text for key in ('"old_path"', '"new_path"', '"previous_path"')):
            names = list(row.get("paths", [])) + _PATH_TOKEN.findall(text)
            for name in names[1:]:
                union(names[0], name)

    groups = {}
    for row in rows:
        for name in row.get("paths", []):
            groups.setdefault(find(name), []).append(row["id"])
    for members in groups.values():
        for other in members[1:]:
            add(members[0], other)

    for row in rows:
        for source, number in _REFERENCE.findall(row.get("text", "")):
            add(row["id"], f"{source}:{int(number)}")

    if plan and plan.get("registry"):
        book = plan["registry"]
        at = registry.boundary(book)
        rule_milestones = {}
        for step in plan["milestones"]:
            for path in evidence_paths(step):
                for state in registry.in_force(book, at=at, target=path):
                    for key in [state["rule"], *state["entries"], *state["exceptions"]]:
                        rule_milestones.setdefault(key, set()).add(step["id"])
        milestone_records = {}
        for step in plan["milestones"]:
            paths = set(evidence_paths(step))
            milestone_records[step["id"]] = {
                row["id"] for row in rows
                if row.get("task") == step["id"] or paths.intersection(row.get("paths", []))}
        for row in rows:
            tokens = {row["task"]} if row.get("task") else set()
            for path in row.get("paths", []):
                for state in registry.in_force(book, at=at, target=path):
                    tokens.update([state["rule"], *state["entries"], *state["exceptions"]])
            for token in tokens:
                for milestone in rule_milestones.get(token, ()):
                    for ident in milestone_records.get(milestone, ()):
                        add(row["id"], ident)

    for row in rows:
        row["links"] = sorted(edges[row["id"]])
    return Records(rows, **scan)


def select(records, query="", *, explicit=(), budget=BUDGET, rows=ROWS, neighbors=1,
           session=None, paths=None, link_hops=2):
    """Return citable records and honest coverage for one reopening request."""
    partial = getattr(records, "partial", False)
    if session is not None:
        records = [row for row in records if row.get("session") == session]
    if paths is not None:
        records = [row for row in records if not row.get("paths")
                   or any(project_files.shareable(path, paths) for path in row["paths"])]
    by_id = {row["id"]: index for index, row in enumerate(records)}
    ordered, missing = [], []
    for ident in explicit:
        index = by_id.get(ident)
        if index is None:
            missing.append(ident)
        elif index not in ordered:
            ordered.append(index)
    if query.strip() and records:
        index = BM25([_document(row) for row in records])
        for hit, _ in index.top(tokenize(query), HITS):
            if hit not in ordered:
                ordered.append(hit)
    chosen = list(ordered)
    for index in chosen:
        row = records[index]
        for offset in range(1, neighbors + 1):
            for near in (index - offset, index + offset):
                if (0 <= near < len(records) and near not in ordered
                        and records[near]["source"] == row["source"]):
                    ordered.append(near)
    timeline = sorted((index for index, row in enumerate(records) if _time(row.get("at")) is not None),
                      key=lambda index: (_time(records[index]["at"]), records[index]["source"],
                                         records[index]["seq"]))
    position = {index: place for place, index in enumerate(timeline)}
    for index in chosen:
        place = position.get(index)
        if place is None:
            continue
        for offset in range(1, neighbors + 1):
            for near in (place - offset, place + offset):
                if 0 <= near < len(timeline):
                    candidate = timeline[near]
                    if candidate not in ordered and records[candidate]["source"] != records[index]["source"]:
                        ordered.append(candidate)
    paths = {path for index in chosen for path in records[index]["paths"]}
    for index, row in enumerate(records):
        if paths.intersection(row["paths"]) and index not in ordered:
            ordered.append(index)
    tasks = {records[index]["task"] for index in chosen if records[index]["task"]}
    for index, row in enumerate(records):
        if row["task"] in tasks and row["event"] in RECEIPT_KINDS and index not in ordered:
            ordered.append(index)
    frontier = list(chosen)
    for _ in range(link_hops):
        found = []
        for index in frontier:
            for ident in records[index].get("links", []):
                other = by_id.get(ident)
                if other is not None and other not in ordered:
                    ordered.append(other)
                    found.append(other)
        frontier = found
        if not frontier:
            break
    selected, omitted, size = [], [], 0
    for index in ordered:
        row = records[index]
        length = len(mission.canonical(row).encode("utf-8")) + 2
        if len(selected) < rows and size + length <= budget:
            selected.append(row)
            size += length
        else:
            omitted.append(row["id"])
    return dict(query=query, explicit_missing=missing, selected=selected,
                omitted=omitted, partial=partial, complete=not (omitted or missing or partial), bytes=size)


def audit(records, *, budget=BUDGET, rows=ROWS):
    """Take the complete eligible prefix, or report exactly what a subset omits."""
    selected, size, cut = [], 0, None
    for index, row in enumerate(records):
        length = len(mission.canonical(row).encode("utf-8")) + 2
        if len(selected) >= rows or size + length > budget:
            cut = index
            break
        selected.append(row)
        size += length
    omitted = records[cut:] if cut is not None else []
    spans = []
    for source in sorted({row["source"] for row in omitted}):
        numbers = sorted(row["seq"] for row in omitted if row["source"] == source)
        start = previous = numbers[0]
        for number in numbers[1:] + [None]:
            if number is not None and number == previous + 1:
                previous = number
                continue
            spans.append(f"{source}:{start}" if start == previous else f"{source}:{start}-{previous}")
            if number is not None:
                start = previous = number
    return dict(selected=selected, omitted=[row["id"] for row in omitted], spans=spans,
                capture_gaps=[row["id"] for row in records if row["event"] == "CaptureGap"],
                withheld=list(getattr(records, "withheld", [])), partial=getattr(records, "partial", False),
                complete=not omitted and not getattr(records, "partial", False), bytes=size)


def packet(plan, records, *, plan_hash=None, query="", explicit=(), budget=BUDGET, rows=ROWS):
    """Keep the applicable register text ahead of the reopened evidence."""
    view = register.from_plan(plan, plan_hash=plan_hash,
                              targets=register.plan_targets(plan) if plan.get("registry") else ["*"])
    reopened = select(records, query, explicit=explicit, budget=budget, rows=rows)
    return dict(plan_hash=plan_hash, register=register.summary(view),
                rules=register.render(view), **reopened)
