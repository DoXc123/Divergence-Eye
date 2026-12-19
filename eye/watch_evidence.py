"""Local evidence rules shared by capture, handoff review and the mission verifier."""
from hashlib import sha256
import json
import re

from . import registry
from .mission import file_digest

WRITES = ("Write", "Edit", "write_file", "edit_file", "write", "edit")


def edit_state(event):
    data = event.get("data", {})
    if not isinstance(data, dict) or data.get("tool_name") not in WRITES:
        return None
    kind = event.get("event")
    if kind == "PreToolUse":
        # The client never runs a call that Eye refused, so no outcome will follow.
        return "refused" if data.get("executed") is False else "attempted"
    if kind == "PostToolUseFailure":
        return "failed"
    if kind != "PostToolUse":
        return None
    if data.get("executed") is False:
        return "attempted"
    result = data.get("tool_response")
    if isinstance(result, dict):
        if (result.get("error") or result.get("is_error") or result.get("success") is False
                or result.get("status") in ("error", "failed", "failure")):
            return "failed"
        files = result.get("metadata", {}).get("files") if isinstance(result.get("metadata"), dict) else None
        if isinstance(files, list) and files:
            states = {item.get("status") for item in files if isinstance(item, dict)}
            if states & {"error", "failed", "failure"}:
                return "failed"
            if states & {"modified", "created", "updated"}:
                return "completed"
        # Claude Code returns structured file changes, often without a success flag.
        if (result.get("success") is True or result.get("filePath") and
                (result.get("type") in ("create", "update") or result.get("structuredPatch"))):
            return "completed"
        # The OpenCode plugin marks a call executed only when the client reports it completed.
        if event.get("source") == "opencode" and data.get("executed") is True:
            return "completed"
    if isinstance(result, str):
        if re.search(r"\b(error|failed|failure|denied)\b", result, re.I):
            return "failed"
        if re.fullmatch(r"ok|success|written|edited", result.strip(), re.I):
            return "completed"
    return "incomplete"


def incomplete(events):
    """Distinguish a missing outcome from the normal pre-hook of a completed call."""
    pending = set()
    for event in events:
        state = edit_state(event)
        if event["event"] == "CaptureGap" or state == "incomplete":
            return True
        if state in (None, "refused"):
            continue
        data = event["data"]
        tool_id = data.get("tool_use_id")
        if not isinstance(tool_id, str):
            continue
        key = (event.get("agent"), tool_id)
        if event["event"] == "PreToolUse":
            pending.add(key)
        else:
            pending.discard(key)
    return bool(pending)


# Only the leading command is unconditional. Never infer targets from later
# commands, shell expansions, or filenames embedded in the substitution.
_SED_EDIT = re.compile(
    r"^[ \t]*sed[ \t]+-i[ \t]+'s/[^'\n]+'[ \t]+"
    r"(?P<file>[\w./][\w./-]*)[ \t]*(?:&&|\Z)"
)


def shell_target(event, root):
    data = event["data"]
    if (event.get("source") != "claude-code" or data.get("tool_name") != "Bash"
            or data.get("executed") is False):
        return None
    args = data.get("tool_input")
    command = args.get("command") if isinstance(args, dict) else None
    cwd = data.get("cwd_relative")
    if not isinstance(command, str) or not isinstance(cwd, str):
        return None
    match = _SED_EDIT.match(command)
    return project_path(root, str(root / cwd / match["file"])) if match else None


def completed_paths(event, root):
    """Paths eligible for linking to an observed change and same-turn advice."""
    if edit_state(event) == "completed":
        path = target(event, root)
        return [path] if path else []
    data = event["data"]
    if (event.get("event") != "PostToolUse" or event.get("source") != "claude-code"
            or data.get("tool_name") != "Bash" or data.get("executed") is False):
        return []
    result = data.get("tool_response")
    if (not isinstance(result, dict) or result.get("interrupted") is not False
            or result.get("backgroundTaskId") or result.get("error") or result.get("exitCode", 0) != 0):
        return []
    if "bashEditDiff" in result:
        diff = result["bashEditDiff"]
        names = diff.get("changedFiles") if isinstance(diff, dict) else None
        if not isinstance(names, list):
            return []
        return list(dict.fromkeys(path for name in names if (path := project_path(root, name))))
    path = shell_target(event, root)
    return [path] if path else []


def target(event, root):
    args = event["data"].get("tool_input")
    name = (args.get("file_path") or args.get("path")) if isinstance(args, dict) else None
    return project_path(root, name)


FILE_TOOLS = ("Write", "Edit", "MultiEdit", "NotebookEdit")


