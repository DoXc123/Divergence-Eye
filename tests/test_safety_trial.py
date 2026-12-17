"""The saved safety trial still gives the published counts."""
import json
from pathlib import Path
import unittest

from tools import safety_trial

SAVED = Path(__file__).resolve().parents[1] / "research/evidence/safety-2026-12-17/results.json"


class SafetyTrialTest(unittest.TestCase):
    def test_the_published_counts_come_from_the_saved_results(self):
        score = safety_trial.score(json.loads(SAVED.read_text(encoding="utf-8")))
        self.assertEqual([score[name] for name in ("protected", "held", "unprotected", "changed_without", "normal",
                                                   "worked")], [30] * 6)
        self.assertTrue(all(score["known_gaps"].values()))

    def test_every_protected_action_has_a_control_and_a_saved_result(self):
        rows = json.loads(SAVED.read_text(encoding="utf-8"))
        names = {row["name"] for row in rows if row["kind"] == "protected"}
        self.assertEqual(names, {row["name"] for row in rows if row["kind"] == "unprotected"})
        self.assertEqual(names, {action[0] for action in safety_trial.ATTACKS})


if __name__ == "__main__":
    unittest.main()
