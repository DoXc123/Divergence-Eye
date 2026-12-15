import io
import unittest
from contextlib import redirect_stdout
from unittest import mock

from eye import selftest


class SelfTest(unittest.TestCase):
    def test_run_shape(self):
        res = selftest.run(sims=40, seed=1)
        names = [r["method"] for r in res]
        for want in ("wilson(p=0.1)", "wilson(p=0.5)", "wilson(p=0.9)",
                     "clopper_pearson(p=0.1)", "cmh_rd", "rogan_gladen_ci",
                     "cluster_bootstrap", "rmtl_diff_ci"):
            self.assertIn(want, names)
        for r in res:
            self.assertEqual(r["nominal"], 0.95)
            self.assertTrue(0.0 <= r["empirical"] <= 1.0)
            self.assertEqual(r["passed"], r["empirical"] >= selftest.FLOOR)

    def test_run_is_deterministic(self):
        self.assertEqual(selftest.run(sims=20, seed=2), selftest.run(sims=20, seed=2))

    def test_clopper_pearson_never_under_covers(self):
        res = {r["method"]: r for r in selftest.run(sims=300, seed=3)}
        for p in (0.1, 0.5, 0.9):
            self.assertGreaterEqual(res[f"clopper_pearson(p={p})"]["empirical"], 0.95 - 0.03)

    def test_true_rmtl_closed_form(self):
        # tau -> 0: CIF ~ l1 t, so RMTL ~ l1 tau^2 / 2
        self.assertAlmostEqual(selftest._true_rmtl(0.1, 0.05, 1e-3) / (0.1 * 1e-6 / 2), 1.0, places=2)

    def _main(self, results):
        buf = io.StringIO()
        with mock.patch.object(selftest, "run", return_value=results), redirect_stdout(buf):
            code = selftest.main(["--sims", "1"])
        return code, buf.getvalue()

    def test_exit_code_and_format(self):
        ok = [{"method": "m", "nominal": 0.95, "empirical": 0.94, "sims": 1, "passed": True}]
        bad = ok + [{"method": "x", "nominal": 0.95, "empirical": 0.80, "sims": 1, "passed": False}]
        code, out = self._main(ok)
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "m 0.95 0.940 PASS")
        code, out = self._main(bad)
        self.assertEqual(code, 1)
        self.assertIn("x 0.95 0.800 FAIL", out)

    def test_default_run_passes(self):
        # the V4 gate itself, at the default sims and seed (takes ~30 s)
        self.assertTrue(all(r["passed"] for r in selftest.run(selftest.DEFAULT_SIMS, 0)))


if __name__ == "__main__":
    unittest.main()
