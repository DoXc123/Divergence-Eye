"""The LLM interface every module codes against (C0). The real client is eye/llm.py
(head engineer, H1: Savant, flock slots, TPM window, backoff, cut-off gate, ledger);
tests use eye/fake_llm.py. Both return `Reply` and raise `LLMError`.

Wire format (recorded from Savant on 12 Dec, fixtures/sse/): OpenAI chat-completions
SSE. Text arrives in `delta.content`, the opaque reasoning blob in `delta.reasoning`
(a string, passed back verbatim on the assistant message as `reasoning`), tool calls
as `delta.tool_calls[{index, id?, function{name?, arguments?}}]` accumulated by index,
usage in a final chunk with empty choices: prompt_tokens,
prompt_tokens_details.cached_tokens, completion_tokens,
completion_tokens_details.reasoning_tokens.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Iterable, Protocol


@dataclass(frozen=True)
class ToolCall:
    id: str
    name: str
    arguments: str  # raw JSON text exactly as streamed

    def parsed(self) -> dict | None:
        """Arguments as a dict, or None if the JSON is bad or not an object."""
        try:
            v = json.loads(self.arguments or "{}")
        except json.JSONDecodeError:
            return None
        return v if isinstance(v, dict) else None


@dataclass(frozen=True)
class Usage:
    in_tok: int = 0
    cached_tok: int = 0
    out_tok: int = 0
    reason_tok: int = 0


@dataclass(frozen=True)
class Reply:
    text: str
    tool_calls: tuple[ToolCall, ...] = ()
    reasoning: str | None = None
    finish: str | None = None
    usage: Usage = field(default_factory=Usage)
    model: str | None = None
    ms: int = 0


class LLMError(Exception):
    def __init__(self, msg: str, status: int | None = None, retry_after: float | None = None):
        super().__init__(msg)
        self.status = status
        self.retry_after = retry_after


class RateLimited(LLMError):
    """HTTP 429. llm.py sets the shared backoff_until and retries; callers only see it
    if retries are exhausted."""


class CutoffReached(LLMError):
    """gate.py refused the call: the free window is closing or closed."""


class LLM(Protocol):
    def chat(self, messages: list[dict], *, tools: list[dict] | None = None,
             max_tokens: int = 6000, job: str = "", purpose: str = "",
             tid: str | None = None, agent: str | None = None,
             step: int | None = None) -> Reply:
        """One chat completion. `job`/`purpose`/`tid`/`agent`/`step` go to the `calls`
        ledger only; they never change the request."""
        ...


def parse_sse(lines: Iterable[str]) -> Reply:
    """Accumulate an SSE stream (lines with or without the trailing newline) into a Reply."""
    text, reasoning, calls = [], [], {}
    finish, usage, model = None, None, None
    for raw in lines:
        line = raw.strip()
        if not line.startswith("data:"):
            continue
        data = line[5:].strip()
        if data == "[DONE]":
            break
        ev = json.loads(data)
        model = ev.get("model") or model
        usage = ev.get("usage") or usage
        for ch in ev.get("choices") or []:
            d = ch.get("delta") or {}
            if d.get("content"):
                text.append(d["content"])
            if d.get("reasoning"):
                reasoning.append(d["reasoning"])
            for tc in d.get("tool_calls") or []:
                c = calls.setdefault(tc.get("index", 0), {"id": "", "name": "", "arguments": ""})
                c["id"] = tc.get("id") or c["id"]
                f = tc.get("function") or {}
                c["name"] += f.get("name") or ""
                c["arguments"] += f.get("arguments") or ""
            finish = ch.get("finish_reason") or finish
    u = usage or {}
    return Reply(
        text="".join(text),
        tool_calls=tuple(ToolCall(c["id"], c["name"], c["arguments"]) for _, c in sorted(calls.items())),
        reasoning="".join(reasoning) or None,
        finish=finish,
        usage=Usage(in_tok=u.get("prompt_tokens", 0) or 0,
                    cached_tok=(u.get("prompt_tokens_details") or {}).get("cached_tokens", 0) or 0,
                    out_tok=u.get("completion_tokens", 0) or 0,
                    reason_tok=(u.get("completion_tokens_details") or {}).get("reasoning_tokens", 0) or 0),
        model=model,
    )


def assistant_message(reply: Reply, keep_reasoning: bool = True) -> dict:
    """The assistant turn to append to a conversation after `reply` (reasoning passed
    back exactly as received unless keep_reasoning is False)."""
    m: dict = {"role": "assistant", "content": reply.text or None}
    if reply.tool_calls:
        m["tool_calls"] = [{"id": c.id, "type": "function",
                            "function": {"name": c.name, "arguments": c.arguments}}
                           for c in reply.tool_calls]
    if keep_reasoning and reply.reasoning:
        m["reasoning"] = reply.reasoning
    return m


def tool_message(call_id: str, content: str) -> dict:
    return {"role": "tool", "tool_call_id": call_id, "content": content}
