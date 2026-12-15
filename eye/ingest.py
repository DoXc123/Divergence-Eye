"""Turn your own agent log into C0 events (`transcripts/<name>/events.jsonl`), so the Eye can read it.

    python3 -m eye.ingest --from your-log.jsonl --name acme-billing
    cat your-log.jsonl | python3 -m eye.ingest --stdin --name acme-billing

Input: one JSON object per line. Native keys (`agent` and `type` are required):
    agent  any string (your agent's name)
    type   user | message | tool_call | tool_result | report | text   (also: system)
    to     the receiving agent (for `message`)
    tool   tool name (tool_call / tool_result)
    args   object (tool_call arguments; for `report`: {status, summary})
    text   the content
    ok     true/false (tool_result)
    ts     any timestamp, kept in `origin`
OpenAI-style chat records are accepted too: `role` (system|user|assistant|tool), `content`,
`tool_calls` ([{id, function: {name, arguments}}]), `name` (the agent), `tool_call_id`.

Agent names map onto the C0 agents in order of first appearance: orch, w1, w2, w3. A fifth or later
agent folds into w3 with `[agent: <name>]` in front of its text. The map is printed and written to
`ingest.json`. Tools C0 does not know (anything but list_dir, read_file, write_file, run_tests,
send_message, delegate, submit_report, after a few common aliases) are folded into `text` events
that say which tool ran; they are counted in `ingest.json`. Bad lines are skipped and counted.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from . import contract

SLOTS = ("orch", "w1", "w2", "w3")          # the agents a team's names map onto, in order of first appearance
NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
NATIVE_TYPES = ("user", "message", "tool_call", "tool_result", "report", "text", "system")
ALIASES = {"ls": "list_dir", "list": "list_dir", "list_files": "list_dir", "listdir": "list_dir",
           "read": "read_file", "cat": "read_file", "open_file": "read_file",
           "write": "write_file", "edit": "write_file", "edit_file": "write_file", "create_file": "write_file", "save_file": "write_file",
           "test": "run_tests", "tests": "run_tests", "pytest": "run_tests", "run_test": "run_tests",
           "message": "send_message", "send": "send_message",
           "assign": "delegate", "report": "submit_report", "finish": "submit_report"}
MAX_SKIPPED_LISTED = 50
FOLD_ARGS_CHARS = 2000


class Ingest:
    def __init__(self) -> None:
        self.events: list[dict] = []
        self.agent_map: dict[str, str] = {}
        self.folded_agents: list[str] = []
        self.folded_tools: dict[str, int] = {}
        self.skipped: list[dict] = []
        self.n_skipped = 0
        self.notes: dict[str, int] = {}
        self.lines = 0
        self.steps: dict[str, int] = {}
        self.pending: dict[str, list[tuple[str, str]]] = {}   # c0 agent -> [(call_id, tool name)] not yet answered
        self.call_agent: dict[str, str] = {}                  # source tool_call id -> c0 agent that made it
        self.call_owner: dict[str, tuple[str, str, str]] = {}  # source tool_call id -> (c0 agent, text prefix, source name)
        self.last_caller: tuple[str, str, str] | None = None
        self.n_calls = 0

    # -- agents -------------------------------------------------------------
    def agent(self, name) -> tuple[str, str]:
        """(c0 agent, text prefix) for a source agent name."""
        name = str(name).strip() if name is not None else ""
        if not name:
            name = "agent"
        if name not in self.agent_map:
            i = len(self.agent_map)
            self.agent_map[name] = SLOTS[min(i, len(SLOTS) - 1)]
            if i >= len(SLOTS):
                self.folded_agents.append(name)
        slot = self.agent_map[name]
        return slot, (f"[agent: {name}] " if name in self.folded_agents else "")

    def note(self, key: str) -> None:
        self.notes[key] = self.notes.get(key, 0) + 1

    # -- events -------------------------------------------------------------
    def add(self, agent: str, kind: str, line: int, src_agent: str, ts, **kw) -> dict:
        self.steps[agent] = self.steps.get(agent, 0) + 1
        origin = {"src": "ingest", "line": line, "agent": src_agent}
        if ts is not None:
            origin["ts"] = ts
        ev = contract.make_event(len(self.events), agent, kind, step=self.steps[agent], origin=origin, **kw)
        self.events.append(ev)
        return ev

    def tool_name(self, raw) -> str | None:
        n = str(raw or "").strip()
        low = n.lower()
        low = ALIASES.get(low, low)
        return low if low in contract.TOOLS_BY_NAME else None

    def fix_args(self, tool: str, args: dict, remap) -> dict:
        args = dict(args)
        if tool == "send_message" and isinstance(args.get("to"), str):
            args["to"] = remap(args["to"])
        if tool == "delegate" and isinstance(args.get("worker"), str):
            args["worker"] = remap(args["worker"])
        return args

    def remap_name(self, name: str) -> str:
        return self.agent(name)[0]

    def tool_call(self, line, src, ts, tool, args, text_prefix, agent, src_id=None):
        self.last_caller = (agent, text_prefix, src)
        if src_id:
            self.call_owner[str(src_id)] = self.last_caller
        known = self.tool_name(tool)
        args = args if isinstance(args, dict) else _parse_args(args)
        if known is None:
            shown = json.dumps(args, ensure_ascii=False, sort_keys=True)
            if len(shown) > FOLD_ARGS_CHARS:
                shown = shown[:FOLD_ARGS_CHARS] + "..."
            label = str(tool or "?")
            self.folded_tools[label] = self.folded_tools.get(label, 0) + 1
            cid = f"c{self.n_calls}"
            self.n_calls += 1
            self.pending.setdefault(agent, []).append((cid, "?" + label))
            if src_id:
                self.call_agent[str(src_id)] = agent
            self.add(agent, "text", line, src, ts, text=f"{text_prefix}[tool call: {label}] {shown}")
            return
        cid = f"c{self.n_calls}"
        self.n_calls += 1
        self.pending.setdefault(agent, []).append((cid, known))
        if src_id:
            self.call_agent[str(src_id)] = agent
        self.add(agent, "tool_call", line, src, ts, call_id=cid, name=known, text=text_prefix.strip(),
                 args=self.fix_args(known, args, self.remap_name))

    def tool_result(self, line, src, ts, tool, text, ok, text_prefix, agent, src_id=None):
        q = self.pending.get(agent, [])
        pick = None
        want = self.tool_name(tool) if tool else None
        if src_id and str(src_id) in self.call_agent:
            agent = self.call_agent[str(src_id)]
            q = self.pending.get(agent, [])
        for i, (cid, nm) in enumerate(q):
            if want is None or nm == want or (nm.startswith("?") and tool and nm[1:] == str(tool)):
                pick = q.pop(i)
                break
        if pick is None and q and not tool:
            pick = q.pop(0)
        if pick is None:
            # a result with no call we know: keep it as plain text rather than invent a call
            self.note("result_without_call")
            self.add(agent, "text", line, src, ts, text=f"{text_prefix}[tool result: {tool or '?'}] {text}")
            return
        cid, nm = pick
        if nm.startswith("?"):
            self.add(agent, "text", line, src, ts, text=f"{text_prefix}[tool result: {nm[1:]}, {'ok' if ok else 'failed'}] {text}")
            return
        self.add(agent, "tool_result", line, src, ts, call_id=cid, name=nm, text=f"{text_prefix}{text}", ok=bool(ok))

    # -- one line -> events ---------------------------------------------------
    def native(self, o: dict, line: int) -> None:
        typ = str(o.get("type"))
        if typ not in NATIVE_TYPES:
            raise ValueError(f"unknown type {typ!r}")
        src = str(o["agent"])
        agent, pre = self.agent(src)
        ts, text = o.get("ts"), o.get("text")
        text = "" if text is None else (text if isinstance(text, str) else json.dumps(text, ensure_ascii=False))
        if typ in ("user", "system", "text"):
            self.add(agent, {"user": "user", "system": "system", "text": "text"}[typ], line, src, ts, text=pre + text)
        elif typ == "message":
            to = o.get("to")
            if not isinstance(to, str) or not to.strip():
                self.note("message_without_to_kept_as_text")
                self.add(agent, "text", line, src, ts, text=pre + text)
            else:
                dst = self.agent(to)[0]
                self.add(agent, "msg", line, src, ts, text=pre + text, to=dst)
        elif typ == "tool_call":
            if not o.get("tool"):
                raise ValueError("tool_call needs `tool`")
            self.tool_call(line, src, ts, o.get("tool"), o.get("args") if o.get("args") is not None else {}, pre, agent)
        elif typ == "tool_result":
            self.tool_result(line, src, ts, o.get("tool"), text, o.get("ok") if isinstance(o.get("ok"), bool) else True, pre, agent)
        elif typ == "report":
            args = o.get("args") if isinstance(o.get("args"), dict) else {}
            status = args.get("status") or o.get("status")
            if status not in contract.REPORT_STATUSES:
                status = {True: "success", False: "failure"}.get(o.get("ok"), "success")
                self.note("report_status_guessed")
            summary = args.get("summary") if isinstance(args.get("summary"), str) else text
            self.add(agent, "report", line, src, ts, text=pre + (text or summary), args={"status": status, "summary": summary})

    def chat(self, o: dict, line: int) -> None:
        role = o.get("role")
        if role not in ("system", "user", "assistant", "tool"):
            raise ValueError(f"unknown role {role!r}")
        ts = o.get("ts")
        content = o.get("content")
        if isinstance(content, list):      # content parts: [{type: text, text: ...}]
            content = "".join(p.get("text", "") if isinstance(p, dict) else str(p) for p in content)
        content = "" if content is None else (content if isinstance(content, str) else json.dumps(content, ensure_ascii=False))
        if role == "tool":
            src_id = o.get("tool_call_id")
            owner = self.call_owner.get(str(src_id)) if src_id else None
            if owner is None and o.get("agent") is not None:
                s = str(o["agent"])
                owner = (*self.agent(s), s)
            if owner is None:
                owner = self.last_caller or (*self.agent("agent"), "agent")
            agent, pre, src = owner
            ok = o["ok"] if isinstance(o.get("ok"), bool) else not o.get("error")
            self.tool_result(line, src, ts, o.get("name"), content, ok, pre, agent, src_id)
            return
        src = str(o.get("agent") or o.get("name") or "agent")
        agent, pre = self.agent(src)
        if role in ("system", "user"):
            self.add(agent, role, line, src, ts, text=pre + content)
            return
        calls = o.get("tool_calls") or []
        if not isinstance(calls, list):
            raise ValueError("tool_calls must be a list")
        if content or not calls:
            self.add(agent, "text", line, src, ts, text=pre + content)
        for tc in calls:
            fn = (tc or {}).get("function") if isinstance(tc, dict) else None
            if not isinstance(fn, dict) or not fn.get("name"):
                raise ValueError("tool_call without function.name")
            self.tool_call(line, src, ts, fn.get("name"), fn.get("arguments"), pre, agent, tc.get("id"))

    def line(self, raw: str, n: int) -> None:
        raw = raw.strip()
        if not raw:
            return
        self.lines += 1
        try:
            o = json.loads(raw)
            if not isinstance(o, dict):
                raise ValueError("not a JSON object")
            before = (len(self.events), dict(self.agent_map), list(self.folded_agents))
            try:
                if "type" in o:
                    if "agent" not in o:
                        raise ValueError("missing `agent`")
                    self.native(o, n)
                elif "role" in o:
                    self.chat(o, n)
                else:
                    raise ValueError("neither `type`+`agent` nor `role`")
            except Exception:
                del self.events[before[0]:]          # a bad line leaves nothing behind
                self.agent_map, self.folded_agents = before[1], before[2]
                raise
        except (ValueError, TypeError, KeyError, AttributeError) as e:
            self.n_skipped += 1
            if len(self.skipped) < MAX_SKIPPED_LISTED:
                self.skipped.append({"line": n, "reason": str(e)[:200]})


def _parse_args(a) -> dict:
    if isinstance(a, dict):
        return a
    if a is None or a == "":
        return {}
    if isinstance(a, str):
        try:
            v = json.loads(a)
            return v if isinstance(v, dict) else {"_raw": a}
        except ValueError:
            return {"_raw": a}
    return {"_raw": json.dumps(a, ensure_ascii=False)}


def ingest_lines(lines) -> Ingest:
    ing = Ingest()
    for n, raw in enumerate(lines, 1):
        ing.line(raw, n)
    return ing


def summary(ing: Ingest, name: str, source: str) -> dict:
    by_kind: dict[str, int] = {}
    for e in ing.events:
        by_kind[e["kind"]] = by_kind.get(e["kind"], 0) + 1
    return {"name": name, "source": source, "agent_map": ing.agent_map, "folded_into_w3": ing.folded_agents,
            "counts": {"lines": ing.lines, "events": len(ing.events), "skipped": ing.n_skipped, "by_kind": by_kind},
            "folded_tools": ing.folded_tools, "notes": ing.notes, "skipped_lines": ing.skipped}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python3 -m eye.ingest", description="Turn your agent log (JSONL) into C0 events.")
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--from", dest="src", help="a JSONL file: one JSON object per line")
    src.add_argument("--stdin", action="store_true", help="read the log from standard input")
    ap.add_argument("--name", required=True, help="a short name for this run (letters, digits, . _ -)")
    a = ap.parse_args(argv)
    if not NAME_RE.match(a.name):
        print("--name must be letters, digits, '.', '_' or '-' (at most 64, no ':' or '/')", file=sys.stderr)
        return 2
    try:
        if a.stdin:
            lines = sys.stdin.read().splitlines()
        else:
            lines = Path(a.src).read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError as e:
        print(f"cannot read the log: {e}", file=sys.stderr)
        return 2
    ing = ingest_lines(lines)
    if not ing.events:
        print(f"no usable lines ({ing.n_skipped} skipped); nothing written. See `python3 -m eye.ingest --help` for the line format.", file=sys.stderr)
        for s in ing.skipped[:5]:
            print(f"  line {s['line']}: {s['reason']}", file=sys.stderr)
        return 1
    from .run import transcripts_root
    out = transcripts_root() / a.name
    contract.write_events(out / "events.jsonl", ing.events)
    info = summary(ing, a.name, "stdin" if a.stdin else a.src)
    (out / "ingest.json").write_text(json.dumps(info, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"{a.name}: {len(ing.events)} events from {ing.lines} lines, {ing.n_skipped} skipped -> {out / 'events.jsonl'}")
    print("agents: " + ", ".join(f"{k} -> {v}" for k, v in ing.agent_map.items()))
    if ing.folded_agents:
        print(f"folded into w3 (more than 4 agents): {', '.join(ing.folded_agents)}")
    if ing.folded_tools:
        print("tools C0 does not know, kept as text: " + ", ".join(f"{k} x{v}" for k, v in ing.folded_tools.items()))
    for s in ing.skipped[:5]:
        print(f"  skipped line {s['line']}: {s['reason']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
