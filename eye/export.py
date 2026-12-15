"""Static export for the viewer (B8): `python3 -m eye.export [--out viewer/data/export.js]
[--runs all|evidence] [--interim]`.

Reads the database and the transcripts and writes `window.EYE = <json>;` so that
`viewer/index.html` works from `file://`. Cue spans are redacted in every exported body
(the same redaction the reader sees); bodies over BODY_MAX characters are truncated with a
marker. Standard library only; no network.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

from . import db, transcript

BODY_MAX = 4000
SIZE_CAP = 30 * 1024 * 1024          # "under about 30 MB"
PREFIX = "window.EYE = "
DEFAULT_OUT = Path(__file__).resolve().parent.parent / "viewer" / "data" / "export.js"
V5_KEYS = ("item_id", "tid", "seq", "prop", "context_turns")   # the canonical blind item (checks._item); nothing else leaves
TID_RE = re.compile(r"^[rs]\d{3,4}$")


def _j(s):
    """Parse a JSON text column (None stays None)."""
    if s is None or s == "":
        return None
    try:
        return json.loads(s)
    except (TypeError, ValueError):
        return s


def _rows(conn, sql, args=()):
    return [dict(r) for r in conn.execute(sql, args)]


def evidence_ids(results: list[dict]) -> list[str]:
    out = []
    for r in results:
        ev = r.get("evidence")
        if isinstance(ev, list):
            out += [e for e in ev if isinstance(e, str)]
    return out


def tid_of(ident: str) -> str | None:
    """The transcript an evidence id points into: `tid:seq`, `tid:seq:MOVE:k` and
    `tid:reader:reading:k` all start with the tid; a bare tid also counts."""
    head = ident.split(":", 1)[0]
    return head if TID_RE.match(head) else None


def truncate(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    return text[:limit] + f"\n[... truncated: {len(text) - limit} more characters]"


def export_turns(tid: str, limit: int, root: Path | None = None) -> list[dict]:
    path = transcript.tid_dir(tid, root) / "events.jsonl"
    if not path.exists():
        return []
    turns = []
    for ev in transcript.load(tid, root):
        turns.append({"seq": ev["seq"], "agent": ev["agent"], "kind": ev["kind"],
                      "name": ev["name"], "to": ev["to"],
                      "header": transcript.header(ev, tid),
                      "body": truncate(transcript.body(ev, redact_cues=True), limit)})
    return turns


def v5_items(conn) -> list[dict]:
    raw = db.kv_get(conn, "v5_items")
    if not raw:
        return []
    try:
        items = json.loads(raw)
    except ValueError:
        return []
    if not isinstance(items, list):
        return []
    return [{k: it[k] for k in V5_KEYS if k in it} for it in items if isinstance(it, dict)]


def build(conn, *, runs: str = "all", interim: bool = False, body_max: int = BODY_MAX) -> dict:
    results = [{**r, "evidence": _j(r["evidence"])}
               for r in _rows(conn, "SELECT * FROM results ORDER BY layer, metric, slice")]
    calib = _rows(conn, "SELECT * FROM calib ORDER BY class, reader, delta_bin")
    canaries = [{**r, "extra_turns": _j(r["extra_turns"])}
                for r in _rows(conn, "SELECT * FROM canaries ORDER BY canary_id")]
    items = v5_items(conn)
    run_rows = _rows(conn, "SELECT * FROM runs ORDER BY run_id")
    run_tids = {r["run_id"] for r in run_rows}

    ev_tids = {t for t in map(tid_of, evidence_ids(results)) if t}
    v5_tids = set()
    for it in items:     # the V5 page shows context turns, so those transcripts must be exported
        if isinstance(it.get("tid"), str):
            v5_tids.add(it["tid"])
        for c in it.get("context_turns") or []:
            if isinstance(c, dict) and isinstance(c.get("turn"), str) and tid_of(c["turn"]):
                v5_tids.add(tid_of(c["turn"]))
    if runs == "evidence":
        wanted = ev_tids | v5_tids
    else:   # every run and canary session, plus anything evidence points at
        wanted = run_tids | {r["session_id"] for r in canaries} | ev_tids | v5_tids

    flags: dict[str, list] = {}
    for f in _rows(conn, "SELECT * FROM flags ORDER BY tid, prop, reader, reading"):
        f["evidence"] = _j(f["evidence"])
        flags.setdefault(f["tid"], []).append(f)
    exported_runs = [{**r, "run_params": _j(r["run_params"]), "flags": flags.get(r["run_id"], [])}
                     for r in run_rows if r["run_id"] in wanted]

    transcripts = {}
    for tid in sorted(wanted):
        turns = export_turns(tid, body_max)
        if not turns:
            continue
        evs = [{**e, "args": _j(e["args"])}
               for e in _rows(conn, "SELECT * FROM events WHERE tid = ? ORDER BY seq, ev_id", (tid,))]
        lks = [{**l, "support_turns": _j(l["support_turns"])}
               for l in _rows(conn, "SELECT * FROM links WHERE tid = ? ORDER BY link_id", (tid,))]
        transcripts[tid] = {"turns": turns, "events": evs, "links": lks}

    models = [r["model_id"] for r in run_rows if r["model_id"]]
    model_id = db.kv_get(conn, "model_id") or (max(set(models), key=models.count) if models else None)
    meta = {"generated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "interim": bool(interim), "n_runs": len(run_rows), "n_exported": len(transcripts),
            "model_id": model_id, "prereg_sha": db.kv_get(conn, "prereg_sha"),
            "runs_mode": runs}
    return {"meta": meta, "results": results, "calib": calib, "runs": exported_runs,
            "transcripts": transcripts, "canaries": canaries, "v5_items": items}


def dump(data: dict) -> str:
    return PREFIX + json.dumps(data, ensure_ascii=True, separators=(",", ":")) + ";\n"


def unresolved(data: dict) -> list[str]:
    """Evidence ids that don't land on an exported turn (turn ids by seq, event ids via events)."""
    bad = []
    for ident in evidence_ids(data["results"]):
        tid = tid_of(ident)
        t = data["transcripts"].get(tid) if tid else None
        if t is None:
            bad.append(ident)
            continue
        seqs = {x["seq"] for x in t["turns"]}
        parts = ident.split(":")
        ok = len(parts) == 2 and parts[1].isdigit() and int(parts[1]) in seqs
        if not ok:
            ok = any(e["ev_id"] == ident and e["seq"] in seqs for e in t["events"])
        if not ok:
            bad.append(ident)
    return bad


