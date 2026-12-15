"""Let Savant review this project's own build from a Claude Code transcript.

The capture plugin only loads when a session starts. This reads the transcript of a
session already under way into the same watcher journal, then runs one checkpoint.

    python3 -m eye.build_review SESSION.jsonl --db DB --ledger LEDGER.json          # preview, local only
    python3 -m eye.build_review SESSION.jsonl --db DB --ledger LEDGER.json --send --hash HASH   # review with Savant

Only --send contacts the provider. The key is read in-process and never printed.
"""
from __future__ import annotations

import argparse
from contextlib import nullcontext
import math
import json
from pathlib import Path
import re
import subprocess
import time

from . import handoff, mission, mission_control as control, registry
from .mission import atomic, canonical, digest, now
from .contract import api_tokens
from .watch_capture import make_event, redact
from .watch_feed import (MAX_INPUT_TOKENS, ROLE, SavantReview, journal, read_events,
                         record_many, validate_alerts)

MAX_OUTPUT = 64_000
KEY_FILE = Path("~/.config/subq/key")
RATES = {"input": 0.10, "cached": 0.01, "output": 0.50}  # USD per million, list price
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
ADDRESS = re.compile(r"\b(?!127\.0\.0\.1\b)(?!0\.0\.0\.0\b)(?:\d{1,3}\.){3}\d{1,3}\b")
GITHUB_OWNER = re.compile(r"(github\.com[/:])[\w.-]+")


def private_terms(root: Path) -> list[str]:
    """Names that identify the operator, taken from this checkout's Git identity."""
    terms = []
    for key in ("user.name", "user.email"):
        try:
            value = subprocess.run(["git", "config", key], cwd=root, capture_output=True,
                                   text=True, timeout=10).stdout.strip()
        except (OSError, subprocess.TimeoutExpired):
            continue
        value = value.split("@")[0]
        if len(value) >= 3:
            terms.append(value)
    return terms


def scrub(value, terms=(), home=None):
    """Remove home paths, addresses and operator names before anything is journalled."""
    home = home or str(Path.home())
    if isinstance(value, str):
        value = value.replace(home, "~")
        value = value.replace(home.replace("/", "-"), "-home")
        value = EMAIL.sub("[email]", value)
        value = ADDRESS.sub("[address]", value)
        value = GITHUB_OWNER.sub(r"\1[owner]", value)
        for term in terms:
            value = re.sub(rf"\b{re.escape(term)}\b", "[operator]", value, flags=re.I)
        return value
    if isinstance(value, dict):
        return {scrub(k, terms, home): scrub(v, terms, home) for k, v in value.items()}
    if isinstance(value, list):
        return [scrub(item, terms, home) for item in value]
    return value


