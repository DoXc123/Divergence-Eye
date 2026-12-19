"""Compact, deterministic view of the decisions that govern a review.

The register is derived from an approved plan snapshot with the existing
:mod:`eye.registry` resolver.  Nothing here invents a rule: every binding line
carries the ID of an approved entry and that entry's source pointer.  A view is
reproducible from the snapshot alone, which is what lets a reviewer ask about an
old handoff and get the rules that applied at that revision.

A legacy plan without a registry still gets a read-only starter view.  Its
entries point at exact fields of that revision, so they stay stable until the
next approved plan introduces canonical registry entries.
"""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import tempfile

from . import registry

FORMAT = 1
# Lower sorts first: an unresolved conflict is more important than a settled rule.
_SEVERITY = {"conflict": 0, "rescinded": 1, "missing": 2, "active": 3}


def _targets(targets):
    items = sorted(set(targets or ("*",)))
    if not items or any(not isinstance(item, str) or not item.strip() or not item.isprintable()
                        for item in items):
        raise ValueError("Use project-relative target paths")
    return items


def plan_targets(plan):
    """Every path the approved plan declares evidence for, in stable order."""
    from .mission_plan import evidence_paths

    paths = {path for step in plan["milestones"] for path in evidence_paths(step)}
    return sorted(paths) or ["*"]


def _entry(item, applies_to, *, exception_of=None, extra=None):
    result = dict(id=item["id"], seq=item["seq"], rule=item["rule"], kind=item["kind"],
                  text=item["text"], authority=item["authority"], source=item["source"],
                  scope=list(item["scope"]), applies_to=sorted(applies_to))
    if exception_of is not None:
        result["exception_of"] = exception_of
    if extra:
        result.update(extra)
    return result


def _aggregate(statuses):
    values = set(statuses.values())
    for status in ("conflict", "active", "rescinded"):
        if status in values:
            return status
    return "missing"


def project(records, *, at=None, targets=None, required=(), plan_hash=None):
    """Resolve every rule for every requested target and merge the results.

    An entry appears once even when several targets share it; ``applies_to``
    keeps the applicability explicit.  Status stays per target so a rule that
    covers one path and not another is never flattened into a false answer.
    """
    registry.validate(records)
    boundary = registry.boundary(records)
    at = boundary if at is None else at
    if type(at) is not int or at <= 0 or at > boundary:
        raise ValueError(f"Choose a registry boundary from 1 to {boundary}")
    targets = _targets(targets)
    by_id = {entry["id"]: entry for entry in records["entries"]}
    first_seq: dict[str, int] = {}
    for entry in records["entries"]:
        first_seq.setdefault(entry["rule"], entry["seq"])

    states: dict[str, dict[str, dict]] = {}
    for target in targets:
        for state in registry.in_force(records, at=at, target=target):
            states.setdefault(state["rule"], {})[target] = state

    rules = []
    for rule in sorted(states, key=lambda name: (first_seq[name], name)):
        per_target = states[rule]
        statuses = {target: per_target[target]["status"] for target in sorted(per_target)}
        entry_targets: dict[str, set[str]] = {}
        exception_targets: dict[str, set[str]] = {}
        exception_parent = {}
        for target, state in per_target.items():
            for key in state["entries"]:
                entry_targets.setdefault(key, set()).add(target)
            parent = state["entries"][0] if state["status"] == "active" and state["entries"] else None
            for key in state["exceptions"]:
                exception_targets.setdefault(key, set()).add(target)
                if parent:
                    exception_parent[key] = parent
        rules.append(dict(
            rule=rule, status=_aggregate(statuses), statuses=statuses,
            entries=[_entry(by_id[key], where) for key, where in
                     sorted(entry_targets.items(), key=lambda pair: by_id[pair[0]]["seq"])],
            exceptions=[_entry(by_id[key], where, exception_of=exception_parent.get(key))
                        for key, where in sorted(exception_targets.items(),
                                                 key=lambda pair: by_id[pair[0]]["seq"])],
            missing=sorted(target for target, status in statuses.items() if status == "missing")))

    conflicts = [dict(rule=item["rule"], target=target,
                      entries=sorted(by_id[key]["id"] for key in
                                     states[item["rule"]][target]["entries"]))
                 for item in rules for target, status in item["statuses"].items() if status == "conflict"]
    missing = [dict(rule=rule, target=target) for rule in required
               for target in targets
               if states.get(rule, {}).get(target, {}).get("status", "missing") == "missing"]
    return dict(
        format=FORMAT, legacy=False, project=records["project"], plan_hash=plan_hash,
        plan_version=None, registry_boundary=at,
        registry_digest=registry.digest(records["entries"]),
        targets=targets, rules=rules, conflicts=conflicts, missing=missing,
        entries=sum(len(item["entries"]) + len(item["exceptions"]) for item in rules))


