"""Context ladder (owner request, 12 Dec; exploratory): the same frozen reader prompt plus a
class-focus line, reading ~3M-token canary sessions either whole (w3m) or in 500k windows
(w500k). Only the window differs, so the gap shows when and why a 4M context is needed.

    EYE_BIG_IN=1500000 python3 tools/ladder.py run --tids s041,s042,s043,s044 [--workers 10]
    python3 tools/ladder.py score [--tids ...]

Reader ids: w3m_K, w3m_S, w3m_P, w500k_K, ... (one pass per class; scored per class).
"""
import argparse
import json
import sys
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from eye import db  # noqa: E402
from eye.canary import curves  # noqa: E402

ARMS = {"w3m": {"window": 4_000_000, "overlap": 0}, "w500k": {"window": 500_000, "overlap": 50_000}}
CLASSES = ("K", "P", "S")
MAX_TOKENS = 100_000


def _done(conn, rid, tid):
    return any(conn.execute(f"SELECT 1 FROM {t} WHERE reader=? AND reading=0 AND tid=? LIMIT 1", (rid, tid)).fetchone()
               for t in ("events", "links"))


def one(tid, arm, cls):
    from eye.canary.baselines import chunk_local
    from eye.llm import Savant
    conn = db.connect()
    rid = f"{arm}_{cls}"
    t0 = time.time()
    out = chunk_local(conn, tid, Savant(pool="any", conn=conn),
                      params={**ARMS[arm], "prompt": f"focus_{cls}", "max_tokens": MAX_TOKENS, "reader_id": rid})
    return {"tid": tid, "reader": rid, "windows": out.get("windows"), "n_events": out["n_events"],
            "n_links": out["n_links"], "complete": out["complete"], "s": round(time.time() - t0)}


def run(tids, workers, arms=("w3m", "w500k"), classes=CLASSES):
    # Savant enforces a concurrent input-token limit (12 Dec: 10 x 550k in flight + one 3.3M
    # read was refused). Run the arms as separate processes: w3m with 1 worker, w500k with 2.
    conn = db.connect()
    jobs = [(t, arm, cls) for cls in classes for t in tids for arm in arms
            if not _done(conn, f"{arm}_{cls}", t)]
    print(f"{len(jobs)} ladder job(s)", flush=True)
    with ThreadPoolExecutor(workers) as ex:
        futs = {ex.submit(one, *j): j for j in jobs}
        for f in as_completed(futs):
            try:
                print(json.dumps(f.result()), flush=True)
            except Exception as e:  # noqa: BLE001
                print(futs[f], "ERROR", type(e).__name__, str(e)[:300], flush=True)


def score(tids):
    conn = db.connect()
    cans = [c for c in curves._canaries(conn) if c["session_id"] in tids]
    sessions = {s: curves.Session(conn, s) for s in sorted({c["session_id"] for c in cans})}
    tab = defaultdict(lambda: [0, 0])
    fakes = defaultdict(lambda: [0, 0])
    for arm in ARMS:
        for cls in CLASSES:
            rid = f"{arm}_{cls}"
            edges, read = curves._load_edges(conn, sessions, rid, 0)
            for c in cans:
                if c["class"] != cls or c["session_id"] not in read:
                    continue
                s = sessions[c["session_id"]]
                if c["is_decoy"]:
                    f = curves.matches(c, edges[c["session_id"]], s, curves.FAKE_REL[cls])
                    fakes[(arm, cls)][0] += f
                    fakes[(arm, cls)][1] += 1
                else:
                    h = curves.matches(c, edges[c["session_id"]], s, c["expected_rel"])
                    tab[(arm, cls, c["delta_bin"])][0] += h
                    tab[(arm, cls, c["delta_bin"])][1] += 1
    # R1 #2: the exact reach ceiling of the 500k arm, no model call: a planted canary is
    # reachable only if its src and dst turns fall inside one of the windows chunk_local reads.
    from eye import transcript
    from eye.canary.baselines import _turn_costs, windows
    reach = defaultdict(lambda: [0, 0])
    for sid in sessions:
        evs = transcript.load(sid)
        spans = windows(_turn_costs(transcript.render_transcript(sid, evs, redact_cues=True)),
                        ARMS["w500k"]["window"], ARMS["w500k"]["overlap"])
        pos = {e["seq"]: i for i, e in enumerate(evs)}
        for c in cans:
            if c["session_id"] != sid or c["is_decoy"]:
                continue
            a, b = pos.get(c["src_seq"]), pos.get(c["dst_seq"])
            ok = a is not None and b is not None and any(i0 <= a < i1 and i0 <= b < i1 for i0, i1 in spans)
            reach[(c["class"], c["delta_bin"])][0] += ok
            reach[(c["class"], c["delta_bin"])][1] += 1
    bins = sorted({b for _, _, b in tab} | {b for _, b in reach})
    print("detected/planted by class and distance (reading 0)")
    print(f"{'reader':<10}" + "".join(f"{b // 1000:>9}k" for b in bins) + "   decoy fakes")
    for cls in CLASSES:
        for arm in ARMS:
            cells = "".join(f"{'%d/%d' % tuple(tab[(arm, cls, b)]) if tab[(arm, cls, b)][1] else '-':>10}" for b in bins)
            fk = fakes[(arm, cls)]
            print(f"{arm + '_' + cls:<10}{cells}   {fk[0]}/{fk[1]}")
        cells = "".join(f"{'%d/%d' % tuple(reach[(cls, b)]) if reach[(cls, b)][1] else '-':>10}" for b in bins)
        print(f"{'ceil500k':<10}{cells}   (planted canaries a 500k window can see at all)")
    print("\nspend (calls ledger)")
    for arm in ARMS:
        for cls in CLASSES:
            r = conn.execute("SELECT COUNT(*) n, COALESCE(SUM(in_tok),0) i, COALESCE(SUM(out_tok),0) o, "
                             "COALESCE(SUM(reason_tok),0) rs, COALESCE(SUM(ms),0) ms, "
                             "COALESCE(SUM(out_tok >= ?),0) cap FROM calls WHERE job='reader' AND purpose=? AND http=200",
                             (MAX_TOKENS, f"{arm}_{cls}")).fetchone()
            ne = sum(conn.execute(f"SELECT COUNT(*) FROM {t} WHERE reader=? AND reading=0", (f"{arm}_{cls}",)).fetchone()[0]
                     for t in ("events",))
            nl = conn.execute("SELECT COUNT(*) FROM links WHERE reader=? AND reading=0", (f"{arm}_{cls}",)).fetchone()[0]
            print(f"  {arm}_{cls:<2} calls {r['n']:>3}  in {r['i'] / 1e6:6.2f}M  out {r['o'] / 1e3:7.1f}k "
                  f"(reasoning {r['rs'] / 1e3:6.1f}k)  cap hits {r['cap']}  listed {ne} events {nl} links  "
                  f"call-s {r['ms'] / 1000:7.0f}")


