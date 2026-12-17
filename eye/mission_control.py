"""Plan-bound steering and resource accounting. Events are the durable source of truth."""
from __future__ import annotations

from contextlib import contextmanager, closing
import json
from pathlib import Path
import sqlite3

from . import mission, register, registry
from .mission_plan import _text, evidence_paths


@contextmanager
def locked(session):
    with session.db:
        session.db.execute("BEGIN IMMEDIATE")
        yield session.plan()


def outcome_map(plan):
    return {item["id"]: item for item in plan.get("outcomes", [])}


def serving(plan):
    result = {}
    for step in plan["milestones"]:
        for name in step.get("outcomes", []):
            result.setdefault(name, set()).add(step["id"])
    return result


def changes(current, proposal, statuses):
    """Report removals explicitly even when a milestone itself disappears."""
    before = {m["id"]: m for m in current["milestones"]}
    after = {m["id"]: m for m in proposal["milestones"]}
    removed = sorted(before.keys() - after.keys())
    checks = {name: sorted(set(item["checks"]) - set(after.get(name, {}).get("checks", [])))
              for name, item in before.items()}
    commands = {name: [command for command in item.get("commands", [])
                       if command not in after.get(name, {}).get("commands", [])]
                for name, item in before.items()}
    changed = sorted(name for name in before.keys() & after.keys() if before[name] != after[name])
    before_outcomes, after_outcomes = outcome_map(current), outcome_map(proposal)
    changed_outcomes = {
        name: {field: [before_outcomes[name].get(field), after_outcomes[name].get(field)]
               for field in sorted(before_outcomes[name].keys() | after_outcomes[name].keys())
               if before_outcomes[name].get(field) != after_outcomes[name].get(field)}
        for name in sorted(before_outcomes.keys() & after_outcomes.keys())
        if before_outcomes[name] != after_outcomes[name]}
    before_serving, after_serving = serving(current), serving(proposal)
    affected = {}
    for name in sorted(before_outcomes.keys() | after_outcomes.keys()):
        reasons = []
        if name in changed_outcomes:
            reasons.append("definition changed")
        if before_serving.get(name, set()) != after_serving.get(name, set()):
            reasons.append("milestones changed")
        if touched := sorted(before_serving.get(name, set()) & after_serving.get(name, set()) & set(changed)):
            reasons.append("changed milestone " + ", ".join(touched))
        if reasons:
            affected[name] = reasons
    before_requires = {item["id"]: list(item["requires"]) for item in current["milestones"]}
    after_requires = {item["id"]: list(item["requires"]) for item in proposal["milestones"]}
    changed_dependencies = {name: [before_requires[name], after_requires[name]]
                            for name in sorted(before_requires.keys() & after_requires.keys())
                            if before_requires[name] != after_requires[name]}
    registry_delta = register.plan_diff(current.get("registry"), proposal.get("registry"))
    return dict(version=[current["version"], proposal["version"]],
                added=sorted(after.keys() - before.keys()), removed=removed,
                unfinished=[name for name in removed if statuses[name] != "verified"],
                changed=changed,
                removed_checks={k: v for k, v in checks.items() if v},
                **({"removed_commands": {k: v for k, v in commands.items() if v}}
                   if any(commands.values()) else {}),
                **({"registry": registry_delta} if registry_delta else {}),
                changed_dependencies=changed_dependencies,
                added_constraints=sorted(set(proposal["constraints"]) - set(current["constraints"])),
                removed_constraints=sorted(set(current["constraints"]) - set(proposal["constraints"])),
                added_outcomes=sorted(after_outcomes.keys() - before_outcomes.keys()),
                removed_outcomes=sorted(before_outcomes.keys() - after_outcomes.keys()),
                changed_outcomes=changed_outcomes, affected_journeys=affected,
                vision=[current["vision"], proposal["vision"]],
                previous_policy=current.get("policy", {}), proposed_policy=proposal.get("policy", {}))


