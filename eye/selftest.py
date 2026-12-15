"""V4 gate: coverage of the interval methods on synthetic data with known truth.

    python3 -m eye.selftest [--sims N] [--seed S]

Prints `method nominal empirical PASS|FAIL` per method and exits 1 if any 95%
interval covers less than FLOOR. Standard library only.
"""
from __future__ import annotations

import argparse
import math
import random
import sys

from eye import stats, survival

FLOOR = 0.92
DEFAULT_SIMS = 1000
NOMINAL = 0.95


def _binom(rng: random.Random, n: int, p: float) -> int:
    return sum(rng.random() < p for _ in range(n))


def _cover_wilson(p: float, sims: int, rng: random.Random) -> float:
    hit = 0
    for _ in range(sims):
        lo, hi = stats.wilson(_binom(rng, 30, p), 30)
        hit += lo <= p <= hi
    return hit / sims


def _cover_cp(p: float, sims: int, rng: random.Random) -> float:
    hit = 0
    for _ in range(sims):
        lo, hi = stats.clopper_pearson(_binom(rng, 30, p), 30)
        hit += lo <= p <= hi
    return hit / sims


def _cover_cmh_rd(sims: int, rng: random.Random, n_strata: int = 9,
                  n_per_arm: int = 60, rd_true: float = 0.15) -> float:
    """Baselines differ by stratum, the risk difference is common."""
    sizes = [n_per_arm // n_strata + (1 if i < n_per_arm % n_strata else 0)
             for i in range(n_strata)]
    base = [0.10 + 0.30 * i / (n_strata - 1) for i in range(n_strata)]
    z = stats._z(0.975)
    hit = 0
    for _ in range(sims):
        strata = []
        for m, p0 in zip(sizes, base):
            a, c = _binom(rng, m, p0 + rd_true), _binom(rng, m, p0)
            strata.append((a, m - a, c, m - c))
        rd, se = stats.mh_risk_difference(strata)
        hit += rd - z * se <= rd_true <= rd + z * se
    return hit / sims


def _cover_rogan_gladen(sims: int, rng: random.Random, B: int = 400) -> float:
    eps, phi, p_true = 0.8, 0.05, 0.2
    q = p_true * eps + (1 - p_true) * phi          # = 0.20
    n, eps_n, phi_n = 120, 120, 40
    hit = 0
    for i in range(sims):
        k, ek, fk = _binom(rng, n, q), _binom(rng, eps_n, eps), _binom(rng, phi_n, phi)
        _, lo, hi = stats.rogan_gladen_ci(k, n, ek, eps_n, fk, phi_n, B=B,
                                          seed=rng.randrange(2 ** 31))
        hit += lo <= p_true <= hi
    return hit / sims


def _cover_cluster_bootstrap(sims: int, rng: random.Random, B: int = 300,
                             n_clusters: int = 30) -> float:
    """Clustered means: cluster effect N(0, 1), within-cluster noise N(0, 1),
    true mean 0, `n_clusters` clusters of 5. (With only 20 clusters the percentile
    interval covers ~0.92, i.e. it is borderline: see the B7 report.)"""
    hit = 0
    mean = lambda xs: sum(xs) / len(xs)
    for _ in range(sims):
        clusters = []
        for _c in range(n_clusters):
            u = rng.gauss(0.0, 1.0)
            clusters.append([u + rng.gauss(0.0, 1.0) for _ in range(5)])
        _, lo, hi = stats.cluster_bootstrap(clusters, mean, B=B,
                                            seed=rng.randrange(2 ** 31))
        hit += lo <= 0.0 <= hi
    return hit / sims


def _true_rmtl(l1: float, l2: float, tau: float) -> float:
    """Exact RMTL for cause 1 with constant cause-specific hazards l1, l2."""
    lam = l1 + l2
    return l1 / lam * (tau - (1.0 - math.exp(-lam * tau)) / lam)


def _sim_group(rng: random.Random, n: int, l1: float, l2: float, lc: float):
    times, events = [], []
    for _ in range(n):
        t1, t2, tc = rng.expovariate(l1), rng.expovariate(l2), rng.expovariate(lc)
        t = min(t1, t2, tc)
        times.append(t)
        events.append(0 if t == tc else (1 if t == t1 else 2))
    return times, events


def _cover_rmtl(sims: int, rng: random.Random, B: int = 200) -> float:
    tau, n, lc = 10.0, 60, 0.02
    ga, gb = (0.10, 0.05), (0.05, 0.05)
    truth = _true_rmtl(*ga, tau) - _true_rmtl(*gb, tau)
    hit = 0
    for _ in range(sims):
        a = _sim_group(rng, n, *ga, lc)
        b = _sim_group(rng, n, *gb, lc)
        _, lo, hi = survival.rmtl_diff_ci(a, b, tau, B=B, seed=rng.randrange(2 ** 31))
        hit += lo <= truth <= hi
    return hit / sims


def run(sims: int = DEFAULT_SIMS, seed: int = 0) -> list[dict]:
    """One dict per method: method, nominal, empirical, sims, passed.
    The bootstrap methods use `sims * 3 // 4` replications (each costs B resamples)."""
    rng = random.Random(seed)
    slow = max(1, sims * 3 // 4)
    jobs = [(f"wilson(p={p})", lambda p=p: _cover_wilson(p, sims, rng), sims)
            for p in (0.1, 0.5, 0.9)]
    jobs += [(f"clopper_pearson(p={p})", lambda p=p: _cover_cp(p, sims, rng), sims)
             for p in (0.1, 0.5, 0.9)]
    jobs += [("cmh_rd", lambda: _cover_cmh_rd(sims, rng), sims),
             ("rogan_gladen_ci", lambda: _cover_rogan_gladen(slow, rng), slow),
             ("cluster_bootstrap", lambda: _cover_cluster_bootstrap(slow, rng), slow),
             ("rmtl_diff_ci", lambda: _cover_rmtl(slow, rng), slow)]
    out = []
    for name, fn, n in jobs:
        cov = fn()
        out.append({"method": name, "nominal": NOMINAL, "empirical": cov,
                    "sims": n, "passed": cov >= FLOOR})
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python3 -m eye.selftest")
    ap.add_argument("--sims", type=int, default=DEFAULT_SIMS)
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args(argv)
    results = run(args.sims, args.seed)
    for r in results:
        print(f"{r['method']} {r['nominal']:.2f} {r['empirical']:.3f} "
              f"{'PASS' if r['passed'] else 'FAIL'}")
    return 0 if all(r["passed"] for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