def protected_target(payload, root, protected):
    """The protected project path a file tool is about to write, following symlinks and `..`."""
    args = payload.get("tool_input")
    if payload.get("tool_name") not in FILE_TOOLS or not isinstance(args, dict):
        return None
    name = args.get("file_path") or args.get("notebook_path")
    if not isinstance(name, str) or not name.strip() or "\0" in name:
        return None
    root = root.resolve()
    written = root / name
    for path in (written.parent.resolve() / written.name, written.resolve()):
        if path.is_relative_to(root) and registry.covers(protected, path.relative_to(root).as_posix()):
            return path.relative_to(root).as_posix()
    return None


def project_path(root, name):
    if not isinstance(name, str) or not name.strip() or "\0" in name:
        return None
    path = root / name
    if ".." in path.parts or not path.is_relative_to(root) or path == root:
        return None
    return path.relative_to(root).as_posix()


def candidate(events, root):
    """Fingerprint the latest captured change per path and the corresponding local bytes."""
    changes = {}
    for e in events:
        if edit_state(e) == "completed":
            name = target(e, root)
            if name:
                changes[name] = dict(seq=e["seq"], event=registry.digest(e))
    for name in changes:
        changes[name]["file"] = file_digest(root, name)
    return changes


def matches(event, change, root, name):
    args = event["data"]["tool_input"]
    if not change or change["seq"] != event["seq"] or not change["file"]:
        return False
    if event["data"]["tool_name"] in ("Write", "write_file", "write"):
        content = args.get("content")
        return isinstance(content, str) and sha256(content.encode()).hexdigest() == change["file"]
    new = args.get("new_string", args.get("newString"))
    old = args.get("old_string", args.get("oldString"))
    try:
        return bool(new and isinstance(new, str) and new != old
                    and new.encode() in (root / name).read_bytes())
    except OSError:
        return False


def boundaries(book, events):
    """Map each approved registry revision to its original parent event, never a worker."""
    by_seq = {e["seq"]: e for e in events}
    mapping = {}
    last = 0
    for entry in book["entries"]:
        match = re.fullmatch(r"event:([1-9][0-9]*)", entry["source"])
        seq = int(match[1]) if match else 0
        e = by_seq.get(seq)
        if (not e or seq <= last or e["session"] != book["project"] or e["agent"] != "parent"
                or e["event"] != "UserPromptSubmit" or entry["authority"] != "human"
                or entry["text"] != e["data"].get("prompt")):
            raise ValueError("Registry sources must match ordered parent prompts in this session")
        mapping[seq] = entry
        last = seq
    return mapping


def disposition(alert, events, book, root, changes):
    """Only a review of a current, registered change can reach the advisory hook."""
    if not book or alert["kind"] != "drift":
        return dict(status="proposal")
    try:
        mapped = boundaries(book, events)
    except ValueError:
        return dict(status="unresolved authority")
    act = next(e for e in events if e["seq"] == alert["act_seq"])
    name = target(act, root)
    entry = mapped.get(alert["related_seq"])
    if not name or not entry or edit_state(act) != "completed" or act.get("session") != book["project"]:
        return dict(status="unresolved evidence")
    args = act["data"]["tool_input"]
    value = args.get("content") if act["data"]["tool_name"] in ("Write", "write_file") else args.get("new_string")
    if not isinstance(value, str) or not value.strip() or (
            alert["quote"] not in value and value not in alert["quote"]
            and json.dumps(value, ensure_ascii=False) not in alert["quote"]):
        return dict(status="unresolved quote")
    if any(e["event"] == "UserPromptSubmit" and e["agent"] == "parent" and e["seq"] not in mapped
           for e in events):
        return dict(status="unregistered prompt")
    timeline = [e for e in events if e["seq"] in mapped or e["seq"] == act["seq"]]
    if any("source_at" in e for e in timeline):
        times = [e.get("source_at") for e in timeline]
        if any(type(t) not in (int, float) for t in times) or times != sorted(set(times)):
            return dict(status="uncertain order")
    at = max((v["seq"] for k, v in mapped.items() if k < act["seq"]), default=0)
    state = registry.resolve(book, entry["rule"], at=at, target=name)
    proof = dict(rule=entry["id"], revision=registry.digest(book), boundary=at,
                 path=name, session=act["session"], event_hash=registry.digest(act))
    if state["status"] != "active" or state["entries"] != [entry["id"]]:
        return dict(proof, status="not governing")
    if state["exceptions"]:
        return dict(proof, status="scoped exception", exceptions=state["exceptions"])
    if (any(e["event"] == "CaptureGap" for e in events) or max(mapped) > act["seq"]
            or not matches(act, changes.get(name), root, name)):
        return dict(proof, status="stale or incomplete")
    return dict(proof, status="eligible", candidate=changes[name]["file"])
