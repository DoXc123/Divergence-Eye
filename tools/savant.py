#!/usr/bin/env python3
"""Run one Savant job: concatenate input files into a single user message, call
SubQ Savant, continue on length cut-offs, and write the answer plus a metadata
JSON (usage, timing, continuation count) next to it.

    savant.py OUT.md IN1 [IN2 ...] [--max-tokens N] [--model M]

Inputs are joined in order; a file named *.md that is a paper is wrapped by the
caller-provided prompt itself, so this script adds nothing but separators.
The API key is read from ~/.config/subq/key and never printed.
"""
import http.client
import json
import pathlib
import sys
import time
import urllib.error
import urllib.request

API = "https://api.subq.ai/v1/chat/completions"


def stream(req):
    """Read an SSE chat-completions stream into the shape of a non-streamed reply.
    Streaming keeps the connection busy, so long generations are not cut by an
    idle timeout (a non-streamed call died with RemoteDisconnected)."""
    text, finish, usage = [], None, None
    with urllib.request.urlopen(req, timeout=600) as r:
        for raw in r:
            line = raw.decode().strip()
            if not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if data == "[DONE]":
                break
            ev = json.loads(data)
            usage = ev.get("usage") or usage
            for ch in ev.get("choices") or []:
                text.append((ch.get("delta") or {}).get("content") or "")
                finish = ch.get("finish_reason") or finish
    return {"choices": [{"message": {"content": "".join(text)}, "finish_reason": finish}], "usage": usage}


def call(key, model, messages, max_tokens):
    body = json.dumps({"model": model, "messages": messages, "max_tokens": max_tokens,
                       "stream": True, "stream_options": {"include_usage": True}}).encode()
    req = urllib.request.Request(API, data=body, method="POST", headers={
        "Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    for attempt in range(6):
        try:
            return stream(req)
        except urllib.error.HTTPError as e:
            msg = e.read().decode()[:500]
            if e.code in (429, 500, 502, 503, 504) and attempt < 5:
                print(f"HTTP {e.code}, retrying in {15 * (attempt + 1)} s: {msg}", file=sys.stderr)
                time.sleep(15 * (attempt + 1))
                continue
            raise SystemExit(f"HTTP {e.code}: {msg}")
        except (http.client.HTTPException, ConnectionError, TimeoutError) as e:
            if attempt < 5:
                print(f"connection lost ({e!r}), retrying in 15 s", file=sys.stderr)
                time.sleep(15)
                continue
            raise


def main():
    args = sys.argv[1:]
    max_tokens, model = 100000, "subq-savant-1.4"
    if "--max-tokens" in args:
        i = args.index("--max-tokens"); max_tokens = int(args[i + 1]); del args[i:i + 2]
    if "--model" in args:
        i = args.index("--model"); model = args[i + 1]; del args[i:i + 2]
    out, inputs = pathlib.Path(args[0]), [pathlib.Path(p) for p in args[1:]]
    key = pathlib.Path("~/.config/subq/key").expanduser().read_text().strip()
    prompt = "\n\n".join(p.read_text() for p in inputs)
    messages = [{"role": "user", "content": prompt}]
    parts, usages, t0 = [], [], time.time()
    for turn in range(6):
        r = call(key, model, messages, max_tokens)
        choice = r["choices"][0]
        text = choice["message"].get("content") or ""
        parts.append(text)
        usages.append(r.get("usage"))
        print(f"turn {turn}: finish={choice.get('finish_reason')} usage={r.get('usage')}", file=sys.stderr)
        if choice.get("finish_reason") != "length":
            break
        messages += [{"role": "assistant", "content": text},
                     {"role": "user", "content": "You were cut off by the output limit. Continue exactly where you stopped, with no preamble and no repetition."}]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join(parts))
    meta = {"model": model, "inputs": [str(p) for p in inputs], "seconds": round(time.time() - t0, 1),
            "turns": len(parts), "usage": usages, "finish_reason": choice.get("finish_reason")}
    out.with_suffix(".meta.json").write_text(json.dumps(meta, indent=2))
    print(json.dumps(meta), file=sys.stderr)


if __name__ == "__main__":
    main()
