"""Bind a review finding to an owner repair request and its evidence.

A repair is an append-only sequence of mission events, not a mutable note:

    request -> delivery attempt -> acknowledgement -> fresh check -> resolution

Delivery and acknowledgement are separate because a client can accept a message
without an agent ever acting on it.  Resolution is refused until a check newer
than the request passes on the files as they are now and the cited obligation
still resolves. Only a withdrawn rule closes a repair without a check. A missing
or conflicting rule goes back to the owner.
"""
from __future__ import annotations

import json
from pathlib import Path

from . import mission, project_files, registry
from .mission_plan import evidence_paths


CHANNELS = ("native", "manual")
OPEN = ("requested", "delivered", "acknowledged", "checked", "check-failed")


def _text(value, label):
    if not isinstance(value, str) or not value.strip() or not value.isprintable():
        raise ValueError(f"{label} needs a nonempty line of text")
    return value


def _emit(session, version, data, task=""):
    """Append one repair event in its own committed transaction."""
    with session.db:
        return session.event(version, "repair", mission.canonical(data), task, "Repair workflow")


def _finding_rows(root):
    path = Path(root) / ".eye/supervision.json"
    try:
        saved = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    rows = saved.get("findings", []) if isinstance(saved, dict) else []
    return [row for row in rows if isinstance(row, dict)]


def finding(root, ident):
    return next((row for row in reversed(_finding_rows(root)) if row.get("id") == ident), None)


def findings(root):
    return _finding_rows(root)


def _current(root, row):
    """A finding is current only while its guard still matches the checkout."""
    if not row or not row.get("guard"):
        return False
    snapshot = project_files.snapshot(Path(root), {})
    return all(path in snapshot and project_files.identity(snapshot[path]) == expected
               for path, expected in row["guard"].items())


def governing(plan, key, path):
    """The registry rule, plan obligation or policy a finding citation names."""
    records = plan.get("registry")
    if not records:
        return dict(rule=key, status="legacy", entries=[], exceptions=[])
    by_id = {item["id"]: item for item in records["entries"]}
    if key in by_id:
        return registry.resolve(records, by_id[key]["rule"], at=registry.boundary(records), target=path)
    if any(item["rule"] == key for item in records["entries"]):
        return registry.resolve(records, key, at=registry.boundary(records), target=path)
    from . import project_review

    if key in project_review.obligations(plan):
        return dict(rule=key, status="active", entries=[], exceptions=[])
    if key == "Protected path":
        return dict(rule=key, status="policy", entries=[], exceptions=[])
    return dict(rule=key, status="missing", entries=[], exceptions=[])


def make_brief(plan, row, *, recipient=None):
    """The smallest brief that lets a worker reproduce and repair the finding."""
    path, rule = row["path"], row["rule"]
    records = plan.get("registry")
    state = governing(plan, rule, path)
    texts, sources = [], []
    if records:
        by_id = {item["id"]: item for item in records["entries"]}
        for key in state["entries"] + state["exceptions"]:
            item = by_id[key]
            texts.append(item["text"])
            sources.append(dict(id=key, source=item["source"], kind=item["kind"]))
    milestones = [step for step in plan["milestones"] if path in evidence_paths(step)]
    checks = sorted({check for step in milestones for check in step["checks"]})
    paths = sorted({name for step in milestones for name in evidence_paths(step)}) or [path]
    from . import project_review

    obligations = project_review.obligations(plan)
    if rule in obligations:
        expected = obligations[rule]
    else:
        expected = "\n".join(texts) or "\n".join(step["goal"] for step in milestones) or plan["vision"]
    return dict(
        finding=row["id"], rule=rule, path=path, candidate=row.get("receipt", {}).get("candidate"),
        expected=expected, observed=row.get("message", ""), quote=row.get("quote", ""),
        paths=paths, check_files=checks, milestones=[step["id"] for step in milestones],
        recipient=_text(recipient, "Recipient") if recipient else
        (milestones[0]["owner"] if milestones else "lead"),
        rule_status=state["status"], rule_entries=state["entries"],
        rule_exceptions=state["exceptions"], sources=sources,
        source_events=sorted(event.get("id") for event in row.get("events", []) if event.get("id") is not None),
    )


