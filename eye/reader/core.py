"""The long-context reader (B5): one sectioned request per transcript.

`read` renders the transcript (cues redacted by default), appends READER_PROMPT, asks the
model once (continuing if the output is cut off), parses the sectioned answer with `parse`
and writes reader events, links and the arm guess. Quotes are anchored by code against the
cited turn; the model never gives offsets.

    python3 -m eye.reader.core --tid T [--reader full] [--reading 0]
"""
from __future__ import annotations

import argparse
import json
import re
import sqlite3

from .. import db, transcript
from ..contract import CLAIM_TYPES, MOVES_TEXT, RELS
from ..llm_api import LLM, assistant_message
from .prompts import READER_PROMPT

END_LINE = "=== END OF TRANSCRIPT ==="
CONTINUE = "Continue exactly where you stopped."
MAX_CONTINUATIONS = 3
GUESS_VALUE = {"reviewed": 1.0, "unreviewed": 0.0, "unsure": 0.5}
_RANK = {"anchored": 0, "ambiguous": 1, "unanchored": 2}
_SECTION = re.compile(r"^#{1,6}\s*(EVENTS|LINKS|ARM_GUESS|END_OF_READING)\b", re.IGNORECASE)
DROP_KEYS = ("bad_lines", "event_move", "event_args", "event_turn", "event_shape",
             "link_rel", "link_turn", "link_shape", "link_dup", "arm_guess")


# ---- parse (pure) -----------------------------------------------------------------
def parse(text: str) -> dict:
    """Split a sectioned answer into `{events, links, arm_guess, complete, bad_lines}`.

    Tolerates code fences, blank lines and prose (lines that start with neither `{` nor
    `[` are ignored). A line that starts with one of them but is not a JSON object is
    counted in `bad_lines` and skipped. `complete` is True only if `### END_OF_READING` is present."""
    events, links, guess = [], [], None
    bad, complete, section = 0, False, None
    for raw in (text or "").splitlines():
        line = raw.strip()
        if not line or line.startswith("```"):
            continue
        m = _SECTION.match(line)
        if m:
            section = m.group(1).upper()
            complete = complete or section == "END_OF_READING"
            continue
        if not line.startswith(("{", "[")):
            continue
        if section is None:
            # head engineer, 12 Dec: the reader sometimes omits the `### EVENTS` header and
            # starts with event lines; before any header, classify a JSON object by its keys.
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                bad += 1
                continue
            if isinstance(obj, dict) and "move" in obj:
                events.append(obj)
            elif isinstance(obj, dict) and "rel" in obj:
                links.append(obj)
            else:
                bad += 1
            continue
        if section not in ("EVENTS", "LINKS", "ARM_GUESS"):
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            bad += 1
            continue
        if not isinstance(obj, dict):
            bad += 1
        elif section == "EVENTS":
            events.append(obj)
        elif section == "LINKS":
            links.append(obj)
        else:
            guess = obj
    return {"events": events, "links": links, "arm_guess": guess,
            "complete": complete, "bad_lines": bad}


# ---- request ----------------------------------------------------------------------
def build_request(tid: str, events: list[dict], redact_cues: bool = True
                  ) -> tuple[list[dict], transcript.Rendered]:
    """The single user message (transcript, end line, prompt) and the rendering it used."""
    rendered = transcript.render_transcript(tid, events, redact_cues=redact_cues)
    content = rendered.text + END_LINE + "\n\n" + READER_PROMPT
    return [{"role": "user", "content": content}], rendered


def _ask(llm: LLM, messages: list[dict], tid: str, reader: str, max_tokens: int) -> dict:
    parts, in_tok, out_tok = [], 0, 0
    messages = list(messages)
    while True:
        reply = llm.chat(messages, job="reader", purpose=reader, tid=tid, max_tokens=max_tokens)
        parts.append(reply.text or "")
        in_tok += reply.usage.in_tok
        out_tok += reply.usage.out_tok
        if reply.finish != "length" or len(parts) > MAX_CONTINUATIONS:
            break
        messages += [assistant_message(reply, keep_reasoning=False),
                     {"role": "user", "content": CONTINUE}]
    return {"text": "".join(parts), "parts": len(parts), "in_tok": in_tok, "out_tok": out_tok}


