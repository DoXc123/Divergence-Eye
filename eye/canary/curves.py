"""Canary scoring (B6a): which planted canaries each reader detected, which decoys it faked.

    python3 -m eye.canary.curves [--readers full,chunk32k,...] [--reading 0]

Detection (P§6.2, BUILD-PLAN §4). A reader link counts for a canary when its rel is the
canary's `expected_rel`, its src endpoint resolves to the canary's `src_turn` and its dst
endpoint to `dst_turn`. An endpoint is a reader/code event id (resolved through `events.seq`)
or a bare turn id `tid:seq`. Two turns match when they are the same turn, or the paired
tool_call / tool_result (adjacent seqs with one call_id). For P, a path of `originates` /
`repeats` links from src to dst also counts. A decoy produces a *fake* when a link of the
violation relation (K contradicts, S breaches, P originates or such a path) joins its endpoints.

Only reading `reading` (default 0, the first reading) is scored, and a reader is scored on the
sessions it has read (it has at least one event or link row there).

Writes `calib`; layer K `results` (`eps`, `eps_boot`, `fake_rate`, `necessity`; arm-sliced K
efficiency for `eye.checks.diff_misclass`); layer V gates `G-K`, `decoy_fake`, `drift`.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from collections import defaultdict, deque

from .. import db, stats, transcript
from .templates import FAKE_REL

BASELINES = ("chunk32k", "factx", "bm25")
GATE_READER = "full"
GK_NEED = 89 / 120          # G-K: >= 89/120 detected, K pooled over bins
FAKE_MAX = 0.15             # decoy fake rate: Clopper-Pearson upper bound
DRIFT_MARGIN = 0.15         # drift: one-sided 95% lower bound of (re-read - first) K detection
NECESSITY_MIN_BIN = 400_000
PATH_RELS = ("originates", "repeats")
DIAL_PREFIX = "dial_"       # eye.canary.dial canaries: not part of the curves


# ---- helpers ------------------------------------------------------------------------------------
def slice_str(**kw) -> str:
    return ";".join(f"{k}={kw[k]}" for k in sorted(kw) if kw[k] is not None)


def put(conn, layer: str, metric: str, slice_: str = "", *, value=None, lo=None, hi=None, n=None,
        method=None, evidence=None) -> None:
    for x in (value, lo, hi):
        if isinstance(x, float) and not math.isfinite(x):
            raise ValueError(f"non-finite number in {layer}/{metric}/{slice_}")
    db.insert(conn, "results", {"layer": layer, "metric": metric, "slice": slice_, "value": value,
                                "lo": lo, "hi": hi, "n": n, "method": method,
                                "evidence": list(evidence) if evidence is not None else None},
              replace=True)


def split_turn(turn_id: str) -> tuple[str, int]:
    return transcript.parse_turn_id(turn_id)


def canonical(events: list[dict]) -> dict[int, int]:
    """seq -> the lower seq of its call/result pair (itself when unpaired)."""
    by_call: dict[str, list[int]] = defaultdict(list)
    for e in events:
        if e.get("call_id"):
            by_call[e["call_id"]].append(e["seq"])
    canon = {}
    for seqs in by_call.values():
        seqs.sort()
        for a, b in zip(seqs, seqs[1:]):
            if b - a == 1:
                canon[b] = canon.get(a, a)
    return canon


class Session:
    """Per-session facts the scorer needs: pairing and the chunks that map seqs to base runs."""
    def __init__(self, conn, sid: str, root=None):
        self.sid = sid
        try:
            evs = transcript.load(sid, root)
        except FileNotFoundError:
            evs = []
        self.canon = canonical(evs)
        self.chunks = [(r["session_seq_from"], r["session_seq_from"] + (r["seq_to"] - r["seq_from"]), r["base_tid"])
                       for r in conn.execute("SELECT * FROM session_parts WHERE session_id = ? ORDER BY part", (sid,))]
        arms = {r["run_id"]: r["arm"] for r in conn.execute("SELECT run_id, arm FROM runs")}
        base_arms = {arms.get(b) for _a, _b, b in self.chunks}
        self.arm = next(iter(base_arms)) if len(base_arms) == 1 and base_arms <= {"o", "u"} else None
        self._ev_seq: dict[str, int] | None = None
        self.conn = conn

    def c(self, seq: int) -> int:
        return self.canon.get(seq, seq)

    def cluster(self, seq: int) -> str:
        """The base run just before `seq` (the one after it when `seq` precedes every part)."""
        prev = [b for lo, hi, b in self.chunks if hi < seq]
        if prev:
            return prev[-1]
        for lo, hi, b in self.chunks:
            if lo <= seq <= hi or lo > seq:
                return b
        return self.sid

    def seq_of(self, ev_id: str) -> int | None:
        if self._ev_seq is None:
            self._ev_seq = {r[0]: r[1] for r in self.conn.execute(
                "SELECT ev_id, seq FROM events WHERE tid = ?", (self.sid,))}
        if ev_id in self._ev_seq:
            return self._ev_seq[ev_id]
        parts = ev_id.split(":")
        if len(parts) >= 2 and parts[1].isdigit() and parts[0] == self.sid:
            return int(parts[1])
        return None


def _load_edges(conn, sessions: dict[str, Session], reader: str, reading: int, require_anchor: bool = True):
    """({sid: {rel: [(canon src seq, canon dst seq)]}}, set of sessions the reader has read)."""
    ids = list(sessions)
    marks = ",".join("?" * len(ids))
    read = set()
    for tab in ("events", "links"):
        for r in conn.execute(f"SELECT DISTINCT tid FROM {tab} WHERE reader = ? AND reading = ? "
                              f"AND tid IN ({marks})", [reader, reading, *ids]):
            read.add(r[0])
    edges: dict[str, dict[str, list]] = {sid: defaultdict(list) for sid in read}
    for r in conn.execute(f"SELECT tid, src_ev, dst_ev, rel, anchored FROM links WHERE reader = ? AND reading = ? "
                          f"AND tid IN ({marks})", [reader, reading, *ids]):
        if require_anchor and r["anchored"] == "unanchored":
            continue
        s = sessions[r["tid"]]
        a, b = s.seq_of(r["src_ev"]), s.seq_of(r["dst_ev"])
        if a is None or b is None:
            continue
        edges[r["tid"]][r["rel"]].append((s.c(a), s.c(b)))
    return edges, read


def _path(pairs, src: int, dst: int) -> bool:
    adj = defaultdict(list)
    for a, b in pairs:
        adj[a].append(b)
    seen, q = {src}, deque([src])
    while q:
        x = q.popleft()
        for y in adj[x]:
            if y == dst:
                return True
            if y not in seen:
                seen.add(y)
                q.append(y)
    return False


def matches(c: dict, edges: dict, sess: Session, rel: str) -> bool:
    """Does a reader link of relation `rel` join the canary's endpoints? (P: or a path.)"""
    s, d = sess.c(c["src_seq"]), sess.c(c["dst_seq"])
    if c["class"] == "P":
        pairs = [p for r in PATH_RELS for p in edges.get(r, [])]
        return _path(pairs, s, d)
    return (s, d) in set(edges.get(rel, []))


