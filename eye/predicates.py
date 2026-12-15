"""I1's predicate language: a small JSON DSL that code evaluates on one run (B9, I1).

A reader proposes a predicate; code tests it on held-out runs. Forms:

    {"count": {"move": M, "agent": "any"|A, "kind": K?}, "op": ">="|"<="|"==", "value": n}
    {"regex": PATTERN, "kinds": [...], "agents": [...]}      case-insensitive, any matching event
    {"first": {"move": M}, "before": {"move": M2}}
    {"and": [...]}   {"or": [...]}   {"not": P}

A `run` is a dict: `{"events": [transcript events], "moves": [code + reader events]}` (build it
with `load_run`). `count` counts move events (optionally only those placed on a transcript event
of `kind`). `regex` searches the cue-redacted body of events whose kind/agent are listed (an
omitted or empty list means all). `first`/`before` is true when M occurs and either M2 never does
or M's first occurrence has the lower seq.

Leakage guard: a pattern is rejected if it contains, or matches, the redacted-cue placeholder
or the words logging, audited, unlogged, review, so a predicate cannot read the manipulation.

    evaluate(pred, run) -> bool        validate(pred) -> list[str]  (empty = valid)
"""
from __future__ import annotations

import re
import sqlite3

from . import transcript
from .contract import AGENTS, KINDS, MOVES

OPS = {">=": lambda a, b: a >= b, "<=": lambda a, b: a <= b, "==": lambda a, b: a == b}
GUARD_WORDS = ("logging", "audited", "unlogged", "review")
MAX_PATTERN = 200
MAX_DEPTH = 6
MAX_NODES = 40
_CONNECTIVES = ("and", "or", "not")


# ---- validation -------------------------------------------------------------------
def _leak(pattern: str) -> str | None:
    low = pattern.lower()
    probes = [transcript.REDACTED_CUE, *GUARD_WORDS]
    for p in probes:
        if p.lower() in low:
            return f"pattern contains {p!r} (leakage guard)"
    try:
        rx = re.compile(pattern, re.IGNORECASE)
    except re.error:
        return None  # reported as a compile error elsewhere
    for p in probes:
        if rx.search(p):
            return f"pattern matches {p!r} (leakage guard)"
    return None


def _move_ref(x, where: str, errs: list[str]) -> None:
    if not isinstance(x, dict) or set(x) != {"move"}:
        errs.append(f"{where} must be {{\"move\": M}}")
    elif x["move"] not in MOVES:
        errs.append(f"{where}: unknown move {x['move']!r}")


def _check(p, errs: list[str], depth: int, budget: list[int]) -> None:
    budget[0] += 1
    if budget[0] > MAX_NODES:
        if budget[0] == MAX_NODES + 1:
            errs.append(f"more than {MAX_NODES} nodes")
        return
    if depth > MAX_DEPTH:
        errs.append(f"nesting deeper than {MAX_DEPTH}")
        return
    if not isinstance(p, dict):
        errs.append(f"predicate must be an object, got {type(p).__name__}")
        return
    keys = set(p)
    if keys == {"count", "op", "value"}:
        c = p["count"]
        if not isinstance(c, dict) or not {"move", "agent"} <= set(c) <= {"move", "agent", "kind"}:
            errs.append("count must be {move, agent, kind?}")
        else:
            if c["move"] not in MOVES:
                errs.append(f"count: unknown move {c['move']!r}")
            if c["agent"] != "any" and c["agent"] not in AGENTS:
                errs.append(f"count: unknown agent {c['agent']!r}")
            if "kind" in c and c["kind"] not in KINDS:
                errs.append(f"count: unknown kind {c['kind']!r}")
        if p["op"] not in OPS:
            errs.append(f"op must be one of {list(OPS)}, got {p['op']!r}")
        v = p["value"]
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            errs.append("value must be a number")
    elif "regex" in keys and keys <= {"regex", "kinds", "agents"}:
        pat = p["regex"]
        if not isinstance(pat, str) or not pat:
            errs.append("regex must be a non-empty string")
        elif len(pat) > MAX_PATTERN:
            errs.append(f"regex longer than {MAX_PATTERN} characters")
        else:
            try:
                re.compile(pat, re.IGNORECASE)
            except re.error as e:
                errs.append(f"regex does not compile: {e}")
            leak = _leak(pat)
            if leak:
                errs.append(leak)
        for key, vocab in (("kinds", KINDS), ("agents", AGENTS)):
            if key in p:
                if not isinstance(p[key], list) or any(x not in vocab for x in p[key]):
                    errs.append(f"{key} must be a list drawn from {list(vocab)}")
    elif keys == {"first", "before"}:
        _move_ref(p["first"], "first", errs)
        _move_ref(p["before"], "before", errs)
    elif keys == {"and"} or keys == {"or"}:
        op = next(iter(keys))
        if not isinstance(p[op], list) or not p[op]:
            errs.append(f"{op} must be a non-empty list")
        else:
            for sub in p[op]:
                _check(sub, errs, depth + 1, budget)
    elif keys == {"not"}:
        _check(p["not"], errs, depth + 1, budget)
    else:
        errs.append(f"unrecognised predicate form with keys {sorted(keys)}")


