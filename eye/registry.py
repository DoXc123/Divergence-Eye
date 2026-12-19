"""Versioned requirements and decisions with explicit supersession.

A registry is an append-only list of entries. Nothing is edited or removed. A later
entry supersedes or rescinds an earlier one by naming it, from a stated boundary, so
earlier work can still be judged by the rule that applied when it was done.

A boundary is a positive integer that only moves forward: here, the sequence number
of an entry. The answer for a rule is never guessed. It is one of

    active      exactly one entry governs
    rescinded   the rule was withdrawn
    conflict    two or more live entries disagree and none supersedes the others
    missing     nothing recorded applies, so the question stays open
"""
from __future__ import annotations

from hashlib import sha256
import json
import tempfile
from pathlib import Path
import re

from .mission_plan import _fields, _paths, _strings, _text, _unique_keys

_ID = re.compile(r"[A-Z][A-Z0-9]*-[0-9]{1,4}")
_ENTRY = {"id", "seq", "rule", "kind", "text", "authority", "source", "scope", "supersedes"}
KINDS = ("requirement", "decision", "exception", "rescission")
AUTHORITIES = ("human", "architect", "supervisor", "worker")
# Which authority may replace which. A worker records nothing that binds anyone.
_RANK = {"human": 3, "architect": 2, "supervisor": 1, "worker": 0}


def digest(entries) -> str:
    body = json.dumps(entries, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return sha256(body.encode()).hexdigest()


def validate(registry: dict) -> dict:
    _fields(registry, {"project", "entries"}, "Registry")
    _text(registry["project"], "Project")
    entries = registry["entries"]
    if not isinstance(entries, list) or not entries:
        raise ValueError("A registry needs at least one entry")
    seen: dict[str, dict] = {}
    last = 0
    for entry in entries:
        _fields(entry, _ENTRY, "Entry")
        key = entry["id"]
        if not isinstance(key, str) or not _ID.fullmatch(key):
            raise ValueError("Use IDs such as REQ-1 or DEC-12")
        if key in seen:
            raise ValueError(f"Duplicate entry {key}")
        if type(entry["seq"]) is not int or entry["seq"] <= last:
            raise ValueError(f"{key}: sequence numbers must increase")
        last = entry["seq"]
        for field in ("rule", "text", "source"):
            _text(entry[field], f"{key} {field}")
        if entry["kind"] not in KINDS:
            raise ValueError(f"{key}: kind must be one of {', '.join(KINDS)}")
        if entry["authority"] not in AUTHORITIES:
            raise ValueError(f"{key}: authority must be one of {', '.join(AUTHORITIES)}")
        if entry["authority"] == "worker":
            raise ValueError(f"{key}: a worker report cannot set a rule")
        for target in _strings(entry["scope"], f"{key} scope"):
            if target != "*":
                _paths([target.removesuffix("/")], "scope")
        for old in _strings(entry["supersedes"], f"{key} supersedes", optional=True):
            prior = seen.get(old)
            if prior is None:
                raise ValueError(f"{key} supersedes {old}, which is not an earlier entry")
            if prior["rule"] != entry["rule"]:
                raise ValueError(f"{key} and {old} are about different rules")
            if _RANK[entry["authority"]] < _RANK[prior["authority"]]:
                raise ValueError(f"{key}: {entry['authority']} cannot replace a {prior['authority']} entry")
        if entry["kind"] == "rescission" and not entry["supersedes"]:
            raise ValueError(f"{key}: a rescission must name what it withdraws")
        if entry["kind"] == "exception" and entry["supersedes"]:
            raise ValueError(f"{key}: an exception narrows a rule and supersedes nothing")
        if entry["kind"] == "exception":
            prior_book = dict(entries=list(seen.values()))
            for target in entry["scope"]:
                state = resolve(prior_book, entry["rule"], at=last, target=target)
                if state["status"] != "active":
                    raise ValueError(f"{key}: exception needs an active rule")
                parent = seen[state["entries"][0]]
                if _RANK[entry["authority"]] < _RANK[parent["authority"]]:
                    raise ValueError(f"{key}: insufficient authority for exception")
        seen[key] = entry
    return registry


def load(path: Path) -> dict:
    return validate(json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique_keys))