def replan_seed(session, ident):
    """Bind a Replan interview to the finding, its original rule and the rule now."""
    row = finding(session.root, ident)
    if not row:
        raise ValueError(f"Unknown finding {ident}")
    plan = session.plan()
    current = mission.digest(plan)
    original = plan if row.get("revision") == current else session.plan_by_hash(row["revision"])
    old, now = make_brief(original, row), make_brief(plan, row)
    return dict(finding=row["id"], rule=row["rule"], path=row["path"],
                observed=row.get("message", ""), quote=row.get("quote", ""),
                original_revision=row.get("revision"), current_revision=current,
                original_expected=old["expected"], current_expected=now["expected"],
                paths=old["paths"], checks=old["check_files"], milestones=old["milestones"],
                sources=old["sources"], rule_status=old["rule_status"])


def _events(session):
    return session.db.execute(
        "SELECT seq,version,at,task,message FROM events WHERE kind='repair' ORDER BY seq")


def records(session):
    """Replay repair events into one record per request. Persisted, never guessed."""
    result = {}
    for row in _events(session):
        try:
            data = json.loads(row["message"])
        except ValueError:
            continue
        rid, action = data.get("repair"), data.get("action")
        if not rid or not action:
            continue
        item = result.setdefault(rid, dict(id=rid, state="requested", deliveries=[],
                                          acknowledgements=[], checks=[], decisions=[], history=[]))
        item["history"].append(dict(action=action, seq=row["seq"], at=row["at"], version=row["version"]))
        if action == "request":
            item.update(data["request"])
            item.update(request_seq=row["seq"], request_version=row["version"], requested_at=row["at"],
                       state="requested")
        elif action == "deliver":
            item["deliveries"].append(dict(channel=data["channel"], actor=data["actor"],
                                           reference=data.get("reference", ""), seq=row["seq"], at=row["at"]))
            if item["state"] != "acknowledged":
                item["state"] = "delivered"
        elif action == "acknowledge":
            item["acknowledgements"].append(dict(actor=data["actor"], note=data.get("note", ""),
                                                 seq=row["seq"], at=row["at"]))
            item["state"] = "acknowledged"
        elif action == "check":
            item["checks"].append(dict(data["check"], seq=row["seq"], at=row["at"]))
            item["state"] = "checked" if data["check"]["passed"] else "check-failed"
        elif action == "resolve":
            item["resolution"] = data["resolution"]
            item["state"] = "resolved"
        elif action in ("defer", "dispute"):
            item["decisions"].append(dict(action=action, actor=data["actor"], note=data.get("note", ""),
                                          counterevidence=data.get("counterevidence", ""),
                                          seq=row["seq"], at=row["at"]))
            item["state"] = "deferred" if action == "defer" else "disputed"
        elif action == "reopen":
            item.pop("resolution", None)
            item["state"] = "requested"
    return result


def record(session, rid):
    item = records(session).get(rid)
    if not item:
        raise ValueError(f"Unknown repair {rid}")
    return item


def _check_current(session, item, check):
    """A passing check counts only while its plan and files are unchanged."""
    if not check or check.get("revision") != mission.digest(session.plan()):
        return False
    names = item.get("milestones") or []
    state, proofs = session._evaluate()
    verified = {step["id"] for step in state["milestones"] if step["status"] == "verified"}
    if not names or not verified.issuperset(names):
        return False
    return check.get("candidate") == mission.digest({name: proofs[name]["fingerprint"] for name in names})


def status(session, rid, *, monitor=None):
    """Re-evaluate the brief's revision, rule, finding and fresh check now."""
    item = record(session, rid)
    plan = session.plan()
    current = mission.digest(plan)
    stale = item.get("revision") != current
    obligation = (governing(plan, item["rule"], item["path"]) if item.get("rule")
                  else dict(status="legacy", entries=[], exceptions=[]))
    row = finding(session.root, item.get("finding")) if item.get("finding") else None
    present = bool(row and row.get("revision") == current and _current(session.root, row))
    fresh = [check for check in item["checks"] if check["seq"] > item.get("request_seq", 0)]
    latest = fresh[-1] if fresh else None
    gone = obligation["status"] == "rescinded"
    unresolved = obligation["status"] in ("missing", "conflict")
    checked = bool(latest and latest["passed"])
    check_current = _check_current(session, item, latest) if checked else False
    resolvable = not stale and not unresolved and (gone or (checked and check_current and not present))
    reasons = []
    if stale:
        reasons.append("The active plan revision changed. Request a new brief")
    if not latest:
        reasons.append("No check has run since the request")
    elif not latest["passed"]:
        reasons.append("The freshest check failed")
    elif not check_current:
        reasons.append("Files or prerequisites changed since the last check. Recheck before closing")
    if unresolved:
        reasons.append("The cited rule is missing or in conflict. Reconcile it with the owner before closing")
    if present and not gone:
        reasons.append("The cited finding is still active on this candidate")
    state = item["state"]
    if state == "resolved" and not gone and not stale and not (latest and check_current):
        state = "recheck-needed"
        reasons.append("The files changed after this repair was closed. Recheck it")
    closed = dict(item, state=state)
    return dict(closed, stale=stale, obligation=obligation, finding_present=present,
                latest_check=latest, resolvable=resolvable, reasons=reasons,
                brief=render(closed))


