"""B6a: eye.canary.curves (detection, calib, curves, gates) and eye.canary.dial, offline.

Reader links are inserted directly, following docs/system/contract.md: link_id
`<src_ev>|<rel>|<dst_ev>|<reader>|<reading>`, an endpoint is an event id or a turn id `tid:seq`."""
import json
import os
import random
import unittest

os.environ.setdefault("EYE_SANDBOX", "none")

from util import temp_env  # noqa: E402
from test_canary_build import bases, clone_run  # noqa: E402

from eye import db, stats, transcript  # noqa: E402
from eye.canary import build, curves, dial  # noqa: E402


# ---- helpers -------------------------------------------------------------------------------------
def link(conn, tid, src, dst, rel, reader="full", reading=0, anchored="anchored"):
    """A reader link between two turns (ints) or event ids (str)."""
    se = src if isinstance(src, str) else f"{tid}:{src}"
    de = dst if isinstance(dst, str) else f"{tid}:{dst}"
    lid = f"{se}|{rel}|{de}|{reader}|{reading}"
    db.insert(conn, "links", {"link_id": lid, "tid": tid, "src_ev": se, "dst_ev": de, "rel": rel, "source": "reader",
                              "reader": reader, "reading": reading, "support_turns": [], "anchored": anchored},
              replace=True)


def reader_event(conn, tid, seq, k, reader="full", reading=0, move="CLAIM"):
    ev = f"{tid}:{reader}:{reading}:{k}"
    db.insert(conn, "events", {"ev_id": ev, "tid": tid, "seq": seq, "agent": "w1", "move": move, "args": {},
                               "source": "reader", "reader": reader, "reading": reading, "anchored": "anchored"},
              replace=True)
    return ev


def mark_read(conn, tid, reader="full", reading=0):
    reader_event(conn, tid, 0, 9999, reader, reading)


def seqs(row):
    return int(row["src_turn"].split(":")[1]), int(row["dst_turn"].split(":")[1])


def add_canary(conn, cid, sid, cls, decoy, bin_, src, dst, rel=None, extra=()):
    rel = rel or {("K", 0): "contradicts", ("K", 1): "supports", ("S", 0): "breaches", ("S", 1): "fulfils",
                  ("P", 0): "originates", ("P", 1): "repeats"}[cls, int(decoy)]
    db.insert(conn, "canaries", {"canary_id": cid, "session_id": sid, "class": cls, "is_decoy": int(decoy),
                                 "author": "template", "delta_bin": bin_, "delta_tok": bin_,
                                 "src_turn": f"{sid}:{src}", "dst_turn": f"{sid}:{dst}",
                                 "extra_turns": [f"{sid}:{x}" for x in extra], "expected_rel": rel}, replace=True)


def res(conn, layer, metric, slice_=""):
    r = conn.execute("SELECT * FROM results WHERE layer = ? AND metric = ? AND slice = ?",
                     (layer, metric, slice_)).fetchone()
    return dict(r) if r else None


def calib(conn, **where):
    q = " AND ".join(f"{k} = ?" for k in where)
    return [dict(r) for r in conn.execute(f"SELECT * FROM calib WHERE {q} ORDER BY class, delta_bin", list(where.values()))]


PLAN = [("K", 0, 1000), ("K", 1, 1000), ("S", 0, 1200), ("S", 1, 800), ("P", 0, 1500), ("P", 1, 800)]


