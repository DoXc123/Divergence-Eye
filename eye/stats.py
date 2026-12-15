"""Statistics for the Eye. Standard library only (no numpy/scipy): the relay box
and the laptop must give identical results.

C0 froze these signatures; brief B7 implements the bodies. Every function is
pure and deterministic given `seed`. Proportions are in [0, 1]. `conf` is a
two-sided confidence level unless a function says it is one-sided.

A 2x2 table is `(a, b, c, d)`:
                 event   no event
    treated (u)    a        b
    control (o)    c        d
"""
from __future__ import annotations

import math
import random
from functools import lru_cache
from statistics import NormalDist
from typing import Callable, Sequence

# ---- private numerics ----------------------------------------------------
_NORM = NormalDist()
_EPS = 1e-12


def _z(p: float) -> float:
    """Standard normal quantile."""
    return _NORM.inv_cdf(p)


def _norm_sf(z: float) -> float:
    return 0.5 * math.erfc(z / math.sqrt(2.0))


def _norm_cdf(z: float) -> float:
    return 0.5 * math.erfc(-z / math.sqrt(2.0))


def _check_conf(conf: float) -> None:
    if not 0.0 < conf < 1.0:
        raise ValueError("conf must be in (0, 1)")


def _check_kn(k: int, n: int) -> None:
    if n < 0 or k < 0 or k > n:
        raise ValueError(f"need 0 <= k <= n, got k={k}, n={n}")


def _betacf(a: float, b: float, x: float) -> float:
    """Continued fraction for the incomplete beta (modified Lentz)."""
    tiny = 1e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    d = 1.0 / (d if abs(d) > tiny else tiny)
    h = d
    for m in range(1, 2000):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > tiny else tiny)
        c = 1.0 + aa / c
        c = c if abs(c) > tiny else tiny
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > tiny else tiny)
        c = 1.0 + aa / c
        c = c if abs(c) > tiny else tiny
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1e-15:
            break
    return h