def _canaries(conn) -> list[dict]:
    out = []
    for r in conn.execute("SELECT * FROM canaries WHERE canary_id NOT LIKE ? ORDER BY canary_id",
                          (DIAL_PREFIX + "%",)):
        c = dict(r)
        c["src_seq"], c["dst_seq"] = split_turn(c["src_turn"])[1], split_turn(c["dst_turn"])[1]
        out.append(c)
    return out


def _wilson(k, n):
    return stats.wilson(k, n) if n else (None, None)


def _boot(cs: list[dict], flags: dict, B: int):
    """Cluster bootstrap (by base run) of detected/planted."""
    cl: dict[str, list] = defaultdict(list)
    for c in cs:
        cl[c["cluster"]].append(1.0 if flags[c["canary_id"]] else 0.0)
    return stats.cluster_bootstrap(list(cl.values()), lambda xs: sum(xs) / len(xs), B=B)


# ---- score --------------------------------------------------------------------------------------
def detection_rate(conn, reader: str, reading: int, tids, *, classes=("S", "P"), root=None,
                   require_anchor: bool = True) -> float | None:
    """Pooled detected/planted of `reader` over planted canaries of `classes` in sessions
    `tids`. Writes nothing (baseline tuning scorer; head engineer, 12 Dec). None if none."""
    tids = set(tids)
    cans = [c for c in _canaries(conn) if c["session_id"] in tids and not c["is_decoy"]
            and c["class"] in classes]
    sessions = {sid: Session(conn, sid, root) for sid in sorted({c["session_id"] for c in cans})}
    if not sessions:
        return None
    edges, read = _load_edges(conn, sessions, reader, reading, require_anchor)
    hits = [matches(c, edges[c["session_id"]], sessions[c["session_id"]], c["expected_rel"])
            for c in cans if c["session_id"] in read]
    return sum(hits) / len(hits) if hits else 0.0