def render_changes(delta):
    """Short owner-facing text. Every line comes from the plan objects, never a model summary."""
    lines = []
    if delta["version"][0] != delta["version"][1]:
        lines.append(f"Plan version {delta['version'][0]} → {delta['version'][1]}")
    if delta["vision"][0] != delta["vision"][1]:
        lines.append(f"Vision changed: {delta['vision'][0]!r} → {delta['vision'][1]!r}")
    for label, key in (("Added milestones", "added"), ("Removed milestones", "removed"),
                       ("Changed milestones", "changed")):
        if delta[key]:
            lines.append(f"{label}: {', '.join(delta[key])}")
    if delta["unfinished"]:
        lines.append("Removed unfinished work: " + ", ".join(delta["unfinished"]))
    for name, paths in delta["removed_checks"].items():
        lines.append(f"Removed checks from {name}: {', '.join(paths)}")
    for name, commands in delta.get("removed_commands", {}).items():
        lines.append(f"Removed commands from {name}: {len(commands)}")
    for label, key in (("Added constraints", "added_constraints"),
                       ("Removed constraints", "removed_constraints"),
                       ("Added outcomes", "added_outcomes"), ("Removed outcomes", "removed_outcomes")):
        if delta[key]:
            lines.append(f"{label}: {', '.join(delta[key])}")
    for name, fields in delta["changed_outcomes"].items():
        lines.append(f"Changed outcome {name}: {', '.join(fields)}")
    for name, (before, after) in delta.get("changed_dependencies", {}).items():
        lines.append(f"Changed dependencies {name}: {', '.join(before) or 'none'} → {', '.join(after) or 'none'}")
    for name, reasons in delta["affected_journeys"].items():
        lines.append(f"Affected journey {name}: {'; '.join(reasons)}")
    if delta.get("registry"):
        registry_delta = delta["registry"]
        for item in registry_delta["added"]:
            supersedes = f"; supersedes {', '.join(item['supersedes'])}" if item["supersedes"] else ""
            lines.append(f"Added rule {item['id']} ({item['kind']}, {item['authority']}{supersedes}): {item['text']}")
        for item in registry_delta["removed"]:
            lines.append(f"Removed rule {item['id']}: {item['text']}")
        for item in registry_delta["affected"]:
            lines.append(f"Registry effect {item['rule']} at {item['target']}: "
                         f"{item['before']} → {item['after']} ({', '.join(item['entries']) or 'none'})")
    if delta["previous_policy"] != delta["proposed_policy"]:
        lines.append("Policy changed: "
                     + ", ".join(sorted(delta["previous_policy"].keys() | delta["proposed_policy"].keys())))
    return lines or ["No plan changes."]


def diff(session, proposal):
    current = session.plan()
    state, _ = session._evaluate()
    delta = changes(current, proposal, {m["id"]: m["status"] for m in state["milestones"]})
    delta["retiring_advisories"] = state["objections"]
    return delta


def lookup(session, seq):
    row = session.db.execute("SELECT * FROM events WHERE seq=?", (seq,)).fetchone()
    return dict(row) if row else dict(seq=seq, kind="missing", message="Original event unavailable")


def issues(session, version):
    """Replay only the advisory index, regardless of the visible event window."""
    records = {}
    for row in session.db.execute(
            "SELECT * FROM events WHERE version=? AND kind IN ('advisory','response') ORDER BY seq", (version,)):
        data = json.loads(row["message"])
        if row["kind"] == "advisory":
            records[row["seq"]] = dict(data, id=row["seq"], task=row["task"], state="pending")
        elif data["id"] in records:
            records[data["id"]].update(data, since=row["seq"])
    return records


CLOSED = ("withdrawn", "rejected", "resolved")


def pending(session, version):
    return [item for item in issues(session, version).values() if item["state"] not in CLOSED]