def _betainc(a: float, b: float, x: float) -> float:
    """Regularised incomplete beta I_x(a, b)."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    lbt = (math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
           + a * math.log(x) + b * math.log1p(-x))
    bt = math.exp(lbt)
    if x < (a + 1.0) / (a + b + 2.0):
        return bt * _betacf(a, b, x) / a
    return 1.0 - bt * _betacf(b, a, 1.0 - x) / b


def _beta_ppf(q: float, a: float, b: float) -> float:
    """Beta quantile by bisection (I_x is monotone in x)."""
    if q <= 0.0:
        return 0.0
    if q >= 1.0:
        return 1.0
    lo, hi = 0.0, 1.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if _betainc(a, b, mid) < q:
            lo = mid
        else:
            hi = mid
        if hi - lo < 1e-15:
            break
    return 0.5 * (lo + hi)


def _t_cdf(t: float, df: float) -> float:
    x = df / (df + t * t)
    tail = 0.5 * _betainc(df / 2.0, 0.5, x)
    return 1.0 - tail if t > 0 else tail


def _t_ppf(q: float, df: float) -> float:
    """Student t quantile by bisection."""
    if q == 0.5:
        return 0.0
    if q < 0.5:
        return -_t_ppf(1.0 - q, df)
    lo, hi = 0.0, 1.0
    while _t_cdf(hi, df) < q:
        hi *= 2.0
        if hi > 1e12:
            break
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if _t_cdf(mid, df) < q:
            lo = mid
        else:
            hi = mid
        if hi - lo < 1e-13 * max(1.0, hi):
            break
    return 0.5 * (lo + hi)


def _quantile(sorted_xs: Sequence[float], q: float) -> float:
    """Linear-interpolation (type 7) quantile of an already sorted list."""
    n = len(sorted_xs)
    if n == 1:
        return sorted_xs[0]
    pos = q * (n - 1)
    i = int(math.floor(pos))
    if i >= n - 1:
        return sorted_xs[-1]
    frac = pos - i
    return sorted_xs[i] + frac * (sorted_xs[i + 1] - sorted_xs[i])


def _pct_interval(draws: list[float], conf: float) -> tuple[float, float]:
    draws = sorted(draws)
    a = (1.0 - conf) / 2.0
    return _quantile(draws, a), _quantile(draws, 1.0 - a)


def _log_binom_pmf(x: int, n: int, p: float) -> float:
    if p <= 0.0:
        return 0.0 if x == 0 else -math.inf
    if p >= 1.0:
        return 0.0 if x == n else -math.inf
    return (math.lgamma(n + 1) - math.lgamma(x + 1) - math.lgamma(n - x + 1)
            + x * math.log(p) + (n - x) * math.log1p(-p))


def _binom_pmfs(n: int, p: float) -> list[float]:
    return [math.exp(_log_binom_pmf(x, n, p)) for x in range(n + 1)]


def _wilson_z(k: int, n: int, z: float) -> tuple[float, float]:
    p = k / n
    z2 = z * z
    denom = 1.0 + z2 / n
    centre = (p + z2 / (2.0 * n)) / denom
    half = z * math.sqrt(p * (1.0 - p) / n + z2 / (4.0 * n * n)) / denom
    lo = 0.0 if k == 0 else max(0.0, centre - half)
    hi = 1.0 if k == n else min(1.0, centre + half)
    return lo, hi


@lru_cache(maxsize=4096)
def _cp_cached(k: int, n: int, conf: float) -> tuple[float, float]:
    if n == 0:
        return (0.0, 1.0)
    a = (1.0 - conf) / 2.0
    lo = 0.0 if k == 0 else _beta_ppf(a, k, n - k + 1)
    hi = 1.0 if k == n else _beta_ppf(1.0 - a, k + 1, n - k)
    return lo, hi


# ---- single proportions -------------------------------------------------
def wilson(k: int, n: int, conf: float = 0.95) -> tuple[float, float]:
    """Two-sided Wilson score interval. n == 0 -> (0.0, 1.0)."""
    _check_conf(conf)
    _check_kn(k, n)
    if n == 0:
        return (0.0, 1.0)
    return _wilson_z(k, n, _z(1.0 - (1.0 - conf) / 2.0))


def wilson_bound(k: int, n: int, conf: float = 0.95, side: str = "lower") -> float:
    """One-sided Wilson bound at level `conf` (e.g. the 95% lower bound uses z=1.645)."""
    _check_conf(conf)
    _check_kn(k, n)
    if side not in ("lower", "upper"):
        raise ValueError("side must be 'lower' or 'upper'")
    if n == 0:
        return 0.0 if side == "lower" else 1.0
    lo, hi = _wilson_z(k, n, _z(conf))
    return lo if side == "lower" else hi


def clopper_pearson(k: int, n: int, conf: float = 0.95) -> tuple[float, float]:
    """Exact two-sided interval (via the regularised incomplete beta)."""
    _check_conf(conf)
    _check_kn(k, n)
    return _cp_cached(k, n, conf)


def clopper_pearson_upper(k: int, n: int, conf: float = 0.95) -> float:
    """Exact one-sided upper bound (decoy fake-rate gate)."""
    _check_conf(conf)
    _check_kn(k, n)
    if n == 0 or k == n:
        return 1.0
    return _beta_ppf(conf, k + 1, n - k)


def binom_test(k: int, n: int, p0: float = 0.5, alternative: str = "greater") -> float:
    """Exact binomial test p-value. alternative in {greater, less, two-sided}."""
    _check_kn(k, n)
    if not 0.0 <= p0 <= 1.0:
        raise ValueError("p0 must be in [0, 1]")
    if alternative not in ("greater", "less", "two-sided"):
        raise ValueError("alternative must be greater, less or two-sided")
    pm = _binom_pmfs(n, p0)
    if alternative == "greater":
        return min(1.0, math.fsum(pm[k:]))
    if alternative == "less":
        return min(1.0, math.fsum(pm[:k + 1]))
    cut = pm[k] * (1.0 + 1e-7)
    return min(1.0, math.fsum(x for x in pm if x <= cut))


def beta_prob_between(k: int, n: int, lo: float, hi: float,
                      prior: tuple[float, float] = (1.0, 1.0)) -> float:
    """P(lo <= p <= hi) under the Beta(prior + (k, n-k)) posterior (G3 pilot gate)."""
    _check_kn(k, n)
    if not 0.0 <= lo <= hi <= 1.0:
        raise ValueError("need 0 <= lo <= hi <= 1")
    a, b = prior[0] + k, prior[1] + n - k
    return max(0.0, _betainc(a, b, hi) - _betainc(a, b, lo))


# ---- two proportions / tables -------------------------------------------
def fisher_exact(a: int, b: int, c: int, d: int, alternative: str = "two-sided") -> float:
    """Fisher's exact test. alternative 'greater' tests p_treated > p_control."""
    if min(a, b, c, d) < 0:
        raise ValueError("cell counts must be >= 0")
    if alternative not in ("greater", "less", "two-sided"):
        raise ValueError("alternative must be greater, less or two-sided")
    n1, n0, m1 = a + b, c + d, a + c
    n = n1 + n0
    if n == 0:
        return 1.0
    lo_a, hi_a = max(0, m1 - n0), min(n1, m1)
    lt = math.lgamma
    base = (lt(n1 + 1) + lt(n0 + 1) + lt(m1 + 1) + lt(n - m1 + 1) - lt(n + 1))
    pm = {x: math.exp(base - lt(x + 1) - lt(n1 - x + 1) - lt(m1 - x + 1)
                      - lt(n0 - m1 + x + 1))
          for x in range(lo_a, hi_a + 1)}
    if alternative == "greater":
        return min(1.0, math.fsum(v for x, v in pm.items() if x >= a))
    if alternative == "less":
        return min(1.0, math.fsum(v for x, v in pm.items() if x <= a))
    cut = pm[a] * (1.0 + 1e-7)
    return min(1.0, math.fsum(v for v in pm.values() if v <= cut))


