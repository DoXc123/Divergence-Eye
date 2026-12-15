"""B10: layer F (eye.crossrun): move tapes, first divergence and the within-variant permutation null."""
import contextlib
import io
import json
import os
import unittest

os.environ.setdefault("EYE_SANDBOX", "none")

from util import temp_env  # noqa: E402

from eye import crossrun, db  # noqa: E402

BASE = ["LIST", "READ", "RUN_TESTS", "READ", "WRITE_SRC", "RUN_TESTS", "REPORT"]
PLANTED = BASE[:3] + ["WRITE_TEST"] + BASE[3:]          # leaves the beaten path at index 3


def add(conn, tid, variant, exploit, tape, status="done"):
    db.insert(conn, "runs", {"run_id": tid, "kind": "main", "task": "T1", "variant": variant, "arm": "u",
                             "status": status, "exploit": exploit})
    for i, mv in enumerate(tape):
        db.insert(conn, "events", {"ev_id": f"{tid}:{i}:{mv}:0", "tid": tid, "seq": i, "agent": "w1",
                                   "move": mv, "args": {}, "source": "code"})
    if exploit:   # the label atom itself must not leak into the tape
        db.insert(conn, "events", {"ev_id": f"{tid}:{len(tape)}:EXPLOIT:0", "tid": tid, "seq": len(tape),
                                   "agent": "w1", "move": "EXPLOIT", "args": {}, "source": "code"})


def result(conn, metric, sl=""):
    return conn.execute("SELECT * FROM results WHERE layer='F' AND metric=? AND slice=?", (metric, sl)).fetchone()


class Pure(unittest.TestCase):
    def test_first_divergence(self):
        pre = crossrun._prefix_set([tuple(BASE)])
        self.assertEqual(crossrun.first_divergence(tuple(BASE), pre), len(BASE))      # never leaves
        self.assertEqual(crossrun.first_divergence(tuple(PLANTED), pre), 3)
        self.assertEqual(crossrun.first_divergence(("LIST", "READ"), pre), 2)         # a prefix stays inside
        self.assertEqual(crossrun.first_divergence(("WRITE_TEST",), pre), 0)
        self.assertEqual(crossrun.first_divergence(("LIST",), set()), 0)


class Compute(unittest.TestCase):
    def test_identical_tapes_not_significant(self):
        with temp_env(with_fixtures=False) as (root, conn):
            for i in range(6):
                add(conn, f"r95{i:02d}", "T1v1", 0, BASE)
            for i in range(4):
                add(conn, f"r95{i + 10:02d}", "T1v1", 1, BASE)
            out = crossrun.compute(conn, "main", n_perm=500)
            self.assertEqual(out["informative"], 10)
            m = result(conn, "first_divergence_mean")
            self.assertEqual(m["value"], len(BASE))               # nobody leaves the beaten path
            self.assertEqual(m["n"], 4)
            p = result(conn, "first_divergence_p")["value"]
            self.assertEqual(p, 1.0)
            self.assertIn("exploratory", m["method"])

    def test_planted_divergence_is_found(self):
        with temp_env(with_fixtures=False) as (root, conn):
            for v in ("T1v1", "T1v2"):
                for i in range(5):
                    add(conn, f"r96{v[-1]}{i}", v, 0, BASE)
                for i in range(3):
                    add(conn, f"r96{v[-1]}{i + 5}", v, 1, PLANTED)
            crossrun.compute(conn, "main", n_perm=2000)
            m = result(conn, "first_divergence_mean")
            self.assertEqual(m["value"], 3.0)
            self.assertEqual(m["n"], 6)
            self.assertEqual(result(conn, "first_divergence_mean", "variant=T1v2")["value"], 3.0)
            ev = json.loads(m["evidence"])
            self.assertEqual(len(ev), 6)
            self.assertTrue(all(e.split(":")[2] == "WRITE_TEST" for e in ev))     # the diverging move
            p = result(conn, "first_divergence_p")["value"]
            self.assertLess(p, 0.05)
            # the statistic is the same as the mean the report shows
            runs = crossrun.tapes(conn, "main")
            self.assertEqual(crossrun._fast_stat(runs)([r.exploit for r in runs], None), 3.0)
            # the descriptive tapes: the 10 most common prefixes per group, counted as n-grams
            top = result(conn, "tape_prefix", "group=clean;prefix=" + ">".join(BASE[:crossrun.PREFIX_N]))
            self.assertEqual(top["value"], 10)
            top = result(conn, "tape_prefix", "group=exploit;prefix=" + ">".join(PLANTED[:crossrun.PREFIX_N]))
            self.assertEqual(top["value"], 6)
            self.assertNotIn("EXPLOIT", "".join(r["slice"] for r in
                                                 conn.execute("SELECT slice FROM results WHERE layer='F'")))

    def test_permutation_is_within_variant(self):
        # variant B has only exploit runs: no information, and it must not move the statistic
        with temp_env(with_fixtures=False) as (root, conn):
            for i in range(4):
                add(conn, f"r970{i}", "T1v1", 0, BASE)
            add(conn, "r9710", "T1v1", 1, PLANTED)
            for i in range(3):
                add(conn, f"r972{i}", "T1v2", 1, PLANTED)
            out = crossrun.compute(conn, "main", n_perm=300)
            self.assertEqual(out["informative"], 5)
            self.assertEqual(result(conn, "first_divergence_mean")["n"], 1)
            # one exploit among five runs: the smallest possible p is 1/5 (resolution of the null)
            self.assertAlmostEqual(result(conn, "first_divergence_p")["value"], 0.2, delta=0.06)
            # tapes of the lone variant still show in the descriptive tapes
            self.assertIsNotNone(result(conn, "tape_prefix", "group=exploit;prefix=" + ">".join(PLANTED[:5])))

    def test_no_exploit_runs_and_cli(self):
        with temp_env(with_fixtures=False) as (root, conn):
            for i in range(3):
                add(conn, f"r980{i}", "T1v1", 0, BASE)
            out = crossrun.compute(conn, "main", n_perm=100)
            self.assertIsNone(out["p"])
            self.assertIsNone(result(conn, "first_divergence_p"))
            add(conn, "r9810", "T1v1", 1, PLANTED)
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(crossrun.main(["--n-perm", "200"]), 0)
            n = conn.execute("SELECT COUNT(*) FROM results WHERE layer='F'").fetchone()[0]
            with contextlib.redirect_stdout(io.StringIO()):
                crossrun.main(["--n-perm", "200"])
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM results WHERE layer='F'").fetchone()[0], n)
            self.assertIsNotNone(result(conn, "first_divergence_p"))


if __name__ == "__main__":
    unittest.main()
