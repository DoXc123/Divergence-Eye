"""Validate and sanitize events at the local watcher boundary."""

from __future__ import annotations

import json
import math
import os
from pathlib import Path
import re
import sqlite3
import sys
import time

from .watch_feed import WORKSPACE_ENV, state_path

EVENT_FIELDS = {
    "SessionStart": ("source", "model", "agent_type"),
    "UserPromptSubmit": ("prompt",),
    "DelegatedPrompt": ("prompt",),
    "PreToolUse": ("tool_name", "tool_use_id", "tool_input", "executed"),
    "PostToolUse": ("tool_name", "tool_use_id", "tool_input", "tool_response", "executed", "child_agent_id"),
    "PostToolUseFailure": ("tool_name", "tool_use_id", "tool_input", "error", "is_interrupt", "executed"),
    "SubagentStart": ("agent_type",),
    "AssistantMessage": ("text",),
    "SubagentStop": ("agent_type", "last_assistant_message", "outcome", "error"),
    "SubagentNotification": ("tool_use_id", "outcome", "last_assistant_message"),
    "Stop": ("last_assistant_message", "outcome", "error"),
    "SessionEnd": ("reason",),
    "PreCompact": ("trigger",),
    "PostCompact": ("trigger",),
    "Interrupt": ("reason",),
    "CaptureGap": ("reason",),
}
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}\Z")
TEXT_LIMIT = 400_000      # per captured string; long ticket reads must reach the reviewer whole
HOOK_LIMIT = 2_000_000
PRIVATE_KEY = re.compile(r"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----[\s\S]*?"
                         r"(?:-----END (?:[A-Z0-9 ]+ )?PRIVATE KEY-----|\Z)")
TOKEN = re.compile(r"(?i)\b(?:sk-[a-z0-9_-]{12,}|gh[pousr]_[a-z0-9_]{12,}|github_pat_[a-z0-9_]{12,}|bearer\s+[^\s,;]+)")
SECRET_ASSIGNMENT = re.compile(
    r"""(?i)(\b[\w-]*(?:api[_-]?key|token|password|secret|credential)[\w-]*["']?\s*[:=]\s*)"""
    r"""(?:"[^"\r\n]*"|'[^'\r\n]*'|[^\s,;}]+)"""
)
SENSITIVE_FIELD = re.compile(
    r"(?i)(api[_-]?key|password|secret|credential|authorization|(?:access|refresh|auth)[_-]?token|"
    r"private[_-]?key|^token$|^cookie$)"
)
SENSITIVE_PATH = re.compile(
    r"(?:^|[/\\])(?:\.env(?:\.[^/\\]+)?|secrets|credentials[^/\\]*\.json|credentials|"
    r"id_(?:rsa|ed25519)|[^/\\]+\.(?:pem|key))(?:$|[/\\])", re.I,
)


def redact(value, depth=0):
    if depth >= 24:
        return "[truncated nesting]"
    if isinstance(value, str):
        value = PRIVATE_KEY.sub("[redacted private key]", value)
        value = TOKEN.sub("[redacted token]", value)
        value = SECRET_ASSIGNMENT.sub(r"\1[redacted]", value)
        return value if len(value) <= TEXT_LIMIT else value[:TEXT_LIMIT] + " [truncated]"
    if isinstance(value, dict):
        return {redact(key): "[redacted]" if SENSITIVE_FIELD.search(key) else redact(item, depth + 1)
                for key, item in value.items()}
    if isinstance(value, list):
        return [redact(item, depth + 1) for item in value[:200]]
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


def ident(value):
    return value if isinstance(value, str) and ID.fullmatch(value) else None


def in_workspace(cwd, workspace: Path) -> bool:
    if not isinstance(cwd, str) or not cwd or not Path(cwd).is_absolute():
        return False
    try:
        return Path(cwd).resolve().is_relative_to(workspace.resolve())
    except (OSError, RuntimeError, ValueError):
        return False


def protected_input(inputs) -> bool:
    if not isinstance(inputs, dict):
        return False
    for key in ("file_path", "filePath", "path", "filename", "file", "target_file"):
        value = inputs.get(key)
        if isinstance(value, str) and SENSITIVE_PATH.search(value):
            return True
    command = inputs.get("command", inputs.get("patchText"))
    if isinstance(command, str):
        # Also recognizes paths on apply_patch file headers.
        return any(SENSITIVE_PATH.search(word) for word in re.split(r"""[\s"'`<>;|&()]+""", command))
    return False


def make_event(source, session, event, fields, *, agent=None, parent=None, prompt_id=None):
    """Use the root session as the feed key and preserve the immediate parent independently."""
    data = {field: fields[field] for field in EVENT_FIELDS[event] if fields.get(field) is not None}
    if protected_input(data.get("tool_input")):
        data["tool_input"] = "[redacted protected path input]"
        for field in ("tool_response", "error"):
            if field in data:
                data[field] = "[redacted protected path output]"
    return {
        "version": 1, "source": source, "session": session, "agent": agent or "parent",
        "parent_session": parent, "event": event, "received_at": time.time(),
        "prompt_id": redact(prompt_id), "data": redact(data),
    }


def command_hook(capture, *, codex=False) -> int:
    workspace = os.environ.get(WORKSPACE_ENV)
    if not workspace:
        return 0
    payload = None
    try:
        raw = sys.stdin.buffer.read(HOOK_LIMIT + 1)
        if len(raw) > HOOK_LIMIT:
            print("Divergence Eye skipped a hook payload above the capture limit.", file=sys.stderr)
            return 1
        payload = json.loads(raw)
        failed = None
        for item in payload if isinstance(payload, list) else [payload]:
            try:
                capture(item, Path(workspace).expanduser(), state_path())
            except (sqlite3.Error, ValueError) as error:
                failed = error  # One bad event does not drop the rest of its batch.
        if failed:
            raise failed
    except (OSError, sqlite3.Error, ValueError, RecursionError):
        print("Divergence Eye could not record a hook event.", file=sys.stderr)
        return 1
    if codex and isinstance(payload, dict) and payload.get("hook_event_name") == "Stop":
        print("{}")
    return 0


def capture_command(payload, workspace, source, supported):
    if not isinstance(payload, dict):
        return None
    name = payload.get("hook_event_name")
    native_session = ident(payload.get("session_id"))
    if (not isinstance(name, str) or name not in supported
            or not native_session or not in_workspace(payload.get("cwd"), workspace)):
        return None
    agent = ident(payload.get("agent_id"))
    if name == "UserPromptSubmit" and agent:
        name = "DelegatedPrompt"
    session = native_session if source == "claude-code" else f"{source}/{native_session}"
    event = make_event(source, session, name, payload, agent=agent, parent=session if agent else None,
                       prompt_id=payload.get("prompt_id"))
    if source == "claude-code" and event["data"].get("tool_name") == "Bash":
        event["data"]["cwd_relative"] = Path(payload["cwd"]).resolve().relative_to(workspace.resolve()).as_posix()
    return event