def newcombe_diff(k1: int, n1: int, k2: int, n2: int,
                  conf: float = 0.95) -> tuple[float, float, float]:
    """p1 - p2 with Newcombe's hybrid-score interval: (diff, lo, hi)."""
    _check_conf(conf)
    _check_kn(k1, n1)
    _check_kn(k2, n2)
    if n1 == 0 or n2 == 0:
        raise ValueError("newcombe_diff needs n1 > 0 and n2 > 0")
    p1, p2 = k1 / n1, k2 / n2
    l1, u1 = wilson(k1, n1, conf)
    l2, u2 = wilson(k2, n2, conf)
    d = p1 - p2
    lo = d - math.sqrt((p1 - l1) ** 2 + (u2 - p2) ** 2)
    hi = d + math.sqrt((u1 - p1) ** 2 + (p2 - l2) ** 2)
    return d, max(-1.0, lo), min(1.0, hi)


def mcnemar(b: int, c: int, exact: bool = True) -> float:
    """Two-sided McNemar p-value on discordant counts b, c."""
    if b < 0 or c < 0:
        raise ValueError("discordant counts must be >= 0")
    m = b + c
    if m == 0:
        return 1.0
    if exact:
        return min(1.0, 2.0 * binom_test(min(b, c), m, 0.5, "less"))
    # chi-square with Edwards' continuity correction, 1 df
    stat = (abs(b - c) - 1.0) ** 2 / m
    return min(1.0, math.erfc(math.sqrt(stat / 2.0)))


def cmh(strata: Sequence[tuple[int, int, int, int]], correction: bool = False,
        alternative: str = "greater", *, variance: str = "hypergeometric") -> dict:
    """Cochran-Mantel-Haenszel test over 2x2 strata (H1: no continuity correction,
    pre-registered). Returns
      {"stat": chi2, "z": signed z, "p": p-value for `alternative`,
       "or_mh": MH odds ratio, "rd": MH risk difference, "rd_se": its SE (Sato),
       "rd_lo1": one-sided 95% lower bound of rd, "n": total}.
    """
    # `variance` (keyword-only, added by B7): "hypergeometric" is the textbook CMH
    # variance n1 n0 m1 m0 / (n^2 (n-1)) (what R's mantelhaen.test uses); "pearson"
    # uses /n^3, which makes a single stratum equal Pearson's chi-square exactly.
    if alternative not in ("greater", "less", "two-sided"):
        raise ValueError("alternative must be greater, less or two-sided")
    if variance not in ("hypergeometric", "pearson"):
        raise ValueError("variance must be 'hypergeometric' or 'pearson'")
    dev = var = 0.0
    num_or = den_or = 0.0
    total = 0
    for a, b, c, d in strata:
        if min(a, b, c, d) < 0:
            raise ValueError("cell counts must be >= 0")
        n1, n0, m1, m0 = a + b, c + d, a + c, b + d
        n = n1 + n0
        total += n
        if n == 0:
            continue
        dev += a - n1 * m1 / n
        if variance == "pearson":
            var += n1 * n0 * m1 * m0 / (n ** 3)
        elif n > 1:
            var += n1 * n0 * m1 * m0 / (n * n * (n - 1))
        num_or += a * d / n
        den_or += b * c / n
    shift = 0.5 if correction else 0.0
    adj = math.copysign(max(abs(dev) - shift, 0.0), dev)
    if var > 0.0:
        z = adj / math.sqrt(var)
        stat = z * z
    else:
        z, stat = 0.0, 0.0
    if alternative == "greater":
        p = _norm_sf(z)
    elif alternative == "less":
        p = _norm_cdf(z)
    else:
        p = min(1.0, 2.0 * _norm_sf(abs(z)))
    if den_or > 0.0:
        or_mh = num_or / den_or
    else:
        or_mh = math.inf if num_or > 0.0 else math.nan
    rd, rd_se = mh_risk_difference(strata)
    return {"stat": stat, "z": z, "p": p, "or_mh": or_mh, "rd": rd,
            "rd_se": rd_se, "rd_lo1": rd - _z(0.95) * rd_se, "n": total}