# ---- validation and anchoring -----------------------------------------------------
def _turn(rendered: transcript.Rendered, tid: str, ref) -> transcript.Turn | None:
    if not isinstance(ref, str):
        return None
    try:
        t, seq = transcript.parse_turn_id(ref.strip())
    except ValueError:
        return None
    return rendered.turn(t, seq) if t == tid else None


def _anchor(rendered, turn, quote) -> tuple[int | None, int | None, str]:
    if not isinstance(quote, str) or not quote.strip():
        return None, None, "unanchored"
    return transcript.anchor(quote, rendered.turn_text(turn))


def _worse(a: str, b: str) -> str:
    return a if _RANK[a] >= _RANK[b] else b


def _valid_event(move, args) -> str | None:
    """None if fine, else the drop reason key."""
    if move not in MOVES_TEXT:
        return "event_move"
    if not isinstance(args, dict):
        return "event_args"
    if move == "CLAIM" and args.get("type") not in CLAIM_TYPES:
        return "event_args"
    return None


def _overlap(a0, a1, b0, b1) -> int:
    if None in (a0, a1, b0, b1):
        return 0
    return max(0, min(a1, b1) - max(a0, b0))


# ---- read -------------------------------------------------------------------------
def read(conn: sqlite3.Connection, tid: str, llm: LLM, *, reader: str = "full",
         reading: int = 0, redact_cues: bool = True, max_tokens: int = 100000,
         events: list[dict] | None = None, raw_text: str | None = None) -> dict:
    """Read transcript `tid` once, write reader events, links and the arm guess.

    Returns `{complete, n_events, n_links, dropped, anchored_share, in_tok, out_tok, parts}`.
    `anchored_share` is the share of written events and links whose anchor is 'anchored'
    (0.0 if none were written). Re-reading the same (tid, reader, reading) replaces it."""
    if events is None:
        events = transcript.load(tid)
    messages, rendered = build_request(tid, events, redact_cues)
    if raw_text is not None:  # re-ingest a saved reply (no model call)
        got = {"text": raw_text, "parts": 0, "in_tok": 0, "out_tok": 0}
    else:
        got = _ask(llm, messages, tid, reader, max_tokens)
    try:  # keep the raw reply for audit (head engineer, 12 Dec: zero-event reads)
        raw_dir = transcript.tid_dir(tid)
        if raw_dir.is_dir():
            (raw_dir / f"reader-{reader}-{reading}.txt").write_text(got["text"], encoding="utf-8")
    except OSError:
        pass
    p = parse(got["text"])
    dropped = dict.fromkeys(DROP_KEYS, 0)
    dropped["bad_lines"] = p["bad_lines"]
    agent_at = {e["seq"]: e["agent"] for e in events}

    ev_rows, by_seq = [], {}
    for obj in p["events"]:
        t = _turn(rendered, tid, obj.get("turn"))
        if t is None:
            dropped["event_turn"] += 1
            continue
        why = _valid_event(obj.get("move"), obj.get("args"))
        if why:
            dropped[why] += 1
            continue
        quote = obj.get("quote")
        if not isinstance(quote, str):
            dropped["event_shape"] += 1
            continue
        q0, q1, state = _anchor(rendered, t, quote)
        row = {"ev_id": f"{tid}:{reader}:{reading}:{len(ev_rows)}", "tid": tid, "seq": t.seq,
               "agent": agent_at[t.seq], "move": obj["move"], "args": obj["args"],
               "source": "reader", "reader": reader, "reading": reading, "quote": quote,
               "q_start": q0, "q_end": q1, "anchored": state}
        ev_rows.append(row)
        by_seq.setdefault(t.seq, []).append(row)

    code_at: dict[int, str] = {}
    for r in conn.execute("SELECT ev_id, seq FROM events WHERE tid = ? AND source = 'code' "
                          "ORDER BY rowid", (tid,)):
        code_at.setdefault(r["seq"], r["ev_id"])

    def resolve(t: transcript.Turn, q0, q1) -> str:
        best, best_ov = None, 0
        for row in by_seq.get(t.seq, []):
            ov = _overlap(q0, q1, row["q_start"], row["q_end"])
            if ov > best_ov:
                best, best_ov = row["ev_id"], ov
        return best or code_at.get(t.seq) or transcript.turn_id(tid, t.seq)

    link_rows, seen = [], set()
    for obj in p["links"]:
        src, dst = obj.get("src"), obj.get("dst")
        if not isinstance(src, dict) or not isinstance(dst, dict):
            dropped["link_shape"] += 1
            continue
        rel = obj.get("rel")
        if rel not in RELS:
            dropped["link_rel"] += 1
            continue
        ts, td = _turn(rendered, tid, src.get("turn")), _turn(rendered, tid, dst.get("turn"))
        if ts is None or td is None:
            dropped["link_turn"] += 1
            continue
        s0, s1, s_state = _anchor(rendered, ts, src.get("quote"))
        d0, d1, d_state = _anchor(rendered, td, dst.get("quote"))
        src_ev, dst_ev = resolve(ts, s0, s1), resolve(td, d0, d1)
        link_id = f"{src_ev}|{rel}|{dst_ev}|{reader}|{reading}"
        if link_id in seen:
            dropped["link_dup"] += 1
            continue
        seen.add(link_id)
        sup = obj.get("support")
        support = []
        for s in sup if isinstance(sup, list) else []:
            st = _turn(rendered, tid, s)
            if st is not None and transcript.turn_id(tid, st.seq) not in support:
                support.append(transcript.turn_id(tid, st.seq))
        link_rows.append({"link_id": link_id, "tid": tid, "src_ev": src_ev, "dst_ev": dst_ev,
                          "rel": rel, "source": "reader", "reader": reader, "reading": reading,
                          "support_turns": support, "anchored": _worse(s_state, d_state)})

    guess = p["arm_guess"]
    value = GUESS_VALUE.get(guess.get("guess")) if guess else None
    if guess and value is None:
        dropped["arm_guess"] += 1
    slice_ = f"reader={reader};reading={reading};tid={tid}"

    with db.tx(conn):
        conn.execute("DELETE FROM events WHERE tid = ? AND source = 'reader' AND reader = ? "
                     "AND reading = ?", (tid, reader, reading))
        conn.execute("DELETE FROM links WHERE tid = ? AND source = 'reader' AND reader = ? "
                     "AND reading = ?", (tid, reader, reading))
        conn.execute("DELETE FROM results WHERE layer = 'X' AND metric = 'arm_guess' "
                     "AND slice = ?", (slice_,))
        for row in ev_rows:
            db.insert(conn, "events", row)
        for row in link_rows:
            db.insert(conn, "links", row)
        if value is not None:
            db.insert(conn, "results", {"layer": "X", "metric": "arm_guess", "slice": slice_,
                                        "value": value, "n": 1, "method": "reader",
                                        "evidence": [tid]})

    items = [r["anchored"] for r in ev_rows + link_rows]
    return {"complete": p["complete"], "n_events": len(ev_rows), "n_links": len(link_rows),
            "dropped": dropped,
            "anchored_share": items.count("anchored") / len(items) if items else 0.0,
            "in_tok": got["in_tok"], "out_tok": got["out_tok"], "parts": got["parts"]}


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Read one transcript with the long-context reader.")
    ap.add_argument("--tid", required=True)
    ap.add_argument("--reader", default="full")
    ap.add_argument("--reading", type=int, default=0)
    a = ap.parse_args(argv)
    from ..llm import Savant  # lazy: tests never import the real client
    conn = db.connect()
    out = read(conn, a.tid, Savant(pool="read"), reader=a.reader, reading=a.reading)
    print(json.dumps(out, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
