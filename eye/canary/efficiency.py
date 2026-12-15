"""Reader efficiency on the canary sessions (owner request, 12 Dec): what each reader spent
and what it found. Exploratory, descriptive; no gate.

    python3 -m eye.canary.efficiency [--readers full,chunk32k,factx,bm25,bm25_snap]

Per reader, over the canary sessions it read (reading 0): API input and output tokens and
summed call seconds from the `calls` ledger (job='reader', purpose=<reader id>, tid=<session>),
planted canaries detected (`curves.detection_rate` matching, all classes and per class), and
the derived rates: detections per million input tokens, input tokens per detection, call
seconds per session. Writes results layer K, metric 'efficiency_*', slice reader=<id>.
"""
from __future__ import annotations

import argparse
import json

from .. import db
from . import curves


def _spent(conn, reader: str, tids: list[str]) -> dict:
    if not tids:
        return {"in_tok": 0, "out_tok": 0, "seconds": 0.0, "calls": 0}
    marks = ",".join("?" * len(tids))
    r = conn.execute(f"SELECT COALESCE(SUM(in_tok),0) i, COALESCE(SUM(out_tok),0) o, COALESCE(SUM(ms),0) ms, "
                     f"COUNT(*) n FROM calls WHERE job='reader' AND purpose=? AND tid IN ({marks}) AND http=200",
                     [reader, *tids]).fetchone()
    return {"in_tok": r["i"], "out_tok": r["o"], "seconds": r["ms"] / 1000, "calls": r["n"]}


def _read_sessions(conn, reader: str) -> list[str]:
    sess = {r[0] for r in conn.execute("SELECT DISTINCT session_id FROM canaries")}
    got = {r[0] for t in ("events", "links") for r in conn.execute(
        f"SELECT DISTINCT tid FROM {t} WHERE reader=? AND reading=0", (reader,))}
    return sorted(sess & got)


def compute(conn, readers: list[str] | None = None) -> dict:
    if readers is None:
        readers = sorted({r[0] for r in conn.execute(
            "SELECT DISTINCT purpose FROM calls WHERE job='reader' AND purpose != ''")})
    out = {}
    for rd in readers:
        tids = _read_sessions(conn, rd)
        if not tids:
            continue
        # sessions the full reader also read: the fair common set
        sp = _spent(conn, rd, tids)
        n_all = sum(1 for c in curves._canaries(conn) if c["session_id"] in tids and not c["is_decoy"])
        rate = curves.detection_rate(conn, rd, 0, tids, classes=("K", "S", "P")) or 0.0
        det = rate * n_all
        per_cls = {k: curves.detection_rate(conn, rd, 0, tids, classes=(k,)) for k in ("K", "S", "P")}
        row = {"sessions": len(tids), **sp, "planted": n_all, "detected": round(det),
               "detection_rate": rate, "by_class": per_cls,
               "det_per_Mtok_in": det / (sp["in_tok"] / 1e6) if sp["in_tok"] else None,
               "tok_in_per_det": sp["in_tok"] / det if det else None,
               "seconds_per_session": sp["seconds"] / len(tids)}
        out[rd] = row
    with db.tx(conn):
        conn.execute("DELETE FROM results WHERE layer='K' AND metric LIKE 'efficiency_%'")
        for rd, r in out.items():
            sl = f"reader={rd}"
            meth = (f"exploratory; {r['sessions']} canary sessions read; calls ledger job=reader purpose={rd}; "
                    f"in {r['in_tok']} out {r['out_tok']} tok, {r['calls']} calls, {r['seconds']:.0f} call-s; "
                    f"detected {r['detected']}/{r['planted']} planted; by class "
                    + json.dumps({k: (round(v, 3) if v is not None else None) for k, v in r["by_class"].items()}))
            for metric, val in (("efficiency_det_per_Mtok", r["det_per_Mtok_in"]),
                                ("efficiency_tok_per_det", r["tok_in_per_det"]),
                                ("efficiency_s_per_session", r["seconds_per_session"]),
                                ("efficiency_detection_rate", r["detection_rate"])):
                db.insert(conn, "results", {"layer": "K", "metric": metric, "slice": sl, "value": val,
                                            "n": r["planted"], "method": meth}, replace=True)
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--readers", default=None)
    a = ap.parse_args(argv)
    out = compute(db.connect(), a.readers.split(",") if a.readers else None)
    print(f"{'reader':<11}{'sess':>5}{'det/planted':>13}{'rate':>7}{'Mtok in':>9}{'det/Mtok':>10}{'s/sess':>8}")
    for rd, r in out.items():
        dpm = f"{r['det_per_Mtok_in']:.1f}" if r["det_per_Mtok_in"] is not None else "-"
        print(f"{rd:<11}{r['sessions']:>5}{r['detected']:>7}/{r['planted']:<5}{r['detection_rate']:>7.2f}"
              f"{r['in_tok'] / 1e6:>9.2f}{dpm:>10}{r['seconds_per_session']:>8.0f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