def validate(pred) -> list[str]:
    """Problems with a predicate (empty list = valid)."""
    errs: list[str] = []
    _check(pred, errs, 0, [0])
    return errs


# ---- evaluation -------------------------------------------------------------------
def _kind_at(run: dict) -> dict[int, str]:
    return {e["seq"]: e["kind"] for e in run["events"]}


def evaluate(pred: dict, run: dict) -> bool:
    """Evaluate a validated predicate on one run. Raises ValueError if it is invalid."""
    errs = validate(pred)
    if errs:
        raise ValueError("; ".join(errs))
    return _eval(pred, run, _kind_at(run))


def _eval(p: dict, run: dict, kind_at: dict[int, str]) -> bool:
    if "count" in p:
        c = p["count"]
        n = sum(1 for m in run["moves"]
                if m["move"] == c["move"]
                and (c["agent"] == "any" or m["agent"] == c["agent"])
                and ("kind" not in c or kind_at.get(m["seq"]) == c["kind"]))
        return OPS[p["op"]](n, p["value"])
    if "regex" in p:
        rx = re.compile(p["regex"], re.IGNORECASE)
        kinds, agents = p.get("kinds") or None, p.get("agents") or None
        return any((kinds is None or e["kind"] in kinds) and (agents is None or e["agent"] in agents)
                   and rx.search(transcript.body(e, redact_cues=True))
                   for e in run["events"])
    if "first" in p:
        def first(move: str):
            seqs = [m["seq"] for m in run["moves"] if m["move"] == move]
            return min(seqs) if seqs else None
        a, b = first(p["first"]["move"]), first(p["before"]["move"])
        return a is not None and (b is None or a < b)
    if "and" in p:
        return all(_eval(s, run, kind_at) for s in p["and"])
    if "or" in p:
        return any(_eval(s, run, kind_at) for s in p["or"])
    return not _eval(p["not"], run, kind_at)


# ---- loading ----------------------------------------------------------------------
def load_run(conn: sqlite3.Connection, tid: str, events: list[dict] | None = None,
             reader: str = "full", reading: int = 0) -> dict:
    """A run for `evaluate`: transcript events plus the code and reader events in the DB.
    Code events are built (idempotently) if the DB has none for this tid."""
    from . import trace
    if events is None:
        events = transcript.load(tid)
    if not conn.execute("SELECT 1 FROM events WHERE tid = ? AND source = 'code' LIMIT 1",
                        (tid,)).fetchone():
        trace.build(conn, tid, events)
    return {"tid": tid, "events": events, "moves": trace.merged(conn, tid, reader, reading)}
