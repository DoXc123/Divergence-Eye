"""Declared capabilities for each coding client the launcher can start.

Keep launcher validation, cockpit controls and plugin documentation on this one
table. A capability is declared only when the shipped client path has it.
"""

EXECUTABLES = {"claude-code": "claude", "codex": "codex", "opencode": "opencode"}

CAPABILITIES = {
    "claude-code": {
        "capture": True,
        "advisory": "hook",   # additionalContext on an eligible parent hook
        "steer_flag": True,   # --steer turns advisory delivery on
        "begin_prompt": True,
    },
    "codex": {
        "capture": True,
        "advisory": None,
        "steer_flag": False,
        "begin_prompt": True,
    },
    "opencode": {
        "capture": True,
        "advisory": "plugin",  # the plugin injects advice after completed tools
        "steer_flag": False,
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
