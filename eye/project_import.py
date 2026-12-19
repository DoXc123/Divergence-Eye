"""Draft a project's rules from the Claude Code sessions that came before Divergence-Eye.

Supervision normally learns decisions from messages captured while it runs. A project with months of work behind it
would start with an empty register. This copies what the owner typed and the agent's last reply to each message into
the project's own event journal, then lets Savant read all of it in one request and draft the decisions in force.

The session files are only read. Nothing leaves the machine before the owner agrees, and nothing governs until the
owner approves the exact draft.
"""
from __future__ import annotations

from contextlib import closing
from datetime import datetime
import json
import math
import os
from pathlib import Path
import re
import sqlite3
import sys

from . import mission, project_files, project_review, register_build, register_check, registry, watch_feed
from .build_review import usd
from .contract import api_tokens
from .mission_plan import with_review_allowance
from .watch_capture import ident, in_workspace, make_event

SOURCE = "claude-code"
ALLOWANCE = 2_000_000  # Micro-dollars. One 2M-token read costs about $0.25. Reservations are higher.
INTERRUPTED = "[Request interrupted"


def session_files(root, folder=None):
    """Saved Claude Code sessions started in this project or a folder inside it."""
    if folder is not None:
        return sorted(Path(folder).expanduser().glob("*.jsonl"))
    home = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude").expanduser() / "projects"
    name = re.sub(r"[^A-Za-z0-9]", "-", str(root))
    # A neighbour such as my-app-old shares the prefix. Each row's own folder decides later.
    return sorted(path for match in (name, name + "-*") for path in home.glob(f"{match}/*.jsonl"))


def _rows(path):
    with path.open(encoding="utf-8", errors="replace") as handle:
        for line in handle:
            try:
                row = json.loads(line)
            except ValueError:
                continue  # A session that is still open can end in half a line.
            if isinstance(row, dict):
                yield row


def _time(row):
    try:
        return datetime.fromisoformat(str(row["timestamp"]).replace("Z", "+00:00")).timestamp()
    except (KeyError, ValueError):
        return None


def _text(content):
    if isinstance(content, str):
        return content
    if not isinstance(content, list):
        return ""
    return "\n".join(part["text"] for part in content if isinstance(part, dict) and part.get("type") == "text"
                     and isinstance(part.get("text"), str))


def _typed(origin, text):
    """Whether a person wrote this. Hooks, commands, summaries and notifications share the same role."""
    if isinstance(origin, dict):
        return origin.get("kind") == "human"
    return not text.lstrip().startswith("<") and not text.startswith(INTERRUPTED)


def _parts(row):
    """The messages in one saved row as (who, text)."""
    kind = row.get("type")
    if row.get("isSidechain") or row.get("isMeta") or row.get("isCompactSummary"):
        return
    if kind == "attachment":  # A message typed while the agent was working.
        item = row.get("attachment")
        if isinstance(item, dict) and item.get("type") == "queued_command":
            text = _text(item.get("prompt"))
            origin = item.get("origin")
            if isinstance(origin, dict) and _typed(origin, text):
                yield "owner", text
        return
    if kind not in ("user", "assistant") or not isinstance(row.get("message"), dict):
        return
    text = _text(row["message"].get("content"))
    if kind == "assistant":
        yield "agent", text
        return
    result = row.get("toolUseResult")
    if isinstance(result, dict) and isinstance(result.get("answers"), dict):
        # The agent wrote the question, so only the answer counts as the owner's words.
        for question, answer in result["answers"].items():
            yield "agent", str(question)
            yield "owner", answer if isinstance(answer, str) else json.dumps(answer, ensure_ascii=False)
    elif _typed(row.get("origin"), text):
        yield "owner", text