def starter(plan, *, plan_hash=None, targets=None):
    """Read-only view of an already-approved legacy plan.

    References are field pointers inside this exact revision.  They are not
    canonical rule IDs, and the view says so, but they let an owner trace every
    line back to the plan they approved.
    """
    version = plan.get("version", 1)
    entries: list[dict] = []

    def add(rule, text, source, **extra):
        entries.append(dict(id=f"PLAN-{len(entries) + 1}", seq=len(entries) + 1, rule=rule,
                            kind="requirement", text=text, authority="human", source=source,
                            scope=["*"], **extra))

    add("vision", plan["vision"], f"plan v{version} vision")
    for index, text in enumerate(plan.get("constraints", [])):
        add("constraint", text, f"plan v{version} constraints[{index}]")
    for index, item in enumerate(plan.get("outcomes", [])):
        add("outcome", item["statement"], f"plan v{version} outcomes[{index}].statement",
            outcome=item["id"], checks=[], milestones=sorted(
                step["id"] for step in plan["milestones"] if item["id"] in step.get("outcomes", [])))
    for index, step in enumerate(plan["milestones"]):
        add("milestone", step["goal"], f"plan v{version} milestones[{index}].goal",
            milestone=step["id"], checks=list(step["checks"]), requires=list(step["requires"]))
    targets = _targets(targets or ["*"])
    by_rule: dict[str, list[dict]] = {}
    for item in entries:
        by_rule.setdefault(item["rule"], []).append(item)
    rules = [dict(rule=rule, status="active", statuses={target: "active" for target in targets},
                  entries=[dict(item, applies_to=list(targets)) for item in items],
                  exceptions=[], missing=[])
             for rule, items in by_rule.items()]
    return dict(format=FORMAT, legacy=True, project=plan.get("vision", "Project"),
                plan_hash=plan_hash, plan_version=version, registry_boundary=0,
                registry_digest=None, targets=targets, rules=rules,
                conflicts=[], missing=[], entries=len(entries))


def from_plan(plan, *, plan_hash=None, targets=None, at=None, required=()):
    """Use the registry when the snapshot has one, otherwise the legacy view."""
    if plan.get("registry"):
        return project(plan["registry"], at=at, targets=targets or plan_targets(plan),
                       required=required, plan_hash=plan_hash)
    return starter(plan, plan_hash=plan_hash, targets=targets)


def summary(view):
    """Small, serializable facts for a cockpit header."""
    return dict(format=view["format"], legacy=view["legacy"], boundary=view["registry_boundary"],
                digest=(view["registry_digest"] or "")[:12], rules=len(view["rules"]),
                entries=view["entries"], conflicts=len(view["conflicts"]),
                missing=len(view["missing"]), targets=len(view["targets"]))


def compare(archived, current, *, archived_hash, current_hash, at=None, targets=None):
    """Show the ruling at an old handoff beside the direction approved now."""
    if targets:
        targets = _targets(targets)
    else:
        targets = _targets(sorted(set(plan_targets(archived)) | set(plan_targets(current))))
    old = from_plan(archived, plan_hash=archived_hash, targets=targets, at=at)
    now = from_plan(current, plan_hash=current_hash, targets=targets)
    return dict(plan_hash=archived_hash, current_plan_hash=current_hash,
                at=old["registry_boundary"], active=archived_hash == current_hash,
                targets=targets,
                archived=dict(summary=summary(old), text=render(old)),
                current=dict(summary=summary(now), text=render(now)))


def _representative(scope):
    return "*" if scope == "*" else scope if not scope.endswith("/") else scope + "sample"


def plan_diff(before, after):
    """What a proposed registry changes, resolved at both boundaries.

    Registry entries are append-only, so an ordinary proposal only adds.  The
    affected list still compares resolved answers, which catches an amendment,
    a scoped exception or a rescission changing a path it never names.
    """
    if before is None and after is None:
        return None
    project = (after or before)["project"]
    before = before or dict(project=project, entries=[])
    after = after or dict(project=project, entries=[])
    old_ids = {item["id"] for item in before["entries"]}
    new_ids = {item["id"] for item in after["entries"]}
    added = [item for item in after["entries"] if item["id"] not in old_ids]
    removed = [item for item in before["entries"] if item["id"] not in new_ids]
    if not added and not removed:
        return None
    scopes = {_representative(scope) for records in (before, after)
               for item in records["entries"] for scope in item["scope"]}
    targets = sorted(scopes) or ["*"]
    at_old = before["entries"][-1]["seq"] if before["entries"] else 0
    at_new = after["entries"][-1]["seq"] if after["entries"] else 0

    def states(records, at):
        return {(state["rule"], target): state for target in targets
                for state in registry.in_force(records, at=at, target=target)}

    old, new = states(before, at_old), states(after, at_new)
    affected = []
    for rule, target in sorted(set(old) | set(new)):
        previous = old.get((rule, target), dict(status="missing", entries=[], exceptions=[]))
        current = new.get((rule, target), dict(status="missing", entries=[], exceptions=[]))
        if (previous["status"], previous["entries"], previous["exceptions"]) != (
                current["status"], current["entries"], current["exceptions"]):
            affected.append(dict(rule=rule, target=target, before=previous["status"],
                                 after=current["status"], entries=current["entries"],
                                 exceptions=current["exceptions"]))
    return dict(added=added, removed=removed, affected=affected, boundary=[at_old, at_new])


