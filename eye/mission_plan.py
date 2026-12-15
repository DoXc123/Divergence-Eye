"""Plan intake for a local mission. Importing or drafting never runs a check."""
from copy import deepcopy
from graphlib import CycleError, TopologicalSorter
import json
from pathlib import Path
import re


_ID = re.compile(r"[a-z][a-z0-9_-]{0,47}")
_CHECK = re.compile(r"tests/test_[a-z0-9_]+\.py")
_PLAN = {"version", "vision", "constraints", "milestones"}
_STEP = {"id", "title", "owner", "goal", "requires", "files", "checks"}


def _fields(value, expected, label):
    if not isinstance(value, dict):
        raise ValueError(f"{label} must be an object")
    missing, extra = expected - value.keys(), value.keys() - expected
    if missing:
        raise ValueError(f"{label} needs {', '.join(sorted(missing))}")
    if extra:
        raise ValueError(f"{label} has unknown fields {', '.join(sorted(map(str, extra)))}")


def _text(value, label):
    if not isinstance(value, str) or not value.strip() or not value.isprintable():
        raise ValueError(f"{label} needs a nonempty line of text")
    return value


def _strings(items, label, *, optional=False):
    if not isinstance(items, list) or not (items or optional):
        raise ValueError(f"{label} needs a list" if optional else f"{label} needs at least one entry")
    for item in items:
        _text(item, label)
    if len(set(items)) != len(items):
        raise ValueError(f"{label} contains duplicates")
    return items


def _identifier(value):
    if not _ID.fullmatch(_text(value, "Milestone ID")):
        raise ValueError("Use a lowercase letter followed by up to 47 lowercase letters, digits, - or _")
    return value


def _paths(items, field):
    # Future deliverables may not exist yet. Verification checks the actual filesystem.
    for name in _strings(items, field):
        if field == "checks":
            if not _CHECK.fullmatch(name):
                raise ValueError("Checks must be tests/test_<lowercase_name>.py paths")
        elif (name != name.strip() or any(c in name for c in r'\:*?[]')
              or any(part in ("", ".", "..") or part.lower() == ".git" for part in name.split("/"))):
            raise ValueError("Use exact project-relative file paths with forward slashes")
    return items


def _dependencies(items, allowed):
    for name in _strings(items, "requires", optional=True):
        if name not in allowed:
            raise ValueError(f"Unknown prerequisite {name}")
    return items


def validate(plan):
    """Validate a complete roadmap without changing its order or dropping fields."""
    optional = {"policy", "registry"} & plan.keys() if isinstance(plan, dict) else set()
    _fields(plan, _PLAN | optional, "Plan")
    if "registry" in plan:
        from . import registry
        registry.validate(plan["registry"])
    if type(plan["version"]) is not int or plan["version"] < 1:
        raise ValueError("Plan version must be a positive integer")
    _text(plan["vision"], "Vision")
    _strings(plan["constraints"], "constraints", optional=True)
    steps = plan["milestones"]
    if not isinstance(steps, list) or not steps:
        raise ValueError("A plan needs at least one milestone")
    graph = {}
    for step in steps:
        _fields(step, _STEP, "Milestone")
        key = _identifier(step["id"])
        if key in graph:
            raise ValueError(f"Duplicate milestone {key}")
        for field in ("title", "owner", "goal"):
            _text(step[field], f"{key} {field}")
        for field in ("files", "checks"):
            _paths(step[field], field)
        graph[key] = step["requires"]
    if "policy" in plan:
        policy = plan["policy"]
        _fields(policy, {"pause_tasks", "review_microusd", "check_hashes"}, "Policy")
        _dependencies(policy["pause_tasks"], graph)
        if type(policy["review_microusd"]) is not int or policy["review_microusd"] < 0:
            raise ValueError("Set a nonnegative integer review limit in microdollars")
        hashes = policy["check_hashes"]
        declared = {path for step in steps for path in step["checks"]}
        if not isinstance(hashes, dict) or set(hashes) != declared or not all(
                isinstance(v, str) and re.fullmatch("[0-9a-f]{64}", v) for v in hashes.values()):
            raise ValueError("Pin each declared check with its SHA-256 digest")
        if policy["pause_tasks"] and "registry" not in plan:
            raise ValueError("A task pause requires a registry")
    for deps in graph.values():
        _dependencies(deps, graph)
    try:
        TopologicalSorter(graph).prepare()
    except CycleError as error:
        raise ValueError("Prerequisite cycle " + " → ".join(error.args[1])) from error
    return plan


def _unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON field {key}")
        result[key] = value
    return result


def read_plan(path: Path, records: Path | None = None):
    """Read an explicit plan version. Reject ambiguous fields before approval."""
    plan = validate(json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique_keys))
    if records is not None:
        from . import registry
        if "registry" in plan:
            raise ValueError("This plan already contains a registry")
        plan["registry"] = registry.load(records)
    return plan


def draft(answers: dict):
    """Build an independent proposal from structured interview answers."""
    if not isinstance(answers, dict):
        raise ValueError("Answers must be an object")
    return validate(deepcopy({"version": 1, **answers}))


def _ask(prompt, check=None):
    while True:
        try:
            value = input(prompt + " ").strip()
        except EOFError:
            raise ValueError("Interview ended before all answers were collected") from None
        try:
            return check(value) if check else _text(value, "Answer")
        except ValueError as error:
            print(error)


def _split(line):
    return [s.strip() for s in line.split(",")] if line else []


def interview(version=1, *, guided=False):
    """Guide the operator through a draft, with prerequisite choices from earlier steps."""
    print("Draft a roadmap. Only include trusted tests. Reviewing this draft runs nothing.")
    vision = _ask("Who is this for and what must they be able to do?")
    constraints = []
    if guided:
        for label in ("Out of scope", "Architecture limits", "Worker autonomy", "Pause and escalate when"):
            answer = _ask(f"{label}?")
            constraints.append(f"{label} — {answer}")
        if "remote" in " ".join(constraints).lower():
            constraints.append("Remote review — " + _ask("Which data may leave the project, and under what budget?"))
    while True:
        rule = _ask("What must the team preserve or avoid? Enter to finish.", str)
        if not rule:
            break
        if rule not in constraints:
            constraints.append(rule)
    steps = {}
    print("Enter milestones in dependency order. Separate multiple paths or IDs with commas.")
    while True:
        key = _ask("Milestone ID" if not steps else "Next milestone ID or Enter to finish",
                   lambda s: "" if steps and not s else _identifier(s))
        if not key:
            break
        if key in steps:
            print(f"Milestone {key} already exists. Choose another ID.")
            continue
        title = _ask("What is the short title?")
        owner = _ask("Which role owns this delivery?")
        goal = _ask("What observable result counts as success?")
        deps = []
        if steps:
            deps = _ask(f"Which earlier IDs must pass first ({', '.join(steps)})? Enter for none.",
                        lambda s: _dependencies(_split(s), steps))
        files = _ask("Which project files must exist at handoff?",
                     lambda s: _paths(_split(s), "files"))
        checks = _ask("Which tests/test_*.py files independently verify the result?",
                      lambda s: _paths(_split(s), "checks"))
        steps[key] = dict(id=key, title=title, owner=owner, goal=goal, requires=deps,
                          files=files, checks=checks)
    return draft(dict(version=version, vision=vision, constraints=constraints,
                      milestones=list(steps.values())))
