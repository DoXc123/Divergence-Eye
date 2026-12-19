"""Draft a project's rules from the Claude Code, Codex and OpenCode sessions that came before Divergence-Eye.

Supervision normally learns decisions from messages captured while it runs. A project with months of work behind it
would start with an empty register. This copies what the owner typed and the agent's last reply to each message into
the project's own event journal, then lets Savant read all of it in one request and draft the decisions in force.

The session files are only read. Nothing leaves the machine before the owner agrees, and nothing governs until the
owner approves the exact draft.
"""
from __future__ import annotations

from contextlib import closing
from datetime import datetime
from hashlib import sha256
from itertools import chain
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

CLIENTS = {"claude-code": "Claude Code", "codex": "Codex", "opencode": "OpenCode"}
LAUNCH = "Read .eye/assignments.json and begin"  # eye open sends this, so no person wrote it.
REPLY = re.compile(r"\s*<send_user_message_question_reply>(.*)</send_user_message_question_reply>\s*", re.S)
ALLOWANCE = 2_000_000  # Micro-dollars. One 2M-token read costs about $0.25. Reservations are higher.
INTERRUPTED = "[Request interrupted"


def session_files(root, folder=None, clients=CLIENTS):
    """Files that may hold sessions started in this project or a folder inside it. Each session's own folder decides."""
    if folder is not None:
        return sorted(Path(folder).expanduser().glob("*.jsonl"))
    home, env, files = Path.home(), os.environ.get, []
    if "claude-code" in clients:
        saved = Path(env("CLAUDE_CONFIG_DIR") or home / ".claude").expanduser() / "projects"
        name = re.sub(r"[^A-Za-z0-9]", "-", str(root))
        # A neighbour such as my-app-old shares the prefix.
        files += [path for match in (name, name + "-*") for path in saved.glob(f"{match}/*.jsonl")]
    if "codex" in clients:
        saved = Path(env("CODEX_HOME") or home / ".codex").expanduser()
        files += [path for place in ("sessions", "archived_sessions") for path in (saved / place).rglob("*.jsonl")]
    if "opencode" in clients:
        store = Path(env("XDG_DATA_HOME") or home / ".local/share").expanduser() / "opencode/opencode.db"
        files += [store] if store.is_file() else []
    return sorted(files)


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
    return not text.lstrip().startswith(("<", "# AGENTS.md")) and not text.startswith(INTERRUPTED)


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


def _claude(rows, root):
    for row in rows:
        if in_workspace(row.get("cwd"), root):
            yield "claude-code", row.get("sessionId"), row.get("uuid"), _time(row), list(_parts(row))


def _codex_parts(payload):
    text = _text([dict(part, type="text") for part in payload.get("content") or [] if isinstance(part, dict)])
    if payload["role"] == "assistant":
        yield "agent", text
    elif reply := REPLY.fullmatch(text):
        # The agent wrote the question, so only the answer counts as the owner's words.
        try:
            answers = json.loads(reply[1])
        except ValueError:
            return
        for item in answers if isinstance(answers, list) else []:
            if isinstance(item, dict) and isinstance(item.get("answer"), str):
                yield "agent", str(item.get("question") or "")
                yield "owner", item["answer"]
    else:
        about = payload.get("internal_chat_message_metadata_passthrough")
        kinds = about.get("content_item_kinds") if isinstance(about, dict) else None
        # Codex labels what it adds itself, such as AGENTS.md. Older sessions carry no label.
        if (not isinstance(kinds, list) or set(kinds) <= {"user.text", "unknown"}) and _typed(None, text):
            yield "owner", text


def _codex(rows, root):
    about = next(rows).get("payload")
    # Subagents, side chats and scripted runs are not the owner talking to the project's agent.
    if not isinstance(about, dict) or about.get("source") not in ("cli", "vscode") \
            or about.get("thread_source") not in (None, "user") or not in_workspace(about.get("cwd"), root):
        return
    session = about.get("id") or about.get("session_id")
    for place, row in enumerate(rows):
        payload = row.get("payload")
        if row.get("type") == "response_item" and isinstance(payload, dict) and payload.get("type") == "message" \
                and payload.get("role") in ("user", "assistant"):
            yield "codex", session, payload.get("id") or f"{session}:{place}", _time(row), list(_codex_parts(payload))