def events(root, files):
    """Owner messages, each after the agent's last reply before it, oldest first, as journal rows."""
    found, seen = [], set()
    for path in files:
        for place, row in enumerate(_rows(path)):
            key, at = row.get("uuid"), _time(row)
            session = ident(row.get("sessionId"))
            # A resumed session repeats earlier rows under the same ID.
            if not isinstance(key, str) or key in seen or at is None or not session \
                    or not in_workspace(row.get("cwd"), root):
                continue
            parts = [(who, text) for who, text in _parts(row) if text.strip()]
            if parts:
                seen.add(key)
                found.append((at, str(path), place, session, key, parts))
    found.sort(key=lambda item: item[:3])
    journal, replies = [], {}

    def add(session, key, name, field, text, at):
        event = make_event(SOURCE, session, name, {field: text})
        event.update(received_at=at, imported=True)
        if name == "Stop":
            event["data"]["handoff_deferred"] = True  # Old work is not a handoff to review now.
        journal.append((event, f"import:{key}:{name}"))

    for at, _, _, session, key, parts in found:
        for number, (who, text) in enumerate(parts):
            if who == "agent":
                replies[session] = (f"{key}:{number}", text, at)
                continue
            if reply := replies.pop(session, None):
                add(session, reply[0], "Stop", "last_assistant_message", reply[1], reply[2])
            add(session, f"{key}:{number}", "UserPromptSubmit", "prompt", text, at)
    return journal


def captured(root):
    """Owner messages already in the journal, as (captured live, imported)."""
    path = root / ".eye/watch.sqlite"
    if path.is_symlink():
        raise ValueError("Use a local watch.sqlite file")
    if not path.is_file():
        return 0, 0
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=1)) as db:
        live, old = db.execute(
            "SELECT COALESCE(SUM(json_extract(payload,'$.imported') IS NULL), 0), "
            "COALESCE(SUM(json_extract(payload,'$.imported') IS NOT NULL), 0) FROM events "
            "WHERE json_extract(payload,'$.event')='UserPromptSubmit'").fetchone()
    return live, old


def describe(journal):
    """What an import would read. Holds counts and dates, never message text."""
    owners = [event for event, _ in journal if event["event"] == "UserPromptSubmit"]
    # Long agent replies are shortened before they are sent.
    longest = dict(UserPromptSubmit=register_build.OWNER_CHARS, Stop=register_build.AGENT_HEAD + register_build.AGENT_TAIL)
    tokens = sum(api_tokens(len(text[:longest[event["event"]]].encode()) + 40) for event, _ in journal
                 for text in (event["data"].get("prompt") or event["data"]["last_assistant_message"],))
    day = lambda event: datetime.fromtimestamp(event["received_at"]).date().isoformat()
    return dict(sessions=len({event["session"] for event in owners}), owner_messages=len(owners),
                agent_messages=len(journal) - len(owners), tokens=min(tokens, register_check.TOKENS),
                first=day(owners[0]) if owners else None, last=day(owners[-1]) if owners else None)


def cost(tokens):
    """A list-price estimate in dollars for one read with a typical answer."""
    return usd(dict(prompt_tokens=tokens, completion_tokens=20_000))


def fund(root, micros):
    """Make sure the approved plan allows the read. Returns the plan in force."""
    from . import mission_control

    with mission.project(root) as project:
        plan = project.plan()
        if mission_control.accounting(project, plan)["remaining"] >= micros:
            return plan
        limit = plan.get("policy", {}).get("review_microusd", 0)
        if "policy" not in plan:
            pins = {path: mission.file_digest(root, path) for step in plan["milestones"] for path in step["checks"]}
            if all(pins.values()):
                plan = dict(plan, policy=dict(pause_tasks=[], check_hashes=pins))
        plan = with_review_allowance(dict(plan, version=plan["version"] + 1), max(limit, micros))
        project.approve(plan, mission.digest(plan))
        return plan


def read(root, client, scope):
    """Draft the register from the whole journal. An empty answer is asked for once more, since it is usually a slip."""
    for attempt in range(2):
        with mission.project(root) as project:
            result = register_check.check(project, client, scope, trigger="import")
        # A rule that ended before there was a register needs no entry and no question.
        result["unclear"] = [item for item in result["unclear"] if register_build.NOTHING_TO_END not in item["question"]]
        if result["proposal"] or result["unclear"]:
            break
    return dict(result, reads=attempt + 1)


def rules(plan):
    """The drafted rules in force, with the owner's words behind each."""
    records = plan["registry"]
    by_id = {item["id"]: item for item in records["entries"]}
    return [dict(id=item["id"], rule=item["rule"], text=item["text"], exception=item["kind"] == "exception",
                 scope=[] if "*" in item["scope"] else item["scope"],
                 source=item["source"].partition(" ")[2] or item["source"],
                 replaced=[by_id[old]["text"] for old in item["supersedes"]]) for item in registry.governing(records)]


