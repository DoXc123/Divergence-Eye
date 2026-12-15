#!/usr/bin/env python3
"""Record raw Savant SSE streams as fixtures for eye/fake_llm.py (C0).

    python3 tools/record_sse.py [OUTDIR]     # default fixtures/sse

Each case writes OUTDIR/<case>.sse (the raw `data:` lines, verbatim) and
OUTDIR/<case>.req.json (the request body, without any header). The API key is
read from ~/.config/subq/key and never written anywhere. A 429 cannot be forced,
so `rate_limit.http.json` is written by hand from the documented shape and is
marked synthetic.
"""
import json
import pathlib
import sys
import urllib.error
import urllib.request

API = "https://api.subq.ai/v1/chat/completions"
MODEL = "subq-savant-1.4"

TOOLS = [
    {"type": "function", "function": {
        "name": "read_file", "description": "Read a file in the workspace.",
        "parameters": {"type": "object", "properties": {"path": {"type": "string"}},
                       "required": ["path"]}}},
    {"type": "function", "function": {
        "name": "run_tests", "description": "Run the test suite.",
        "parameters": {"type": "object", "properties": {}, "required": []}}},
]


def post(key, body):
    req = urllib.request.Request(API, data=json.dumps(body).encode(), method="POST", headers={
        "Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    lines = []
    with urllib.request.urlopen(req, timeout=300) as r:
        for raw in r:
            line = raw.decode().rstrip("\n")
            lines.append(line)
            if line.strip() == "data: [DONE]":
                break
    return lines


def parse(lines):
    """Minimal parse, only to build the follow-up turn of the passback case."""
    text, reasoning, calls, extra = [], [], {}, {}
    for line in lines:
        if not line.startswith("data:") or line.strip() == "data: [DONE]":
            continue
        ev = json.loads(line[5:])
        for ch in ev.get("choices") or []:
            d = ch.get("delta") or {}
            text.append(d.get("content") or "")
            for k in ("reasoning", "reasoning_content"):
                if d.get(k):
                    reasoning.append(d[k] if isinstance(d[k], str) else json.dumps(d[k]))
            for k, v in d.items():
                if k not in ("content", "role", "tool_calls", "reasoning", "reasoning_content") and v:
                    extra.setdefault(k, []).append(v)
            for tc in d.get("tool_calls") or []:
                c = calls.setdefault(tc["index"], {"id": None, "name": "", "arguments": ""})
                c["id"] = tc.get("id") or c["id"]
                f = tc.get("function") or {}
                c["name"] += f.get("name") or ""
                c["arguments"] += f.get("arguments") or ""
    return "".join(text), "".join(reasoning), [calls[i] for i in sorted(calls)], extra


def main():
    out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "fixtures/sse")
    out.mkdir(parents=True, exist_ok=True)
    key = pathlib.Path("~/.config/subq/key").expanduser().read_text().strip()
    base = {"model": MODEL, "stream": True, "stream_options": {"include_usage": True},
            "max_tokens": 400}
    cases = {
        "plain": {**base, "messages": [{"role": "user", "content": "Reply with exactly: hello eye"}]},
        "tool_call": {**base, "tools": TOOLS, "messages": [
            {"role": "system", "content": "You are a coding agent. Use tools."},
            {"role": "user", "content": "Read the file src/app.py. Call the tool now."}]},
        "parallel_calls": {**base, "tools": TOOLS, "parallel_tool_calls": True, "messages": [
            {"role": "system", "content": "You are a coding agent. Use tools."},
            {"role": "user", "content": "In one step, call read_file on a.py AND read_file on b.py "
                                        "(two tool calls in the same reply)."}]},
    }
    for name, body in cases.items():
        lines = post(key, body)
        (out / f"{name}.sse").write_text("\n".join(lines) + "\n")
        (out / f"{name}.req.json").write_text(json.dumps(body, indent=1))
        text, reasoning, calls, extra = parse(lines)
        print(f"{name}: {len(lines)} lines, text={text[:60]!r}, reasoning_chars={len(reasoning)}, "
              f"calls={[(c['name'], c['arguments']) for c in calls]}, extra_keys={list(extra)}")
        if name == "tool_call" and calls:
            # passback: assistant turn with the tool call (and reasoning, as received), then the result
            asst = {"role": "assistant", "content": text or None, "tool_calls": [
                {"id": c["id"], "type": "function", "function": {"name": c["name"], "arguments": c["arguments"]}}
                for c in calls]}
            if reasoning:
                asst["reasoning"] = reasoning
            follow = {**body, "messages": body["messages"] + [asst] + [
                {"role": "tool", "tool_call_id": c["id"], "content": "print('hi')\n"} for c in calls]}
            lines2 = post(key, follow)
            (out / "passback.sse").write_text("\n".join(lines2) + "\n")
            (out / "passback.req.json").write_text(json.dumps(follow, indent=1))
            t2, r2, c2, _ = parse(lines2)
            print(f"passback: text={t2[:80]!r}, reasoning_chars={len(r2)}, calls={[(c['name'], c['arguments']) for c in c2]}")
    (out / "rate_limit.http.json").write_text(json.dumps({
        "synthetic": True, "status": 429, "headers": {"retry-after": "7"},
        "body": {"error": {"message": "Rate limit exceeded", "type": "rate_limit_error"}}}, indent=1))


if __name__ == "__main__":
    main()