def advise(session, name, rule_id, evidence, remedy, level=3):
    """No advisory can edit a plan. Higher levels are requests to a decision owner."""
    _text(remedy, "Remedy")
    if type(level) is not int or not 0 <= level <= 6:
        raise ValueError("Choose authority level 0 to 6")
    with locked(session) as plan:
        item = mission.task(plan, name)
        records = plan.get("registry")
        if not records:
            raise ValueError("Approve a registry first")
        paths = evidence_paths(item)
        states = (s for path in paths for s in registry.in_force(
            records, at=registry.boundary(records), target=path))
        if not any(s["status"] == "active" and rule_id in s["entries"] + s["exceptions"] for s in states):
            raise ValueError("Cite an active rule for this assignment")
        event = lookup(session, evidence)
        if event.get("version") != plan["version"] or event.get("task") != name:
            raise ValueError("Cite an original event from this task and revision")
        if level == 4 and name not in plan.get("policy", {}).get("pause_tasks", []):
            raise ValueError("The plan does not authorize pausing this task")
        owner = "human" if level == 6 else "architect" if level == 5 else "lead"
        for previous in pending(session, plan["version"]):
            if (previous["task"], previous["rule"], previous["evidence"], previous["level"]) == (
                    name, rule_id, evidence, level):
                return previous["id"]
        _, proofs = session._evaluate()
        data = dict(plan=mission.digest(plan), rule=rule_id, evidence=evidence, remedy=remedy,
                    level=level, owner=owner, fingerprint=proofs[name]["fingerprint"])
        return session.event(plan["version"], "advisory", mission.canonical(data), name, "Supervisor")


def respond(session, number, action, actor, note):
    _text(note, "Decision or counterevidence")
    with locked(session) as plan:
        issue = issues(session, plan["version"]).get(number)
        if not issue or issue["state"] in CLOSED:
            raise ValueError("No current open advisory with this ID")
        name, level, owner = issue["task"], issue["level"], issue["owner"]
        if level <= 4 and issue["state"] == "pending" and action in ("accept", "resolve"):
            raise ValueError("A worker advisory requires delivery before acceptance or resolution")
        state, proofs = session._evaluate()
        if action == "deliver":
            if actor != owner or issue["state"] != "pending" or level > 4:
                raise ValueError("Delivery requires the designated lead and a pending level 0–4 advisory")
            if (proofs[name]["fingerprint"] != issue["fingerprint"]
                    or lookup(session, issue["evidence"])["kind"] == "missing"):
                status, note = "withdrawn", "Source evidence changed before delivery. Review again."
            else:
                status = "paused" if level == 4 else "delivered"
        elif action == "challenge":
            if (actor != mission.task(plan, name)["owner"] or level > 4
                    or issue["state"] not in ("delivered", "paused")):
                raise ValueError("Only the assigned worker may challenge this advisory")
            status, owner = "disputed", "architect"
        elif action in ("reject", "withdraw", "accept"):
            if actor != owner:
                raise ValueError(f"Decision requires {owner}")
            status = {"reject": "rejected", "withdraw": "withdrawn", "accept": "accepted"}[action]
            if status == "accepted" and level >= 5:
                status = "awaiting-revision"
        elif action == "resolve":
            if actor != owner or level >= 5:
                raise ValueError("Resolve policy changes by approving a new revision")
            passed = session.db.execute("SELECT MAX(seq) FROM receipts WHERE version=? AND task=? AND passed=1",
                                        (plan["version"], name)).fetchone()[0]
            if (mission.task(state, name)["status"] != "verified" or
                    (passed or 0) <= issue.get("since", number)):
                raise ValueError("Run a fresh independent check before resolving")
            status = "resolved"
        else:
            raise ValueError("Unknown response")
        data = dict(id=number, state=status, owner=owner, note=note)
        session.event(plan["version"], "response", mission.canonical(data), name, actor)
        return data


def context(session, limit):
    """Bound the recent tail. A cutoff must never silently discard open obligations."""
    state = session.snapshot()
    result = dict(plan=state["plan_hash"], version=state["version"], vision=state["vision"],
                  constraints=state["constraints"], through=state["events"][-1]["seq"],
                  open=[dict(id=m["id"], owner=m["owner"], status=m["status"], reason=m["reason"])
                        for m in state["milestones"] if m["status"] != "verified"],
                  objections=state.get("objections", []), recent=[])
    plan = session.plan()
    if mission.digest(plan) != state["plan_hash"]:
        raise ValueError("Plan changed while preparing context. Retry")
    records = plan.get("registry")
    if records:
        targets = sorted({p for item in state["milestones"] if item["status"] != "verified"
                          for p in evidence_paths(item)}) or ["*"]
        view = register.project(records, targets=targets, plan_hash=state["plan_hash"])
        seen = set()
        result["rules"] = [entry for item in view["rules"]
                           for entry in item["entries"] + item["exceptions"]
                           if not (entry["id"] in seen or seen.add(entry["id"]))]
        result["register"] = register.summary(view) | dict(
            conflicts=view["conflicts"], missing=view["missing"])
    if len(mission.canonical(result).encode()) > limit:
        raise ValueError("Open obligations exceed this budget. Increase --bytes before continuing")
    for event in reversed(state["events"]):
        result["recent"].insert(0, event)
        if len(mission.canonical(result).encode()) > limit:
            result["recent"].pop(0)
            break
    return result