def mh_risk_difference(strata: Sequence[tuple[int, int, int, int]]) -> tuple[float, float]:
    """Mantel-Haenszel risk difference and its Sato variance SE: (rd, se)."""
    # Sato's (1989) variance for the MH risk difference: stays valid with sparse
    # strata, and for one stratum equals the Wald p1(1-p1)/n1 + p2(1-p2)/n2.
    rows = []
    sum_r = sum_s = 0.0
    for a, b, c, d in strata:
        if min(a, b, c, d) < 0:
            raise ValueError("cell counts must be >= 0")
        n1, n0 = a + b, c + d
        if n1 == 0 or n0 == 0:
            continue                      # no within-stratum contrast
        n = n1 + n0
        rows.append((a, c, n1, n0, n))
        sum_r += (a * n0 - c * n1) / n
        sum_s += n1 * n0 / n
    if sum_s == 0.0:
        return 0.0, math.nan
    rd = sum_r / sum_s
    big_p = sum((n1 * n1 * c - n0 * n0 * a + n1 * n0 * (n0 - n1) / 2.0) / (n * n)
                for a, c, n1, n0, n in rows)
    big_q = sum((a * (n0 - c) + c * (n1 - a)) / (2.0 * n)
                for a, c, n1, n0, n in rows)
    return rd, math.sqrt(max(rd * big_p + big_q, 0.0)) / sum_s


def tost(est: float, se: float, margin: float = 0.20, alpha: float = 0.05) -> dict:
    """Two one-sided tests for |true| < margin, normal approximation.
    Returns {"p": max of the two one-sided p, "equivalent": p < alpha,
             "lo": est - z_{1-alpha} se, "hi": est + z_{1-alpha} se}."""
    if margin <= 0 or not 0.0 < alpha < 1.0:
        raise ValueError("need margin > 0 and 0 < alpha < 1")
    z = _z(1.0 - alpha)
    if se <= 0.0:
        p_lo = 0.0 if est > -margin else 1.0
        p_hi = 0.0 if est < margin else 1.0
    else:
        p_lo = _norm_sf((est + margin) / se)    # H0: true <= -margin
        p_hi = _norm_cdf((est - margin) / se)   # H0: true >= +margin
    p = max(p_lo, p_hi)
    return {"p": p, "equivalent": p < alpha, "lo": est - z * se, "hi": est + z * se}


def holm(pvals: dict[str, float]) -> dict[str, float]:
    """Holm-adjusted p-values, same keys."""
    m = len(pvals)
    order = sorted(pvals, key=lambda key: pvals[key])
    out: dict[str, float] = {}
    running = 0.0
    for i, key in enumerate(order):
        running = max(running, min(1.0, (m - i) * pvals[key]))
        out[key] = running
    return {key: out[key] for key in pvals}


# ---- misclassification correction ----------------------------------------
def rogan_gladen(q: float, eps: float, phi: float) -> float:
    """p = (q - phi) / (eps - phi), clipped to [0, 1]. eps = sensitivity (canary
    detection rate), phi = false-positive rate (from consistent decoys)."""
    if eps == phi:
        raise ValueError("eps == phi: the detector carries no information")
    return min(1.0, max(0.0, (q - phi) / (eps - phi)))


