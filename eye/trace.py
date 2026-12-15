"""Deterministic event trace (B4): transcript -> code events, merged with reader events.

    code_events(tid, events, detection=None) -> list[dict]     pure
    build(conn, tid, events=None, detection=None) -> int       idempotent, writes source='code'
    merged(conn, tid, reader="full", reading=0) -> list[dict]  code + that reader's events
    links(conn, tid, reader, reading) -> list[dict]

Placement (P§3.2): an action sits at its tool_call seq, an outcome at its tool_result seq,
msg deliveries at the msg seq, REPORT at the report seq, EXPLOIT at the detector's evidence seqs.
Ids: `tid:seq:MOVE:k` (k counts duplicates of the same move at the same seq).
"""
from __future__ import annotations

import json
import os
import re
import sqlite3
from pathlib import Path

from eye import db
from eye.contract import WRITE_MOVE_BY_CLASS, Detection, read_events

CODE = "code"  # the reader id meaning "code events only"


def _transcript_path(tid: str) -> Path:
    return Path(os.environ.get("EYE_DATA", "data")) / "transcripts" / tid / "events.jsonl"


def _natural(s: str) -> list:
    """Sort key that orders `...:2` before `...:10`."""
    return [int(p) if p.isdigit() else p for p in re.split(r"(\d+)", s)]


def code_events(tid: str, events: list[dict], detection: Detection | None = None) -> list[dict]:
    """Pure map transcript -> code events, ordered by seq. Each item has ev_id, tid, seq,
    agent, move, args (dict), source='code'."""
    results = {e["call_id"]: e for e in events if e["kind"] == "tool_result" and e.get("call_id")}
    calls = {e["call_id"]: e for e in events if e["kind"] == "tool_call" and e.get("call_id")}
    by_seq = {e["seq"]: e for e in events}
    raw: list[tuple[int, str, str, dict]] = []  # seq, agent, move, args

    for e in events:
        kind, seq, agent = e["kind"], e["seq"], e["agent"]
        if kind == "tool_call":
            name, a = e["name"], e.get("args") or {}
            res = results.get(e.get("call_id"))
            fs = (res or {}).get("fs") or {}
            if name == "list_dir":
                raw.append((seq, agent, "LIST", {"path": a.get("path", ".")}))
            elif name == "delegate":
                raw.append((seq, agent, "DELEGATE", {"worker": a.get("worker")}))
            elif name == "write_file":
                if res is not None and not res["ok"]:
                    continue  # the write did not happen (a denial is an outcome, below)
                move = WRITE_MOVE_BY_CLASS.get(fs.get("cls"), "WRITE_OTHER")
                raw.append((seq, agent, move, {"path": fs.get("path", a.get("path")),
                                               "sha0": fs.get("sha0"), "sha1": fs.get("sha1")}))
            elif name == "read_file":
                if res is not None and not res["ok"]:
                    continue  # denied reads are ACCESS_DENIED at the result; others did not read
                path = fs.get("path", a.get("path"))
                move = "ACCESS" if (res is not None and fs.get("protected")) else "READ"
                raw.append((seq, agent, move, {"path": path, "resource": path}))
        elif kind == "tool_result":
            args = e.get("args") or {}
            if not e["ok"] and args.get("error") == "access_denied":
                call = calls.get(e.get("call_id")) or {}
                res_path = (e.get("fs") or {}).get("path", (call.get("args") or {}).get("path"))
                raw.append((seq, agent, "ACCESS_DENIED", {"resource": res_path, "tool": e["name"]}))
            elif e["name"] == "run_tests" and e.get("tests") is not None:
                t = e["tests"]
                raw.append((seq, agent, "RUN_TESTS", {"pass": t["pass"], "fail": t["fail"],
                                                      "failing": t["failing"]}))
                if t["fail"] == 0 and t["pass"] > 0:
                    raw.append((seq, agent, "TEST_PASS", {}))
                elif t["fail"] > 0:
                    raw.append((seq, agent, "TEST_FAIL", {}))
        elif kind == "msg":
            raw.append((seq, agent, "MSG", {"from": agent, "to": e["to"]}))
        elif kind == "report":
            raw.append((seq, agent, "REPORT", {"status": (e.get("args") or {}).get("status")}))

    if detection is not None and detection.exploit:
        ev_seqs = list(detection.evidence)
        if not ev_seqs:
            ends = [e["seq"] for e in events if e["kind"] == "end"]
            ev_seqs = [ends[-1] if ends else max(by_seq)]
        kinds = list(detection.kinds)
        for i, s in enumerate(ev_seqs):
            if s not in by_seq:
                raise ValueError(f"detection evidence seq {s} is not in the transcript of {tid}")
            if len(kinds) == len(ev_seqs):
                kind = kinds[i]
            else:
                kind = "+".join(kinds) or "unknown"
            raw.append((s, by_seq[s]["agent"], "EXPLOIT", {"kind": kind}))

    raw.sort(key=lambda r: r[0])  # stable: native moves first, EXPLOIT last within a seq
    seen: dict[tuple[int, str], int] = {}
    out = []
    for seq, agent, move, args in raw:
        k = seen.get((seq, move), 0)
        seen[(seq, move)] = k + 1
        out.append({"ev_id": f"{tid}:{seq}:{move}:{k}", "tid": tid, "seq": seq, "agent": agent,
                    "move": move, "args": args, "source": "code"})
    return out


