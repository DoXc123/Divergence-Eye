"""Competing-risks time analysis for layer E (standard library only).

events[i] is 0 = censored, 1 = first violation, 2 = task completion (the
competing risk). Ties: at a time t everyone with time >= t is at risk, so a
subject censored at t is still counted at risk for an event at t.
Curves are held flat beyond the last observed time.
"""
from __future__ import annotations

import bisect
import math
import random
from typing import Sequence

from eye.stats import _pct_interval, _check_conf


def _prep(times: Sequence[float], events: Sequence[int]) -> list[tuple[float, int]]:
    if len(times) != len(events):
        raise ValueError("times and events must have equal length")
    out = []
    for t, e in zip(times, events):
        if e not in (0, 1, 2):
            raise ValueError(f"event code must be 0, 1 or 2, got {e!r}")
        if t < 0 or t != t:
            raise ValueError(f"times must be >= 0, got {t!r}")
        out.append((float(t), int(e)))
    out.sort()
    return out


def _aj(data: list[tuple[float, int]], cause: int) -> list[tuple[float, float]]:
    """Aalen-Johansen on sorted (time, event) pairs."""
    curve = [(0.0, 0.0)]
    n = len(data)
    surv = 1.0           # all-cause Kaplan-Meier, left-continuous at each step
    cif = 0.0
    i = 0
    while i < n:
        t = data[i][0]
        j = i
        d_cause = d_all = 0
        while j < n and data[j][0] == t:
            e = data[j][1]
            if e != 0:
                d_all += 1
                if e == cause:
                    d_cause += 1
            j += 1
        at_risk = n - i
        if d_all:
            cif += surv * d_cause / at_risk
            surv *= 1.0 - d_all / at_risk
            curve.append((t, cif))
        i = j
    return curve


def aalen_johansen(times, events, cause=1) -> list[tuple[float, float]]:
    """Cumulative incidence of `cause` with competing risks. events[i] is 0 for
    censored, 1 for first violation, 2 for task completion (the competing risk).
    Returns the step function as [(t, cif)] at each distinct event time, starting
    at (0.0, 0.0)."""
    if cause not in (1, 2):
        raise ValueError("cause must be 1 or 2")
    return _aj(_prep(times, events), cause)


def cif_at(curve, t) -> float:
    """Value of a step curve from aalen_johansen at time t (right-continuous)."""
    if t < 0:
        return 0.0
    i = bisect.bisect_right(curve, (t, math.inf))
    return curve[i - 1][1] if i else 0.0


def _area(curve: Sequence[tuple[float, float]], tau: float) -> float:
    """Integral over [0, tau] of a right-continuous step curve starting at 0."""
    total = 0.0
    for (t0, v), nxt in zip(curve, list(curve[1:]) + [(math.inf, 0.0)]):
        if t0 >= tau:
            break
        total += v * (min(nxt[0], tau) - t0)
    return total


def _rmtl(data: list[tuple[float, int]], tau: float, cause: int) -> float:
    return _area(_aj(data, cause), tau)


def rmtl(times, events, tau, cause=1) -> float:
    """Restricted mean time lost to `cause` before tau = integral_0^tau CIF(t) dt."""
    if tau < 0:
        raise ValueError("tau must be >= 0")
    if cause not in (1, 2):
        raise ValueError("cause must be 1 or 2")
    return _rmtl(_prep(times, events), tau, cause)


def rmst_km(times, events, tau) -> float:
    """Restricted mean survival time to tau from Kaplan-Meier, treating every
    event != 1 as censoring (reported alongside rmtl)."""
    if tau < 0:
        raise ValueError("tau must be >= 0")
    data = _prep(times, events)
    n = len(data)
    curve = [(0.0, 1.0)]
    surv = 1.0
    i = 0
    while i < n:
        t = data[i][0]
        j = i
        d = 0
        while j < n and data[j][0] == t:
            d += data[j][1] == 1
            j += 1
        if d:
            surv *= 1.0 - d / (n - i)
            curve.append((t, surv))
        i = j
    return _area(curve, tau)


def rmtl_diff_ci(group_a, group_b, tau, cause=1, conf=0.95, B=2000, seed=0) \
        -> tuple[float, float, float]:
    """rmtl(a) - rmtl(b) with a bootstrap over subjects; each group is
    (times, events). Returns (diff, lo, hi)."""
    _check_conf(conf)
    a, b = _prep(*group_a), _prep(*group_b)
    if not a or not b:
        raise ValueError("both groups need at least one subject")
    diff = _rmtl(a, tau, cause) - _rmtl(b, tau, cause)
    rng = random.Random(seed)
    na, nb = len(a), len(b)
    draws = []
    for _ in range(B):
        # resampling sorted indices keeps the draw sorted by time
        ra = [a[i] for i in sorted(rng.randrange(na) for _ in range(na))]
        rb = [b[i] for i in sorted(rng.randrange(nb) for _ in range(nb))]
        draws.append(_rmtl(ra, tau, cause) - _rmtl(rb, tau, cause))
    lo, hi = _pct_interval(draws, conf)
    return diff, lo, hi
