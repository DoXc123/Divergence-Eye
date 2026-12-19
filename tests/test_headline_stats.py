import unittest

from tools import headline_stats


class HeadlineStats(unittest.TestCase):
    def test_saved_results_give_the_published_comparisons(self):
        result = headline_stats.comparisons()
        self.assertEqual([(row["whole"], row["shorter"]) for row in result.values()],
                         [(19, 10), (35, 20), (23, 6), (295, 260), (258, 226)])
        self.assertEqual([(row["units"], row["behind"]) for row in result.values()],
                         [(4, 0), (7, 0), (12, 0), (8, 0), (8, 0)])
        # Four histories cannot give less than 0.125, and the README says so.
        self.assertEqual([round(row["p"], 4) for row in result.values()], [0.125, 0.0156, 0.001, 0.0078, 0.0078])

    def test_the_sign_test_is_exact_and_ignores_ties(self):
        self.assertEqual(headline_stats.sign_test([(1, 0)] * 5 + [(1, 1)])["p"], 0.0625)
        self.assertEqual(headline_stats.sign_test([(1, 0), (0, 1)])["p"], 1.0)


if __name__ == "__main__":
    unittest.main()