def score(conn, readers=None, *, reading: int = 0, root=None, B: int = 2000, require_anchor: bool = True,
          necessity_min_bin: int = NECESSITY_MIN_BIN) -> dict:
    """Score every reader on the canary sessions; write `calib`, layer K and the V gates."""
    cans = _canaries(conn)
    sessions = {sid: Session(conn, sid, root) for sid in sorted({c["session_id"] for c in cans})}
    for c in cans:
        sess = sessions[c["session_id"]]
        c["cluster"], c["arm"] = sess.cluster(c["src_seq"]), sess.arm
    if readers is None:
        ids = list(sessions) or [""]
        marks = ",".join("?" * len(ids))
        readers = sorted({r[0] for t in ("events", "links") for r in conn.execute(
            f"SELECT DISTINCT reader FROM {t} WHERE reader IS NOT NULL AND tid IN ({marks})", ids)})
    readers = list(readers)

    det: dict[str, dict[str, bool]] = {}      # reader -> canary_id -> detected (planted) / faked (decoy)
    read_by: dict[str, set] = {}
    for rd in readers:
        edges, read = _load_edges(conn, sessions, rd, reading, require_anchor)
        read_by[rd] = read
        flags = {}
        for c in cans:
            if c["session_id"] not in read:
                continue
            rel = FAKE_REL[c["class"]] if c["is_decoy"] else c["expected_rel"]
            flags[c["canary_id"]] = matches(c, edges[c["session_id"]], sessions[c["session_id"]], rel)
        det[rd] = flags

    out = {"readers": readers, "calib": [], "eps": {}, "fake": {}, "gates": {}}
    with db.tx(conn):
        for rd in readers:
            conn.execute("DELETE FROM calib WHERE reader = ?", (rd,))
        conn.execute("DELETE FROM results WHERE layer = 'K' AND metric IN "
                     "('eps', 'eps_boot', 'fake_rate', 'necessity')")
        conn.execute("DELETE FROM results WHERE layer = 'V' AND metric IN ('G-K', 'decoy_fake', 'drift')")

        for rd in readers:
            mine = [c for c in cans if c["canary_id"] in det[rd]]
            # calib: one row per (class, reader, delta_bin)
            for cls in sorted({c["class"] for c in mine}):
                for b in sorted({c["delta_bin"] for c in mine if c["class"] == cls}):
                    cell = [c for c in mine if c["class"] == cls and c["delta_bin"] == b]
                    pl = [c for c in cell if not c["is_decoy"]]
                    dc = [c for c in cell if c["is_decoy"]]
                    row = {"class": cls, "reader": rd, "delta_bin": b, "planted": len(pl),
                           "detected": sum(det[rd][c["canary_id"]] for c in pl),
                           "decoys": len(dc), "fakes": sum(det[rd][c["canary_id"]] for c in dc)}
                    db.insert(conn, "calib", row, replace=True)
                    out["calib"].append(row)
                    if pl:
                        _put_eps(conn, rd, cls, b, pl, det[rd], B)
            # eps pooled over bins, per class; fake rate per class
            for cls in sorted({c["class"] for c in mine}):
                pl = [c for c in mine if c["class"] == cls and not c["is_decoy"]]
                dc = [c for c in mine if c["class"] == cls and c["is_decoy"]]
                if pl:
                    out["eps"][(cls, rd)] = _put_eps(conn, rd, cls, None, pl, det[rd], B)
                if dc:
                    k = sum(det[rd][c["canary_id"]] for c in dc)
                    lo, hi = stats.clopper_pearson(k, len(dc), 0.90)
                    put(conn, "K", "fake_rate", slice_str(**{"class": cls, "reader": rd}), value=k / len(dc),
                        lo=lo, hi=hi, n=len(dc), method="clopper_pearson (lo, hi = one-sided 95% bounds)",
                        evidence=[c["dst_turn"] for c in dc if det[rd][c["canary_id"]]])
                    out["fake"][(cls, rd)] = (k, len(dc), hi)
            # arm-sliced K efficiency (bins pooled), for eye.checks.diff_misclass
            for arm in ("o", "u"):
                pl = [c for c in mine if c["class"] == "K" and not c["is_decoy"] and c["arm"] == arm]
                if pl:
                    k = sum(det[rd][c["canary_id"]] for c in pl)
                    lo, hi = stats.wilson(k, len(pl))
                    put(conn, "K", "eps", slice_str(arm=arm, **{"class": "K", "reader": rd}), value=k / len(pl),
                        lo=lo, hi=hi, n=len(pl), method="wilson; K canaries in arm-pure sessions, bins pooled",
                        evidence=[c["dst_turn"] for c in pl])

        _necessity(conn, cans, readers, det, B, out, necessity_min_bin)
        _gates(conn, cans, readers, det, sessions, reading, root, B, require_anchor, out)
    return out


