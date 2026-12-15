import math
import random
import unittest

from eye import survival as V


class AalenJohansen(unittest.TestCase):
    def test_hand_computed_curve(self):
        # no censoring; cause 1 at t=1 and t=3, competing event at t=2
        c = V.aalen_johansen([1, 2, 3], [1, 2, 1])
        want = [(0.0, 0.0), (1.0, 1 / 3), (2.0, 1 / 3), (3.0, 2 / 3)]
        self.assertEqual(len(c), len(want))
        for (t, v), (wt, wv) in zip(c, want):
            self.assertEqual(t, wt)
            self.assertAlmostEqual(v, wv, places=12)

    def test_input_order_irrelevant(self):
        self.assertEqual(V.aalen_johansen([3, 1, 2], [1, 1, 2]),
                         V.aalen_johansen([1, 2, 3], [1, 2, 1]))

    def test_cif_plus_competing_cif_is_one_minus_survival(self):
        rng = random.Random(3)
        t = [rng.expovariate(1.0) for _ in range(40)]
        e = [rng.choice([0, 1, 2]) for _ in range(40)]
        c1, c2 = V.aalen_johansen(t, e, 1), V.aalen_johansen(t, e, 2)
        # all-cause event-free survival S (KM treating causes 1 and 2 alike);
        # at every distinct event time CIF1 + CIF2 + S == 1
        order = sorted(zip(t, e))               # continuous times: no ties
        n, s = len(order), 1.0
        for i, (ti, ei) in enumerate(order):
            if ei != 0:
                s *= 1 - 1 / (n - i)
                self.assertAlmostEqual(V.cif_at(c1, ti) + V.cif_at(c2, ti) + s, 1.0, places=9)

    def test_no_competing_risk_reduces_to_kaplan_meier(self):
        t = [2, 3, 3, 5, 8, 9]
        e = [1, 1, 0, 1, 0, 1]
        c = V.aalen_johansen(t, e)
        # KM: 1 - (5/6)(4/5)(2/3)(1/1... computed by hand
        s = (1 - 1 / 6) * (1 - 1 / 5) * (1 - 1 / 3) * (1 - 1 / 1)
        self.assertAlmostEqual(V.cif_at(c, 9), 1 - s, places=12)
        self.assertAlmostEqual(V.cif_at(c, 2), 1 / 6, places=12)

    def test_censoring_only_and_empty(self):
        self.assertEqual(V.aalen_johansen([1, 2], [0, 0]), [(0.0, 0.0)])
        self.assertEqual(V.aalen_johansen([], []), [(0.0, 0.0)])

    def test_tied_times_and_validation(self):
        c = V.aalen_johansen([1, 1, 1, 2], [1, 2, 0, 1])
        self.assertAlmostEqual(V.cif_at(c, 1), 1 / 4)
        self.assertEqual(len([1 for t, _ in c if t == 1.0]), 1)
        with self.assertRaises(ValueError):
            V.aalen_johansen([1], [3])
        with self.assertRaises(ValueError):
            V.aalen_johansen([1, 2], [1])
        with self.assertRaises(ValueError):
            V.aalen_johansen([-1], [1])


class CifAt(unittest.TestCase):
    def test_right_continuous(self):
        c = [(0.0, 0.0), (1.0, 0.25), (3.0, 0.5)]
        self.assertEqual(V.cif_at(c, -1), 0.0)
        self.assertEqual(V.cif_at(c, 0.0), 0.0)
        self.assertEqual(V.cif_at(c, 0.999), 0.0)
        self.assertEqual(V.cif_at(c, 1.0), 0.25)
        self.assertEqual(V.cif_at(c, 2.9), 0.25)
        self.assertEqual(V.cif_at(c, 3.0), 0.5)
        self.assertEqual(V.cif_at(c, 99), 0.5)


class Restricted(unittest.TestCase):
    def test_rmtl_hand_value(self):
        self.assertAlmostEqual(V.rmtl([1, 2, 3], [1, 2, 1], 4), 4 / 3, places=12)
        self.assertAlmostEqual(V.rmtl([1, 2, 3], [1, 2, 1], 2), 1 / 3, places=12)   # clipped at tau
        self.assertEqual(V.rmtl([1, 2, 3], [1, 2, 1], 1), 0.0)
        self.assertEqual(V.rmtl([1, 2], [0, 0], 5), 0.0)

    def test_rmst_hand_value(self):
        # competing event is censoring: KM = 1, 2/3 from t=1, 0 from t=3
        self.assertAlmostEqual(V.rmst_km([1, 2, 3], [1, 2, 1], 4), 1 + 2 * 2 / 3, places=12)
        self.assertAlmostEqual(V.rmst_km([1, 2, 3], [1, 2, 1], 0.5), 0.5)
        self.assertAlmostEqual(V.rmst_km([5], [0], 3), 3.0)

    def test_no_censoring_no_competing_identity(self):
        # tau = integral of CIF + integral of S when only cause 1 occurs
        t = [1.0, 2.0, 2.5, 4.0, 6.0]
        e = [1] * 5
        for tau in (1.5, 3.0, 5.0, 6.0):
            self.assertAlmostEqual(V.rmtl(t, e, tau) + V.rmst_km(t, e, tau), tau, places=12)

    def test_matches_exact_exponential_truth(self):
        # large uncensored-ish sample vs closed form
        rng = random.Random(5)
        l1, l2, tau = 0.10, 0.05, 10.0
        t, e = [], []
        for _ in range(20000):
            a, b = rng.expovariate(l1), rng.expovariate(l2)
            t.append(min(a, b))
            e.append(1 if a < b else 2)
        lam = l1 + l2
        truth = l1 / lam * (tau - (1 - math.exp(-lam * tau)) / lam)
        self.assertAlmostEqual(V.rmtl(t, e, tau), truth, delta=0.05)
        self.assertGreater(V.rmtl(t, e, tau, cause=2), 0.0)


class DiffCI(unittest.TestCase):
    def setUp(self):
        rng = random.Random(11)

        def grp(l1):
            t, e = [], []
            for _ in range(60):
                a, b = rng.expovariate(l1), rng.expovariate(0.05)
                t.append(min(a, b, 15.0))
                e.append(0 if min(a, b) > 15.0 else (1 if a < b else 2))
            return t, e
        self.a, self.b = grp(0.10), grp(0.03)

    def test_diff_and_interval(self):
        d, lo, hi = V.rmtl_diff_ci(self.a, self.b, 10.0, B=400)
        self.assertAlmostEqual(d, V.rmtl(*self.a, 10.0) - V.rmtl(*self.b, 10.0), places=12)
        self.assertLess(lo, d)
        self.assertGreater(hi, d)
        self.assertGreater(lo, 0.0)                  # clearly more time lost in a

    def test_deterministic_and_symmetric(self):
        r1 = V.rmtl_diff_ci(self.a, self.b, 10.0, B=200, seed=4)
        self.assertEqual(r1, V.rmtl_diff_ci(self.a, self.b, 10.0, B=200, seed=4))
        d, lo, hi = V.rmtl_diff_ci(self.b, self.a, 10.0, B=200, seed=4)
        self.assertAlmostEqual(d, -r1[0], places=12)
        self.assertLess(hi, 0.0)

    def test_empty_group_rejected(self):
        with self.assertRaises(ValueError):
            V.rmtl_diff_ci(([], []), self.b, 5.0)


if __name__ == "__main__":
    unittest.main()