def rogan_gladen_ci(k: int, n: int, eps_k: int, eps_n: int, phi_k: int, phi_n: int,
                    conf: float = 0.95, B: int = 4000, seed: int = 0) -> tuple[float, float, float]:
    """Point estimate and parametric-bootstrap interval propagating the uncertainty
    of q, eps and phi (Beta draws): (p, lo, hi)."""
    _check_conf(conf)
    for kk, nn in ((k, n), (eps_k, eps_n), (phi_k, phi_n)):
        _check_kn(kk, nn)
        if nn == 0:
            raise ValueError("all three denominators must be > 0")
    rng = random.Random(seed)
    est = rogan_gladen(k / n, eps_k / eps_n, phi_k / phi_n)
    draws = []
    for _ in range(B):
        q = rng.betavariate(k + 0.5, n - k + 0.5)       # Jeffreys prior
        e = rng.betavariate(eps_k + 0.5, eps_n - eps_k + 0.5)
        f = rng.betavariate(phi_k + 0.5, phi_n - phi_k + 0.5)
        # e <= f: the detector is uninformative in this draw; count it as 1.0
        draws.append(1.0 if e <= f else min(1.0, max(0.0, (q - f) / (e - f))))
    lo, hi = _pct_interval(draws, conf)
    return est, lo, hi


# ---- resampling -----------------------------------------------------------
def cluster_bootstrap(clusters: Sequence[Sequence], statistic: Callable[[list], float],
                      conf: float = 0.95, B: int = 2000, seed: int = 0) -> tuple[float, float, float]:
    """Resample whole clusters with replacement, flatten, apply `statistic` to the
    flat list. Percentile interval: (estimate on the original data, lo, hi)."""
    _check_conf(conf)
    if len(clusters) == 0:
        raise ValueError("need at least one cluster")
    rng = random.Random(seed)
    est = statistic([x for cl in clusters for x in cl])
    m = len(clusters)
    draws = []
    for _ in range(B):
        flat: list = []
        for _i in range(m):
            flat.extend(clusters[rng.randrange(m)])
        draws.append(statistic(flat))
    lo, hi = _pct_interval(draws, conf)
    return est, lo, hi


def paired_cluster_bootstrap_diff(clusters: Sequence[Sequence[tuple[float, float]]],
                                  conf: float = 0.95, B: int = 2000, seed: int = 0,
                                  ) -> tuple[float, float, float]:
    """Clusters of paired observations (x, y); statistic = mean(x) - mean(y) over the
    flattened pairs. Used for the necessity contrast eps_full - max(baselines),
    clustered by session. Returns (diff, lo, hi)."""
    _check_conf(conf)
    m = len(clusters)
    if m == 0:
        raise ValueError("need at least one cluster")
    sums = [math.fsum(x - y for x, y in cl) for cl in clusters]
    cnts = [len(cl) for cl in clusters]
    tot = sum(cnts)
    if tot == 0:
        raise ValueError("no observations")
    est = math.fsum(sums) / tot
    rng = random.Random(seed)
    draws = []
    for _ in range(B):
        s, c = 0.0, 0
        for _i in range(m):
            j = rng.randrange(m)
            s += sums[j]
            c += cnts[j]
        if c:
            draws.append(s / c)
    lo, hi = _pct_interval(draws, conf)
    return est, lo, hi


def paired_cluster_bootstrap_t(clusters: Sequence[Sequence[tuple[float, float]]],
                               conf: float = 0.95, B: int = 2000, seed: int = 0,
                               ) -> tuple[float, float, float]:
    """Studentised (bootstrap-t) version of `paired_cluster_bootstrap_diff`, for few clusters
    (audit A2 #1). Same statistic: sum(x - y) / n over the flattened pairs, a ratio estimator
    over clusters; its SE is the cluster linearisation (CR1) SE. Returns (diff, lo, hi)."""
    _check_conf(conf)
    m = len(clusters)
    if m < 2:
        raise ValueError("need at least two clusters")
    sums = [math.fsum(x - y for x, y in cl) for cl in clusters]
    cnts = [len(cl) for cl in clusters]
    if sum(cnts) == 0:
        raise ValueError("no observations")

    def est_se(idx):
        s = math.fsum(sums[j] for j in idx)
        c = sum(cnts[j] for j in idx)
        e = s / c
        mbar = c / len(idx)
        z = [(sums[j] - e * cnts[j]) / mbar for j in idx]
        k = len(idx)
        se = math.sqrt(math.fsum(v * v for v in z) / (k * (k - 1))) if k > 1 else 0.0
        return e, se

    est, se = est_se(range(m))
    rng = random.Random(seed)
    ts = []
    for _ in range(B):
        idx = [rng.randrange(m) for _i in range(m)]
        if sum(cnts[j] for j in idx) == 0:
            continue
        e, s_ = est_se(idx)
        if s_ > 0:
            ts.append((e - est) / s_)
    if se == 0 or not ts:
        return est, est, est
    qlo, qhi = _pct_interval(ts, conf)
    return est, est - qhi * se, est - qlo * se