def _text(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(b.get("text", "") for b in content
                         if isinstance(b, dict) and b.get("type") == "text")
    return ""


def transcript_events(lines, session: str, terms=()):
    """Yield (event, source_id). Only a human turn may become a user requirement."""
    calls = {}

    def event(name, key, fields, stamp):
        made = make_event("claude-code", session, name, scrub(fields, terms))
        made["received_at"] = stamp
        return made, f"{name}:{key}"

    for line in lines:
        try:
            entry = json.loads(line)
        except ValueError:
            continue  # the live transcript can end part way through a line
        if not isinstance(entry, dict) or entry.get("isSidechain") or entry.get("isMeta"):
            continue
        kind, uid, stamp = entry.get("type"), entry.get("uuid"), entry.get("timestamp")
        if not uid:
            continue
        if kind == "attachment":
            item = entry.get("attachment") or {}
            origin = item.get("origin") or {}
            if item.get("type") == "queued_command" and origin.get("kind") == "human":
                yield event("UserPromptSubmit", uid, {"prompt": item.get("prompt")}, stamp)
            continue
        content = (entry.get("message") or {}).get("content")
        if kind == "user":
            origin = entry.get("origin")
            if isinstance(origin, dict) and origin.get("kind") == "human":
                yield event("UserPromptSubmit", uid, {"prompt": _text(content)}, stamp)
            for block in content if isinstance(content, list) else []:
                if isinstance(block, dict) and block.get("type") == "tool_result":
                    call = block.get("tool_use_id")
                    name, inputs = calls.get(call, ("unknown", None))
                    result = _text(block.get("content"))
                    failed = bool(block.get("is_error"))
                    fields = {"tool_name": name, "tool_use_id": call, "tool_input": inputs}
                    fields["error" if failed else "tool_response"] = result
                    yield event("PostToolUseFailure" if failed else "PostToolUse", call, fields, stamp)
        elif kind == "assistant":
            for index, block in enumerate(content if isinstance(content, list) else []):
                if block.get("type") == "text" and block.get("text", "").strip():
                    yield event("AssistantMessage", f"{uid}:{index}", {"text": block["text"]}, stamp)
                elif block.get("type") == "tool_use":
                    calls[block.get("id")] = (block.get("name"), block.get("input"))
                    yield event("PreToolUse", block.get("id"), {
                        "tool_name": block.get("name"), "tool_use_id": block.get("id"),
                        "tool_input": block.get("input")}, stamp)


def usd(usage: dict) -> float:
    cached = (usage.get("prompt_tokens_details") or {}).get("cached_tokens") or 0
    fresh = (usage.get("prompt_tokens") or 0) - cached
    return (fresh * RATES["input"] + cached * RATES["cached"]
            + (usage.get("completion_tokens") or 0) * RATES["output"]) / 1e6


VERDICTS = ("confirmed", "rejected", "withdrawn", "disputed")


def governing_header(records: dict, terms=()) -> str:
    """Include scope and superseded history. Registry sequence is not transcript time."""
    entries = [redact(scrub(entry, terms)) for entry in records["entries"]]
    return ("Recorded requirements for context. Registry order is separate from captured event order. "
            "Never infer an effective event from a registry sequence number. If timing is unclear, "
            "abstain. Cite only captured events.\n" + canonical(entries) + "\nCaptured events:\n")


def dispose(ledger: Path, number: int, finding: int, verdict: str, note: str, *,
            root: Path | None = None, checker="", checks=None, files=None) -> dict:
    """Keep earlier decisions and require an independent test run to record a repair."""
    if verdict not in VERDICTS or not note.strip():
        raise ValueError(f"Give a note and a verdict from {', '.join(VERDICTS)}")
    history = json.loads(ledger.read_text(encoding="utf-8"))
    if not (0 <= number < len(history) and 0 <= finding < len(history[number]["findings"])):
        raise ValueError("No such finding")
    item = history[number]["findings"][finding]
    receipt = None
    if checks or files or checker:
        if verdict != "confirmed" or not root or not checks or not files or checker in ("lead", "worker"):
            raise ValueError("A confirmed repair needs a separate checker, files and checks")
        receipt = handoff.check_receipt(root, checker, checks, files)
    if "disposition" in item:
        item.setdefault("earlier", []).append(item["disposition"])
    item["disposition"] = dict(verdict=verdict, note=note, check=receipt,
                               repaired=bool(receipt and receipt["passed"]), at=now())
    atomic(ledger, json.dumps(history, indent=2, ensure_ascii=False) + "\n")
    return item


class Replay:
    """A recorded answer standing in for the model. No network, no key, same validation."""
    usage: dict = {}

    def __init__(self, path: Path):
        self.answer = json.loads(path.read_text(encoding="utf-8"))

    def __call__(self, feed: str) -> dict:
        return self.answer


def queue(ledger: Path) -> list[dict]:
    """Findings still owed a decision. A disputed one goes to the human."""
    history = json.loads(ledger.read_text(encoding="utf-8")) if ledger.exists() else []
    waiting = []
    for number, entry in enumerate(history):
        for index, finding in enumerate(entry["findings"]):
            done = finding.get("disposition") or {}
            owner = "lead" if not done else "human" if done["verdict"] == "disputed" else None
            if done and done["verdict"] == "confirmed" and not done["repaired"]:
                owner = "verifier"
            if owner:
                waiting.append(dict(checkpoint=number, finding=index, label=entry["label"],
                                    owner=owner, kind=finding["kind"],
                                    why=finding["why"], quote=finding["quote"]))
    return waiting


def checkpoint(transcript: Path, database: Path, ledger: Path, *, send: bool, label: str,
               max_usd: float, terms=(), reviewer=None, records: dict | None = None,
               packet: Path | None = None, expected: str | None = None,
               project=None, task: str | None = None) -> dict:
    plan_hash = ""
    if project:
        if records is not None or not task:
            raise ValueError("A mission review needs --task and uses the approved registry")
        plan = project.plan()
        mission.task(plan, task)
        plan_hash = digest(plan)
        records = plan.get("registry")
        if not records:
            raise ValueError("Approve a requirement registry for mission review first")
    session = digest(str(transcript.resolve()))[:24]
    with transcript.open(encoding="utf-8") as handle:
        captured = list(transcript_events(handle, session, terms))
    record_many(database, captured)
    with journal(database) as connection:
        events = read_events(connection, session)
    if [event for event, _ in captured] != [{k: v for k, v in e.items() if k != "seq"} for e in events]:
        raise ValueError("Transcript differs from the journal. Inspect the source and use a fresh database")
    if not events:
        raise ValueError("The transcript holds no reviewable events")
    feed = "\n".join(json.dumps(event, ensure_ascii=False) for event in events)
    header = governing_header(records, terms) if records else ""
    if project:
        header = f"Approved plan {plan_hash}, task {task}.\n" + header
    body = header + feed
    messages = [dict(role="system", content=ROLE), dict(role="user", content=body)]
    estimate = api_tokens(len(ROLE) + len(body))
    # Conservative UTF-8 byte allowance plus room for message framing and schema.
    allowance = len(canonical(messages).encode()) + 4096
    ceiling = usd({"prompt_tokens": allowance, "completion_tokens": MAX_OUTPUT})
    summary = dict(label=label, events=len(events), through=events[-1]["seq"],
                   instructions=sum(e["event"] == "UserPromptSubmit" for e in events),
                   estimated_input_tokens=estimate, list_price_ceiling_usd=round(ceiling, 6),
                   registry=digest(records) if records else "", packet_hash=digest(messages))
    if project:
        summary.update(plan=plan_hash, task=task, budget=control.accounting(project, plan))
    if packet:
        if packet.resolve() in {path.resolve() for path in (transcript, database, ledger)}:
            raise ValueError("Write the preview to a separate file")
        atomic(packet, json.dumps(messages, indent=2, ensure_ascii=False) + "\n")
    if not send:
        return dict(summary, sent=False)
    replay = isinstance(reviewer, Replay)
    adapter = "replay" if replay else "savant"
    if not replay:
        if reviewer is None and expected != summary["packet_hash"]:
            raise ValueError("Inspect the current packet before sending and supply --hash")
        if not math.isfinite(max_usd) or ceiling > max_usd:
            raise ValueError(f"Review could cost ${ceiling:.6f}, above the ${max_usd} limit")
        if estimate > MAX_INPUT_TOKENS:
            raise ValueError("Captured history exceeds the supported model context")
    history = json.loads(ledger.read_text(encoding="utf-8")) if ledger.exists() else []
    previous = [e for e in history if e.get("adapter") == adapter and e.get("session") == session
                and e["registry"] == summary["registry"] and e.get("plan", "") == plan_hash
                and e.get("task") == task]
    if not replay and any(e["packet_hash"] == summary["packet_hash"] for e in previous):
        return dict(summary, sent=False, note="Nothing new since the last review")
    if reviewer is None:
        reviewer = SavantReview(KEY_FILE.expanduser().read_text().strip(), session, max_tokens=MAX_OUTPUT)
    if project and not replay:
        reservation = control.reserve(project, plan_hash, math.ceil(ceiling * 1e6), summary["packet_hash"])
    started = time.monotonic()
    answer = reviewer(body)
    usage = getattr(reviewer, "usage", {}) or {}
    if project and not replay and usage.get("prompt_tokens") and usage.get("completion_tokens") is not None:
        control.settle(project, reservation, math.ceil(usd(usage) * 1e6), usage, time.monotonic() - started)
    by_seq = {event["seq"]: event for event in events}

    def identity(item):
        return item["kind"], item["act_seq"], item["related_seq"]

    # A decision may have arrived while the provider was working.
    history = json.loads(ledger.read_text(encoding="utf-8")) if ledger.exists() else []
    known = {identity(f) for entry in previous for f in entry["findings"]}
    findings = [dict(alert, act_event=by_seq[alert["act_seq"]]["event"],
                     related_event=by_seq[alert["related_seq"]]["event"])
                for alert in validate_alerts(answer, events) if identity(alert) not in known]
    entry = dict(summary, sent=not replay, session=session, adapter=adapter, at=now(),
                 seconds=round(time.monotonic() - started, 1), usage=usage,
                 list_price_usd=round(usd(usage), 5), returned=len(answer["alerts"]), findings=findings)
    if project:
        with control.locked(project) as current:
            if digest(current) == plan_hash:
                summary = dict(packet=entry["packet_hash"], adapter=adapter,
                               citations=[(a["act_seq"], a["related_seq"]) for a in findings])
                entry["event"] = project.event(current["version"], "review", canonical(summary), task,
                                               "Replay" if replay else "Savant")
            else:
                entry["note"] = "Revision changed during review. Do not deliver."
    atomic(ledger, json.dumps(history + [entry], indent=2, ensure_ascii=False) + "\n")
    return entry


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("transcript", type=Path, nargs="?")
    parser.add_argument("--db", type=Path)
    parser.add_argument("--project", type=Path, help="bind to an approved mission and its review budget")
    parser.add_argument("--task", help="milestone for a project review")
    parser.add_argument("--packet", type=Path, help="write the exact private messages locally")
    parser.add_argument("--hash", help="packet hash from preview, required with --send")
    parser.add_argument("--decide", type=int, nargs=2, metavar=("CHECKPOINT", "FINDING"))
    parser.add_argument("--verdict", choices=VERDICTS)
    parser.add_argument("--note", default="")
    parser.add_argument("--checker", default="")
    parser.add_argument("--check", action="append", help="run a trusted unittest file to verify the repair")
    parser.add_argument("--file", action="append", help="repaired project file")
    parser.add_argument("--ledger", type=Path, required=True)
    parser.add_argument("--label", default="checkpoint")
    parser.add_argument("--registry", type=Path, help="recorded requirements to review against")
    parser.add_argument("--send", action="store_true", help="send the captured events to the SubQ API")
    parser.add_argument("--replay", type=Path, help="use a recorded answer instead of the provider")
    parser.add_argument("--queue", action="store_true", help="list findings that still need a decision")
    parser.add_argument("--max-usd", type=float, default=0.50, help="refuse a review that could cost more")
    args = parser.parse_args(argv)
    if sum(map(bool, (args.send, args.replay, args.queue, args.decide))) > 1:
        parser.error("Choose one of --send, --replay, --queue or --decide")
    if args.queue:
        print(json.dumps(queue(args.ledger), indent=2, ensure_ascii=False))
        return
    try:
        if args.decide:
            result = dispose(args.ledger, *args.decide, args.verdict, args.note, root=Path.cwd(),
                             checker=args.checker, checks=args.check, files=args.file)
            print(json.dumps(result, indent=2, ensure_ascii=False))
            return
        if not args.transcript or not args.db:
            parser.error("Provide a transcript and --db")
        if bool(args.project) != bool(args.task):
            parser.error("Use --project and --task together")
        with mission.project(args.project) if args.project else nullcontext() as project:
            result = checkpoint(args.transcript, args.db, args.ledger, send=args.send or bool(args.replay),
                                project=project, task=args.task, label=args.label, packet=args.packet,
                                expected=args.hash, reviewer=Replay(args.replay) if args.replay else None,
                                max_usd=args.max_usd, terms=private_terms(Path.cwd()),
                                records=registry.load(args.registry) if args.registry else None)
    except (ValueError, OSError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