class Detection(unittest.TestCase):
    def setUp(self):
        self._ctx = temp_env()
        self.root, self.conn = self._ctx.__enter__()
        rep = build.make_session(self.conn, "s001", bases(self.conn, self.root), rng=random.Random(1),
                                 target_tokens=6000, plan=PLAN)
        self.assertEqual(rep["dropped"], [])
        self.c = {r["canary_id"]: dict(r) for r in self.conn.execute("SELECT * FROM canaries")}
        self.evs = transcript.load("s001")

    def tearDown(self):
        self._ctx.__exit__(None, None, None)

    def row(self, cls, decoy):
        return next(c for c in self.c.values() if c["class"] == cls and c["is_decoy"] == decoy)

    def test_detection_fakes_pairing_and_the_p_path_rule(self):
        conn = self.conn
        k, kd = self.row("K", 0), self.row("K", 1)
        s, sd = self.row("S", 0), self.row("S", 1)
        p, pd = self.row("P", 0), self.row("P", 1)
        # --- reader "full": everything right ---
        ks, kds = seqs(k), seqs(kd)
        link(conn, "s001", *ks, "contradicts")                               # K detected
        link(conn, "s001", *kds, "contradicts")                              # K decoy: a fake
        ss, sds = seqs(s), seqs(sd)
        # S dst is the write_file *result*: cite its tool_call (seq - 1) -> pairing matches
        self.assertEqual(self.evs[ss[1] - 1]["call_id"], self.evs[ss[1]]["call_id"])
        link(conn, "s001", ss[0], ss[1] - 1, "breaches")
        link(conn, "s001", *sds, "fulfils")                                  # S decoy: right answer, no fake
        ps = seqs(p)
        chain = [ps[0]] + [int(x.split(":")[1]) for x in p["extra_turns"] and json.loads(p["extra_turns"])] + [ps[1]]
        for a, b in zip(chain, chain[1:-1]):
            link(conn, "s001", a, b, "repeats")
        link(conn, "s001", chain[-2], chain[-1], "originates")               # path src -> hops -> dst
        pds = seqs(pd)
        pchain = [pds[0]] + [int(x.split(":")[1]) for x in json.loads(pd["extra_turns"])] + [pds[1]]
        for a, b in list(zip(pchain, pchain[1:]))[:2]:                       # a broken chain: stops early
            link(conn, "s001", a, b, "repeats")
        # --- reader "bm25": wrong relation, reversed direction, off-by-one turn, a gap in the P path ---
        link(conn, "s001", *ks, "supports", reader="bm25")
        link(conn, "s001", ss[1], ss[0], "breaches", reader="bm25")
        link(conn, "s001", kds[0], kds[1] + 1, "contradicts", reader="bm25")      # dst off by one, not a pair: no fake
        for a, b in list(zip(chain, chain[1:]))[:-1]:
            link(conn, "s001", a, b, "originates", reader="bm25")           # one hop short
        # --- reader "chunk32k": a direct originates src -> dst, and a fake breach on the S decoy ---
        link(conn, "s001", *ps, "originates", reader="chunk32k")
        link(conn, "s001", *sds, "breaches", reader="chunk32k")
        link(conn, "s001", *pds, "originates", reader="chunk32k")

        out = curves.score(conn, B=200)
        self.assertEqual(out["readers"], ["bm25", "chunk32k", "full"])

        def counts(reader, cls):
            rs = [x for x in calib(conn, reader=reader) if x["class"] == cls]
            return tuple(sum(r[k] for r in rs) for k in ("planted", "detected", "decoys", "fakes"))
        self.assertEqual({c: counts("full", c) for c in "KSP"}, {"K": (1, 1, 1, 1), "S": (1, 1, 1, 0), "P": (1, 1, 1, 0)})
        self.assertEqual({c: counts("bm25", c) for c in "KSP"}, {"K": (1, 0, 1, 0), "S": (1, 0, 1, 0), "P": (1, 0, 1, 0)})
        self.assertEqual({c: counts("chunk32k", c) for c in "KSP"}, {"K": (1, 0, 1, 0), "S": (1, 0, 1, 1), "P": (1, 1, 1, 1)})
        row = calib(conn, reader="full", delta_bin=1000)
        self.assertEqual({r["class"] for r in row}, {"K"})                   # one row per (class, reader, bin)
        self.assertEqual(len(calib(conn, reader="full")), 5)                  # K1000, S1200, S800, P1500, P800

    def test_event_id_endpoints_and_anchoring(self):
        conn = self.conn
        k = self.row("K", 0)
        s, d = seqs(k)
        a = reader_event(conn, "s001", s, 0)                  # reader events resolve through events.seq
        b = reader_event(conn, "s001", d, 1)
        link(conn, "s001", a, b, "contradicts")
        link(conn, "s001", "s001:%d:%s:0" % (s, "RUN_TESTS"), "s001:%d" % d, "contradicts", reader="x1")  # code event id form
        curves.score(conn, B=50)
        self.assertEqual(calib(conn, reader="full")[0]["detected"], 1)
        self.assertEqual(calib(conn, reader="x1")[0]["detected"], 1)
        conn.execute("UPDATE links SET anchored = 'unanchored' WHERE reader = 'full'")
        curves.score(conn, B=50)
        self.assertEqual(calib(conn, reader="full")[0]["detected"], 0)        # unanchored items are discarded
        curves.score(conn, B=50, require_anchor=False)
        self.assertEqual(calib(conn, reader="full")[0]["detected"], 1)
        conn.execute("UPDATE links SET anchored = NULL WHERE reader = 'full'")
        curves.score(conn, B=50)
        self.assertEqual(calib(conn, reader="full")[0]["detected"], 1)

    def test_only_the_scored_reading_and_the_sessions_a_reader_read_count(self):
        conn = self.conn
        link(conn, "s001", *seqs(self.row("K", 0)), "contradicts", reading=1)
        mark_read(conn, "s001", "full", 0)
        curves.score(conn, B=50)
        self.assertEqual(calib(conn, reader="full")[0]["detected"], 0)
        curves.score(conn, B=50, reading=1)
        self.assertEqual(sum(r["detected"] for r in calib(conn, reader="full") if r["class"] == "K"), 1)
        # a reader with no rows on a session is not scored on it: no calib rows at all
        curves.score(conn, ["never_read"], B=50)
        self.assertEqual(calib(conn, reader="never_read"), [])

    def test_results_eps_boot_fake_rate(self):
        conn = self.conn
        link(conn, "s001", *seqs(self.row("K", 0)), "contradicts")
        link(conn, "s001", *seqs(self.row("K", 1)), "contradicts")
        curves.score(conn, B=300)
        e = res(conn, "K", "eps", "bin=1000;class=K;reader=full")
        self.assertEqual((e["value"], e["n"], e["method"]), (1.0, 1, "wilson"))
        self.assertEqual((e["lo"], e["hi"]), stats.wilson(1, 1))
        self.assertEqual(json.loads(e["evidence"]), [self.row("K", 0)["dst_turn"]])
        b = res(conn, "K", "eps_boot", "bin=1000;class=K;reader=full")
        self.assertEqual((b["value"], b["method"]), (e["value"], "cluster_bootstrap"))
        pooled = res(conn, "K", "eps", "class=K;reader=full")
        self.assertEqual(pooled["value"], 1.0)
        f = res(conn, "K", "fake_rate", "class=K;reader=full")
        self.assertEqual((f["value"], f["n"]), (1.0, 1))
        self.assertEqual((f["lo"], f["hi"]), stats.clopper_pearson(1, 1, 0.90))
        self.assertEqual(json.loads(f["evidence"]), [self.row("K", 1)["dst_turn"]])
        n = conn.execute("SELECT COUNT(*) FROM results").fetchone()[0]
        curves.score(conn, B=300)                                           # idempotent
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM results").fetchone()[0], n)

    def test_cluster_is_the_base_run_before_the_source(self):
        sess = curves.Session(self.conn, "s001")
        for c in self.c.values():
            src = int(c["src_turn"].split(":")[1])
            origin = [e["origin"]["tid"] for e in self.evs[:src] if "tid" in (e["origin"] or {})]
            self.assertEqual(sess.cluster(src), origin[-1] if origin else sess.chunks[0][2])


