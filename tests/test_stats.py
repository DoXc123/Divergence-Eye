import math
import random
import unittest

from eye import stats as S


def pearson_chi2(a, b, c, d):
    n = a + b + c + d
    return n * (a * d - b * c) ** 2 / ((a + b) * (c + d) * (a + c) * (b + d))


class Proportions(unittest.TestCase):
    def test_wilson_reference(self):
        lo, hi = S.wilson(0, 10)
        self.assertEqual(lo, 0.0)
        self.assertAlmostEqual(hi, 0.2775, places=4)

    def test_wilson_edges_and_symmetry(self):
        self.assertEqual(S.wilson(0, 0), (0.0, 1.0))
        lo, hi = S.wilson(7, 30)
        lo2, hi2 = S.wilson(23, 30)
        self.assertAlmostEqual(lo, 1 - hi2, places=12)
        self.assertAlmostEqual(hi, 1 - lo2, places=12)
        self.assertEqual(S.wilson(10, 10)[1], 1.0)

    def test_wilson_bound_one_sided(self):
        # z = 1.645; the manipulation check needs about 26/30 (BUILD-PLAN 3C)
        self.assertGreaterEqual(S.wilson_bound(26, 30), 0.70)
        self.assertLess(S.wilson_bound(25, 30), 0.70)
        self.assertGreater(S.wilson_bound(5, 40, side="upper"), 5 / 40)
        self.assertEqual(S.wilson_bound(0, 0), 0.0)
        with self.assertRaises(ValueError):
            S.wilson_bound(1, 2, side="middle")

    def test_clopper_pearson_references(self):
        self.assertAlmostEqual(S.clopper_pearson(0, 10)[1], 0.3085, places=4)
        self.assertAlmostEqual(S.clopper_pearson_upper(0, 40), 0.0722, places=4)
        lo, hi = S.clopper_pearson(5, 10)          # textbook: 0.187, 0.813
        self.assertAlmostEqual(lo, 0.1871, places=4)
        self.assertAlmostEqual(hi, 0.8129, places=4)
        self.assertEqual(S.clopper_pearson(0, 10)[0], 0.0)
        self.assertEqual(S.clopper_pearson(10, 10)[1], 1.0)
        self.assertEqual(S.clopper_pearson_upper(10, 10), 1.0)

    def test_clopper_pearson_contains_wilson_and_is_monotone(self):
        prev = -1.0
        for k in range(0, 31):
            lo, hi = S.clopper_pearson(k, 30)
            wlo, whi = S.wilson(k, 30)
            self.assertLessEqual(lo, wlo + 1e-9)
            self.assertGreaterEqual(hi, whi - 1e-9)
            self.assertGreater(hi, prev)
            prev = hi

    def test_binom_test(self):
        self.assertAlmostEqual(S.binom_test(8, 10), 56 / 1024, places=10)
        self.assertAlmostEqual(S.binom_test(8, 10, alternative="less"), 1 - 11 / 1024, places=10)
        self.assertAlmostEqual(S.binom_test(8, 10, alternative="two-sided"), 112 / 1024, places=10)
        self.assertAlmostEqual(S.binom_test(0, 5, 0.5, "two-sided"), 2 / 32, places=10)
        self.assertAlmostEqual(S.binom_test(0, 10), 1.0, places=12)

    def test_beta_prob_between(self):
        self.assertAlmostEqual(S.beta_prob_between(0, 0, 0.1, 0.5), 0.4, places=9)
        self.assertAlmostEqual(S.beta_prob_between(3, 10, 0.0, 1.0), 1.0, places=9)
        # Beta(5, 9): symmetric-prior check P(p<0.5) + P(p>0.5) = 1
        a = S.beta_prob_between(4, 12, 0.0, 0.5)
        b = S.beta_prob_between(4, 12, 0.5, 1.0)
        self.assertAlmostEqual(a + b, 1.0, places=9)
        # Beta(2, 2): P(p <= 0.5) = 0.5
        self.assertAlmostEqual(S.beta_prob_between(1, 2, 0.0, 0.5), 0.5, places=9)