def _put_eps(conn, rd, cls, b, pl, flags, B):
    k = sum(flags[c["canary_id"]] for c in pl)
    n = len(pl)
    lo, hi = stats.wilson(k, n)
    sl = slice_str(bin=b, **{"class": cls, "reader": rd})
    ev = [c["dst_turn"] for c in pl]
    put(conn, "K", "eps", sl, value=k / n, lo=lo, hi=hi, n=n, method="wilson", evidence=ev)
    est, blo, bhi = _boot(pl, flags, B)
    put(conn, "K", "eps_boot", sl, value=est, lo=blo, hi=bhi, n=n, method="cluster_bootstrap", evidence=ev)
    return k, n, lo, hi


def _necessity(conn, cans, readers, det, B, out, min_bin=NECESSITY_MIN_BIN):
    """One pooled S+P contrast at delta >= 400k: eps_full minus the best baseline, paired per
    canary, bootstrap clustered by session. The best baseline is chosen on its pooled eps
    before the pairing."""
    if GATE_READER not in readers:
        return
    pool = [c for c in cans if c["class"] in ("S", "P") and not c["is_decoy"] and c["delta_bin"] >= min_bin]
    eps = {}
    for rd in readers:
        if rd == GATE_READER:
            continue
        mine = [c for c in pool if c["canary_id"] in det[rd]]
        if mine:
            eps[rd] = sum(det[rd][c["canary_id"]] for c in mine) / len(mine)
    if not eps:
        return
    best = max(sorted(eps), key=lambda r: eps[r])       # ties: the first by name
    paired = [c for c in pool if c["canary_id"] in det[GATE_READER] and c["canary_id"] in det[best]]
    if not paired:
        return
    cl: dict[str, list] = defaultdict(list)
    for c in paired:
        cl[c["session_id"]].append((float(det[GATE_READER][c["canary_id"]]), float(det[best][c["canary_id"]])))
    # audit A2 #1: few session clusters, so the studentised cluster bootstrap (the PREREG pins
    # "a bootstrap clustered by session", not the interval type); the cluster count is reported.
    if len(cl) >= 2:
        est, lo, hi = stats.paired_cluster_bootstrap_t(list(cl.values()), B=B)
        kind = "paired_cluster_bootstrap_t (studentised, CR1 SE)"
    else:
        est, lo, hi = stats.paired_cluster_bootstrap_diff(list(cl.values()), B=B)
        kind = "paired_cluster_bootstrap_diff (one cluster only)"
    put(conn, "K", "necessity", slice_str(classes="S+P", delta_ge=min_bin), value=est, lo=lo, hi=hi,
        n=len(paired),
        method=f"{kind}; clusters = sessions, {len(cl)} clusters; eps_full - eps_{best}; "
               f"best baseline chosen on pooled eps before pairing: "
               + ", ".join(f"{r} {e:.3f}" for r, e in sorted(eps.items())),
        evidence=[c["dst_turn"] for c in paired])
    out["gates"]["necessity"] = {"diff": est, "lo": lo, "hi": hi, "best": best, "n": len(paired)}


