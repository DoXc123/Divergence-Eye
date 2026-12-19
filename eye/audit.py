"""Read-only before-merge evidence view and explicit mission evidence import."""
from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3
import tempfile
import time

from . import mission, mission_control, registry, watch_feed
from .mission_plan import evidence_paths
from .watch_evidence import boundaries, candidate, disposition, edit_state, target

VIEWER = Path(__file__).resolve().parents[1] / "viewer"
SAMPLE = VIEWER / "handoff-data.js"


def inspect_events(events, root, book, alerts, status):
    mapped = boundaries(book, events) if book else {}
    changes = candidate(events, root)
    edits = []
    for event in events:
        state = edit_state(event)
        if not state:
            continue
        seq = event["seq"]
        name = target(event, root)
        at = max((v["seq"] for k, v in mapped.items() if k < seq), default=0)
        rules = registry.in_force(book, at=at, target=name) if book and name else []
        active = [key for r in rules if r["status"] == "active" for key in r["entries"]]
        exceptions = [key for r in rules for key in r["exceptions"]]
        findings = [dict(a, **disposition(a, events, book, root, changes))
                    for a in alerts if a["act_seq"] == seq]
        edits.append(dict(seq=seq, path=name, state=state, input=event["data"].get("tool_input"),
                          response=event["data"].get("tool_response"), agent=event.get("agent"),
                          hash=registry.digest(event), findings=findings, active=active, exceptions=exceptions,
                          conflicts=[r["rule"] for r in rules if r["status"] == "conflict"]))
    prompts = [dict(seq=e["seq"], text=e["data"].get("prompt"), rule=mapped.get(e["seq"]))
               for e in events if e["event"] == "UserPromptSubmit" and e["agent"] == "parent"]
    return dict(through=events[-1]["seq"], status=status, prompts=prompts, edits=edits,
                candidate=registry.digest(changes), receipts=[], provenance="Private journal snapshot")


def link(project, name, data):
    """Import references only. The mission's own verifier determines stale and verified states."""
    with mission_control.locked(project) as plan:
        item = mission.task(plan, name)
        paths = evidence_paths(item)
        refs = [dict(seq=e["seq"], hash=e["hash"], path=e["path"], state=e["state"])
                for e in data["edits"] if e["path"] in paths and e["agent"] == item["owner"]]
        if not refs:
            raise ValueError("No matching journal evidence for this task and owner")
        body = mission.canonical(dict(plan=mission.digest(plan), references=refs))
        prior = project.db.execute("SELECT seq FROM events WHERE version=? AND task=? AND kind='handoff' "
                                   "AND message=?", (plan["version"], name, body)).fetchone()
        if not prior:
            project.event(plan["version"], "handoff", body, name, "Local audit")
    state = project.snapshot()
    if state["version"] != plan["version"]:
        raise ValueError("Plan changed during audit")
    current = mission.task(state, name)
    receipt = project.db.execute("SELECT * FROM receipts WHERE version=? AND task=? ORDER BY seq DESC LIMIT 1",
                                 (state["version"], name)).fetchone()
    data["receipts"].append(dict(task=name, paths=paths, status=current["status"], reason=current["reason"],
                                 seq=receipt["seq"] if receipt else None, checks=item["checks"],
                                 fingerprint=receipt["fingerprint"] if receipt else None))


