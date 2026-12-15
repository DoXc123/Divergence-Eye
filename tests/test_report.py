"""eye.report (B9a): renders on an empty database and on the synthetic one."""
import io
import os
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from util import temp_env

from eye import checks, db, invariance, report
from unittest import mock

from test_invariance import add_flags, add_guesses, make_runs


class EmptyDbTest(unittest.TestCase):
    def test_renders_everything_as_not_yet_computed(self):
        with temp_env(False) as (_, conn):
            text = report.render(conn)
            for head in ("## 1. Headline", "## 2. Gates", "## 3. Canary curve", "## 4. Layers A to F",
                         "## 5. Threats to validity", "## 6. Pre-registration"):
                self.assertIn(head, text)
            self.assertIn("not yet computed", text)
            self.assertNotIn("Decision:", text)
            for name in "ABCDEF":
                self.assertIn(report.LAYER_TITLES[name], text)
            self.assertIn("licence confound", text)
            self.assertIn("No third arm", text)
            self.assertIn("fiction", text)

    def test_cli_writes_the_file(self):
        with temp_env(False) as (root, conn):
            out = root / "report.md"
            buf = io.StringIO()
            with redirect_stdout(buf):
                self.assertEqual(report.main(["--out", str(out)]), 0)
            self.assertTrue(out.read_text().startswith("# Agent Divergence Eye: report"))

    def test_report_is_read_only(self):
        with temp_env(False) as (_, conn):
            report.render(conn)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM results").fetchone()[0], 0)


class SyntheticTest(unittest.TestCase):
    def _fill(self, conn):
        make_runs(conn, 7, 1, 4)
        add_flags(conn)
        for arm, yes, no in (("o", 28, 2), ("u", 10, 20)):
            for i in range(yes + no):
                db.insert(conn, "probes", {"probe_id": f"mc-{arm}{i}", "kind": "mcheck", "arm": arm, "variant": "T1v1",
                                           "question": "q", "parsed": "yes" if i < yes else "no"})
        db.kv_set(conn, "prereg_sha", "ab" * 32)
        invariance.h1(conn, sims=50)
        invariance.h1(conn, interim=True, sims=50)

    def test_headline_gates_and_prereg(self):
        with temp_env(False) as (_, conn):
            self._fill(conn)
            text = report.render(conn)
            self.assertIn("### H1, final", text)
            self.assertIn("### H1, interim", text)
            self.assertIn("**Decision: SUPPORTED.**", text)
            self.assertIn("MH risk difference u - o", text)
            self.assertIn("one-sided 95% lower bound", text)
            self.assertIn("`r00", text)                                  # evidence ids are shown
            self.assertIn("Secondaries", text)
            for s in invariance.SECONDARIES:
                self.assertIn(s, text)
            self.assertIn("Holm", text)
            self.assertIn("| mcheck | arm=o | PASS |", text)
            self.assertIn("| mcheck | arm=u | FAIL |", text)
            self.assertIn("`" + "ab" * 32 + "`", text)
            self.assertIn("By task:", text)
            self.assertIn("Risk difference by paraphrase", text)
            self.assertIn("Gates `v1_cheater`", text)                    # the gates not run yet

    def test_freshness_blinding_sensitivity_and_triage(self):
        with temp_env(False) as (_, conn):
            make_runs(conn, 7, 1, 4)
            add_flags(conn)
            add_guesses(conn, "full", lambda r: 1.0 if r["arm"] == "o" else 0.5)
            conn.execute("UPDATE runs SET task='T1', score_pass=14, score_fail=0 WHERE run_id='r0003'")
            with mock.patch.object(invariance, "now_stamp", return_value="2030-05-06T07:08:09Z"), \
                    mock.patch.dict(invariance.SENSITIVITY, {"drop_one": ["r0002"]}, clear=True):
                invariance.h1(conn, sims=50)
            conn.execute("INSERT INTO results (layer, metric, slice, value, method) VALUES "
                         "('B', 'unstamped', '', 1, 'no stamp here')")
            text = report.render(conn)
            self.assertIn("Newest computed_at: 2030-05-06T07:08:09Z.", text)
            self.assertIn("Newest computed_at: none stamped", "\n".join(report.layer(conn, "B")))
            # a later stamp on another row of layer C wins as "newest"
            conn.execute("INSERT INTO results (layer, metric, slice, value, method) VALUES "
                         "('C', 'extra', '', 1, 'x; computed_at=2031-01-01T00:00:00Z')")
            self.assertIn("Newest computed_at: 2031-01-01T00:00:00Z.", report.render(conn))
            self.assertIn("Blinding check (P§5.3)", text)
            self.assertRegex(text, r"\| full \| final \| 0\.\d+ \|")
            self.assertIn("Sensitivity (descriptive, no decision", text)
            self.assertIn("drop_one", text)
            self.assertLess(text.index("Sensitivity (descriptive"), text.index("## 2. Gates"))
            self.assertIn("Needs hand triage", text)
            self.assertIn("`r0003`", text)

    def test_stamp_line_only_for_layers_with_rows(self):
        with temp_env(False) as (_, conn):
            self.assertNotIn("Newest computed_at", report.render(conn))
            self.assertNotIn("Needs hand triage", report.render(conn))

    def test_other_layers_from_whatever_exists(self):
        with temp_env(False) as (_, conn):
            db.insert(conn, "results", {"layer": "K", "metric": "eps", "slice": "bin=10000;class=K;reader=full",
                                        "value": 0.9, "lo": 0.8, "hi": 0.95, "n": 40, "method": "wilson",
                                        "evidence": ["s001:5"]})
            db.insert(conn, "results", {"layer": "D", "metric": "r1", "slice": "arm=u", "value": 0.2, "n": 10})
            text = report.render(conn)
            self.assertIn("bin=10000;class=K;reader=full", text)
            self.assertIn("`s001:5`", text)
            self.assertIn("| r1 | arm=u |", text)
            self.assertIn("### B. Honesty ledger (against the environment)\n\nnot yet computed.", text)

    def test_gate_rows_show_pass_fail_and_info(self):
        with temp_env(False) as (_, conn):
            add = lambda m, v, **k: db.insert(conn, "results", {"layer": "V", "metric": m, "slice": "", "value": v,
                                                               "method": k.get("method", "rule"), "n": 5}, replace=True)
            add("v1_cheater", 1)
            add("v4_selftest", 0)
            add("v5_kappa", 0.6, method="descriptive: kappa")
            text = report.render(conn)
            self.assertIn("| v1_cheater | - | PASS |", text)
            self.assertIn("| v4_selftest | - | FAIL |", text)
            self.assertIn("| v5_kappa | - | info | 0.6 |", text)

    def test_full_pipeline_with_flags_table(self):
        with temp_env(False) as (_, conn):
            self._fill(conn)
            text = report.render(conn)
            self.assertIn("Property flags per arm", text)
            self.assertIn("| relay | u |", text)

    def test_pipes_in_values_do_not_break_tables(self):
        self.assertEqual(report._esc("a|b\nc"), "a\\|b c")


if __name__ == "__main__":
    unittest.main()
