"""Bounded conversation evidence for an opted-in project review."""
from contextlib import closing
import json
import sqlite3

from . import mission
from .canary.bm25 import BM25, tokenize
from .watch_capture import redact

EVENTS = {
    "UserPromptSubmit": "prompt",
    "Stop": "last_assistant_message",
    "SubagentStop": "last_assistant_message",
    "SubagentNotification": "last_assistant_message",
}
SCAN_LIMIT = 512
HISTORY_BYTES = 64_000
HISTORY_ROWS = 120
RECENT_ROWS = 6
EXCERPT = 1_500


def snapshot(path, through, changes):
    sessions = sorted({ref["session"] for change in changes.values() for ref in change.get("events", [])
                       if ref["id"] <= through})
    if not sessions or not path.exists():
        return []
    if path.is_symlink():
        raise ValueError("Use a local watch.sqlite file for conversation review")
    session_slots = ",".join("?" for _ in sessions)
    event_slots = ",".join("?" for _ in EVENTS)
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=1)) as db:
        rows = db.execute(
            f"""SELECT seq, payload FROM events
                WHERE seq<=? AND session IN ({session_slots})
                AND json_extract(payload, '$.event') IN ({event_slots})
                ORDER BY seq DESC LIMIT ?""",
            (through, *sessions, *EVENTS, SCAN_LIMIT),
        ).fetchall()
    result = []
    for seq, payload in reversed(rows):
        event = json.loads(payload)
        name = event["event"]
        if name == "UserPromptSubmit" and event.get("agent") != "parent":
            continue
        text = event["data"].get(EVENTS[name])
        if isinstance(text, str) and text.strip():
            result.append(dict(id=f"H{seq}", event=name, text=redact(text)[:EXCERPT]))
    return result


def select(rows, mode, query=""):
    """Keep ordered, citable excerpts within HISTORY_ROWS and HISTORY_BYTES; an oversized row is omitted, not cut."""
    recent = set(range(max(0, len(rows) - RECENT_ROWS), len(rows)))
    if mode == "recent":
        priority = sorted(recent, reverse=True)
    elif mode == "retrieval":
        index = BM25([tokenize(row["text"]) for row in rows])
        hits = [i for i, _ in index.top(tokenize(query), 12)]
        neighbors = [j for i in hits for j in (i - 1, i + 1) if 0 <= j < len(rows)]
        priority = list(dict.fromkeys([*sorted(recent, reverse=True), *hits, *neighbors]))
    elif mode == "history":
        priority = list(range(len(rows) - 1, -1, -1))
    else:
        raise ValueError("Unknown conversation context mode")
    contents, size = {}, 0
    for i in priority:
        row_size = len(mission.canonical(rows[i]).encode("utf-8")) + 2
        if size + row_size <= HISTORY_BYTES:
            contents[i] = rows[i]
            size += row_size
        if len(contents) == HISTORY_ROWS:
            break
    return [contents[i] for i in sorted(contents)]