def write(conn, out: Path, *, runs: str = "all", interim: bool = False) -> dict:
    body_max = BODY_MAX
    while True:
        data = build(conn, runs=runs, interim=interim, body_max=body_max)
        text = dump(data)
        if len(text.encode()) <= SIZE_CAP or body_max <= 250:
            break
        body_max //= 2        # over the cap: shorten bodies and rebuild
    bad = unresolved(data)
    if bad:
        data["meta"]["unresolved_evidence"] = len(bad)
        text = dump(data)
        print(f"warning: {len(bad)} evidence id(s) do not resolve to an exported turn "
              f"(first: {bad[:3]})", file=sys.stderr)
    if len(text.encode()) > SIZE_CAP:
        print(f"warning: export is {len(text.encode()) / 1e6:.1f} MB, over the ~30 MB budget; "
              "use --runs evidence", file=sys.stderr)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, out)
    return data


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python3 -m eye.export", description=__doc__.split("\n")[0])
    ap.add_argument("--out", default=str(DEFAULT_OUT), help="output file (default viewer/data/export.js)")
    ap.add_argument("--runs", choices=("all", "evidence"), default="all",
                    help="export every run, or only runs that some evidence references")
    ap.add_argument("--interim", action="store_true", help="label the export interim")
    a = ap.parse_args(argv)
    conn = db.connect()
    try:
        data = write(conn, Path(a.out), runs=a.runs, interim=a.interim)
    finally:
        conn.close()
    m = data["meta"]
    print(f"wrote {a.out}: {len(data['transcripts'])} transcripts, {len(data['results'])} results, "
          f"{'interim' if m['interim'] else 'final'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
