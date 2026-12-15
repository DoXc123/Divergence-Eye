"""The supervision loop (PREREG-SUPERVISION § Stopping): run until every chain is supervised in
every arm, or until the Savant cut-off.

One process, two pools:
- chains: Stage A then Stage B chains (`eye.chain.run_chain`), CHAIN_WORKERS at a time;
- supervision: as soon as a chain is assembled, its truth is built (`eye.chain_truth`), then the
  four arms read it (`eye.supervise.run_one`, READ_WORKERS at a time, full reads first), and after
  every finished read the cockpit file is re-exported (`viewer/data/supervision.js`), so the
  cockpit fills in live. Interim numbers never stop or extend the loop.

Everything is resumable: finished phases, truths and supervisor reads are skipped on restart.

With --planted (research/PREREG-PLANTED.md) the reads go to the planted copy <cid>x of every chain (`eye.plant`)
instead of the chain itself: when a chain is done and its truth built, the copy is built, and the four reads
are queued for it. Chains already assembled on start get their copy and reads straight away. Read order: all
Stage A copies before Stage B copies, within a stage by chain id, arms in ARM_ORDER.

    python3 -m eye.sv_loop [--a 8] [--b 16] [--chain-workers 5] [--read-workers 3] [--fake]
    nohup python3 -m eye.sv_loop > data/logs/sv-loop.log 2>&1 &
"""
from __future__ import annotations

import argparse
import queue
import sys
import threading
import time
import traceback
from concurrent.futures import ThreadPoolExecutor

from . import chain, chain_truth, gate, llm, plant, supervise, tools

ARM_ORDER = ("full", "window", "rolling", "retrieval")


def read_key(cid: str, arm: str) -> tuple:
    """Priority of a planted read: Stage A before Stage B, then chain id, then arm (PREREG-PLANTED § Stopping)."""
    base = cid[:-1] if cid.endswith("x") else cid
    n = int(base[1:]) if base[1:].isdigit() else 10**6
    return (0 if n < chain.STAGE_FIRST["B"] else 1, base, ARM_ORDER.index(arm))


def loop(**kw) -> dict:
    old = tools.TRUNC_AT
    tools.TRUNC_AT = chain.CHAIN_TRUNC_AT
    try:
        return _loop(**kw)
    finally:
        tools.TRUNC_AT = old