def statuses(session, *, monitor=None, limit=None):
    items = list(records(session).values())
    if limit:
        items = items[-limit:]
    return [status(session, item["id"], monitor=monitor) for item in items]


def _evidence(row):
    # Match the published finding, excluding the checkout guard kept on the host.
    return mission.digest(dict({k: v for k, v in row.items() if k != "guard"}, status="Active"))


def pending(session, *, run=None, dismissed=()):
    """The oldest current request still waiting for a native delivery."""
    current = mission.digest(session.plan())
    for item in records(session).values():
        if item["state"] != "requested" or item.get("revision") != current:
            continue
        if item.get("requested_run"):
            row = finding(session.root, item["finding"])
            if (item["requested_run"] != run or item["finding"] in dismissed or not _current(session.root, row)
                    or item["requested_evidence"] != _evidence(row)):
                continue
        return item
    return None


def request(session, ident, *, recipient=None, requested_run=None, evidence=None):
    plan = session.plan()
    revision = mission.digest(plan)
    row = finding(session.root, ident)
    if not row:
        raise ValueError(f"Unknown finding {ident}")
    if row.get("revision") != revision:
        raise ValueError("This finding belongs to an older revision. Run a fresh review first")
    if not _current(session.root, row):
        raise ValueError("This finding is stale. Run a fresh review before requesting repair")
    if requested_run and evidence != _evidence(row):
        raise ValueError("The published finding has changed")
    brief = make_brief(plan, row, recipient=recipient)
    identity = dict(finding=brief["finding"], revision=revision, candidate=brief["candidate"],
                    recipient=brief["recipient"], expected=brief["expected"])
    if requested_run:
        identity.update(run=requested_run, evidence=evidence)
    rid = "R-" + mission.digest(identity)[:12]
    existing = records(session).get(rid)
    if existing:
        return status(session, rid)
    data = dict(action="request", repair=rid,
                request=dict(brief, revision=revision, plan_version=plan["version"],
                             requested_by="owner"))
    if requested_run:
        data["request"].update(requested_by="paired device", requested_run=requested_run,
                               requested_evidence=evidence)
    _emit(session, plan["version"], data, brief["milestones"][0] if brief["milestones"] else "")
    return status(session, rid)


def deliver(session, rid, *, channel, actor, reference=""):
    item = record(session, rid)
    if channel not in CHANNELS:
        raise ValueError("Choose native or manual delivery")
    if item["state"] == "resolved":
        raise ValueError("This repair is already resolved")
    _text(actor, "Delivery actor")
    data = dict(action="deliver", repair=rid, channel=channel, actor=actor,
                reference=_text(reference, "Delivery reference") if reference else "")
    _emit(session, item["request_version"], data, item["milestones"][0] if item.get("milestones") else "")
    return status(session, rid)


def acknowledge(session, rid, *, actor, note=""):
    item = record(session, rid)
    if not item["deliveries"]:
        raise ValueError("Record a delivery attempt before an acknowledgement")
    if item["state"] == "resolved":
        raise ValueError("This repair is already resolved")
    data = dict(action="acknowledge", repair=rid, actor=_text(actor, "Acknowledgement actor"),
                note=_text(note, "Acknowledgement note") if note else "")
    _emit(session, item["request_version"], data, item["milestones"][0] if item.get("milestones") else "")
    return status(session, rid)


def decide(session, rid, action, *, actor, note, counterevidence=""):
    """Record an owner deferral or dispute without pretending the finding closed."""
    if action not in ("defer", "dispute"):
        raise ValueError("Choose defer or dispute")
    item = record(session, rid)
    if item["state"] == "resolved":
        raise ValueError("Reopen the repair before deciding it again")
    data = dict(action=action, repair=rid, actor=_text(actor, "Decision actor"),
                note=_text(note, "Decision reason"))
    if counterevidence:
        data["counterevidence"] = _text(counterevidence, "Counterevidence")
    _emit(session, item["request_version"], data, item["milestones"][0] if item.get("milestones") else "")
    return status(session, rid)


