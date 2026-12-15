"""Receive OpenCode's allowlisted, local history snapshots over stdin."""

import json
import math
import os
from pathlib import Path
import sqlite3
import sys

from .watch_capture import EVENT_FIELDS, HOOK_LIMIT, ident, in_workspace, make_event
from .watch_feed import WORKSPACE_ENV, record_many, state_path


def normalize(row, workspace):
    if not isinstance(row, dict):
        return None
    session, root, key = (ident(row.get(field)) for field in ("session", "root", "key"))
    parent = ident(row.get("parent"))
    name = row.get("event")
    data = row.get("data")
    if (not session or not root or not key or not isinstance(name, str) or name not in EVENT_FIELDS
            or not isinstance(data, dict) or not in_workspace(row.get("cwd"), workspace)
            or (session != root) != bool(parent) or parent == session):
        return None
    if name == "UserPromptSubmit" and parent:
        name = "DelegatedPrompt"
    event = make_event("opencode", f"opencode/{root}", name, data, agent=session if parent else None,
                       parent=f"opencode/{parent}" if parent else None,
                       prompt_id=key if name in {"UserPromptSubmit", "DelegatedPrompt"} else None)
    event["native_session"] = session
    event["native_id"] = key
    timestamp = row.get("time")
    if type(timestamp) in (float, int) and 0 <= timestamp < 10**14 and math.isfinite(timestamp):
        event["source_at"] = timestamp / 1000
    return event, f"{session}/{key}"


def main():
    workspace = os.environ.get(WORKSPACE_ENV)
    if not workspace:
        return 0
    workspace = Path(workspace).expanduser().resolve()
    pending = []
    try:
        while raw := sys.stdin.buffer.readline(HOOK_LIMIT + 1):
            if len(raw) > HOOK_LIMIT:
                raise ValueError("capture limit exceeded")
            row = normalize(json.loads(raw), workspace)
            if row:
                pending.append(row)
            if len(pending) >= 50:
                record_many(state_path(), pending)
                pending.clear()
        if pending:
            record_many(state_path(), pending)
    except (OSError, sqlite3.Error, ValueError, RecursionError):
        print("Divergence Eye could not record an OpenCode history batch.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
