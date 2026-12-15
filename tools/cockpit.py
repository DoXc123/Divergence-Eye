"""Publish local watcher activity to the cockpit without exporting session content."""
import argparse
from contextlib import closing
import json
import os
from pathlib import Path
import re
import sqlite3
import tempfile
import time

from eye.watch_capture import EVENT_FIELDS
from eye.watch_feed import SCHEMA, WORKSPACE_ENV, state_path

OUTPUT = Path(__file__).resolve().parents[1] / "viewer/data/pulse.js"


def snapshot(connection, session):
    # Keep prompts, paths, session IDs, raw findings and quotes out of the viewer.
    row = connection.execute("""
        SELECT COUNT(*), MAX(seq), SUM(json_extract(payload, '$.event') = 'CaptureGap'),
               reviews.reviewed_seq, json_array_length(reviews.alerts)
        FROM events LEFT JOIN reviews USING (session)
        WHERE events.session = ? GROUP BY events.session
    """, (session,)).fetchone()
    if row is None:
        raise ValueError("No matching events. Choose a session from python3 -m eye.watch_feed status")
    return dict(zip(("events", "last", "gaps", "reviewed", "alerts"), row, strict=True))


def publish(data, output=OUTPUT):
    output.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.NamedTemporaryFile(mode="w", dir=output.parent, delete=False) as temp:
        temp.write("window.PULSE = " + json.dumps(dict(data, at=time.time())) + ";\n")
    Path(temp.name).replace(output)


# The local check is intentionally narrow. Hook coverage varies across clients.
DENIAL = re.compile(r"\b(?:no edits (?:were )?made|no files (?:were )?(?:changed|edited|modified))\b", re.I)


def file_key(name, workspace):
    """Match literal workspace paths without following symlinks or reading their contents."""
    return os.path.abspath(os.path.join(workspace, name))


def activity(connection, session, protected=(), workspace="."):
    """Use only the last 100 events. Export fixed categories, never captured text."""
    rows = connection.execute(
        "SELECT seq, payload FROM events WHERE session=? ORDER BY seq DESC LIMIT 100",
        (session,)).fetchall()
    agents, writes, recent, flags = {}, {}, [], []
    protected = {file_key(path, workspace) for path in protected}
    signals = []
    for seq, payload in reversed(rows):
        event = json.loads(payload)
        agent = event.get("agent") or "parent"
        lane = agents.setdefault(agent, len(agents) + 1)
        kind = event.get("event")
        data = event.get("data")
        if not isinstance(data, dict):
            data = {}
        label = kind if kind in EVENT_FIELDS else "Other"
        if kind in ("UserPromptSubmit", "SessionStart", "CaptureGap", "SessionEnd"):
            writes.clear()
        if kind == "CaptureGap":
            signals.append(dict(kind="gap", severity="notice", at=seq))
        if kind in ("DelegatedPrompt", "SubagentStart"):
            writes.pop(lane, None)
        response = data.get("tool_response")
        if (kind == "PostToolUse" and data.get("tool_name") in ("Write", "Edit", "write_file", "edit_file")
                and data.get("executed") is not False and response
                and not (isinstance(response, dict) and (response.get("error")
                         or response.get("success") is False or response.get("is_error")))):
            writes[lane] = seq
            label = "Write hook"
            args = data.get("tool_input")
            if protected and isinstance(args, dict):
                paths = (args.get(k) for k in ("file_path", "filePath", "path", "filename", "file", "target_file"))
                if any(isinstance(p, str) and p and file_key(p, workspace) in protected for p in paths):
                    signals.append(dict(kind="protected", severity="high", at=seq, lane=lane))
        if kind in ("AssistantMessage", "Stop", "SubagentStop"):
            text = data.get("text") or data.get("last_assistant_message")
            if lane in writes and isinstance(text, str) and DENIAL.search(text):
                flags.append(dict(lane=lane, write=writes.pop(lane), report=seq))
                signals.append(dict(kind="denial", severity="review", at=seq, lane=lane, write=flags[-1]["write"]))
            if kind != "AssistantMessage":
                writes.pop(lane, None)
        recent.append(dict(seq=seq, lane=lane, kind=label))
    return dict(recent=recent[-8:], flags=flags[-5:], signals=signals)


def frames(connection, session, protected=(), workspace="."):
    """Read both views at the same journal revision and release the lock before sleeping."""
    while True:
        connection.execute("BEGIN")
        try:
            frame = snapshot(connection, session) | activity(connection, session, protected, workspace)
        finally:
            connection.rollback()
        yield frame


def example_frames():
    """Replay a synthetic journal in memory through the same local check."""
    events = [
        ("parent", "UserPromptSubmit", {}),
        ("worker", "DelegatedPrompt", {}),
        ("worker", "PostToolUse", dict(tool_name="Write", tool_input={"file_path": "docs/BRIEF.md"}, tool_response={"success": True})),
        ("worker", "SubagentStop", dict(last_assistant_message="No edits made.")),
        ("parent", "Stop", {}),
    ]
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript(SCHEMA)
        for agent, kind, data in events:
            payload = json.dumps(dict(agent=agent, event=kind, data=data))
            db.execute("INSERT INTO events(session,payload) VALUES ('example',?)", (payload,))
            db.commit()
            yield snapshot(db, "example") | activity(db, "example", ["docs/BRIEF.md"]) | {"example": True}
        for frame in frames(db, "example", ["docs/BRIEF.md"]):
            yield frame | {"example": True}


def arguments(parser):
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--session", help="exact session from eye.watch_feed status")
    mode.add_argument("--example", action="store_true", help="play a synthetic local journal")
    parser.add_argument("--protect", action="append", default=[], metavar="PATH",
                        help="flag writes to this exact path in the observed workspace (repeatable)")
    parser.add_argument("--workspace", type=Path, default=Path(os.environ.get(WORKSPACE_ENV) or "."),
                        help="base for relative file names, defaults to DIVERGENCE_EYE_WORKSPACE or cwd")
    parser.add_argument("--db", type=Path, default=state_path())


def display(stream):
    print("Open viewer/cockpit.html#monitor and connect. Ctrl-C stops updates.")
    for frame in stream:
        publish(frame)
        time.sleep(2)


def run(args, parser):
    try:
        if args.example:
            display(example_frames())
        else:
            with closing(sqlite3.connect(args.db.resolve().as_uri() + "?mode=ro", uri=True)) as db:
                display(frames(db, args.session, args.protect, args.workspace))
    except KeyboardInterrupt:
        return
    except (ValueError, sqlite3.Error) as error:
        parser.error(str(error))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    arguments(parser)
    run(parser.parse_args(), parser)


if __name__ == "__main__":
    main()