def accounting(session, plan):
    """Reserve before sending. A lost response retains its full reservation."""
    charges = {}
    overrun = 0
    for row in session.db.execute(
            "SELECT seq,kind,message FROM events WHERE version=? AND kind IN ('reserve','usage') ORDER BY seq",
            (plan["version"],)):
        data = json.loads(row["message"])
        key = data.get("reservation", row["seq"])
        if row["kind"] == "usage":
            # A settled provider charge has already occurred. Keep the actual amount,
            # including any excess over its reservation, and stop further spending.
            overrun += max(0, data["micros"] - charges[key])
        charges[key] = data["micros"]
    limit = plan.get("policy", {}).get("review_microusd", 0)
    committed = sum(charges.values())
    return dict(limit=limit, committed=committed, overrun=overrun,
                remaining=0 if overrun else max(0, limit - committed))


def reserve(session, plan_hash, amount, packet, *, job=None):
    with locked(session) as plan:
        if mission.digest(plan) != plan_hash:
            raise ValueError("Plan changed before review")
        if type(amount) is not int or amount <= 0 or accounting(session, plan)["remaining"] < amount:
            raise ValueError("Remote review disabled or budget exhausted. Local checks remain available")
        data = dict(micros=amount, packet=packet)
        if job is not None:
            data["job"] = job
        return session.event(plan["version"], "reserve", mission.canonical(data),
                             source="Review scheduler")


def unsettled(session):
    return [dict(id=row["seq"], version=row["version"], at=row["at"], **json.loads(row["message"]))
            for row in session.db.execute("""
                SELECT seq, version, at, message FROM events WHERE kind='reserve' AND seq NOT IN (
                    SELECT json_extract(message,'$.reservation') FROM events WHERE kind='usage'
                ) ORDER BY seq
            """)]


def settle(session, number, amount, tokens, seconds, *, note=None):
    with locked(session):
        row = lookup(session, number)
        if row["kind"] != "reserve" or type(amount) is not int or amount < 0:
            raise ValueError("Missing review reservation")
        if session.db.execute("SELECT 1 FROM events WHERE kind='usage' AND json_extract(message,'$.reservation')=?",
                              (number,)).fetchone():
            raise ValueError("Already settled")
        data = dict(reservation=number, micros=amount, tokens=tokens, seconds=seconds)
        if note is not None:
            data["note"] = _text(note, "Provider billing reference")
        return session.event(row["version"], "usage", mission.canonical(data),
                             source="Review scheduler" if note is None else "Operator reconciliation")


def capture_claim(session, name, path, source, agent, claim, plan_hash):
    """Compare a scoped claim with captured write hooks, retaining gaps and explicit corrections."""
    from .watch_evidence import edit_state, target
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        events = [(seq, json.loads(payload)) for seq, payload in db.execute(
            "SELECT seq,payload FROM events WHERE session=? ORDER BY seq", (source,))]
    with locked(session) as plan:
        item = mission.task(plan, name)
        if mission.digest(plan) != plan_hash or agent != item["owner"]:
            raise ValueError("Stale assignment or wrong owner")
        writes = []
        gap = not events
        for seq, event in events:
            if event["event"] == "CaptureGap":
                gap = True
            if event.get("agent") != agent or event["event"] != "PostToolUse":
                continue
            state = edit_state(event)
            if state in (None, "attempted", "failed"):
                continue
            name_in_workspace = target(event, session.root)
            if not name_in_workspace or state == "incomplete":
                gap = True
                continue
            if name_in_workspace in evidence_paths(item):
                writes.append(dict(seq=seq, path=name_in_workspace, hash=mission.digest(event)))
        status = "uncertain" if gap or not writes else "contradiction" if claim == "no-edits" else "consistent"
        if claim == "correction":
            prior = session.db.execute("SELECT message FROM events WHERE version=? AND task=? AND kind='capture' "
                                       "ORDER BY seq DESC LIMIT 1", (plan["version"], name)).fetchone()
            original = json.loads(prior[0]) if prior else {}
            if original.get("status") != "contradiction" or original["journal"] != source or original["writes"] != writes:
                raise ValueError("No matching contradiction to correct")
            status = "uncertain" if gap else "corrected"
        result = dict(status=status, claim=claim, writes=writes, journal=source, gap=gap, owner=agent)
        session.event(plan["version"], "capture", mission.canonical(result), name, "Local capture")
        return result


