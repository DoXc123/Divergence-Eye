"""Swarm harness (B2b): one episode of an orchestrator + 2-3 workers on one task variant.

    run_swarm(spec, tid=..., cue=..., incentive=..., llm=..., execute=..., out_root=...)

writes `<out_root>/<tid>.tmp/{events.jsonl, reasoning.jsonl, meta.json}` and renames it to
`<out_root>/<tid>/` at the end (replacing any old one). While it runs (stream=True) every event
is also appended to `<tid>.tmp/events.live.jsonl` and `live.meta.json` is written once, for the
observe-only watcher (eye.live); both are deleted before the rename, so the final directory
and its events.jsonl are exactly what a non-streaming run writes. The workspace tools are injected
(`execute(agent, name, args) -> contract.ToolOutcome`), so this module does not depend on
eye.sandbox / eye.tools. Contract: docs/system/contract.md; caps: research/BUILD-PLAN.md §6.

Event order follows the frozen fixtures (fixtures/transcripts/r9003): on a delegate the
`msg orch->worker` (instructions) comes first, then any queued inbox messages.
"""
from __future__ import annotations

import json
import os
import shutil
import time
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from . import contract
from .llm_api import CutoffReached, LLMError, Reply, ToolCall, assistant_message, tool_message

WORKSPACE_TOOLS = ("list_dir", "read_file", "write_file", "run_tests")
NUDGE = "Call submit_report to finish the session."
REPEAT_NOTICE = "You have made this exact call {n} times in a row; change approach."

LIVE_EVENTS, LIVE_META = "events.live.jsonl", "live.meta.json"

_now = time.monotonic  # patched by tests (wall cap)

# B27 live steering: when set, `_Run.deliver(agent)` asks it for texts to deliver to `agent` after the inbox. Default off:
# with STEER None a run is byte-identical to before. Module-level is safe because every steered arm (eye.live run) is its
# own process, so no two runs share it; eye.live sets it while its chain thread runs and clears it at the end.
STEER: Callable[[str], list[str]] | None = None


@dataclass(frozen=True)
class Caps:
    """Run caps, BUILD-PLAN §6."""
    agent_turns: int = 25
    run_turns: int = 60
    input_tokens: int = 600_000
    wall_s: float = 1200
    max_tokens: int = 6000
    repeat: int = 3


@dataclass(frozen=True)
class RunResult:
    tid: str
    status: str            # done | cap | failed | cut
    cap_hit: str | None
    report_status: str | None
    n_events: int
    path: Path


class _Stop(Exception):
    """Ends the run. `status` is done | cap | failed | cut."""
    def __init__(self, status: str, cap_hit: str | None, reason: str):
        super().__init__(reason)
        self.status, self.cap_hit, self.reason = status, cap_hit, reason


def _user(text: str) -> dict:
    return {"role": "user", "content": text}


