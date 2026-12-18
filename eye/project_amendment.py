"""Draft and track scoped registry amendments bound to a review finding.

A proposal is a complete next plan snapshot plus a durable origin receipt.  It
changes nothing until the owner approves its exact hash through Mission.  Two
competing proposals can exist at once, and a later revision marks the one that
did not win as superseded rather than deleting it.
"""
from __future__ import annotations

import json
from pathlib import Path

from . import mission, mission_control, project_repair, register, registry
from .mission_plan import _text, validate


PROPOSALS = ".eye/proposals"


def _event(session, data, version):
    with session.db:
        return session.event(version, "proposal", mission.canonical(data), "", "Amendment proposal")


def propose(session, finding_id, entry, *, rationale=""):
    """Validate an appended registry entry and freeze the exact next plan."""
    plan = session.plan()
    records = plan.get("registry")
    if not records:
        raise ValueError("Approve a registry before proposing a scoped amendment")
    revision = mission.digest(plan)
    row = project_repair.finding(session.root, finding_id)
    if not row:
        raise ValueError(f"Unknown finding {finding_id}")
    if row.get("revision") != revision or not project_repair._current(session.root, row):
        raise ValueError("This finding belongs to an older or changed candidate. Run a fresh review first")
    if not isinstance(entry, dict):
        raise ValueError("Supply one JSON registry entry object")
    grown = registry.validate(dict(records, entries=records["entries"] + [entry]))
    proposal = validate(dict(plan, version=plan["version"] + 1, registry=grown))
    key = mission.digest(proposal)
    folder = session.root / PROPOSALS
    path = folder / f"{key}.json"
    mission.atomic(path, json.dumps(proposal, indent=2, ensure_ascii=False) + "\n")
    receipt = dict(proposal=key, base=revision, finding=finding_id, rationale=rationale,
                   entry=entry["id"], at=mission.now())
    if not session.db.execute("SELECT 1 FROM events WHERE kind='proposal' AND "
                              "json_extract(message,'$.proposal')=?", (key,)).fetchone():
        _event(session, receipt, plan["version"])
    delta = mission_control.diff(session, proposal)
    return dict(receipt, path=str(path), registry=delta.get("registry"),
                changes=mission_control.render_changes(delta))


def link_impacts(session, key, corrections):
    """Attach the impact note only where a frozen entry cites the same owner event."""
    proposal = load(session, key)
    if mission.digest(proposal) != key:
        raise ValueError("The register proposal changed")
    sources = {entry["source"].split(" ", 1)[0] for entry in proposal["registry"]["entries"]}
    impacts = [item for item in corrections if item["verdict"] == "deviation" and f"event:{item['seq']}" in sources]
    if impacts:
        with session.db:
            session.event(session.plan()["version"], "register-impact",
                          mission.canonical(dict(proposal=key, impacts=impacts)), "", "Savant review")


def proposals(session):
    """Every frozen proposal with its state under the current active revision."""
    current = mission.digest(session.plan())
    result = {}
    for row in session.db.execute("SELECT seq,at,message FROM events WHERE kind='proposal' ORDER BY seq"):
        data = json.loads(row["message"])
        key = data["proposal"]
        state = "active" if key == current else "pending" if data["base"] == current else "superseded"
        result[key] = dict(data, seq=row["seq"], at=row["at"], state=state, responses=[])
        # A register draft that carries an earlier one takes its place.
        carried = result.get(data.get("replaces"))
        if carried and carried["state"] == "pending":
            carried["state"] = "superseded"
    for row in session.db.execute("SELECT seq,at,message FROM events WHERE kind='proposal-response' ORDER BY seq"):
        data = json.loads(row["message"])
        item = result.get(data.get("proposal"))
        if not item:
            continue
        item["responses"].append(dict(data, seq=row["seq"], at=row["at"]))
        if item["state"] in ("pending", "deferred", "disputed", "declined"):
            item["state"] = {"decline": "declined", "defer": "deferred",
                             "dispute": "disputed"}.get(data.get("action"), item["state"])
    for (message,) in session.db.execute("SELECT message FROM events WHERE kind='register-impact' ORDER BY seq"):
        data = json.loads(message)
        if data["proposal"] in result:
            result[data["proposal"]]["impacts"] = data["impacts"]
    return list(result.values())


def respond(session, key, action, *, note="", counterevidence=""):
    """Record an owner decline, deferral or dispute on a frozen proposal."""
    if action not in ("decline", "defer", "dispute"):
        raise ValueError("Choose decline, defer or dispute")
    item = next((row for row in proposals(session) if row["proposal"] == key), None)
    if not item:
        raise ValueError(f"Unknown proposal {key}")
    if item["state"] == "active":
        raise ValueError("This proposal is already the active plan")
    data = dict(proposal=key, action=action, at=mission.now(),
                note=_text(note, "Proposal note") if note else "")
    if counterevidence:
        data["counterevidence"] = _text(counterevidence, "Counterevidence")
    with session.db:
        session.event(session.plan()["version"], "proposal-response", mission.canonical(data),
                      "", "Amendment proposal")
    return next(row for row in proposals(session) if row["proposal"] == key)


def decline(session, key, *, note=""):
    return respond(session, key, "decline", note=note)


def defer(session, key, *, note=""):
    return respond(session, key, "defer", note=note)


def dispute(session, key, *, note="", counterevidence=""):
    return respond(session, key, "dispute", note=note, counterevidence=counterevidence)


def load(session, key):
    path = session.root / PROPOSALS / f"{key}.json"
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Unknown proposal {key}")
    try:
        return validate(json.loads(path.read_text(encoding="utf-8")))
    except ValueError as error:
        raise ValueError(f"Proposal {key} is not a valid plan: {error}") from None