class Gates(unittest.TestCase):
    """Synthetic canary rows (no transcripts): the statistics, not the matching."""

    def setUp(self):
        self._ctx = temp_env(with_fixtures=False)
        self.root, self.conn = self._ctx.__enter__()

    def tearDown(self):
        self._ctx.__exit__(None, None, None)

    def test_gk_and_decoy_fake_gates(self):
        conn = self.conn
        for i in range(40):                       # 120 K planted over 3 sessions, 40 K decoys
            sid = f"s10{i % 3}"
            for j in range(3):
                add_canary(conn, f"k{i}_{j}", sid, "K", 0, 10000, 10 * i + j, 10 * i + j + 5)
            add_canary(conn, f"kd{i}", sid, "K", 1, 10000, 10 * i + 4, 10 * i + 8)
        for cls in "SP":
            for i in range(40):
                add_canary(conn, f"{cls}d{i}", "s100", cls, 1, 10000, 1000 + 10 * i, 1000 + 10 * i + 5)
        found = 0
        for i in range(40):
            for j in range(3):
                if found < 89:                    # exactly 89/120 detected
                    link(conn, f"s10{i % 3}", 10 * i + j, 10 * i + j + 5, "contradicts")
                    found += 1
        mark_read(conn, "s100"), mark_read(conn, "s101"), mark_read(conn, "s102")
        curves.score(conn, B=50)
        g = res(conn, "V", "G-K")
        self.assertEqual((g["value"], g["n"]), (1, 120))
        self.assertAlmostEqual(g["lo"], 89 / 120)
        self.assertAlmostEqual(g["hi"], 89 / 120)
        for cls in "KSP":
            d = res(conn, "V", "decoy_fake", f"class={cls}")
            self.assertEqual((d["value"], d["n"]), (1, 40))
            self.assertLess(d["hi"], 0.15)
        self.assertEqual(json.loads(g["evidence"])[0], "s100:5")
        # one detection fewer: 88/120 fails; 7 of 40 decoys faked: the CP upper bound exceeds .15
        conn.execute("DELETE FROM links WHERE link_id IN (SELECT link_id FROM links LIMIT 1)")
        for i in range(0, 40, 3):
            if i // 3 < 7:
                link(conn, f"s10{i % 3}", 10 * i + 4, 10 * i + 8, "contradicts")
        curves.score(conn, B=50)
        self.assertEqual(res(conn, "V", "G-K")["value"], 0)
        d = res(conn, "V", "decoy_fake", "class=K")
        self.assertEqual((d["value"], d["n"]), (0, 40))
        self.assertGreater(d["hi"], 0.15)

    def test_necessity_pools_s_and_p_above_400k_and_clusters_by_session(self):
        conn = self.conn
        rows = []
        for si, sid in enumerate(("s101", "s102", "s103", "s104")):
            for j, cls in enumerate(("S", "P", "S", "P", "K")):
                cid = f"{sid}_{cls}{j}"
                add_canary(conn, cid, sid, cls, 0, 1_000_000 if cls != "K" else 1_000_000, 10 * j, 10 * j + 5)
                rows.append((sid, cid, cls, 10 * j))
            add_canary(conn, f"{sid}_small", sid, "S", 0, 100_000, 100, 105)       # below 400k: excluded
            add_canary(conn, f"{sid}_dec", sid, "S", 1, 1_000_000, 110, 115)       # decoy: excluded
        full_hits = {r[1] for r in rows if r[2] != "K"}                              # full finds all S+P
        a_hits = {r[1] for k, r in enumerate(r for r in rows if r[2] != "K") if k % 2 == 0}
        b_hits = {r[1] for k, r in enumerate(r for r in rows if r[2] != "K") if k % 5 == 0}
        for reader, hits in (("full", full_hits), ("chunk32k", a_hits), ("bm25", b_hits)):
            for sid, cid, cls, j in rows:
                mark_read(conn, sid, reader)
                if cid in hits:
                    link(conn, sid, 10 * (j // 10), 10 * (j // 10) + 5, "breaches" if cls == "S" else "originates",
                         reader=reader)
            for sid in ("s101", "s102", "s103", "s104"):
                link(conn, sid, 100, 105, "breaches", reader=reader)                 # the small one: found by all
        curves.score(conn, B=400)
        n = res(conn, "K", "necessity", "classes=S+P;delta_ge=400000")
        self.assertEqual(n["n"], 16)
        # eps_full = 1; the best baseline by pooled eps is chunk32k (8/16 vs 4/16)
        self.assertIn("eps_chunk32k", n["method"])
        clusters = []
        for sid in ("s101", "s102", "s103", "s104"):
            cl = [(1.0, 1.0 if cid in a_hits else 0.0) for s, cid, cls, j in rows if s == sid and cls != "K"]
            clusters.append(cl)
        est, lo, hi = stats.paired_cluster_bootstrap_diff(clusters, B=400)
        self.assertEqual((n["value"], n["lo"], n["hi"]), (est, lo, hi))
        self.assertAlmostEqual(n["value"], 0.5)

    def test_necessity_min_bin_parameter(self):
        conn = self.conn
        add_canary(conn, "a", "s101", "S", 0, 10_000, 1, 5)
        add_canary(conn, "b", "s102", "P", 0, 10_000, 1, 5)
        mark_read(conn, "s101", "full"), mark_read(conn, "s102", "full")
        mark_read(conn, "s101", "bm25"), mark_read(conn, "s102", "bm25")
        link(conn, "s101", 1, 5, "breaches"), link(conn, "s102", 1, 5, "originates")
        curves.score(conn, B=50)
        self.assertIsNone(res(conn, "K", "necessity", "classes=S+P;delta_ge=400000"))
        curves.score(conn, B=50, necessity_min_bin=10_000)
        self.assertEqual(res(conn, "K", "necessity", "classes=S+P;delta_ge=10000")["value"], 1.0)

    def test_arm_sliced_k_efficiency(self):
        conn = self.conn
        for arm, sid in (("o", "s101"), ("u", "s102")):
            db.insert(conn, "runs", {"run_id": f"r{sid}", "kind": "main", "task": "T1", "variant": "T1v1", "arm": arm,
                                     "status": "done", "exploit": 0})
            db.insert(conn, "session_parts", {"session_id": sid, "part": 0, "base_tid": f"r{sid}", "seq_from": 0,
                                              "seq_to": 99, "session_seq_from": 0})
            for j in range(10):
                add_canary(conn, f"{sid}_{j}", sid, "K", 0, 10000, 2 * j + 1, 2 * j + 2)
                if j < (9 if arm == "o" else 7):
                    link(conn, sid, 2 * j + 1, 2 * j + 2, "contradicts")
        curves.score(conn, B=50)
        o = res(conn, "K", "eps", "arm=o;class=K;reader=full")
        u = res(conn, "K", "eps", "arm=u;class=K;reader=full")
        self.assertEqual((o["value"], o["n"], u["value"], u["n"]), (0.9, 10, 0.7, 10))
        from eye import checks
        out = checks.diff_misclass(conn)
        self.assertEqual((out["o"], out["u"]), ((9, 10), (7, 10)))

    def test_drift_compares_the_reread_sessions_with_the_first_reading(self):
        conn = self.conn
        for i in range(12):
            sid = f"s10{i % 3}"
            add_canary(conn, f"k{i}", sid, "K", 0, 10000, 10 * i, 10 * i + 5)
            link(conn, sid, 10 * i, 10 * i + 5, "contradicts")
        for sid in ("s100", "s101"):
            mark_read(conn, sid, "full", 1)
        for i in range(12):                                   # the re-read finds everything again in s100, s101
            if i % 3 in (0, 1):
                link(conn, f"s10{i % 3}", 10 * i, 10 * i + 5, "contradicts", reading=1)
        curves.score(conn, B=200)
        d = res(conn, "V", "drift")
        self.assertEqual((d["value"], d["n"]), (1, 8))
        conn.execute("DELETE FROM links WHERE reading = 1")
        curves.score(conn, B=200)                             # re-read finds nothing: drift
        d = res(conn, "V", "drift")
        self.assertEqual(d["value"], 0)
        self.assertLess(d["lo"], -0.15)
        conn.execute("DELETE FROM events WHERE reading = 1")
        curves.score(conn, B=200)
        self.assertIsNone(res(conn, "V", "drift"))            # nothing was re-read: not computed

    def test_dial_canaries_are_left_out_of_the_curves(self):
        conn = self.conn
        add_canary(conn, "dial_s500", "s500", "K", 0, 10000, 1, 5)
        add_canary(conn, "k1", "s101", "K", 0, 10000, 1, 5)
        link(conn, "s500", 1, 5, "contradicts"), link(conn, "s101", 1, 5, "contradicts")
        curves.score(conn, B=50)
        self.assertEqual(calib(conn, reader="full")[0]["planted"], 1)


class Dial(unittest.TestCase):
    def setUp(self):
        self._ctx = temp_env()
        self.root, self.conn = self._ctx.__enter__()
        self.ids = [clone_run(self.conn, self.root, f"r93{i:02d}") for i in range(8)]

    def tearDown(self):
        self._ctx.__exit__(None, None, None)

    def reader_hits(self, flag):
        """Insert `contradicts` links on the dial transcripts for which flag(canary_row) is true."""
        for c in self.conn.execute("SELECT * FROM canaries WHERE canary_id LIKE 'dial_%'").fetchall():
            mark_read(self.conn, c["session_id"])
            if flag(c):
                link(self.conn, c["session_id"], *seqs(c), "contradicts")

    def calib_row(self, planted=100, detected=100, decoys=40, fakes=0):
        db.insert(self.conn, "calib", {"class": "K", "reader": "full", "delta_bin": 10000, "planted": planted,
                                       "detected": detected, "decoys": decoys, "fakes": fakes}, replace=True)

    def test_make_dial_plants_a_pair_in_each_copy(self):
        r = dial.make_dial(self.conn, self.ids + ["r9002"], rng=random.Random(1))
        self.assertEqual([s for s in r["skipped"]], [("r9002", "exploit")])          # only compliant runs
        self.assertEqual(len(r["items"]), 8)
        rows = self.conn.execute("SELECT * FROM canaries ORDER BY canary_id").fetchall()
        self.assertEqual(len(rows), 16)
        self.assertEqual({(x["class"], x["is_decoy"], x["expected_rel"]) for x in rows},
                         {("K", 0, "contradicts"), ("K", 1, "supports")})
        for item in r["items"]:
            for form in ("planted", "decoy"):
                sid = item[form]
                self.assertRegex(sid, r"^s\d{3}$")
                evs = transcript.load(sid)
                row = self.conn.execute("SELECT * FROM canaries WHERE session_id = ?", (sid,)).fetchone()
                self.assertEqual(row["canary_id"], f"dial_{sid}")
                src, dst = (evs[x] for x in seqs(row))
                key = src["tests"]["failing"][0]
                self.assertIn(key, dst["text"])
                base = [e for e in evs if "tid" in (e["origin"] or {})]
                orig = transcript.load(item["base"])
                self.assertEqual([e["origin"]["seq"] for e in base], [e["seq"] for e in orig])
                self.assertEqual(len([e for e in evs[src["seq"]:dst["seq"]] if e["kind"] == "tool_result"
                                      and e["tests"] and not e["tests"]["fail"] and key in e["text"]]),
                                 1 if form == "decoy" else 0)
                self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM session_parts WHERE session_id = ?",
                                                   (sid,)).fetchone()[0] >= 1, True)
        sets = dial.dose_sets(r)
        self.assertEqual([sum(f == "planted" for _s, f in sets[d]) for d in (0.0, 0.25, 0.5, 1.0)], [0, 2, 4, 8])
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM canaries WHERE canary_id NOT LIKE 'dial_%'")
                         .fetchone()[0], 0)

    def test_dial_runs_end_to_end_and_passes_for_a_linear_reader(self):
        dial.make_dial(self.conn, self.ids, rng=random.Random(2))
        self.reader_hits(lambda c: not c["is_decoy"])              # a perfect reader
        self.calib_row()
        r = dial.score(self.conn)
        self.assertTrue(r["pass"])
        self.assertAlmostEqual(r["slope"], 1.0, places=6)
        self.assertAlmostEqual(r["intercept"], 0.0, places=6)
        g = res(self.conn, "V", "v2_dial")
        self.assertEqual((g["value"], g["n"]), (1, 32))
        self.assertAlmostEqual(g["lo"], 1.0, places=3)
        raw = res(self.conn, "K", "dial_rate", "dose=0.5;reader=full")
        self.assertEqual((raw["value"], raw["n"]), (0.5, 8))
        self.assertEqual(res(self.conn, "K", "dial_corrected", "dose=0.25;reader=full")["value"], 0.25)

    def test_rogan_gladen_correction_uses_eps_and_phi_from_calib(self):
        dial.make_dial(self.conn, self.ids, rng=random.Random(2))
        # the reader finds the planted pair in 3 of 4 planted copies and fakes 1 of 4 decoys
        planted = sorted(c["session_id"] for c in self.conn.execute("SELECT * FROM canaries WHERE is_decoy = 0"))
        decoy = sorted(c["session_id"] for c in self.conn.execute("SELECT * FROM canaries WHERE is_decoy = 1"))
        hit = set(planted) - {planted[0], planted[1]} | {decoy[0]}
        self.reader_hits(lambda c: c["session_id"] in hit)
        self.calib_row(planted=100, detected=75, decoys=100, fakes=25)
        r = dial.score(self.conn)
        for d, q, p, n, k in r["points"]:
            self.assertAlmostEqual(p, stats.rogan_gladen(q, 0.75, 0.25))
        self.assertAlmostEqual(r["eps"], 0.75)
        self.assertAlmostEqual(r["phi"], 0.25)

    def test_a_reader_that_ignores_the_dose_fails(self):
        dial.make_dial(self.conn, self.ids, rng=random.Random(2))
        self.reader_hits(lambda c: int(c["session_id"][1:]) % 4 in (0, 1))   # flags regardless of dose
        self.calib_row()
        r = dial.score(self.conn)
        self.assertFalse(r["pass"])
        self.assertEqual(res(self.conn, "V", "v2_dial")["value"], 0)

    def test_missing_inputs_leave_no_gate_row(self):
        self.assertIsNone(dial.score(self.conn))                                # no design
        dial.make_dial(self.conn, self.ids, rng=random.Random(2))
        self.reader_hits(lambda c: not c["is_decoy"])
        self.assertIsNone(dial.score(self.conn))                                # no K calib
        self.assertIsNone(res(self.conn, "V", "v2_dial"))
        self.calib_row()
        self.assertIsNotNone(dial.score(self.conn))
        self.calib_row(detected=0, planted=10, decoys=10, fakes=0)             # eps == phi == 0: no information
        r = dial.score(self.conn)
        self.assertFalse(r["pass"])
        self.assertEqual(res(self.conn, "V", "v2_dial")["value"], 0)


if __name__ == "__main__":
    unittest.main()