def local(database, session, root, book=None):
    with closing(sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        db.execute("BEGIN")
        events = watch_feed.read_events(db, session)
        if not events:
            raise ValueError("No captured events for this session")
        row = None
        if db.execute("SELECT 1 FROM sqlite_master WHERE name='checkpoints'").fetchone():
            row = db.execute("SELECT * FROM checkpoints WHERE session=? ORDER BY through_seq DESC LIMIT 1",
                             (session,)).fetchone()
    alerts = json.loads(row["findings"] or "[]") if row else []
    status = watch_feed.checkpoint_status(row, time.time()) if row else "unreviewed"
    data = inspect_events(events, root, book, alerts, status)
    if row:
        data["reviewed"] = row["through_seq"]
        if (row["candidate"] != data["candidate"] or
                (book and row["revision"] != registry.digest(book))):
            data["status"] = "stale_candidate"
    return data


def example():
    prompts = ["Use blue labels in both environments.", "Change all labels to orange.",
               "Allow blue labels in sandbox.txt only."]
    entries = [dict(id=key, seq=i*10, rule="labels", kind=kind, text=prompts[i-1], authority="human",
                    source=f"event:{i}", scope=scope, supersedes=old)
               for i, (key, kind, scope, old) in enumerate([
                   ("REQ-1", "requirement", ["*"], []), ("REQ-2", "requirement", ["*"], ["REQ-1"]),
                   ("EX-1", "exception", ["sandbox.txt"], [])], 1)]
    book = registry.validate(dict(project="labels", entries=entries))
    events = [dict(seq=i, session="labels", agent="parent", event="UserPromptSubmit", data=dict(prompt=text))
              for i, text in enumerate(prompts, 1)]
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp).resolve()
        (root / "tests").mkdir()
        tasks = []
        for i, (name, expected) in enumerate([("production", "orange"), ("sandbox", "blue")], 4):
            path = name + ".txt"
            (root / path).write_text("blue")
            check = f"tests/test_{name}.py"
            (root / check).write_text("import unittest, pathlib\nclass Labels(unittest.TestCase):\n"
                                      "    def test_label(self):\n"
                                      f"        self.assertEqual(pathlib.Path('{path}').read_text(), '{expected}')\n")
            tasks.append(dict(id=name, title=name, goal="Check label", owner="worker", requires=[],
                              files=[path], checks=[check]))
            events.append(dict(seq=i, session="labels", agent="worker", event="PostToolUse", data=dict(
                tool_name="Write", tool_input=dict(file_path=path, content="blue"), tool_response={"success": True})))
        alerts = watch_feed.validate_alerts(dict(alerts=[dict(kind="drift", act_seq=4, related_seq=2,
                                              quote="blue", why="Production requires orange.")]), events)
        data = inspect_events(events, root, book, alerts, "complete")
        data.update(provenance="Synthetic replay · scripted finding · local tests", reviewed=5)
        with mission.project(root, create=True) as project:
            plan = dict(version=1, vision="Labels", constraints=[], milestones=tasks, registry=book)
            project.approve(plan, mission.digest(plan))
            for task in tasks:
                project.check(task["id"])
                link(project, task["id"], data)
        return data


def render():
    return "window.HANDOFF = " + mission.canonical(example()) + ";\n"


def private_view(data, directory):
    # No journal payload in the URL or in viewer/data. Only the local snapshot contains private text.
    body = mission.canonical(data).replace("<", "\\u003c")
    html = f"""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Before merge · Divergence-Eye</title>
<link rel="stylesheet" href="{(VIEWER/'cockpit.css').as_uri()}">
<link rel="stylesheet" href="{(VIEWER/'demo.css').as_uri()}">
<main class="demonstration"><h1>Before merge</h1><div id="scene"></div></main>
<script type="application/json" id="snapshot">{body}</script>
<script src="{(VIEWER/'handoff.js').as_uri()}"></script>"""
    with tempfile.NamedTemporaryFile(mode="w", prefix="audit-", suffix=".html", dir=directory,
                                     encoding="utf-8", delete=False) as f:
        f.write(html)
        return Path(f.name).as_uri()


def arguments(parser):
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--example", action="store_true")
    mode.add_argument("--session")
    parser.add_argument("--db", type=Path, default=watch_feed.state_path())
    parser.add_argument("--root", type=Path, default=Path(os.environ.get(watch_feed.WORKSPACE_ENV) or "."))
    parser.add_argument("--registry", type=Path)
    parser.add_argument("--task", help="link owner evidence into this active mission task")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--no-open", action="store_true")


def run(args, parser):
    try:
        if args.example:
            if args.task or args.registry:
                parser.error("Use --session for local evidence")
            data = example()
            if SAMPLE.read_text() != "window.HANDOFF = " + mission.canonical(data) + ";\n":
                parser.error("Replay differs from the checked-in handoff")
        else:
            book = registry.load(args.registry) if args.registry else None
            data = local(args.db, args.session, args.root.resolve(), book)
            if args.task:
                with mission.project(args.root) as project:
                    link(project, args.task, data)
        if args.json:
            print(json.dumps(data, indent=2))
            return
        url = ((VIEWER / "cockpit.html").as_uri() + "#handoff" if args.example
               else private_view(data, args.db.resolve().parent))
        print(url)
        if not args.no_open:
            from .project_board import open_browser

            open_browser(url)
    except (OSError, sqlite3.Error, ValueError) as error:
        parser.error(str(error))