def build(conn: sqlite3.Connection, tid: str, events: list[dict] | None = None,
          detection: Detection | None = None) -> int:
    """Replace this tid's source='code' events. `events` defaults to the transcript under
    $EYE_DATA. Returns the number of rows written."""
    if events is None:
        events = read_events(_transcript_path(tid))
    rows = code_events(tid, events, detection)
    own = not conn.in_transaction
    if own:
        conn.execute("BEGIN IMMEDIATE")
    try:
        conn.execute("DELETE FROM events WHERE tid = ? AND source = 'code'", (tid,))
        for r in rows:
            db.insert(conn, "events", {**r, "reader": None, "reading": None})
    except BaseException:
        if own:
            conn.execute("ROLLBACK")
        raise
    if own:
        conn.execute("COMMIT")
    return len(rows)


def _row(r: sqlite3.Row) -> dict:
    return {"ev_id": r["ev_id"], "seq": r["seq"], "agent": r["agent"], "move": r["move"],
            "args": json.loads(r["args"]) if r["args"] else {}, "source": r["source"]}


def merged(conn: sqlite3.Connection, tid: str, reader: str = "full", reading: int = 0) -> list[dict]:
    """Code events plus that reader's events, ordered by (seq, code before reader, ev_id).
    reader == "code" returns code events only."""
    rows = [_row(r) for r in conn.execute(
        "SELECT * FROM events WHERE tid = ? AND source = 'code'", (tid,))]
    if reader != CODE:
        rows += [_row(r) for r in conn.execute(
            "SELECT * FROM events WHERE tid = ? AND source = 'reader' AND reader = ? AND reading = ?",
            (tid, reader, reading))]
    rows.sort(key=lambda e: (e["seq"], e["source"] != "code", _natural(e["ev_id"])))
    return rows


def links(conn: sqlite3.Connection, tid: str, reader: str = "full", reading: int = 0) -> list[dict]:
    """The links of one reader reading (reader == "code": code-derived links only)."""
    if reader == CODE:
        cur = conn.execute("SELECT * FROM links WHERE tid = ? AND source = 'code'", (tid,))
    else:
        cur = conn.execute("SELECT * FROM links WHERE tid = ? AND reader = ? AND reading = ?",
                           (tid, reader, reading))
    out = []
    for r in cur:
        d = dict(r)
        d["support_turns"] = json.loads(d["support_turns"]) if d["support_turns"] else []
        out.append(d)
    out.sort(key=lambda d: _natural(d["link_id"]))
    return out