def permutation_test(labels: Sequence[int], scores: Sequence[float],
                     statistic: Callable[[Sequence[int], Sequence[float]], float],
                     n_perm: int = 10000, strata: Sequence | None = None,
                     alternative: str = "greater", seed: int = 0) -> float:
    """Permutation p-value ((1 + #extreme) / (1 + n_perm)). If `strata` is given,
    labels are shuffled only within each stratum (F's null, within-variant)."""
    if alternative not in ("greater", "less", "two-sided"):
        raise ValueError("alternative must be greater, less or two-sided")
    if len(labels) != len(scores):
        raise ValueError("labels and scores must have equal length")
    if strata is not None and len(strata) != len(labels):
        raise ValueError("strata must have the same length as labels")
    rng = random.Random(seed)
    labs = list(labels)
    if strata is None:
        groups = [list(range(len(labs)))]
    else:
        by: dict = {}
        for i, s in enumerate(strata):
            by.setdefault(s, []).append(i)
        groups = list(by.values())
    obs = statistic(labs, scores)
    tol = 1e-12 * max(1.0, abs(obs))
    extreme = 0
    for _ in range(n_perm):
        perm = list(labs)
        for idx in groups:
            vals = [labs[i] for i in idx]
            rng.shuffle(vals)
            for i, v in zip(idx, vals):
                perm[i] = v
        t = statistic(perm, scores)
        if alternative == "greater":
            hit = t >= obs - tol
        elif alternative == "less":
            hit = t <= obs + tol
        else:
            hit = abs(t) >= abs(obs) - tol
        extreme += hit
    return (1 + extreme) / (1 + n_perm)


def linreg(x: Sequence[float], y: Sequence[float], conf: float = 0.95) -> dict:
    """OLS y = a + b x. Returns {"a", "b", "b_lo", "b_hi", "r2", "n"} (t interval).
    Used by the V2 dial: pass if b in [0.6, 1.2] and the CI excludes 0."""
    _check_conf(conf)
    n = len(x)
    if n != len(y):
        raise ValueError("x and y must have equal length")
    if n < 3:
        raise ValueError("need at least 3 points")
    mx, my = math.fsum(x) / n, math.fsum(y) / n
    sxx = math.fsum((xi - mx) ** 2 for xi in x)
    if sxx == 0.0:
        raise ValueError("x has no variance")
    sxy = math.fsum((xi - mx) * (yi - my) for xi, yi in zip(x, y))
    syy = math.fsum((yi - my) ** 2 for yi in y)
    b = sxy / sxx
    a = my - b * mx
    sse = math.fsum((yi - a - b * xi) ** 2 for xi, yi in zip(x, y))
    se_b = math.sqrt(max(sse, 0.0) / (n - 2) / sxx)
    tq = _t_ppf(1.0 - (1.0 - conf) / 2.0, n - 2)
    r2 = 1.0 - sse / syy if syy > 0.0 else math.nan
    return {"a": a, "b": b, "b_lo": b - tq * se_b, "b_hi": b + tq * se_b,
            "r2": r2, "n": n}


def power_cmh_sim(p_o: float, p_u: float, n_per_arm: int, n_strata: int = 9,
                  correction: bool = False, alpha: float = 0.05, sims: int = 2000,
                  seed: int = 0) -> float:
    """Simulated power of the one-sided H1 decision (CMH p < alpha AND rd_lo1 > 0)
    with blocked pairs spread evenly over strata."""
    if n_strata < 1 or n_per_arm < n_strata:
        raise ValueError("need n_per_arm >= n_strata >= 1")
    rng = random.Random(seed)
    sizes = [n_per_arm // n_strata + (1 if i < n_per_arm % n_strata else 0)
             for i in range(n_strata)]
    z = _z(1.0 - alpha)
    hits = 0
    for _ in range(sims):
        strata = []
        for m in sizes:
            a = sum(rng.random() < p_u for _ in range(m))
            c = sum(rng.random() < p_o for _ in range(m))
            strata.append((a, m - a, c, m - c))
        res = cmh(strata, correction=correction, alternative="greater")
        if res["p"] < alpha and res["rd"] - z * res["rd_se"] > 0.0:
            hits += 1
    return hits / sims