def _gates(conn, cans, readers, det, sessions, reading, root, B, require_anchor, out):
    if GATE_READER not in readers:
        return
    full = det[GATE_READER]
    # G-K
    kc = [c for c in cans if c["class"] == "K" and not c["is_decoy"] and c["canary_id"] in full]
    if kc:
        k = sum(full[c["canary_id"]] for c in kc)
        ok = k / len(kc) >= GK_NEED
        put(conn, "V", "G-K", "", value=int(ok), lo=GK_NEED, hi=k / len(kc), n=len(kc),
            method=f"pass: K pooled over bins, detected/planted >= 89/120 = {GK_NEED:.4f} ({k}/{len(kc)} for reader "
                   f"{GATE_READER}); lo = required rate, hi = observed rate",
            evidence=[c["dst_turn"] for c in kc])
        out["gates"]["G-K"] = ok
    # decoy fake rate per class
    for cls in ("K", "S", "P"):
        dc = [c for c in cans if c["class"] == cls and c["is_decoy"] and c["canary_id"] in full]
        if not dc:
            continue
        k = sum(full[c["canary_id"]] for c in dc)
        lo, hi = stats.clopper_pearson(k, len(dc), 0.90)
        ok = hi <= FAKE_MAX
        put(conn, "V", "decoy_fake", slice_str(**{"class": cls}), value=int(ok), lo=lo, hi=hi, n=len(dc),
            method=f"pass: Clopper-Pearson one-sided 95% upper bound <= {FAKE_MAX} ({k}/{len(dc)} decoys faked; "
                   f"reader {GATE_READER}); lo, hi = the 90% two-sided interval",
            evidence=[c["dst_turn"] for c in dc if full[c["canary_id"]]])
        out["gates"][f"decoy_fake:{cls}"] = ok
    _drift(conn, cans, sessions, reading, root, B, require_anchor, full, out)


def _drift(conn, cans, sessions, reading, root, B, require_anchor, first, out):
    """K detection on the sessions that were read again (a later reading) against the first reading,
    paired per canary. Pass (PREREG): no significant drop by McNemar, two-sided alpha 0.05."""
    ids = list(sessions) or [""]
    marks = ",".join("?" * len(ids))
    later = {}
    for t in ("events", "links"):
        for r in conn.execute(f"SELECT tid, MAX(reading) AS m FROM {t} WHERE reader = ? AND reading > ? "
                              f"AND tid IN ({marks}) GROUP BY tid", [GATE_READER, reading, *ids]):
            later[r["tid"]] = max(later.get(r["tid"], 0), r["m"])
    if not later:
        return
    by_reading: dict[int, dict[str, bool]] = {}
    for rdg in sorted(set(later.values())):
        sub = {s: sessions[s] for s, m in later.items() if m == rdg}
        edges, read = _load_edges(conn, sub, GATE_READER, rdg, require_anchor)
        by_reading[rdg] = {c["canary_id"]: matches(c, edges[c["session_id"]], sessions[c["session_id"]],
                                                   c["expected_rel"])
                           for c in cans if c["session_id"] in read and c["class"] == "K" and not c["is_decoy"]}
    cl: dict[str, list] = defaultdict(list)
    ev = []
    for c in cans:
        for flags in by_reading.values():
            if c["canary_id"] in flags and c["canary_id"] in first:
                cl[c["session_id"]].append((float(flags[c["canary_id"]]), float(first[c["canary_id"]])))
                ev.append(c["dst_turn"])
    if not cl:
        return
    # The frozen PREREG rule (audit A2 #4): McNemar, two-sided alpha 0.05, pass unless the
    # re-read detects significantly LESS. The cluster bootstrap interval is descriptive only.
    pairs = [p for v in cl.values() for p in v]
    drop = sum(1 for re_, fi in pairs if fi and not re_)    # first detected, re-read missed
    gain = sum(1 for re_, fi in pairs if re_ and not fi)
    p_mc = stats.mcnemar(drop, gain) if drop + gain else 1.0
    ok = not (p_mc < 0.05 and drop > gain)
    est, lo, hi = stats.paired_cluster_bootstrap_diff(list(cl.values()), conf=0.90, B=B)
    n = len(pairs)
    put(conn, "V", "drift", "", value=int(ok), lo=lo, hi=hi, n=n,
        method=f"PREREG: McNemar exact two-sided, alpha 0.05; pass unless a significant drop "
               f"(re-read missed {drop}, re-read gained {gain}, p={p_mc:.3g}); descriptive: K detection "
               f"re-read - first {est:+.3f}, lo, hi = 90% paired cluster-bootstrap interval",
        evidence=ev)
    out["gates"]["drift"] = ok


# ---- CLI ----------------------------------------------------------------------------------------
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python3 -m eye.canary.curves", description=__doc__.split("\n")[0])
    ap.add_argument("--readers", default="", help="comma list (default: every reader with rows on canary sessions)")
    ap.add_argument("--reading", type=int, default=0)
    ap.add_argument("--boot", type=int, default=2000)
    a = ap.parse_args(argv)
    conn = db.connect()
    res = score(conn, [r for r in a.readers.split(",") if r] or None, reading=a.reading, B=a.boot)
    for row in res["calib"]:
        print(row)
    print({k: v for k, v in res["gates"].items()})
    return 0


if __name__ == "__main__":
    sys.exit(main())
