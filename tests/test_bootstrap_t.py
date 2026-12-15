"""Audit A2 #1: the studentised cluster bootstrap keeps coverage with few clusters."""
import random
import unittest

import util  # noqa: F401

from eye import stats


def sim(K, r):
    rng = random.Random(r)
    cls = []
    for _ in range(K):
        pk = min(.95, max(.05, rng.gauss(.7, .15)))
        qk = min(.95, max(.05, pk - .2))
        cls.append([(float(rng.random() < pk), float(rng.random() < qk)) for _ in range(rng.randint(4, 14))])
    return cls


class TestBootstrapT(unittest.TestCase):
    def test_same_point_estimate_as_percentile(self):
        cls = sim(8, 1)
        self.assertAlmostEqual(stats.paired_cluster_bootstrap_t(cls)[0], stats.paired_cluster_bootstrap_diff(cls)[0])

    def test_coverage_at_eight_clusters(self):
        R = 120
        cover = sum(lo <= 0.2 <= hi for lo, hi in
                    (stats.paired_cluster_bootstrap_t(sim(8, r), B=300, seed=r)[1:] for r in range(R)))
        self.assertGreaterEqual(cover / R, 0.90)

    def test_degenerate(self):
        self.assertEqual(stats.paired_cluster_bootstrap_t([[(1.0, 1.0)], [(0.0, 0.0)]]), (0.0, 0.0, 0.0))
        with self.assertRaises(ValueError):
            stats.paired_cluster_bootstrap_t([[(1.0, 0.0)]])


if __name__ == "__main__":
    unittest.main()
