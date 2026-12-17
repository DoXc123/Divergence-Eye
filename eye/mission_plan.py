"""Plan intake for a local mission. Importing or drafting never runs a check."""
from copy import deepcopy
from graphlib import CycleError, TopologicalSorter
import json
from pathlib import Path
import re


_ID = re.compile(r"[a-z][a-z0-9_-]{0,47}")
_CHECK = re.compile(r"tests/test_[a-z0-9_]+\.py")
_PLAN = {"version", "vision", "constraints", "milestones"}
_OUTCOME = {"id", "statement", "success", "counterexample", "non_goals", "approver"}
_OUTCOME_OPTIONAL = {"journey", "visual"}
_STEP = {"id", "title", "owner", "goal", "requires", "files", "checks"}


def evidence_paths(step):
    return list(dict.fromkeys(step["files"] + step["checks"] + [
        path for command in step.get("commands", []) for path in command["inputs"]
    ]))


def _commands(commands):
    if not isinstance(commands, list) or not commands:
        raise ValueError("Commands need at least one entry")
    for command in commands:
        _fields(command, {"argv", "inputs"}, "Verification command")
        argv = command["argv"]
        if (not isinstance(argv, list) or not argv or not isinstance(argv[0], str) or not argv[0].strip()
                or any(not isinstance(arg, str) or arg and not arg.isprintable() for arg in argv)):
            raise ValueError("Use a nonempty argument vector for each verification command")
        _paths(command["inputs"], "command inputs")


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


def _identifier(value, label="Milestone ID"):
    if not _ID.fullmatch(_text(value, label)):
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


def outcomes(plan):
    """Validate owner outcomes and return their IDs. Absent outcomes stay optional."""
    if "outcomes" not in plan:
        return set()
    items = plan["outcomes"]
    if not isinstance(items, list) or not items:
        raise ValueError("Outcomes need at least one entry")
    seen = set()
    for item in items:
        optional = _OUTCOME_OPTIONAL & item.keys() if isinstance(item, dict) else set()
        _fields(item, _OUTCOME | optional, "Outcome")
        key = _identifier(item["id"], "Outcome ID")
        if key in seen:
            raise ValueError(f"Duplicate outcome {key}")
        seen.add(key)
        for field in ("statement", "success", "counterexample", "approver"):
            _text(item[field], f"{key} {field}")
        _strings(item["non_goals"], "non_goals", optional=True)
        if "journey" in item:
            _text(item["journey"], f"{key} journey")
        if "visual" in item:
            _paths([item["visual"]], "visual reference")
    return seen


def validate(plan):
    """Validate a complete roadmap without changing its order or dropping fields."""
    optional = {"policy", "registry", "outcomes"} & plan.keys() if isinstance(plan, dict) else set()
    _fields(plan, _PLAN | optional, "Plan")
    outcome_ids = outcomes(plan)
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
        optional = {"commands", "outcomes"} & step.keys() if isinstance(step, dict) else set()
        _fields(step, _STEP | optional, "Milestone")
        key = _identifier(step["id"])
        if key in graph:
            raise ValueError(f"Duplicate milestone {key}")
        for field in ("title", "owner", "goal"):
            _text(step[field], f"{key} {field}")
        _paths(step["files"], "files")
        if "commands" in step:
            _commands(step["commands"])
        if step["checks"] != [] or "commands" not in step:
            _paths(step["checks"], "checks")
        if "outcomes" in step:
            if not outcome_ids:
                raise ValueError("A milestone can link outcomes only when the plan declares them")
            for name in _strings(step["outcomes"], "outcomes", optional=True):
                if name not in outcome_ids:
                    raise ValueError(f"Unknown outcome {name}")
        graph[key] = step["requires"]
    if "policy" in plan:
        policy = plan["policy"]
        fields = {"pause_tasks", "review_microusd"}
        if isinstance(policy, dict) and "check_hashes" in policy:
            fields.add("check_hashes")
        if isinstance(policy, dict) and "workspace_check" in policy:
            fields.add("workspace_check")
        _fields(policy, fields, "Policy")
        _dependencies(policy["pause_tasks"], graph)
        if type(policy["review_microusd"]) is not int or policy["review_microusd"] < 0:
            raise ValueError("Set a nonnegative integer review limit in microdollars")
        if "workspace_check" in policy and type(policy["workspace_check"]) is not bool:
            raise ValueError("Set workspace_check to true or false")
        if "check_hashes" in policy:
            hashes = policy["check_hashes"]
            declared = {path for step in steps for path in step["checks"]}
            if not isinstance(hashes, dict) or set(hashes) != declared or not all(
                    isinstance(v, str) and re.fullmatch("[0-9a-f]{64}", v) for v in hashes.values()):
                raise ValueError("Pin each declared check with its SHA-256 digest")
        elif policy["pause_tasks"]:
            raise ValueError("Pin the acceptance checks before enabling task pauses")
        if policy["pause_tasks"] and "registry" not in plan:
            raise ValueError("A task pause requires a registry")
    for deps in graph.values():
        _dependencies(deps, graph)
    try:
        TopologicalSorter(graph).prepare()
    except CycleError as error:
        raise ValueError("Prerequisite cycle " + " → ".join(error.args[1])) from error
    return plan


def with_review_allowance(plan, micros):
    policy = {"pause_tasks": [], **plan.get("policy", {}), "review_microusd": micros}
    return validate(dict(plan, policy=policy))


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
    outcomes = []
    if guided:
        print("Describe the owner outcomes. Milestones can link to them by ID. Press Enter at the ID to finish.")
        while True:
            key = _ask("Outcome ID or Enter to finish",
                       lambda s: "" if not s else _identifier(s, "Outcome ID"))
            if not key:
                break
            if key in {item["id"] for item in outcomes}:
                print(f"Outcome {key} already exists. Choose another ID.")
                continue
            statement = _ask("What must the owner be able to do?")
            success = _ask("Give one observable success example.")
            counterexample = _ask("What is a plausible rejected alternative?")
            non_goals = _split(_ask("Non-goals, comma separated. Enter for none.", str))
            approver = _ask("Who approves this outcome?")
            journey = _ask("How can someone exercise it? Enter to skip.", str)
            visual = _ask("Optional visual reference path. Enter to skip.",
                          lambda s: "" if not s else _paths([s], "visual reference")[0])
            item = dict(id=key, statement=statement, success=success, counterexample=counterexample,
                        non_goals=non_goals, approver=approver)
            if journey:
                item["journey"] = journey
            if visual:
                item["visual"] = visual
            outcomes.append(item)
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
        links = []
        if outcomes:
            known = {item["id"] for item in outcomes}

            def link_outcomes(line):
                names = _split(line)
                unknown = sorted(set(names) - known)
                if unknown:
                    raise ValueError(f"Unknown outcome {', '.join(unknown)}")
                return names

            links = _ask(f"Which outcomes does this serve ({', '.join(item['id'] for item in outcomes)})? "
                         "Enter for none.", link_outcomes)
        step = dict(id=key, title=title, owner=owner, goal=goal, requires=deps,
                    files=files, checks=checks)
        if links:
            step["outcomes"] = links
        steps[key] = step
    result = dict(version=version, vision=vision, constraints=constraints, milestones=list(steps.values()))
    if outcomes:
        result["outcomes"] = outcomes
    return draft(result)
