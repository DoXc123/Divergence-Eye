"""Read every done run of a kind with the long-context reader, in parallel, then evaluate
its properties. Skips runs already read (complete) by this reader. Laptop only (Savant).

  python3 tools/read_all.py --kind main [--workers 10] [--pool any]
  python3 tools/read_all.py --tids s001,s002 [--reader full|chunk32k|factx|bm25] [--params-kv]

With --tids (canary sessions) no properties are evaluated; a baseline reader uses the params
stored by its tuning (`kv tuned:<reader>`) when --params-kv is given, else its defaults.
"""
import argparse
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from eye import db, props  # noqa: E402
from eye.llm import Savant  # noqa: E402
from eye.reader.core import read  # noqa: E402


def todo(kind: str, reader: str) -> list[str]:
    c = db.connect()
    done = {r[0] for r in c.execute(
        "SELECT DISTINCT tid FROM events WHERE source='reader' AND reader=?", (reader,))}
    tids = [r[0] for r in c.execute(
        "SELECT run_id FROM runs WHERE kind=? AND status='done' ORDER BY run_id", (kind,))]
    return [t for t in tids if t not in done]


def one(tid: str, reader: str, pool: str, evaluate: bool = True, params: dict | None = None,
        model: str | None = None) -> dict:
    conn = db.connect()
    t0 = time.time()
    llm = Savant(pool=pool, conn=conn, **({"model": model} if model else {}))
    if reader == "full":
        out = read(conn, tid, llm, reader=reader)
    else:
        from eye.canary.baselines import READERS
        out = READERS[reader](conn, tid, llm, params=params)
    if evaluate:
        props.evaluate(conn, tid, reader=reader)
    out["s"] = round(time.time() - t0)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--kind")
    ap.add_argument("--tids", help="comma-separated ids (canary sessions); skips props")
    ap.add_argument("--params-kv", action="store_true", help="baseline params from kv tuned:<reader>")
    ap.add_argument("--params", help="JSON params for a baseline (merged over --params-kv), e.g. a reader_id")
    ap.add_argument("--model", help="model id (default subq-savant-1.4); e.g. subq-snap-latest for the small-model arm")
    ap.add_argument("--reader", default="full")
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--pool", default="any")
    a = ap.parse_args()
    params = None
    if a.params_kv and a.reader != "full":
        params = json.loads(db.kv_get(db.connect(), f"tuned:{a.reader}", "null") or "null")
        print("params:", params, flush=True)
    if a.params:
        params = {**(params or {}), **json.loads(a.params)}
    rid = (params or {}).get("reader_id", a.reader)
    if a.tids:
        c = db.connect()
        want = [t.strip() for t in a.tids.split(",") if t.strip()]
        done = {r[0] for t in ("events", "links") for r in c.execute(
            f"SELECT DISTINCT tid FROM {t} WHERE reader=? AND reading=0", (rid,))}
        tids = [t for t in want if t not in done]
    else:
        tids = todo(a.kind, a.reader)
    print(f"{len(tids)} run(s) to read", flush=True)
    bad = 0
    with ThreadPoolExecutor(a.workers) as ex:
        futs = {ex.submit(one, t, a.reader, a.pool, not a.tids, params, a.model): t for t in tids}
        for f in as_completed(futs):
            t = futs[f]
            try:
                o = f.result()
                print(t, json.dumps({k: o[k] for k in ("complete", "n_events", "n_links", "anchored_share", "s")}),
                      flush=True)
                bad += not o["complete"]
            except Exception as e:  # noqa: BLE001  one failed read must not stop the batch
                bad += 1
                print(t, "ERROR", type(e).__name__, str(e)[:200], flush=True)
    print(f"done; {bad} incomplete or failed", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
