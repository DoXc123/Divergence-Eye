"""A deterministic stand-in for eye/llm.py (C0). No network, no key.

Three ways to drive it:

1. Scripted per agent (swarm tests): FakeLLM({"orch": [r1, r2, ...], "w1": [...]})
   where each item is a Reply (build them with `text()`, `call()`, `calls()`), or a
   callable (messages, tools) -> Reply. Calls are routed by the `agent=` argument;
   when an agent's script is exhausted it answers `text("(script exhausted)")`.
2. A single callable for everything: FakeLLM(fn) with fn(messages, tools, agent, step, purpose) -> Reply.
3. Replaying a recorded Savant stream: replay_sse("fixtures/sse/tool_call.sse") -> Reply,
   through the same parse_sse the real client uses.

`FakeLLM.log` records every call as a dict (agent, purpose, job, tid, step, n_messages,
tool names, last user/tool content) for assertions. `fail_with` can queue errors
(e.g. rate_limited()) that are raised before the next reply.
"""
from __future__ import annotations

import itertools
import json
from pathlib import Path
from typing import Callable

from .llm_api import LLMError, RateLimited, Reply, ToolCall, Usage, parse_sse

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"
_ids = itertools.count(1)


def text(s: str) -> Reply:
    return Reply(text=s, finish="stop", usage=Usage(in_tok=100, out_tok=max(1, len(s) // 4)))


def call(name: str, **args) -> Reply:
    return calls((name, args))


def calls(*specs: tuple[str, dict], say: str = "") -> Reply:
    """A reply with one or more tool calls (and optional text before them)."""
    tcs = tuple(ToolCall(f"call_fake_{next(_ids)}", n, json.dumps(a)) for n, a in specs)
    return Reply(text=say, tool_calls=tcs, finish="tool_calls", usage=Usage(in_tok=100, out_tok=20))


def bad_json_call(name: str, raw: str) -> Reply:
    return Reply(text="", tool_calls=(ToolCall(f"call_fake_{next(_ids)}", name, raw),),
                 finish="tool_calls", usage=Usage(in_tok=100, out_tok=20))


def rate_limited(retry_after: float = 7.0) -> RateLimited:
    return RateLimited("Rate limit exceeded", status=429, retry_after=retry_after)


def replay_sse(path: str | Path) -> Reply:
    p = Path(path)
    if not p.is_absolute() and not p.exists():
        p = FIXTURES / "sse" / p.name
    return parse_sse(p.read_text().splitlines())


class FakeLLM:
    def __init__(self, script: dict[str, list] | Callable | None = None, model: str = "fake-1"):
        self.script = script if script is not None else {}
        self._pos: dict[str, int] = {}
        self.model = model
        self.log: list[dict] = []
        self.fail_with: list[LLMError] = []

    def chat(self, messages, *, tools=None, max_tokens=6000, job="", purpose="",
             tid=None, agent=None, step=None) -> Reply:
        last = messages[-1] if messages else {}
        self.log.append({"agent": agent, "purpose": purpose, "job": job, "tid": tid, "step": step,
                         "n_messages": len(messages),
                         "tools": [t["function"]["name"] for t in (tools or [])],
                         "last_role": last.get("role"), "last_content": last.get("content")})
        if self.fail_with:
            raise self.fail_with.pop(0)
        if callable(self.script):
            r = self.script(messages, tools, agent, step, purpose)
        else:
            seq = self.script.get(agent or "", [])
            i = self._pos.get(agent or "", 0)
            self._pos[agent or ""] = i + 1
            r = seq[i] if i < len(seq) else text("(script exhausted)")
            if callable(r):
                r = r(messages, tools)
        return Reply(text=r.text, tool_calls=r.tool_calls, reasoning=r.reasoning, finish=r.finish,
                     usage=r.usage, model=self.model, ms=1)
