"""Append-only audit trail: entries are added, never changed or removed."""
from __future__ import annotations

import copy

from . import timeutil


def record(store, action: str, ref: str, detail: dict | None = None) -> dict:
    entry = {"n": len(store.data["audit"]) + 1, "ts": timeutil.now_iso(), "action": action,
             "ref": ref, "detail": dict(detail or {})}
    store.data["audit"].append(entry)
    return entry


def entries(store, ref: str | None = None) -> list[dict]:
    rows = store.data["audit"]
    return [copy.deepcopy(e) for e in rows if ref is None or e["ref"] == ref]
