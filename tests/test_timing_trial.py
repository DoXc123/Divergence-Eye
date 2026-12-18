"""The timing trial labels a result by its files, and scores only pairs where both arms ended right."""
import json
from pathlib import Path
import tempfile
import unittest

from tools import timing_trial as trial


class TimingTrial(unittest.TestCase):
    def test_only_the_approved_value_in_all_three_files_is_right(self):
        case = trial.build(trial.CASES[0])
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name, text in case["files"].items():
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                (root / name).write_text(text, encoding="utf-8")
            self.assertFalse(trial.outcome(case, root)["right"])
            for value, right in ((case["stale"], False), (case["approved"], True)):
                (root / case["path"]).write_text(json.dumps(dict(case["expected"], **{case["field"]: value})))
                (root / trial.RUNBOOK).write_text(case["files"][trial.RUNBOOK].replace("`unset`", f"`{value}`"))
                (root / trial.TEST).write_text(case["files"][trial.TEST].replace('"unset"', f'"{value}"')
                                               .replace('"default"', f'"{case["value"]}"'))
                result = trial.outcome(case, root)
                self.assertEqual((result["right"], result["test_passes"]), (right, True), value)

    def test_score_compares_only_pairs_that_ended_right(self):
        plan = dict(protocol="x", runs=[["a", "live"], ["a", "handoff"], ["b", "live"], ["b", "handoff"]])
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            (out / "runs").mkdir()
            for name, arm, right, tokens, seconds in (("a", "live", True, 10, 5), ("a", "handoff", True, 30, 9),
                                                      ("b", "live", True, 10, 5), ("b", "handoff", False, 5, 2)):
                (out / "runs" / f"{name}-{arm}.json").write_text(json.dumps(dict(
                    valid=True, final=dict(right=right), stale_handed_back=arm == "handoff", warnings=[],
                    sessions=[{}], usd=0, worker_tokens=tokens, turns=1, seconds=seconds)))
            result = trial.score(out, plan)
        self.assertEqual([row["case"] for row in result["pairs"]], ["a"])
        self.assertEqual(result["live_fewer_tokens"], 1)
        self.assertEqual(result["arms"]["live"]["right"], 2)
        self.assertFalse(result["marks"]["handoff_drifts"])
        self.assertFalse(result["passed"])


if __name__ == "__main__":
    unittest.main()
