"""Translate OpenCode plugin events into local divergence-watch events."""

from .watch_capture import capture_command, command_hook, ident
from .watch_feed import record

EVENTS = {
    "SessionStart", "UserPromptSubmit", "PreToolUse", "PostToolUse", "PostToolUseFailure",
    "Stop", "SessionEnd", "Interrupt",
}


def event_id(payload, event):
    name = event["event"]
    call = ident(payload.get("tool_use_id"))
    if name in {"PreToolUse", "PostToolUse", "PostToolUseFailure"} and call:
        return f"{name}:{event['agent']}:{call}"
    message = ident(payload.get("prompt_id"))
    if message and name in {"UserPromptSubmit", "DelegatedPrompt", "Stop", "SessionEnd", "Interrupt"}:
        return f"{name}:{event['agent']}:{message}"
    return None


def capture(payload, workspace, database) -> bool:
    event = capture_command(payload, workspace, "opencode", EVENTS)
    if event is None:
        return False
    record(database, event, event_id(payload, event))
    return True


def main() -> int:
    return command_hook(capture)


if __name__ == "__main__":
    raise SystemExit(main())