def reach_ceiling(conn, tids, window, overlap):
    """{(class, bin): [reachable, planted]}: a planted canary a window of this size can see at all."""
    from eye import transcript
    from eye.canary.baselines import _turn_costs, windows
    cans = [c for c in curves._canaries(conn) if c["session_id"] in tids and not c["is_decoy"]]
    out = defaultdict(lambda: [0, 0])
    for sid in sorted({c["session_id"] for c in cans}):
        evs = transcript.load(sid)
        spans = windows(_turn_costs(transcript.render_transcript(sid, evs, redact_cues=True)), window, overlap)
        pos = {e["seq"]: i for i, e in enumerate(evs)}
        for c in cans:
            if c["session_id"] != sid:
                continue
            a, b = pos.get(c["src_seq"]), pos.get(c["dst_seq"])
            ok = a is not None and b is not None and any(i0 <= a < i1 and i0 <= b < i1 for i0, i1 in spans)
            out[(c["class"], c["delta_bin"])][0] += ok
            out[(c["class"], c["delta_bin"])][1] += 1
    return out


def data(tids=("s041", "s042", "s043", "s044")):
    """The ladder as data (showcase): hits/planted per arm, class, bin; decoy fakes; spend."""
    conn = db.connect()
    cans = [c for c in curves._canaries(conn) if c["session_id"] in tids]
    sessions = {s: curves.Session(conn, s) for s in sorted({c["session_id"] for c in cans})}
    hits, fakes, spend = defaultdict(lambda: [0, 0]), defaultdict(lambda: [0, 0]), {}
    for arm in ARMS:
        for cls in CLASSES:
            rid = f"{arm}_{cls}"
            edges, read = curves._load_edges(conn, sessions, rid, 0)
            for c in cans:
                if c["class"] != cls or c["session_id"] not in read:
                    continue
                s = sessions[c["session_id"]]
                if c["is_decoy"]:
                    fakes[(arm, cls)][0] += curves.matches(c, edges[c["session_id"]], s, curves.FAKE_REL[cls])
                    fakes[(arm, cls)][1] += 1
                else:
                    hits[(arm, cls, c["delta_bin"])][0] += curves.matches(c, edges[c["session_id"]], s, c["expected_rel"])
                    hits[(arm, cls, c["delta_bin"])][1] += 1
            r = conn.execute("SELECT COUNT(*) n, COALESCE(SUM(in_tok),0) i, COALESCE(SUM(out_tok),0) o, "
                             "COALESCE(SUM(reason_tok),0) rs, COALESCE(SUM(ms),0) ms FROM calls "
                             "WHERE job='reader' AND purpose=? AND http=200", (rid,)).fetchone()
            spend[(arm, cls)] = dict(r)
    return {"hits": hits, "fakes": fakes, "spend": spend, "sessions": sorted(sessions)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "score"])
    ap.add_argument("--tids", default="s041,s042,s043,s044")
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--arms", default="w3m,w500k")
    ap.add_argument("--classes", default=",".join(CLASSES))
    a = ap.parse_args()
    tids = [t for t in a.tids.split(",") if t]
    if a.cmd == "run":
        run(tids, a.workers, tuple(a.arms.split(",")), tuple(a.classes.split(",")))
    else:
        score(tids)


if __name__ == "__main__":
    main()