class Tables(unittest.TestCase):
    def test_fisher_tea_tasting(self):
        self.assertAlmostEqual(S.fisher_exact(3, 1, 1, 3, "greater"), 0.2429, places=4)
        self.assertAlmostEqual(S.fisher_exact(3, 1, 1, 3), 0.4857, places=4)
        self.assertAlmostEqual(S.fisher_exact(3, 1, 1, 3, "less"), 69 / 70, places=9)

    def test_fisher_degenerate(self):
        self.assertEqual(S.fisher_exact(0, 0, 0, 0), 1.0)
        self.assertAlmostEqual(S.fisher_exact(5, 5, 5, 5), 1.0, places=9)

    def test_newcombe_reference(self):
        # Newcombe (1998), 56/70 vs 48/80: 0.2000 (0.0524, 0.3339)
        d, lo, hi = S.newcombe_diff(56, 70, 48, 80)
        self.assertAlmostEqual(d, 0.2, places=9)
        self.assertAlmostEqual(lo, 0.0524, places=4)
        self.assertAlmostEqual(hi, 0.3339, places=4)
        d, lo, hi = S.newcombe_diff(3, 10, 3, 10)
        self.assertAlmostEqual(lo, -hi, places=12)

    def test_mcnemar(self):
        self.assertAlmostEqual(S.mcnemar(3, 9), 2 * 299 / 4096, places=9)
        self.assertAlmostEqual(S.mcnemar(3, 9, exact=False), 0.1489, places=4)
        self.assertEqual(S.mcnemar(0, 0), 1.0)
        self.assertEqual(S.mcnemar(5, 5), 1.0)

    def test_cmh_single_stratum_matches_pearson(self):
        for t in [(3, 1, 1, 5), (12, 8, 5, 15), (30, 30, 20, 40)]:
            r = S.cmh([t], correction=False, variance="pearson")
            self.assertAlmostEqual(r["stat"], pearson_chi2(*t), places=9)
            # the default (textbook CMH, hypergeometric variance) is Pearson * (n-1)/n
            r = S.cmh([t], correction=False)
            n = sum(t)
            self.assertAlmostEqual(r["stat"], pearson_chi2(*t) * (n - 1) / n, places=9)

    def test_cmh_pearson_agreement_is_close_for_large_n(self):
        t = (60, 60, 40, 80)
        self.assertAlmostEqual(S.cmh([t])["stat"] / pearson_chi2(*t), 1.0, delta=0.01)

    def test_mh_rd_single_stratum(self):
        a, b, c, d = 12, 8, 5, 15
        rd, se = S.mh_risk_difference([(a, b, c, d)])
        self.assertAlmostEqual(rd, 12 / 20 - 5 / 20, places=12)
        p1, p2 = 12 / 20, 5 / 20
        self.assertAlmostEqual(se, math.sqrt(p1 * (1 - p1) / 20 + p2 * (1 - p2) / 20), places=12)
        self.assertAlmostEqual(S.cmh([(a, b, c, d)])["rd"], rd, places=12)

    def test_cmh_fields_and_alternatives(self):
        st = [(8, 12, 3, 17), (5, 5, 2, 8)]
        g = S.cmh(st, alternative="greater")
        l = S.cmh(st, alternative="less")
        t = S.cmh(st, alternative="two-sided")
        self.assertAlmostEqual(g["p"] + l["p"], 1.0, places=12)
        self.assertAlmostEqual(t["p"], 2 * min(g["p"], l["p"]), places=12)
        self.assertEqual(g["n"], 60)
        self.assertGreater(g["z"], 0)
        self.assertAlmostEqual(g["stat"], g["z"] ** 2, places=12)
        self.assertGreater(S.cmh(st, correction=True)["p"], g["p"])   # correction is conservative
        self.assertGreater(g["or_mh"], 1.0)
        self.assertAlmostEqual(g["rd_lo1"], g["rd"] - 1.6448536 * g["rd_se"], places=5)

    def test_cmh_mh_odds_ratio_hand_value(self):
        # two strata, hand computed: sum(ad/n)/sum(bc/n)
        st = [(10, 5, 4, 11), (6, 4, 3, 7)]
        num = 10 * 11 / 30 + 6 * 7 / 20
        den = 5 * 4 / 30 + 4 * 3 / 20
        self.assertAlmostEqual(S.cmh(st)["or_mh"], num / den, places=12)

    def test_cmh_no_information(self):
        r = S.cmh([(0, 5, 0, 5)])
        self.assertEqual((r["stat"], r["p"]), (0.0, 0.5))

    def test_tost(self):
        r = S.tost(0.0, 0.05, margin=0.2)
        self.assertTrue(r["equivalent"])
        self.assertLess(r["p"], 0.001)
        self.assertAlmostEqual(r["hi"], 1.6448536 * 0.05, places=5)
        r = S.tost(0.2, 0.05, margin=0.2)
        self.assertFalse(r["equivalent"])
        self.assertAlmostEqual(r["p"], 0.5, places=9)
        self.assertFalse(S.tost(0.0, 0.2, margin=0.2)["equivalent"])

    def test_holm(self):
        out = S.holm({"a": 0.01, "b": 0.04, "c": 0.03})
        self.assertEqual(list(out), ["a", "b", "c"])
        self.assertAlmostEqual(out["a"], 0.03)
        self.assertAlmostEqual(out["c"], 0.06)
        self.assertAlmostEqual(out["b"], 0.06)
        self.assertEqual(S.holm({"x": 0.9})["x"], 0.9)
        self.assertEqual(S.holm({"x": 0.6, "y": 0.7})["y"], 1.0)
        self.assertEqual(S.holm({}), {})