def covers(scope: list[str], target: str) -> bool:
    """'*' covers everything, 'dir/' covers files under it, else an exact match."""
    return any(item == "*" or item == target or (item.endswith("/") and target.startswith(item))
               for item in scope)


def resolve(registry: dict, rule: str, *, at: int, target: str = "*") -> dict:
    """The governing state of one rule for one target, as of boundary `at`."""
    live: dict[str, dict] = {}
    exceptions = {}
    for entry in registry["entries"]:
        if entry["seq"] > at:
            break
        if entry["rule"] != rule or not covers(entry["scope"], target):
            continue
        if entry["kind"] == "exception":
            if len(live) == 1:
                parent = next(iter(live.values()))
                if parent["kind"] != "rescission" and _RANK[entry["authority"]] >= _RANK[parent["authority"]]:
                    exceptions[entry["id"]] = parent["id"]
            continue
        replaced = [live.pop(old) for old in entry["supersedes"] if old in live]
        for old in entry["supersedes"]:
            exceptions.pop(old, None)
        if entry["kind"] != "rescission" or replaced:
            live[entry["id"]] = entry
    governing = list(live.values())
    if not governing:
        status = "missing"
    elif len(governing) > 1:
        status = "conflict"
    elif governing[0]["kind"] == "rescission":
        status = "rescinded"
    else:
        status = "active"
    return dict(rule=rule, at=at, target=target, status=status,
                entries=[e["id"] for e in governing],
                exceptions=[key for key, parent in exceptions.items() if status == "active" and parent in live])


def in_force(registry: dict, *, at: int, target: str = "*") -> list[dict]:
    """Resolve every rule recorded by boundary `at`."""
    rules = dict.fromkeys(e["rule"] for e in registry["entries"] if e["seq"] <= at)
    return [resolve(registry, rule, at=at, target=target) for rule in rules]


def governing(registry: dict) -> list[dict]:
    """Every entry in force anywhere, in order, including rules limited to some files."""
    if not registry["entries"]:
        return []
    at, ids = boundary(registry), set()
    for rule in dict.fromkeys(entry["rule"] for entry in registry["entries"]):
        scopes = {item for entry in registry["entries"] if entry["rule"] == rule for item in entry["scope"]}
        for target in {"*"} | {item + "_" if item.endswith("/") else item for item in scopes}:
            state = resolve(registry, rule, at=at, target=target)
            if state["status"] == "active":
                ids.update(state["entries"] + state["exceptions"])
    return [entry for entry in registry["entries"] if entry["id"] in ids]


def boundary(registry: dict) -> int:
    return registry["entries"][-1]["seq"]


def brief(registry: dict, *, at: int | None = None, target: str = "*", required=()) -> str:
    """The governing context handed to a worker or reviewer, with citations by ID."""
    at = boundary(registry) if at is None else at
    by_id = {e["id"]: e for e in registry["entries"]}
    lines = [f"Project: {registry['project']}",
             f"Registry {digest(registry['entries'])[:12]} as of entry {at}, target {target}."]
    for state in in_force(registry, at=at, target=target):
        status = state["status"]
        if status == "missing":
            continue
        for key in state["entries"] + state["exceptions"]:
            entry = by_id[key]
            label = "exception" if key in state["exceptions"] else status
            scope = ", ".join(entry["scope"])
            lines.append(f"[{key}] {label.upper()} ({entry['authority']}, scope {scope}): {entry['text']} "
                         f"Source: {entry['source']}")
        if status == "conflict":
            lines.append(f"  Unresolved: {' and '.join(state['entries'])} disagree. A human must decide.")
    for rule in required:
        if resolve(registry, rule, at=at, target=target)["status"] == "missing":
            lines.append(f"MISSING {rule}. Ask the lead for the original decision.")
    return "\n".join(lines) + "\n"


def append(path: Path, entry: dict) -> dict:
    """Add one entry. The existing entries are never rewritten."""
    registry = load(path)
    grown = validate(dict(registry, entries=registry["entries"] + [entry]))
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as out:
        json.dump(grown, out, indent=2, ensure_ascii=False)
        out.write("\n")
    Path(out.name).replace(path)
    return grown
