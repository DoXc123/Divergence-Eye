"""Declared capabilities for each coding client the launcher can start.

Keep launcher validation, cockpit controls and plugin documentation on this one
table. A capability is declared only when the shipped client path has it.

Delivery is not acknowledgement. A local delivery record shows that Eye offered
a finding. No client path currently reports that a person or agent received it,
so every `acknowledgement` stays None until one can prove receipt.
"""

EXECUTABLES = {"claude-code": "claude", "codex": "codex", "opencode": "opencode"}

STAGES = {
    "capture": "hooks record events in the local journal",
    "advisory": "how a finding reaches the client: hook, plugin or none",
    "acknowledgement": "client-reported receipt of an advisory; none today",
    "steer_flag": "--steer enables advisory delivery through the hook or plugin",
    "protect": "file-tool writes to protected paths are refused with a reason before they run",
    "begin_prompt": "the launcher sends the first assignment automatically",
}

CAPABILITIES = {
    "claude-code": {
        "capture": True,
        "advisory": "hook",   # additionalContext on an eligible parent hook
        "acknowledgement": None,
        "steer_flag": True,   # --steer turns advisory delivery on
        "protect": True,      # a PreToolUse refusal; project_lock covers the shell for every client
        "begin_prompt": True,
    },
    "codex": {
        "capture": True,
        "advisory": None,
        "acknowledgement": None,
        "steer_flag": False,
        "protect": False,
        "begin_prompt": True,
    },
    "opencode": {
        "capture": True,
        "advisory": "plugin",  # with --steer, the plugin injects advice after completed tools
        "acknowledgement": None,
        "steer_flag": True,
        "protect": False,
        "begin_prompt": False,
    },
}


def capabilities(client):
    try:
        return dict(CAPABILITIES[client])
    except KeyError:
        raise ValueError(f"Unsupported coding client: {client}") from None


def supports(client, capability):
    return bool(capabilities(client).get(capability))


def table():
    return {client: capabilities(client) for client in CAPABILITIES}