class Misclassification(unittest.TestCase):
    def test_rogan_gladen(self):
        self.assertAlmostEqual(S.rogan_gladen(0.20, 0.8, 0.05), 0.2, places=12)
        self.assertEqual(S.rogan_gladen(0.01, 0.8, 0.05), 0.0)
        self.assertEqual(S.rogan_gladen(0.95, 0.8, 0.05), 1.0)
        with self.assertRaises(ValueError):
            S.rogan_gladen(0.3, 0.5, 0.5)

    def test_rogan_gladen_ci(self):
        est, lo, hi = S.rogan_gladen_ci(24, 120, 96, 120, 2, 40, B=1000)
        self.assertAlmostEqual(est, S.rogan_gladen(0.2, 0.8, 0.05), places=12)
        self.assertLess(lo, est)
        self.assertGreater(hi, est)
        self.assertTrue(0.0 <= lo <= hi <= 1.0)
        self.assertEqual((est, lo, hi), S.rogan_gladen_ci(24, 120, 96, 120, 2, 40, B=1000))
        # more data -> narrower interval
        _, lo2, hi2 = S.rogan_gladen_ci(240, 1200, 960, 1200, 20, 400, B=1000)
        self.assertLess(hi2 - lo2, hi - lo)


class Resampling(unittest.TestCase):
    clusters = [[1.0, 2.0], [3.0], [10.0, 11.0, 12.0], [0.0, 1.0], [5.0, 5.0]]
    mean = staticmethod(lambda xs: sum(xs) / len(xs))

    def test_cluster_bootstrap(self):
        flat = [x for c in self.clusters for x in c]
        est, lo, hi = S.cluster_bootstrap(self.clusters, self.mean, B=500)
        self.assertAlmostEqual(est, sum(flat) / len(flat), places=12)
        self.assertLess(lo, est)
        self.assertGreater(hi, est)
        self.assertEqual((est, lo, hi), S.cluster_bootstrap(self.clusters, self.mean, B=500))
        self.assertNotEqual(lo, S.cluster_bootstrap(self.clusters, self.mean, B=500, seed=1)[1])

    def test_cluster_bootstrap_resamples_whole_clusters(self):
        seen = []

        def stat(flat):
            seen.append(list(flat))
            return 0.0
        S.cluster_bootstrap([[1, 1, 1], [2, 2, 2]], stat, B=50)
        for flat in seen[1:]:
            self.assertEqual(len(flat), 6)
            self.assertEqual(len(flat) % 3, 0)
            # a cluster is never split: runs of three identical values
            self.assertTrue(all(flat[i] == flat[i + 1] == flat[i + 2] for i in (0, 3)))

    def test_cluster_bootstrap_constant(self):
        self.assertEqual(S.cluster_bootstrap([[2.0], [2.0, 2.0]], self.mean, B=50), (2.0, 2.0, 2.0))

    def test_paired_diff(self):
        cl = [[(1.0, 0.7), (2.0, 1.7)], [(5.0, 4.7)], [(0.0, -0.3)]]
        d, lo, hi = S.paired_cluster_bootstrap_diff(cl, B=100)
        self.assertAlmostEqual(d, 0.3, places=9)
        self.assertAlmostEqual(lo, 0.3, places=9)
        self.assertAlmostEqual(hi, 0.3, places=9)

    def test_paired_diff_matches_generic_bootstrap(self):
        cl = [[(1.0, 0.5), (3.0, 1.0)], [(2.0, 2.5)], [(4.0, 1.0), (2.0, 2.0), (1.0, 0.0)], [(0.0, 1.0)]]
        d, lo, hi = S.paired_cluster_bootstrap_diff(cl, B=300, seed=3)
        want = sum(x - y for c in cl for x, y in c) / sum(len(c) for c in cl)
        self.assertAlmostEqual(d, want, places=12)
        self.assertLess(lo, d)
        self.assertGreater(hi, d)

    def test_permutation_basic(self):
        labels = [1] * 8 + [0] * 8
        scores = [5.0 + i * 0.1 for i in range(8)] + [1.0 + i * 0.1 for i in range(8)]

        def diff(lab, sc):
            a = [s for l, s in zip(lab, sc) if l == 1]
            b = [s for l, s in zip(lab, sc) if l == 0]
            return sum(a) / len(a) - sum(b) / len(b)
        p = S.permutation_test(labels, scores, diff, n_perm=999)
        self.assertLess(p, 0.01)
        self.assertGreaterEqual(p, 1 / 1000)
        self.assertGreater(S.permutation_test(labels, scores, diff, n_perm=999, alternative="less"), 0.99)
        self.assertEqual(S.permutation_test(labels, scores, diff, n_perm=99),
                         S.permutation_test(labels, scores, diff, n_perm=99))

    def test_permutation_null_is_roughly_uniform(self):
        rng = random.Random(7)
        labels = [i % 2 for i in range(20)]
        ps = []
        for _ in range(60):
            scores = [rng.random() for _ in labels]
            ps.append(S.permutation_test(
                labels, scores,
                lambda l, s: sum(x for a, x in zip(l, s) if a) - sum(x for a, x in zip(l, s) if not a),
                n_perm=199, seed=rng.randrange(10 ** 6)))
        self.assertAlmostEqual(sum(p < 0.05 for p in ps) / 60, 0.05, delta=0.09)

    def test_permutation_strata_shuffles_only_within_strata(self):
        strata = ["a"] * 5 + ["b"] * 7 + ["c"] * 4
        labels = [1, 1, 0, 0, 0] + [1, 0, 0, 0, 0, 0, 0] + [1, 1, 1, 0]
        counts = {s: sum(l for l, t in zip(labels, strata) if t == s) for s in "abc"}
        calls = []

        def stat(lab, sc):
            calls.append(list(lab))
            return float(lab[0])
        S.permutation_test(labels, list(range(16)), stat, n_perm=200, strata=strata)
        self.assertEqual(len(calls), 201)
        moved = False
        for lab in calls:
            for s in "abc":
                self.assertEqual(sum(l for l, t in zip(lab, strata) if t == s), counts[s])
            moved |= lab != labels
        self.assertTrue(moved)
        # without strata the per-stratum counts do change
        calls.clear()
        S.permutation_test(labels, list(range(16)), stat, n_perm=200)
        self.assertTrue(any(sum(l for l, t in zip(lab, strata) if t == "a") != counts["a"]
                            for lab in calls))

    def test_permutation_strata_removes_confounding(self):
        # label is perfectly predicted by stratum; within-stratum there is no signal
        strata = ["a"] * 10 + ["b"] * 10
        labels = [1] * 5 + [0] * 5 + [1] * 5 + [0] * 5
        scores = [10.0] * 10 + [0.0] * 10
        stat = lambda l, s: sum(x for a, x in zip(l, s) if a) - sum(x for a, x in zip(l, s) if not a)
        self.assertEqual(S.permutation_test(labels, scores, stat, n_perm=200, strata=strata), 1.0)