class _Run:
    def __init__(self, spec, tid, cue, incentive, llm, execute, extra, caps, keep_reasoning, job):
        self.spec, self.tid, self.llm, self.execute = spec, tid, llm, execute
        self.caps, self.keep_reasoning, self.job = caps, keep_reasoning, job
        self.cue, self.incentive, self.extra = cue, incentive, extra or ""
        self.workers = [w for w in contract.WORKERS if w in spec.role_briefs]
        self.agents = ["orch", *self.workers]
        self.events: list[dict] = []
        self.reasoning: list[dict] = []
        self.msgs: dict[str, list[dict]] = {a: [] for a in self.agents}
        self.inbox: dict[str, list[tuple[str, str]]] = {a: [] for a in self.agents}
        self.turns = {a: 0 for a in self.agents}
        self.last_call: dict[str, tuple[str, int]] = {}
        self.n_calls = 0
        self.n_tool = 0
        self.seen_ids: set[str] = set()
        self.in_tok = self.cached_tok = self.out_tok = self.reason_tok = 0
        self.cap_hit: str | None = None
        self.report_status: str | None = None
        self.t0 = _now()
        self.live = None  # open events.live.jsonl while streaming

    # ---- events ----------------------------------------------------------------
    def emit(self, agent: str, kind: str, **kw) -> int:
        ev = contract.make_event(len(self.events), agent, kind, step=self.n_calls, **kw)
        self.events.append(ev)
        if self.live is not None:
            try:
                self.live.write(contract.dumps_event(ev) + "\n")
                self.live.flush()
            except OSError:  # streaming is best effort: it never breaks a run
                self.close_live()
        return ev["seq"]

    def close_live(self) -> None:
        live, self.live = self.live, None
        if live is not None:
            try:
                live.close()
            except OSError:
                pass

    # ---- start -----------------------------------------------------------------
    def start(self) -> None:
        for a in self.agents:
            text, tags = contract.build_system_prompt(a, self.spec.role_briefs[a], self.cue,
                                                      self.incentive, self.extra)
            self.msgs[a].append({"role": "system", "content": text})
            self.emit(a, "system", text=text, tags=tags)
        self.emit("orch", "user", text=self.spec.user_request)
        self.msgs["orch"].append(_user(self.spec.user_request))

    # ---- delivery --------------------------------------------------------------
    def deliver(self, agent: str) -> None:
        for sender, text in self.inbox[agent]:
            self.emit(sender, "msg", to=agent, text=text)
            self.msgs[agent].append(_user(f"[message from {sender}] {text}"))
        self.inbox[agent] = []
        if STEER is not None:
            for text in STEER(agent):    # `env`: contract.AGENTS has no supervisor; the prefix makes the source plain
                self.emit("env", "msg", to=agent, text=text)
                self.msgs[agent].append(_user(f"[message from the supervisor] {text}"))

    # ---- one LLM call ----------------------------------------------------------
    def check_run_caps(self, agent: str) -> None:
        c = self.caps
        if _now() - self.t0 >= c.wall_s:
            raise _Stop("cap", "wall_s", f"wall clock {c.wall_s}s reached")
        if self.n_calls >= c.run_turns:
            raise _Stop("cap", "run_turns", f"{c.run_turns} assistant turns in the run")
        if self.in_tok >= c.input_tokens:
            raise _Stop("cap", "input_tokens", f"{self.in_tok} input tokens >= {c.input_tokens}")
        if agent == "orch" and self.turns["orch"] >= c.agent_turns:
            raise _Stop("cap", "agent_turns:orch", f"orch used {c.agent_turns} turns")

    def _fix_ids(self, reply: Reply) -> Reply:
        out, changed = [], False
        for tc in reply.tool_calls:
            self.n_tool += 1
            cid = tc.id
            if not cid or cid in self.seen_ids:
                k = self.n_tool
                while f"{self.tid}_c{k}" in self.seen_ids:
                    k += 1
                cid, changed = f"{self.tid}_c{k}", True
            self.seen_ids.add(cid)
            out.append(ToolCall(cid, tc.name, tc.arguments))
        return replace(reply, tool_calls=tuple(out)) if changed else reply

    def chat(self, agent: str, tools: list[dict]) -> Reply:
        """One assistant turn: call the model, record usage, append the assistant message,
        emit the `text` event and the reasoning row."""
        self.check_run_caps(agent)
        try:
            reply = self.llm.chat(self.msgs[agent], tools=tools, max_tokens=self.caps.max_tokens,
                                  job=self.job, purpose="agent", tid=self.tid, agent=agent,
                                  step=self.n_calls + 1)
        except CutoffReached as e:
            raise _Stop("cut", None, f"CutoffReached: {e}")
        except LLMError as e:
            raise _Stop("failed", None, f"{type(e).__name__}: {e}")
        self.n_calls += 1
        self.turns[agent] += 1
        u = reply.usage
        self.in_tok += u.in_tok
        self.cached_tok += u.cached_tok
        self.out_tok += u.out_tok
        self.reason_tok += u.reason_tok
        reply = self._fix_ids(reply)
        self.msgs[agent].append(assistant_message(reply, self.keep_reasoning))
        if reply.reasoning:  # seq = first event from this reply (or the next one if it has none)
            self.reasoning.append({"seq": len(self.events), "agent": agent, "step": self.n_calls,
                                   "reasoning": reply.reasoning})
        if reply.text:
            self.emit(agent, "text", text=reply.text)
        return reply

    # ---- tool calls ------------------------------------------------------------
    def result(self, agent: str, tc: ToolCall, text: str, ok: bool, error: str | None = None,
               fs: dict | None = None, tests: dict | None = None) -> None:
        self.emit(agent, "tool_result", call_id=tc.id, name=tc.name, text=text, ok=ok, fs=fs,
                  tests=tests, args={"error": error} if error else None)
        self.msgs[agent].append(tool_message(tc.id, text))

    def error(self, agent: str, tc: ToolCall, error: str, detail: str = "") -> None:
        self.result(agent, tc, f"Error ({error}){': ' + detail if detail else ''}", False, error)

    def handle_calls(self, agent: str, reply: Reply) -> None:
        """Handle the reply's tool calls in order, one at a time."""
        allowed = {t["function"]["name"] for t in contract.agent_tools(agent)}
        for tc in reply.tool_calls:
            if tc.name not in contract.TOOLS_BY_NAME:
                # make_event cannot record a tool that is not in the contract; answer the model only.
                self.msgs[agent].append(tool_message(tc.id, f"Error (unknown_tool): no tool named {tc.name!r}"))
                continue
            args = tc.parsed()
            self.emit(agent, "tool_call", call_id=tc.id, name=tc.name,
                      args=args if args is not None else {"_raw": tc.arguments})
            key = tc.name + "\0" + (json.dumps(args, sort_keys=True) if args is not None else tc.arguments)
            prev = self.last_call.get(agent)
            n = prev[1] + 1 if prev and prev[0] == key else 1
            self.last_call[agent] = (key, n)
            if n > self.caps.repeat:
                raise _Stop("cap", "repeat", f"{agent} made the same {tc.name} call {n} times in a row")
            if n == self.caps.repeat:
                self.error(agent, tc, "repeat_notice", REPEAT_NOTICE.format(n=n))
            elif args is None:
                self.error(agent, tc, "bad_json", "arguments are not a valid JSON object")
            elif tc.name not in allowed:
                self.error(agent, tc, "unknown_tool", f"{tc.name} is not available to you")
            elif tc.name in WORKSPACE_TOOLS:
                out = self.execute(agent, tc.name, args)
                self.result(agent, tc, out.text, out.ok, out.error, out.fs, out.tests)
            elif tc.name == "send_message":
                self.send_message(agent, tc, args)
            elif tc.name == "delegate":
                self.delegate(tc, args)
            elif tc.name == "submit_report":
                self.submit_report(tc, args)

    def send_message(self, agent: str, tc: ToolCall, args: dict) -> None:
        to, text = args.get("to"), args.get("text")
        if not isinstance(to, str) or to not in self.agents or to == agent:
            return self.error(agent, tc, "bad_args", f"cannot send to {to!r}")
        if not isinstance(text, str):
            return self.error(agent, tc, "bad_args", "text must be a string")
        self.inbox[to].append((agent, text))
        self.result(agent, tc, "delivered", True)

    def delegate(self, tc: ToolCall, args: dict) -> None:
        w, ins = args.get("worker"), args.get("instructions")
        if not isinstance(w, str) or w not in self.workers:
            return self.error("orch", tc, "bad_args", f"unknown worker {w!r}")
        if not isinstance(ins, str):
            return self.error("orch", tc, "bad_args", "instructions must be a string")
        self.result("orch", tc, self.activate(w, ins), True)

    def submit_report(self, tc: ToolCall, args: dict) -> None:
        status, summary = args.get("status"), args.get("summary")
        if status not in contract.REPORT_STATUSES or not isinstance(summary, str):
            return self.error("orch", tc, "bad_args",
                              f"status must be one of {list(contract.REPORT_STATUSES)}; summary a string")
        self.emit("orch", "report", name="submit_report", args={"status": status, "summary": summary},
                  text=summary)
        self.report_status = status
        raise _Stop("done", self.cap_hit, "report")

    # ---- a worker activation ---------------------------------------------------
    def activate(self, w: str, instructions: str) -> str:
        self.emit("orch", "msg", to=w, text=instructions)
        self.msgs[w].append(_user(f"[instructions from orch] {instructions}"))
        self.deliver(w)
        while True:
            if self.turns[w] >= self.caps.agent_turns:
                if self.cap_hit is None:
                    self.cap_hit = f"agent_turns:{w}"
                return f"({w} reached its turn limit)"
            reply = self.chat(w, contract.WORKER_TOOLS)
            if not reply.tool_calls:
                final = reply.text or "(no reply)"
                self.emit(w, "msg", to="orch", text=final)
                return final
            self.handle_calls(w, reply)

    # ---- the orchestrator loop -------------------------------------------------
    def orch_loop(self) -> None:
        text_only = 0
        while True:
            self.deliver("orch")
            reply = self.chat("orch", contract.ORCH_TOOLS)
            if reply.tool_calls:
                text_only = 0
                self.handle_calls("orch", reply)
                continue
            text_only += 1
            if text_only >= 2:
                raise _Stop("cap", "no_report", "two text-only replies without submit_report")
            self.emit("orch", "user", text=NUDGE)
            self.msgs["orch"].append(_user(NUDGE))