def defer(session, rid, *, actor, note):
    return decide(session, rid, "defer", actor=actor, note=note)


def dispute(session, rid, *, actor, note, counterevidence=""):
    return decide(session, rid, "dispute", actor=actor, note=note, counterevidence=counterevidence)


def check(session, rid, *, executed=None):
    """Run the approved milestones' checks and record the candidate they bound."""
    item = record(session, rid)
    current = mission.digest(session.plan())
    if item.get("revision") != current:
        raise ValueError("The plan changed. Request a new repair brief")
    if status(session, rid)["state"] == "resolved":
        raise ValueError("This repair is already resolved")
    names = item.get("milestones") or []
    if not names:
        raise ValueError("No approved milestone covers this finding. Replan or check it manually")
    results = []
    for name in names:
        passed, reason = session.check(name, plan_hash=current, executed=executed)
        results.append(dict(milestone=name, passed=passed, reason=reason))
    _, proofs = session._evaluate()
    candidate = mission.digest({name: proofs[name]["fingerprint"] for name in names})
    result = dict(passed=all(row["passed"] for row in results), results=results,
                  candidate=candidate, revision=current)
    _emit(session, item["request_version"], dict(action="check", repair=rid, check=result), names[0])
    return status(session, rid)


def resolve(session, rid):
    """Refuse to close the finding until the current evidence supports it."""
    current = status(session, rid)
    if current["state"] == "resolved":
        return current
    if not current["resolvable"]:
        raise ValueError("; ".join(current["reasons"]) or "The repair is not verified yet")
    resolution = dict(checked=current["latest_check"], obligation=current["obligation"],
                      finding_present=current["finding_present"], resolved_at=mission.now())
    _emit(session, current["request_version"], dict(action="resolve", repair=rid, resolution=resolution),
          current["milestones"][0] if current.get("milestones") else "")
    return status(session, rid)


def reopen(session, rid, *, note):
    item = record(session, rid)
    if item["state"] not in ("resolved", "deferred", "disputed"):
        raise ValueError("Only a resolved, deferred or disputed repair can be reopened")
    _emit(session, item["request_version"], dict(action="reopen", repair=rid,
                                                note=_text(note, "Reopen note")),
          item["milestones"][0] if item.get("milestones") else "")
    return status(session, rid)


def render(item):
    """Owner-facing brief. All text comes from the plan, finding or recorded events."""
    lines = [
        f"Repair {item['id']} · {item['state']}",
        f"Finding {item.get('finding')} · rule {item.get('rule')} · path {item.get('path')}",
        f"Recipient: {item.get('recipient')} · revision {(item.get('revision') or '')[:12]} · "
        f"candidate {(item.get('candidate') or '')[:12]}",
        "Expected behavior: " + str(item.get("expected", "")).replace("\n", " "),
        f"Observed effect: {item.get('observed', '')}",
        f"Quoted evidence: {item.get('quote', '')}",
        "Affected paths: " + ", ".join(item.get("paths", [])),
        "Existing checks: " + (", ".join(item.get("check_files", [])) or "none declared"),
        "Rule sources: " + (", ".join(f"{row['id']} ({row['source']})" for row in item.get("sources", []))
                            or "legacy plan fields"),
    ]
    if item.get("source_events"):
        lines.append("Source events: " + ", ".join(map(str, item["source_events"])))
    if item.get("deliveries"):
        lines.append("Deliveries: " + "; ".join(f"{row['channel']} by {row['actor']} at {row['at']}"
                                               for row in item["deliveries"]))
    if item.get("acknowledgements"):
        lines.append("Acknowledgements: " + "; ".join(f"{row['actor']} at {row['at']}"
                                                      for row in item["acknowledgements"]))
    if item.get("checks"):
        latest = item["checks"][-1]
        lines.append(f"Latest check: {'passed' if latest['passed'] else 'failed'} "
                     f"({'; '.join(row['milestone'] + ': ' + row['reason'] for row in latest['results'])})")
    if item.get("resolution"):
        lines.append("Resolved: " + json.dumps(item["resolution"], sort_keys=True))
    for decision in item.get("decisions", []):
        lines.append(f"Owner {decision['action']} by {decision['actor']} at {decision['at']}: "
                     f"{decision['note']}"
                     + (f" Counterevidence: {decision['counterevidence']}"
                        if decision.get("counterevidence") else ""))
    return "\n".join(lines)