def _lines(view):
    """(sort key, rule block lines) in review priority order."""
    head = [f"Project: {view['project']}",
            (f"Legacy plan v{view['plan_version']} · read-only starter register · format {view['format']}"
             if view["legacy"] else
             f"Plan {view['plan_hash'][:12] if view['plan_hash'] else 'unapproved'} · "
             f"registry {view['registry_digest'][:12]} at entry {view['registry_boundary']} · format {view['format']}"),
            "Targets: " + ", ".join(view["targets"])]
    blocks = []
    for item in view["rules"]:
        if item["status"] == "missing" and not item["entries"] and not item["exceptions"]:
            continue
        lines = [f"{item['status'].upper()} {item['rule']}"]
        for entry in item["entries"]:
            lines.append(f"  [{entry['id']}] {entry['kind']} ({entry['authority']}; scope "
                         f"{', '.join(entry['scope'])}; applies {', '.join(entry['applies_to'])}): {entry['text']}")
            lines.append(f"      Source: {entry['source']}")
        for entry in item["exceptions"]:
            parent = f" of {entry['exception_of']}" if entry.get("exception_of") else ""
            lines.append(f"  [{entry['id']}] exception{parent} ({entry['authority']}; scope "
                         f"{', '.join(entry['scope'])}; applies {', '.join(entry['applies_to'])}): {entry['text']}")
            lines.append(f"      Source: {entry['source']}")
        for target, status in item["statuses"].items():
            if status == "conflict":
                names = ", ".join(sorted(entry["id"] for entry in item["entries"]))
                lines.append(f"  Unresolved at {target}: {names} disagree. A human must decide.")
        blocks.append(((_SEVERITY[item["status"]], item["entries"][0]["seq"] if item["entries"] else 10 ** 9,
                        item["rule"]), lines))
    for item in view["missing"]:
        blocks.append(((1, 10 ** 9, item["rule"]),
                       [f"MISSING {item['rule']} at {item['target']}. Ask the lead for the original decision."]))
    blocks.sort(key=lambda pair: pair[0])
    return head, [lines for _, lines in blocks]


def render(view):
    head, blocks = _lines(view)
    return "\n".join(head + [line for block in blocks for line in block]) + "\n"


def fit(view, budget):
    """Keep whole rule blocks, highest priority first, within ``budget`` bytes.

    When everything does not fit, the caller is told what was omitted and which
    target-scoped jobs would be smaller.  Callers must not treat a partial view
    as complete coverage.
    """
    if type(budget) is not int or budget <= 0:
        raise ValueError("Choose a positive byte budget")
    head, blocks = _lines(view)
    kept, omitted = list(head), []
    for lines in blocks:
        trial = "\n".join(kept + lines) + "\n"
        if len(trial.encode()) <= budget:
            kept.extend(lines)
        else:
            omitted.append(lines[0].split(" ", 1)[-1])
    text = "\n".join(kept) + "\n"
    complete = not omitted
    return dict(text=text, complete=complete, omitted=omitted,
                splits=[] if complete or len(view["targets"]) < 2 else list(view["targets"]),
                bytes=len(text.encode()))


def cache_key(plan_hash, scope, at, *, required=(), format=FORMAT):
    body = json.dumps(dict(format=format, plan_hash=plan_hash, at=at, scope=sorted(scope),
                           required=sorted(required)),
                      sort_keys=True, separators=(",", ":"))
    return sha256(body.encode()).hexdigest()


def read_cache(folder, key):
    """Return only a view that this format and key produced, never a stale one."""
    try:
        data = json.loads((Path(folder) / f"{key}.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if data.get("cache_key") != key or data.get("view", {}).get("format") != FORMAT:
        return None
    return data["view"]


def write_cache(folder, key, view):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=folder, delete=False) as out:
        json.dump(dict(cache_key=key, view=view), out, ensure_ascii=False, sort_keys=True)
        out.write("\n")
    Path(out.name).replace(folder / f"{key}.json")


def text_for(plan, *, plan_hash, targets=None, at=None, budget=None, cache=None,
             required=(), refresh=False):
    """Project, optionally reuse a cache, then render or fit to a byte budget."""
    if targets:
        targets = _targets(targets)
    else:
        targets = _targets(plan_targets(plan) if plan.get("registry") else ["*"])
    key = cache_key(plan_hash, targets, at, required=required)
    view = None if refresh or cache is None else read_cache(cache, key)
    if view is None:
        view = from_plan(plan, plan_hash=plan_hash, targets=targets, at=at, required=required)
        if cache is not None:
            write_cache(cache, key, view)
    return render(view) if budget is None else fit(view, budget)