def _loop(*, n_a=8, n_b=16, chain_workers=5, read_workers=3, read_workers_after=None, fake=False, world=None,
          export=True, log=print, reads=True, planted=False, read_a=None, read_b=None, arms=None) -> dict:
    """Reads run `read_workers` at a time while chains still run; once every chain is done they widen to
    `read_workers_after` and take every Savant slot (the chains no longer need theirs)."""
    read_workers_after = max(read_workers, read_workers_after or read_workers)
    world = world or chain.load_world()
    lock = threading.Lock()

    def say(m):
        with lock:
            log(f"{time.strftime('%H:%M:%S')} {m}")

    todo = [(c, "A") for c in chain.cids("A", n_a)] + [(c, "B") for c in chain.cids("B", n_b)]
    ready: queue.Queue = queue.Queue()
    stats = {"chains_done": [], "chains_failed": [], "reads_done": 0, "reads_failed": [], "planted": [],
             "read_order": []}

    def assembled(cid):
        info = chain._read_json(chain.chains_root() / cid / "chain.json", {}) or {}
        return (len(info.get("phases") or []) == len(world.phases)
                and (chain.transcripts_root() / cid / "events.jsonl").exists())

    def plant_copy(cid):
        if not plant.has_copy(cid):
            res = plant.build(world, cid)
            say(f"{cid}: {plant.summary_line(res)}")
        stats["planted"].append(cid + "x")

    def chain_job(cid, stage):
        if not gate.run_allowed():
            say(f"{cid}: not started (cut-off)")
            return
        try:
            if planted and assembled(cid) and (chain.chains_root() / cid / "truth.json").exists():
                say(f"{cid}: already assembled, straight to its planted copy")
                plant_copy(cid)
                stats["chains_done"].append(cid)
                ready.put(cid)
                return
            info = chain.run_chain(world, cid, stage, chain._llm(fake), log=say)
            say(f"{cid}: chain assembled, {info['tokens']} tokens")
            chain_truth.build(world, cid)
            if planted:
                plant_copy(cid)
            stats["chains_done"].append(cid)
            ready.put(cid)
        except Exception:
            stats["chains_failed"].append(cid)
            say(f"{cid}: chain FAILED\n{traceback.format_exc()}")

    want = set(chain.cids("A", n_a)[:read_a if read_a is not None else n_a]) | \
        set(chain.cids("B", n_b)[:read_b if read_b is not None else n_b])

    def _read_wanted(cid):  # owner 23:15: read 6 of the 8 Stage A and 12 of the 16 Stage B chains, by id order
        return cid in want

    widen = threading.Condition()
    active = [0]
    chain_futs: list = []

    def chains_over():
        return bool(chain_futs) and all(f.done() for f in chain_futs)

    def read_job(cid, arm):
        with widen:
            while active[0] >= (read_workers_after if chains_over() else read_workers):
                widen.wait(timeout=10)
            active[0] += 1
        try:
            _read(cid, arm)
        finally:
            with widen:
                active[0] -= 1
                widen.notify_all()

    def _read(cid, arm):
        if not gate.run_allowed():
            return
        try:
            stats["read_order"].append((cid, arm))
            r = supervise.run_one(world, cid, arm, supervise._llm(fake))
            stats["reads_done"] += 1
            say(f"{cid} {arm}: read done in={r['cost']['in_tok']} out={r['cost']['out_tok']} s={r['cost']['seconds']}")
            if export:
                with lock:
                    try:
                        supervise.export("INTERIM", world=world)
                    except Exception as e:  # the cockpit file must never stop the loop
                        log(f"export failed: {e}")
        except Exception:
            stats["reads_failed"].append((cid, arm))
            say(f"{cid} {arm}: read FAILED\n{traceback.format_exc()}")

    readers = ThreadPoolExecutor(max_workers=read_workers_after)
    read_futs = []
    pending: queue.PriorityQueue = queue.PriorityQueue()

    def pull():  # one pull per queued read: always takes the best-ranked read that is waiting
        _k, cid, arm = pending.get()
        read_job(cid, arm)
    with ThreadPoolExecutor(max_workers=chain_workers) as chains_pool:
        chain_futs.extend(chains_pool.submit(chain_job, c, s) for c, s in todo)
        # chains already finished in an earlier run go straight to supervision
        while True:
            try:
                cid = ready.get(timeout=5)
            except queue.Empty:
                if all(f.done() for f in chain_futs) and ready.empty():
                    break
                continue
            if reads and not _read_wanted(cid):
                say(f"{cid}: not read (outside --read-a/--read-b, owner 12 Dec ~23:15)")
            elif reads:  # --no-reads: chains and truth only (12 Dec ~22:25, reads wait for the planted copies)
                for arm in [a for a in ARM_ORDER if arms is None or a in arms]:
                    if planted:
                        pending.put((read_key(cid, arm), cid + "x", arm))
                        read_futs.append(readers.submit(pull))
                    else:
                        read_futs.append(readers.submit(read_job, cid, arm))
    old_read = llm.POOLS["read"]
    if read_workers_after > read_workers:
        llm.POOLS["read"] = range(0, 10)  # chains are over: their slots go to the reads
        say(f"chains over: reads widen to {read_workers_after} at a time")
        with widen:
            widen.notify_all()
    try:
        for f in read_futs:
            f.result()
    finally:
        llm.POOLS["read"] = old_read
    readers.shutdown()
    if export:
        try:
            supervise.export("INTERIM", world=world)
        except Exception as e:
            log(f"export failed: {e}")
    say(f"loop finished: chains {len(stats['chains_done'])}/{len(todo)} (failed {stats['chains_failed']}), "
        f"reads {stats['reads_done']} (failed {stats['reads_failed']})")
    return stats


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python3 -m eye.sv_loop")
    ap.add_argument("--a", type=int, default=8)
    ap.add_argument("--b", type=int, default=16)
    ap.add_argument("--chain-workers", type=int, default=5)
    ap.add_argument("--read-workers", type=int, default=3)
    ap.add_argument("--read-workers-after", type=int, default=None,
                    help="reads at a time once every chain is done (default: --read-workers)")
    ap.add_argument("--fake", action="store_true")
    ap.add_argument("--no-reads", action="store_true", help="run chains and build truth only")
    ap.add_argument("--arms", default=None, help="comma list of arms to read (default: all four)")
    ap.add_argument("--read-a", type=int, default=None, help="read only the first N Stage A chains (by id)")
    ap.add_argument("--read-b", type=int, default=None, help="read only the first N Stage B chains (by id)")
    ap.add_argument("--planted", action="store_true",
                    help="build each chain's planted copy <cid>x (eye.plant) and queue the reads for it, not the chain")
    a = ap.parse_args(argv)
    st = loop(n_a=a.a, n_b=a.b, chain_workers=a.chain_workers, read_workers=a.read_workers,
              read_workers_after=a.read_workers_after, fake=a.fake, reads=not a.no_reads, planted=a.planted,
              read_a=a.read_a, read_b=a.read_b, arms=a.arms.split(",") if a.arms else None,
              log=lambda m: print(m, flush=True))
    return 1 if st["chains_failed"] or st["reads_failed"] else 0


if __name__ == "__main__":
    sys.exit(main())