def _opencode(path, root):
    with closing(sqlite3.connect(path.absolute().as_uri() + "?mode=ro", uri=True, timeout=5)) as db:
        sessions = [key for key, folder in db.execute("SELECT id, directory FROM session_v2 WHERE parent_id IS NULL")
                    if in_workspace(folder, root)]
        for session in sessions:
            for key, kind, at, data in db.execute(
                    "SELECT id, type, time_created, data FROM session_message WHERE session_id=? "
                    "AND type IN ('user', 'assistant') ORDER BY seq", (session,)).fetchall():
                if kind == "user":
                    text = json.loads(data).get("text")
                    parts = [("owner", text)] if isinstance(text, str) and _typed(None, text) else []
                else:
                    parts = [("agent", _text([json.loads(part) for part, in db.execute(
                        "SELECT data FROM session_part WHERE message_id=? AND type='text' ORDER BY ordinal", (key,))]))]
                # A forked session repeats earlier messages under new IDs.
                body = json.dumps([at, parts], ensure_ascii=False)
                yield "opencode", session, sha256(body.encode()).hexdigest()[:32], at / 1000, parts


def _messages(path, root):
    if path.suffix == ".db":
        return _opencode(path, root)
    rows = _rows(path)
    first = next(rows, None)
    if first is None:
        return iter(())
    rows = chain([first], rows)
    return _codex(rows, root) if first.get("type") == "session_meta" else _claude(rows, root)


def events(root, files, unread=None):
    """Owner messages, each after the agent's last reply before it, oldest first, as journal rows.

    Names of session files that could not be read are added to `unread`."""
    found, seen = [], set()
    for path in files:
        try:
            for place, (source, session, key, at, parts) in enumerate(list(_messages(path, root))):
                session = ident(session)
                parts = [(who, text) for who, text in parts if text.strip() and not text.startswith(LAUNCH)]
                # A resumed session repeats earlier rows under the same ID.
                if parts and isinstance(key, str) and key not in seen and at is not None and session:
                    seen.add(key)
                    found.append((at, str(path), place, source, session, key, parts))
        except (OSError, sqlite3.Error, ValueError, TypeError, AttributeError):
            if unread is None:
                raise
            unread.append(path.name)
    found.sort(key=lambda item: item[:3])
    journal, replies = [], {}

    def add(source, session, key, name, field, text, at):
        event = make_event(source, session, name, {field: text})
        event.update(received_at=at, imported=True)
        if name == "Stop":
            event["data"]["handoff_deferred"] = True  # Old work is not a handoff to review now.
        journal.append((event, f"import:{key}:{name}"))

    for at, _, _, source, session, key, parts in found:
        for number, (who, text) in enumerate(parts):
            if who == "agent":
                replies[session] = (f"{key}:{number}", text, at)
                continue
            if reply := replies.pop(session, None):
                add(source, session, reply[0], "Stop", "last_assistant_message", reply[1], reply[2])
            add(source, session, f"{key}:{number}", "UserPromptSubmit", "prompt", text, at)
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
    sessions = {(event["source"], event["session"]) for event in owners}
    return dict(sessions=len(sessions), owner_messages=len(owners),
                clients={name: count for name in CLIENTS if (count := sum(source == name for source, _ in sessions))},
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


def run(root, *, folder=None, clients=CLIENTS, share=(), yes=False, dry_run=False, micros=ALLOWANCE, client=None):
    """Import past sessions, draft the register and offer it for approval. Returns a process exit code."""
    live, old = captured(root)
    if live:
        raise ValueError("This project already has messages from supervised sessions, so older ones would be read out "
                         "of order. Build the register from what was captured with eye mission register --build")
    unread = []
    journal = events(root, session_files(root, folder, clients), unread)
    found = describe(journal)
    if unread:
        print(f"Left out {len(unread)} session file(s) that could not be read: {', '.join(sorted(set(unread))[:3])}")
    if not found["owner_messages"]:
        raise ValueError(f"No saved messages from {', '.join(CLIENTS[name] for name in clients)} found for {root}. Use --sessions FOLDER if they are elsewhere")
    print(f"Found {found['owner_messages']:,} of your messages in "
          f"{' and '.join(f'{count} {CLIENTS[name]}' for name, count in found['clients'].items())} session(s), "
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