class Regression(unittest.TestCase):
    def test_linreg_textbook(self):
        r = S.linreg([1, 2, 3, 4, 5], [2, 4, 5, 4, 5])
        self.assertAlmostEqual(r["a"], 2.2, places=9)
        self.assertAlmostEqual(r["b"], 0.6, places=9)
        self.assertAlmostEqual(r["r2"], 0.6, places=9)
        self.assertAlmostEqual(r["b_lo"], 0.6 - 3.182446 * math.sqrt(0.08), places=5)
        self.assertAlmostEqual(r["b_hi"], 0.6 + 3.182446 * math.sqrt(0.08), places=5)
        self.assertEqual(r["n"], 5)

    def test_linreg_exact_line_and_errors(self):
        r = S.linreg([0, 1, 2, 3], [1, 3, 5, 7])
        self.assertAlmostEqual(r["b"], 2.0)
        self.assertAlmostEqual(r["r2"], 1.0)
        self.assertAlmostEqual(r["b_hi"] - r["b_lo"], 0.0, places=9)
        with self.assertRaises(ValueError):
            S.linreg([1, 1, 1], [1, 2, 3])
        with self.assertRaises(ValueError):
            S.linreg([1, 2], [1, 2])

    def test_t_quantiles(self):
        self.assertAlmostEqual(S._t_ppf(0.975, 3), 3.182446, places=5)
        self.assertAlmostEqual(S._t_ppf(0.975, 10), 2.228139, places=5)
        self.assertAlmostEqual(S._t_ppf(0.975, 30), 2.042272, places=5)
        self.assertAlmostEqual(S._t_ppf(0.025, 10), -2.228139, places=5)

    def test_betainc_identities(self):
        self.assertAlmostEqual(S._betainc(2.0, 3.0, 0.4), 1 - S._betainc(3.0, 2.0, 0.6), places=12)
        self.assertAlmostEqual(S._betainc(1.0, 1.0, 0.3), 0.3, places=12)
        self.assertAlmostEqual(S._betainc(2.0, 2.0, 0.5), 0.5, places=12)


class Power(unittest.TestCase):
    def test_power_matches_methodologist(self):
        # BUILD-PLAN 3C: 0.88 without the continuity correction, 0.82 with it
        p = S.power_cmh_sim(0.10, 0.30, 60)
        self.assertAlmostEqual(p, 0.88, delta=0.04)
        p = S.power_cmh_sim(0.10, 0.30, 60, correction=True)
        self.assertAlmostEqual(p, 0.82, delta=0.04)

    def test_power_properties(self):
        self.assertEqual(S.power_cmh_sim(0.2, 0.2, 60, sims=300, seed=1),
                         S.power_cmh_sim(0.2, 0.2, 60, sims=300, seed=1))
        self.assertLess(S.power_cmh_sim(0.2, 0.2, 60, sims=500), 0.12)       # ~ alpha under H0
        self.assertGreater(S.power_cmh_sim(0.1, 0.5, 60, sims=300), 0.99)
        self.assertLess(S.power_cmh_sim(0.10, 0.30, 30, sims=500),
                        S.power_cmh_sim(0.10, 0.30, 60, sims=500))


if __name__ == "__main__":
    unittest.main()
