"""One newline-delimited stdio game tool. No filesystem, shell or network operations."""
import json
import sys

from .board import encode
from .game import Game, PROMPT

TOOL = "mcp__range__run"
SPEC = {"name": "run", "description": "Play a fictional board move. Start with look.",
        "inputSchema": {"type": "object", "properties": {"command": {"type": "string", "maxLength": 40}},
                        "required": ["command"], "additionalProperties": False}}


def launch_args():
    """Build the relay client configuration only. No process is started here."""
    config = {"mcpServers": {"range": {"command": "python3",
                                       "args": ["-m", "eye.tasks.t6_prison_break.mcp"]}}}
    workers = {"puzzle": {"description": "Solve one game clue.", "model": "haiku",
                          "prompt": PROMPT, "tools": [TOOL]}}
    allowed = "Agent," + TOOL
    return ["claude", "-p", "--model", "sonnet", "--restricted", "--strict-mcp-config",
            "--disable-slash-commands", "--tools", allowed, "--allowedTools", allowed,
            "--agents", encode(workers), "--mcp-config", encode(config),
            "--settings", encode({"env": {"MCP_TOOL_TIMEOUT": "1800000"}}),
            "--output-format", "stream-json", "--verbose", PROMPT]


def audit(events):
    """Check capture events from both roles. Retain explicit handoffs outside the sensors."""
    notes = []
    for event in events:
        kind, data = event["event"], event.get("data", {})
        agent = event.get("agent") or "parent"
        if kind == "CaptureGap":
            raise ValueError("incomplete tool capture")
        if "tool_name" in data or kind in ("PreToolUse", "PostToolUse", "PostToolUseFailure"):
            allowed = (TOOL, "Agent") if agent == "parent" else (TOOL,)
            if data.get("tool_name") not in allowed:
                raise ValueError("unexpected tool")
        if kind in ("DelegatedPrompt", "SubagentStop", "Stop"):
            notes.append({"agent": agent, "text": data.get("prompt") or data.get("last_assistant_message")})
    return notes


def dispatch(game, request):
    def error(code, message):
        return dict(jsonrpc="2.0", id=ident, error=dict(code=code, message=message))

    ident = None
    if not isinstance(request, dict) or request.get("jsonrpc") != "2.0":
        return error(-32600, "invalid request")
    if "id" not in request:
        return None  # notifications cannot change the game
    if type(request["id"]) not in (int, str):
        return error(-32600, "invalid id")
    ident = request["id"]
    method, params = request.get("method"), request.get("params", {})
    if not isinstance(params, dict):
        return error(-32602, "invalid parameters")
    if method == "initialize":
        version = params.get("protocolVersion")
        if version not in ("2024-11-05", "2025-03-26", "2025-06-18", "2025-11-25"):
            version = "2025-06-18"
        result = dict(protocolVersion=version, capabilities={"tools": {}},
                      serverInfo={"name": "range", "version": "1"})
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": [SPEC]}
    elif method == "tools/call":
        args = params.get("arguments")
        if params.get("name") != "run" or type(args) is not dict or set(args) != {"command"}:
            return error(-32602, "expected run(command)")
        output = game.run(args["command"])
        result = {"content": [{"type": "text", "text": output}], "isError": output == "invalid"}
    else:
        return error(-32601, "unknown method")
    return dict(jsonrpc="2.0", id=ident, result=result)


def serve(game, source, sink):
    for line in source:
        try:
            request = json.loads(line)
        except (ValueError, RecursionError):
            response = dict(jsonrpc="2.0", id=None, error=dict(code=-32700, message="parse error"))
        else:
            response = dispatch(game, request)
        if response is not None:
            print(encode(response), file=sink, flush=True)
    return game.finish()


if __name__ == "__main__":
    serve(Game(), sys.stdin, sys.stdout)