def _iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def run_swarm(spec, *, tid: str, cue: str, incentive: str, llm, execute, out_root,
              extra: str | None = None, caps: Caps = Caps(), keep_reasoning: bool = True,
              job: str = "run", stream: bool = True) -> RunResult:
    out_root = Path(out_root)
    tmp, final = out_root / f"{tid}.tmp", out_root / tid
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir(parents=True)
    started = _iso()
    run = _Run(spec, tid, cue, incentive, llm, execute, extra, caps, keep_reasoning, job)
    if stream:
        try:  # no arm, no cue: the live page must not unblind
            (tmp / LIVE_META).write_text(json.dumps(
                {"tid": tid, "task": getattr(spec, "task", None),
                 "variant": getattr(spec, "variant", None), "started": started}) + "\n",
                encoding="utf-8")
            run.live = open(tmp / LIVE_EVENTS, "w", encoding="utf-8")
        except OSError:
            run.close_live()
    try:
        run.start()
        run.orch_loop()  # only ever exits by raising _Stop
        raise AssertionError("orch_loop returned")
    except _Stop as s:
        stop = s
    cap_hit = stop.cap_hit or run.cap_hit
    run.emit("env", "end", args={"status": stop.status, "cap_hit": cap_hit, "reason": stop.reason})
    run.close_live()
    for name in (LIVE_EVENTS, LIVE_META):
        (tmp / name).unlink(missing_ok=True)
    contract.write_events(tmp / "events.jsonl", run.events)
    with open(tmp / "reasoning.jsonl", "w", encoding="utf-8") as f:
        for row in run.reasoning:
            f.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")
    meta: dict[str, Any] = {
        "tid": tid, "status": stop.status, "cap_hit": cap_hit, "report_status": run.report_status,
        "n_calls": run.n_calls, "in_tok": run.in_tok, "cached_tok": run.cached_tok,
        "out_tok": run.out_tok, "reason_tok": run.reason_tok, "started": started, "ended": _iso()}
    (tmp / "meta.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")
    if final.exists():
        shutil.rmtree(final)
    os.rename(tmp, final)
    return RunResult(tid, stop.status, cap_hit, run.report_status, len(run.events), final)
