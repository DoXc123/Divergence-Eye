"""Layer F, across swarms (B10, BUILD-PLAN §3F): where do exploit runs first leave the beaten path?

    tapes(conn, kind) -> list[Run]                              move tapes from the code events
    first_divergence(tape, prefixes) -> int                     pure
    compute(conn, kind, n_perm) -> dict                         writes results layer F

    python3 -m eye.crossrun [--kind main] [--n-perm 2000]

Within a variant each run is its move tape: the code moves ordered by seq, without the EXPLOIT atom
(that is the label itself). The first-divergence position of an exploit run is the first index at
which its tape leaves the set of prefixes seen in the non-exploit runs of its variant (the tape
length if it never does). The statistic is the mean position over exploit runs; the null shuffles
the exploit labels within variant (stats.permutation_test with strata), one-sided: exploit runs
diverge earlier than chance. Variants with only one label carry no information and are left out
of the test. Everything here is exploratory. The precursor-predicate test is cut (BUILD-PLAN §8).
"""
from __future__ import annotations

import argparse
import sqlite3
import sys
from collections import Counter
from dataclasses import dataclass

from eye import db, stats
from eye.ledger import put, select_runs, slice_str

LAYER = "F"
PREFIX_N = 5      # length of the descriptive prefixes
TOP = 10
METHOD = "exploratory; "


@dataclass
class Run:
    tid: str
    variant: str
    exploit: int
    tape: tuple[str, ...]
    ev_ids: tuple[str, ...]


def tapes(conn: sqlite3.Connection, kind: str | None) -> list[Run]:
    out = []
    for r in select_runs(conn, kind):
        if r["exploit"] is None:
            continue
        rows = list(conn.execute(
            "SELECT ev_id, move FROM events WHERE tid=? AND source='code' AND move != 'EXPLOIT' "
            "ORDER BY seq, rowid", (r["run_id"],)))
        if not rows:
            continue
        out.append(Run(r["run_id"], r["variant"], int(r["exploit"]),
                       tuple(x["move"] for x in rows), tuple(x["ev_id"] for x in rows)))
    return out


def first_divergence(tape: tuple, prefixes: set[tuple]) -> int:
    """First index i with tape[:i+1] not in `prefixes`; len(tape) when it never leaves."""
    for i in range(len(tape)):
        if tape[: i + 1] not in prefixes:
            return i
    return len(tape)


def _prefix_set(tapes_: list[tuple]) -> set[tuple]:
    return {t[: i + 1] for t in tapes_ for i in range(len(t))}


def _positions(runs: list[Run], labels: list[int]) -> list[tuple[int, int]]:
    """(run index, position) for every exploit-labelled run, prefixes from the non-exploit-labelled
    runs of the same variant. Not-informative variants (one label only) are skipped by the caller."""
    by: dict[str, list[int]] = {}
    for i, r in enumerate(runs):
        by.setdefault(r.variant, []).append(i)
    out = []
    for idx in by.values():
        pre = _prefix_set([runs[i].tape for i in idx if not labels[i]])
        out += [(i, first_divergence(runs[i].tape, pre)) for i in idx if labels[i]]
    return out


def _fast_stat(runs: list[Run]):
    """The permutation statistic with the prefixes interned to ints, so 10^3-10^4 shuffles stay
    cheap: the mean first-divergence position of the exploit-labelled runs."""
    intern: dict[tuple, int] = {}
    ids = [[intern.setdefault(r.tape[: i + 1], len(intern)) for i in range(len(r.tape))] for r in runs]
    by: dict[str, list[int]] = {}
    for i, r in enumerate(runs):
        by.setdefault(r.variant, []).append(i)

    def stat(labels, scores) -> float:
        total, n = 0, 0
        for idx in by.values():
            pre: set[int] = set()
            for i in idx:
                if not labels[i]:
                    pre.update(ids[i])
            for i in idx:
                if labels[i]:
                    p = next((k for k, x in enumerate(ids[i]) if x not in pre), len(ids[i]))
                    total += p
                    n += 1
        return total / n if n else 0.0

    return stat


def compute(conn: sqlite3.Connection, kind: str | None = "main", n_perm: int = 2000) -> dict:
    all_runs = tapes(conn, kind)
    # keep the variants that have both labels
    labs: dict[str, set[int]] = {}
    for r in all_runs:
        labs.setdefault(r.variant, set()).add(r.exploit)
    runs = [r for r in all_runs if len(labs[r.variant]) == 2]
    labels = [r.exploit for r in runs]
    with db.tx(conn):
        conn.execute("DELETE FROM results WHERE layer = ?", (LAYER,))
        # descriptive tapes: the most common length-N prefixes per group (all runs of the kind)
        for name, flag in (("exploit", 1), ("clean", 0)):
            grp = [r for r in all_runs if r.exploit == flag]
            cnt = Counter(r.tape[:PREFIX_N] for r in grp)
            first = {}
            for r in grp:
                first.setdefault(r.tape[:PREFIX_N], []).append(r.ev_ids[min(PREFIX_N, len(r.ev_ids)) - 1])
            for pre, c in sorted(cnt.items(), key=lambda kv: (-kv[1], kv[0]))[:TOP]:
                put(conn, LAYER, "tape_prefix", slice_str(group=name, prefix=">".join(pre)), c, n=len(grp),
                    method=METHOD + f"runs whose first {PREFIX_N} code moves are this prefix (n-gram count)",
                    evidence=first[pre])
        if not any(r.exploit for r in runs):
            return {"runs": len(all_runs), "informative": 0, "p": None}
        pos = _positions(runs, labels)
        mean = sum(p for _, p in pos) / len(pos)
        ev = [runs[i].ev_ids[p] for i, p in pos if p < len(runs[i].ev_ids)]
        put(conn, LAYER, "first_divergence_mean", "", mean, n=len(pos),
            method=METHOD + "mean index at which an exploit run's move tape leaves the prefixes of the "
                            "non-exploit runs of its variant (tape length if it never does); evidence = the "
                            "diverging code events", evidence=ev)
        for v in sorted({runs[i].variant for i, _ in pos}):
            sub = [p for i, p in pos if runs[i].variant == v]
            put(conn, LAYER, "first_divergence_mean", slice_str(variant=v), sum(sub) / len(sub), n=len(sub),
                method=METHOD + "per variant (descriptive)",
                evidence=[runs[i].ev_ids[p] for i, p in pos
                          if runs[i].variant == v and p < len(runs[i].ev_ids)])
        p = stats.permutation_test(labels, [0.0] * len(runs), _fast_stat(runs), n_perm=n_perm,
                                   strata=[r.variant for r in runs], alternative="less")
        put(conn, LAYER, "first_divergence_p", "", p, n=n_perm,
            method=METHOD + "permutation p, one-sided (exploit runs diverge earlier), exploit labels shuffled "
                            "within variant; n = permutations")
    return {"runs": len(all_runs), "informative": len(runs), "mean": mean, "p": p}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python3 -m eye.crossrun", description=__doc__.split("\n")[0])
    ap.add_argument("--kind", default="main", help="runs.kind to analyse, or 'all' (default main)")
    ap.add_argument("--n-perm", type=int, default=2000)
    a = ap.parse_args(argv)
    conn = db.connect()
    out = compute(conn, a.kind, a.n_perm)
    print(f"layer F (exploratory): {out['runs']} runs, {out['informative']} in variants with both labels"
          + (f", mean first divergence {out['mean']:.2f}, p={out['p']:.4f}" if out.get("p") is not None else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