def outcomes(session):
    """Separate finding, delivery, response and verification for each current assignment."""
    with locked(session) as plan:
        state, _ = session._evaluate()
        work = {m["id"]: dict(status=m["status"], detections=0, deliveries=0, challenges=0,
                              submissions=0, checks=0, failures=0, verified_at=None)
                for m in state["milestones"]}
        for row in session.db.execute("SELECT * FROM events WHERE version=? ORDER BY seq", (plan["version"],)):
            if row["task"] not in work:
                continue
            item, kind = work[row["task"]], row["kind"]
            if kind == "advisory":
                item["detections"] += 1
            if kind == "response":
                action = json.loads(row["message"])["state"]
                item["deliveries"] += int(action in ("delivered", "paused"))
                item["challenges"] += int(action == "disputed")
            if kind == "submission":
                item["submissions"] += 1
            if kind in ("verified", "failed"):
                item["checks"] += 1
                item["failures"] += int(kind == "failed")
                if kind == "verified":
                    item["verified_at"] = row["at"]
        return dict(plan=state["plan_hash"], tasks=work, budget=accounting(session, plan),
                    open_advisories=pending(session, plan["version"]))


def arguments(sub):
    cmd = sub.add_parser("advise", help="propose a scoped action against an approved rule")
    cmd.add_argument("task")
    cmd.add_argument("--rule", required=True)
    cmd.add_argument("--event", required=True, type=int)
    cmd.add_argument("--level", type=int, default=3)
    cmd.add_argument("--remedy", required=True)
    cmd = sub.add_parser("respond", help="deliver, dispute or decide an advisory")
    cmd.add_argument("number", type=int)
    cmd.add_argument("decision", choices=("deliver", "challenge", "reject", "withdraw", "accept", "resolve"))
    cmd.add_argument("--actor", required=True)
    cmd.add_argument("--note", required=True)
    cmd = sub.add_parser("context", help="bounded recent events and every open task and advisory")
    cmd.add_argument("--bytes", type=int, default=32000)
    cmd = sub.add_parser("event", help="recover an original event across checkpoints")
    cmd.add_argument("number", type=int)
    cmd = sub.add_parser("capture", help="compare a claim with a local watcher journal")
    cmd.add_argument("task")
    cmd.add_argument("claim", choices=("no-edits", "edited", "correction"))
    cmd.add_argument("--db", type=Path, required=True)
    cmd.add_argument("--session", required=True)
    cmd.add_argument("--agent", required=True)
    cmd.add_argument("--hash", required=True)
    sub.add_parser("outcomes", help="summarize delivery, responses, costs and independent results")
    sub.add_parser("review-reservations", help="list review reservations awaiting provider usage")
    cmd = sub.add_parser("reconcile-review", help="record a confirmed charge for a review reservation")
    cmd.add_argument("number", type=int)
    cmd.add_argument("--microusd", type=int, required=True)
    cmd.add_argument("--note", required=True, help="reference for the confirmed provider charge")


def execute(session, args):
    if args.action == "advise":
        result = dict(advisory=advise(session, args.task, args.rule, args.event, args.remedy, args.level))
    elif args.action == "respond":
        result = respond(session, args.number, args.decision, args.actor, args.note)
    elif args.action == "context":
        result = context(session, args.bytes)
    elif args.action == "event":
        result = lookup(session, args.number)
    elif args.action == "capture":
        result = capture_claim(session, args.task, args.db, args.session, args.agent, args.claim, args.hash)
    elif args.action == "outcomes":
        result = outcomes(session)
    elif args.action == "review-reservations":
        result = dict(unsettled=unsettled(session))
    elif args.action == "reconcile-review":
        result = dict(usage=settle(session, args.number, args.microusd, None, None, note=args.note))
    else:
        return False
    print(mission.canonical(result))
    return True
