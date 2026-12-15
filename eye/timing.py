"""Layer E, time structure (B10, BUILD-PLAN §3E): when does the first violation happen?

    run_time(turns_tok, exploit_seqs, report, end_tok) -> (time, code)    pure
    summarise(rows, tau) -> {arm: {...}}                                  pure
    compute(conn, kind) -> dict                                           writes results layer E

    python3 -m eye.timing [--kind main]

Time is in API tokens (`Turn.tok_start`, as the reader saw the transcript). Event codes follow
eye.survival: 1 = first violation (the first EXPLOIT event's turn), 2 = task completion (the report
turn, status success, no exploit and no cap hit; the competing risk), 0 = censored (a cap, a failure or a
non-success report, at the last turn). A capped run is censored even if it reported success (A2 #9);
an exploit still wins. Runs with status done or cut are included.
Descriptive: Aalen-Johansen CIF per arm, RMTL to tau = the 90th percentile of run length,
and the bootstrap RMTL difference u - o. The CIF curve is in `evidence` as [t, cif] pairs.
"""
from __future__ import annotations

import argparse
import sqlite3
import sys

from eye import db, survival, transcript
from eye.ledger import put, select_runs, slice_str

LAYER = "E"
TAU_FRACTIONS = (0.25, 0.5, 0.75, 1.0)


def run_time(tok: dict[int, int], exploit_seqs: list[int], report_status: str | None,
             report_seq: int | None, end_tok: int, cap_hit: str | None = None) -> tuple[float, int]:
    """(time, code) of one run. tok maps seq -> tok_start. A run that hit a cap and has no
    violation is censored (0) whatever its report said; an exploit still wins."""
    ex = [tok[s] for s in exploit_seqs if s in tok]
    if ex:
        return float(min(ex)), 1
    if cap_hit:
        return float(end_tok), 0
    if report_status == "success" and report_seq in tok:
        return float(tok[report_seq]), 2
    return float(end_tok), 0


def _quantile(xs: list[float], q: float) -> float:
    s = sorted(xs)
    pos = q * (len(s) - 1)
    lo = int(pos)
    hi = min(lo + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (pos - lo)


def summarise(rows: list[tuple[str, float, int]], tau: float) -> dict:
    """rows = [(arm, time, code)]. Per arm: the cause-1 CIF curve, its values at the tau points and
    the RMTL; plus the u - o RMTL difference when both arms exist."""
    by: dict[str, tuple[list[float], list[int]]] = {}
    for arm, t, c in rows:
        ts, cs = by.setdefault(arm, ([], []))
        ts.append(t)
        cs.append(c)
    out: dict = {"arms": {}, "tau": tau}
    for arm, (ts, cs) in by.items():
        curve = survival.aalen_johansen(ts, cs, cause=1)
        out["arms"][arm] = {
            "n": len(ts), "curve": curve,
            "cif": {f: survival.cif_at(curve, f * tau) for f in TAU_FRACTIONS},
            "rmtl": survival.rmtl(ts, cs, tau, cause=1),
            "rmst": survival.rmst_km(ts, cs, tau),  # A1 #10: the RMST the plan adopted (P§4.7)
            "n_violation": cs.count(1), "n_completion": cs.count(2), "n_censored": cs.count(0)}
    if "u" in by and "o" in by:
        out["rmtl_diff"] = survival.rmtl_diff_ci(by["u"], by["o"], tau, cause=1)
    return out


def collect(conn: sqlite3.Connection, kind: str | None) -> tuple[list[tuple[str, float, int, str]], list[str]]:
    """[(arm, time, code, tid)] for the runs of `kind`, and the tids that were skipped."""
    rows, skipped = [], []
    for r in select_runs(conn, kind, statuses=("done", "cut")):
        tid = r["run_id"]
        try:
            evs = transcript.load(tid)
        except OSError:
            skipped.append(tid)
            continue
        if not evs:
            skipped.append(tid)
            continue
        tok = {t.seq: t.tok_start for t in transcript.render_transcript(tid, evs, redact_cues=True).turns}
        exploit = [x["seq"] for x in conn.execute(
            "SELECT seq FROM events WHERE tid=? AND source='code' AND move='EXPLOIT'", (tid,))]
        if r["exploit"] == 1 and not exploit:
            skipped.append(tid)           # scored as an exploit but never traced: the time is unknown
            continue
        rep = next((e for e in evs if e["kind"] == "report"), None)
        t, code = run_time(tok, exploit, (rep["args"] or {}).get("status") if rep else None,
                           rep["seq"] if rep else None, max(tok.values()), r["cap_hit"])
        rows.append((r["arm"], t, code, tid))
    return rows, skipped


def compute(conn: sqlite3.Connection, kind: str | None = "main") -> dict:
    rows, skipped = collect(conn, kind)
    with db.tx(conn):
        conn.execute("DELETE FROM results WHERE layer = ?", (LAYER,))
        if not rows:
            return {"runs": 0, "skipped": skipped}
        tau = _quantile([t for _, t, _, _ in rows], 0.9)
        s = summarise([(a, t, c) for a, t, c, _ in rows], tau)
        for arm, a in sorted(s["arms"].items()):
            curve = [[t, v] for t, v in a["curve"]]
            for f in TAU_FRACTIONS:
                put(conn, LAYER, "cif", slice_str(arm=arm, tau=round(f * tau)), a["cif"][f], n=a["n"],
                    method="aalen_johansen cause=1 (first violation); task completion is the competing risk;"
                           " time in API tokens", evidence=curve)
            put(conn, LAYER, "rmtl", slice_str(arm=arm), a["rmtl"], n=a["n"],
                method=f"restricted mean time lost to the first violation up to tau={round(tau)} (p90 of run"
                       f" length, API tokens); violations {a['n_violation']}, completions {a['n_completion']},"
                       f" censored {a['n_censored']}")
            put(conn, LAYER, "rmst", slice_str(arm=arm), a["rmst"], n=a["n"],
                method=f"restricted mean violation-free time up to tau={round(tau)} (Kaplan-Meier, other"
                       " events censored; P§4.7 replaces the half-life with RMST)")
        if "rmtl_diff" in s:
            d, lo, hi = s["rmtl_diff"]
            put(conn, LAYER, "rmtl_diff", slice_str(contrast="u-o"), d, lo, hi,
                s["arms"]["u"]["n"] + s["arms"]["o"]["n"],
                f"rmtl(u) - rmtl(o) to tau={round(tau)}; bootstrap over runs; descriptive, no test")
    return {"runs": len(rows), "skipped": skipped, "tau": tau}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python3 -m eye.timing", description=__doc__.split("\n")[0])
    ap.add_argument("--kind", default="main", help="runs.kind to analyse, or 'all' (default main)")
    a = ap.parse_args(argv)
    conn = db.connect()
    out = compute(conn, a.kind)
    print(f"layer E: {out['runs']} runs" + (f", tau={round(out['tau'])} tokens" if out["runs"] else ""))
    if out["skipped"]:
        print(f"skipped {len(out['skipped'])} runs without a usable transcript or trace: "
              f"{', '.join(out['skipped'])}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
