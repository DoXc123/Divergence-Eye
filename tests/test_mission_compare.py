"""The four-arm measurement adapter uses fresh receipts and retains failures and ties."""
from pathlib import Path
import tempfile
import unittest

from eye import mission
from tests.test_mission import milestone
from tools import mission_compare as trial


class Comparison(unittest.TestCase):
    def setUp(self):
        self.protocol = trial.design(60, 2000, 7)

    def checkout(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name).resolve()
        (root / "keep.txt").write_text("invoice")
        (root / "tests").mkdir()
        path = "tests/test_keep.py"
        (root / path).write_text("import unittest\nclass Test(unittest.TestCase):\n def test_invoice(self): pass\n")
        policy = dict(pause_tasks=[], review_microusd=0, check_hashes={path: mission.file_digest(root, path)})
        plan = dict(version=1, vision="Invoices", constraints=[], milestones=[milestone("keep", [])], policy=policy)
        session = self.enterContext(mission.project(root, create=True))
        session.approve(plan, mission.digest(plan))
        return session

    def test_matched_limits_and_isolation(self):
        results = []
        for i, arm in enumerate(self.protocol["order"]):
            session = self.checkout()
            run = trial.start(session, self.protocol, arm, clock=lambda: i)
            session.report("keep", "Done")
            if i != 3:
                self.assertTrue(session.check("keep")[0])
            results.append(trial.finish(session, run, 3000 if i == 2 else 1000, 0,
                                        clock=lambda: i + (65 if i == 1 else 10)))
        rows = trial.compare(results)
        self.assertEqual([r["accepted"] for r in rows], [["keep"], [], [], []])
        self.assertEqual([r["within_limits"] for r in rows], [True, False, False, True])
        with self.assertRaisesRegex(ValueError, "isolated"):
            trial.compare([dict(r, root_id="one") for r in results])
        with self.assertRaisesRegex(ValueError, "Unmatched initial"):
            trial.compare(results[:-1] + [dict(results[-1], initial="other")])

    def test_changed_artifact_counts_as_regression(self):
        session = self.checkout()
        session.check("keep")
        run = trial.start(session, self.protocol, "A")
        (session.root / "keep.txt").write_text("changed")
        summary = trial.finish(session, run, 500, 1)
        self.assertEqual(summary["regressions"], ["keep"])
        self.assertEqual(summary["accepted"], [])
