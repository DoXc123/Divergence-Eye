"""Addressable owner archive of findings, repairs and amendment proposals.

Nothing here is a new source of truth.  Each row names an existing record and
the approved plan hash and registry boundary it belongs to, so an owner can
reopen an old decision without the current plan rewriting it.
"""
from __future__ import annotations

from . import project_amendment, project_repair, registry


def _boundaries(session):
    result = {}
    for row in session.plan_versions():
        try:
            plan = session.plan_by_hash(row["digest"])
        except ValueError:
            result[row["digest"]] = None
            continue
        result[row["digest"]] = registry.boundary(plan["registry"]) if plan.get("registry") else 0
    return result


def rows(session):
    """Every owner-visible record with its revision address, newest plan first."""
    boundary = _boundaries(session)
    result = []
    for item in project_amendment.proposals(session):
        result.append(dict(
            kind="proposal", id=item["proposal"], plan_hash=item["base"],
            registry_boundary=boundary.get(item["base"]), state=item["state"], at=item["at"],
            summary=f"Amendment {item['entry']}: {item.get('rationale') or 'no rationale'}"))
    for item in project_repair.records(session).values():
        result.append(dict(
            kind="repair", id=item["id"], plan_hash=item.get("revision"),
            registry_boundary=boundary.get(item.get("revision")), state=item["state"],
            at=item.get("requested_at"),
            summary=f"{item.get('rule')} at {item.get('path')} for {item.get('recipient')}"))
    for item in project_repair.findings(session.root):
        result.append(dict(
            kind="finding", id=item.get("id"), plan_hash=item.get("revision"),
            registry_boundary=boundary.get(item.get("revision")), state="recorded",
            at=item.get("at"),
            summary=f"{item.get('rule')} at {item.get('path')}: {item.get('message', '')}"))
    for row in result:
        row["address"] = f"{row['kind']}:{row['id']}"
    return sorted(result, key=lambda row: (str(row.get("plan_hash") or ""), row["kind"], row["id"]))


def find(session, address):
    for row in rows(session):
        if row["address"] == address:
            return row
    raise ValueError(f"Unknown archived record {address}")
