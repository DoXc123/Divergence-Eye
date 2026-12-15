"""Translate Codex command hooks into local divergence-watch events."""

import hashlib
import json

from .watch_capture import capture_command, command_hook, ident
from .watch_feed import record

EVENTS = {
    "SessionStart", "UserPromptSubmit", "PreToolUse", "PostToolUse", "SubagentStart", "SubagentStop",
    "Stop", "SessionEnd", "PreCompact", "PostCompact", "Interrupt",
}


def event_id(payload, event, turn):
    name = event["event"]
    is_prompt = name in {"UserPromptSubmit", "DelegatedPrompt"}
    if name in {"PreToolUse", "PostToolUse"}:
        call = ident(payload.get("tool_use_id"))
        if call:
            return f"{name}:{event['agent']}:{call}"
    if is_prompt:
        prompt = ident(payload.get("prompt_id"))
        if prompt:
            return f"{name}:{event['agent']}:{prompt}"
    # Codex has a turn ID on these hooks, and can report several distinct messages in a turn.
    if turn and (is_prompt or name in {"Stop", "SubagentStop"}):
        text = payload.get("prompt" if is_prompt else "last_assistant_message")
        if isinstance(text, str):
            digest = hashlib.sha256(text.encode("utf-8", errors="surrogatepass")).hexdigest()
            return f"{name}:{turn}:{event['agent']}:{digest}"
    if name == "SubagentStart" and event["parent_session"]:
        return f"{name}:{event['agent']}"
    return None


def spawned_agent(event):
    if event["event"] != "PostToolUse":
        return None
    data = event["data"]
    if data.get("tool_name") not in ("spawn_agent", "collaborationspawn_agent"):
        return None
    response = data.get("tool_response")
    if isinstance(response, str):
        try:
            response = json.loads(response)
        except (ValueError, RecursionError):
            return None
    return ident(response.get("agent_id")) if isinstance(response, dict) else None


def capture(payload, workspace, database) -> bool:
    event = capture_command(payload, workspace, "codex", EVENTS)
    if event is None:
        return False
    turn = ident(payload.get("turn_id"))
    if turn:
        event["turn_id"] = turn
    child = spawned_agent(event)
    if child:
        event["data"]["child_agent_id"] = child
    record(database, event, event_id(payload, event, turn))
    return True


def main() -> int:
    return command_hook(capture, codex=True)


if __name__ == "__main__":
    raise SystemExit(main())