def ended(plan):
    """What the owner withdrew, kept so that later work does not bring it back."""
    records = plan["registry"]
    live = {key for state in (registry.in_force(records, at=registry.boundary(records)) if records["entries"] else [])
            if state["status"] == "rescinded" for key in state["entries"]}
    return [dict(id=item["id"], text=item["text"], source=item["source"].partition(" ")[2] or item["source"])
            for item in records["entries"] if item["id"] in live]


def show(rows, unclear, gone=()):
    for row in rows:
        print(f"\n{row['id']}  {'Exception: ' if row['exception'] else ''}{row['text']}")
        print(f"    You said: {row['source']}")
        if row["scope"]:
            print(f"    Only for: {', '.join(row['scope'])}")
        for old in row["replaced"]:
            print(f"    Replaces: {old}")
    if gone:
        print("\nEnded rules it will remember, so they do not come back:")
        for row in gone:
            print(f"\n{row['id']}  {row['text']}\n    You said: {row['source']}")
    if unclear:
        print("\nOnly you can settle these:")
        for item in unclear:
            print(f"  - {item['question']}")


def agreed(question):
    return sys.stdin.isatty() and input(f"{question} [y/N] ").strip().lower() in ("y", "yes")


def run(root, *, folder=None, share=(), yes=False, dry_run=False, micros=ALLOWANCE, client=None):
    """Import past sessions, draft the register and offer it for approval. Returns a process exit code."""
    live, old = captured(root)
    if live:
        raise ValueError("This project already has messages from supervised sessions, so older ones would be read out "
                         "of order. Build the register from what was captured with eye mission register --build")
    journal = events(root, session_files(root, folder))
    found = describe(journal)
    if not found["owner_messages"]:
        raise ValueError(f"No saved Claude Code messages found for {root}. Use --sessions FOLDER if they are elsewhere")
    print(f"Found {found['owner_messages']:,} of your messages in {found['sessions']} Claude Code session(s), "
          f"{found['first']} to {found['last']}.")
    print(f"One Savant read: about {found['tokens']:,} tokens, roughly ${cost(found['tokens']):.2f} at list price.",
          flush=True)
    if dry_run:
        return 0
    scope = list(share) or ["*"]
    print("This sends your messages and the agent's replies to SubQ. Known secrets are redacted, but check that nothing "
          "private is in there. Messages that name a sensitive file stay here." +
          ("" if scope == ["*"] else f" So do messages that name files outside {', '.join(scope)}."), flush=True)
    if not yes and not agreed(f"Send them, and allow up to ${micros / 1e6:.2f} of Savant review for this project?"):
        print("Nothing was sent.")
        return 0
    if client is None:
        client = register_check.client(project_review.model_key())
    project_files.exclude_state(root)
    fund(root, micros)
    watch_feed.record_many(root / ".eye/watch.sqlite", journal)
    print("Savant is reading the whole history. This can take a few minutes.", flush=True)
    result = read(root, client, scope)
    if result["withheld"]:
        print(f"{result['withheld']} message(s) were not sent because of the files they name or their length.")
    if not result["proposal"]:
        show([], result["unclear"])
        print("\nSavant found no lasting rules in these sessions. Supervision starts with an empty register."
              if not result["unclear"] else "\nNo rule was clear enough to draft.")
        return 0
    key = result["proposal"]
    path = root / ".eye/proposals" / f"{key}.json"
    plan = json.loads(path.read_text(encoding="utf-8"))
    rows = rules(plan)
    show(rows, result["unclear"], ended(plan))
    print(f"\n{len(rows)} rule(s) drafted from {result['tokens']:,} tokens in {math.ceil(result['seconds'])} seconds.")
    if agreed("Approve these rules exactly as shown?"):
        with mission.project(root) as project:
            project.approve(plan, key)
        print("Approved. Run eye open to start supervising against them.")
    else:
        print("Nothing governs yet. Review the draft in the cockpit with eye open, or approve it with:\n"
              f"  eye mission --root {root} approve {path} --hash {key}")
    return 0
