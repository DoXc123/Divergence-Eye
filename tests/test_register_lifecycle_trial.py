"""The lifecycle trial's projects, grading and search work before any paid request."""
import unittest

from tools import register_lifecycle_trial as trial


class Trial(unittest.TestCase):
    def test_a_perfect_reader_scores_every_rule_and_search_reaches_the_start(self):
        trial.selftest(tokens=20_000)

    def test_both_times_hold_every_history_and_x_cuts_between_events(self):
        case = trial.scenario("tickets", 30_000)
        self.assertLess(case["tokens_x"], case["tokens_y"])
        at_x, at_y = trial.truth(case, case["x"]), trial.truth(case, len(case["messages"]))
        patterns = {rule["pattern"]: index for index, rule in enumerate(case["rules"])}
        self.assertNotIn(patterns["new-late"], at_x)
        self.assertEqual(at_y[patterns["withdrawn-late"]]["status"], "withdrawn")
        reverted = case["rules"][patterns["reverted-late"]]["values"]
        self.assertEqual((at_x[patterns["reverted-late"]]["value"], at_y[patterns["reverted-late"]]["value"]),
                         (reverted[1], reverted[0]))


if __name__ == "__main__":
    unittest.main()
