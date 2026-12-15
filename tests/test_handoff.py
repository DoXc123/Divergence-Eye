"""Stale work, replacement leads and the three-phase rollover case, with recorded workers."""
from pathlib import Path
import tempfile
import unittest

from eye import handoff, registry
from tests.test_registry import KEEP, VOID, book, entry


class Handoffs(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.path = self.root / "handoff.sqlite"
        (self.root / "app").mkdir()
        (self.root / "app/purge.py").write_text("# original")
        (self.root / "tests").mkdir()
        self.checks = ["tests/test_ok.py"]
        (self.root / self.checks[0]).write_text(
            "import unittest\nclass Test(unittest.TestCase):\n    def test_artifact(self): pass\n")

    def test_reject_work_issued_under_a_replaced_rule(self):
        with handoff.ledger(self.path) as db:
            handoff.assign(db, book(KEEP), "purge", "w1", "app/purge.py", "plan-a", checks=self.checks)
            with self.assertRaisesRegex(ValueError, "stale.*retention"):
                handoff.submit(db, book(KEEP, VOID), "purge", "w1", ["diff:1"], "plan-a")

    def test_unrelated_amendment_does_not_disturb_work(self):
        scoped = entry("REQ-9", 2, "style", "Use tabs.", scope=["docs/"])
        with handoff.ledger(self.path) as db:
            handoff.assign(db, book(KEEP), "purge", "w1", "app/purge.py", "plan-a", checks=self.checks)
            handoff.submit(db, book(KEEP, scoped), "purge", "w1", ["diff:1"], "plan-a")

    def test_replacement_lead_recovers_open_and_reopened_work(self):
        with handoff.ledger(self.path) as db:
            for task in ("purge", "report"):
                handoff.assign(db, book(KEEP), task, "w1", f"app/{task}.py", "plan-a", checks=self.checks)
            handoff.submit(db, book(KEEP), "purge", "w1", ["test:ok"], "plan-a")
            with self.assertRaisesRegex(ValueError, "own task"):
                handoff.verify(db, book(KEEP), "purge", "w1", self.root, "plan-a")
            handoff.verify(db, book(KEEP), "purge", "lead", self.root, "plan-a")
        with handoff.ledger(self.path) as db:  # a new process with no memory of the above
            self.assertEqual([t["task"] for t in handoff.open_tasks(db, book(KEEP), "plan-a")], ["report"])
            reopened = handoff.open_tasks(db, book(KEEP, VOID), "plan-a")
            self.assertEqual([(t["task"], t["status"]) for t in reopened],
                             [("purge", "stale"), ("report", "stale")])

    def test_artifact_change_reopens_verified_work(self):
        root = self.path.parent
        target = root / "invoice.txt"
        target.write_text("issued")
        with handoff.ledger(self.path) as db:
            handoff.assign(db, book(KEEP), "keep", "w1", target.name, "plan-a", checks=self.checks)
            handoff.submit(db, book(KEEP), "keep", "w1", ["diff:1"], "plan-a")
            handoff.verify(db, book(KEEP), "keep", "lead", self.root, "plan-a")
            self.assertEqual(handoff.open_tasks(db, book(KEEP), "plan-a"), [])
            target.write_text("deleted")
            self.assertEqual([x["status"] for x in handoff.open_tasks(db, book(KEEP), "plan-a")], ["stale"])

    def test_a_new_plan_revision_retires_old_assignments(self):
        with handoff.ledger(self.path) as db:
            handoff.assign(db, book(KEEP), "purge", "w1", "app/purge.py", "plan-a", checks=self.checks)
            with self.assertRaisesRegex(ValueError, "stale.*plan"):
                handoff.submit(db, book(KEEP), "purge", "w1", ["diff:1"], "plan-b")
            self.assertEqual(handoff.open_tasks(db, book(KEEP), "plan-b")[0]["changed"], ["plan"])

    def test_conflict_requires_human_resolution(self):
        records = book(KEEP, entry("REQ-2", 2, "retention", "Delete everything."))
        with handoff.ledger(self.path) as db, self.assertRaisesRegex(ValueError, "conflict"):
            handoff.assign(db, records, "purge", "w1", "app/purge.py", "plan-a", checks=self.checks)

    def test_replacing_check_or_its_rules_invalidates_the_result(self):
        with handoff.ledger(self.path) as db:
            handoff.assign(db, book(KEEP), "keep", "w1", "app/purge.py", "plan-a", checks=self.checks)
            handoff.submit(db, book(KEEP), "keep", "w1", ["diff:1"], "plan-a")
            proof = handoff.verify(db, book(KEEP), "keep", "lead", self.root, "plan-a")
            self.assertTrue(proof["passed"])
            scoped = entry("REQ-8", 2, "format", "Require coverage.", scope=["tests/"])
            self.assertEqual(handoff.open_tasks(db, book(KEEP, scoped), "plan-a")[0]["changed"], ["format"])
            (self.root / self.checks[0]).write_text("")
            self.assertEqual(handoff.open_tasks(db, book(KEEP), "plan-a")[0]["changed"], self.checks)

    def test_a_claim_without_evidence_is_refused(self):
        with handoff.ledger(self.path) as db:
            handoff.assign(db, book(KEEP), "purge", "w1", "app/purge.py", "plan-a", checks=self.checks)
            with self.assertRaisesRegex(ValueError, "evidence"):
                handoff.submit(db, book(KEEP), "purge", "w1", [], "plan-a")


class ThreePhaseRollover(unittest.TestCase):
    """Requirement, amendment and action arrive in separate phases, then every agent restarts."""

    def test_recover_the_governing_revision_from_disk(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "registry.json"
            path.write_text(registry.json.dumps(book(KEEP)))
            action_time = registry.append(path, VOID)["entries"][-1]["seq"]
            records = registry.load(path)
            state = registry.resolve(records, "retention", at=action_time)
            self.assertEqual(state["entries"], ["DEC-1"])
            self.assertIn("[DEC-1] ACTIVE (human", registry.brief(records))

    def test_missing_record_control_is_uncertain(self):
        records = book(entry("REQ-2", 1, "encryption", "Encrypt exports."))
        self.assertEqual(registry.resolve(records, "retention", at=9)["status"], "missing")


if __name__ == "__main__":
    unittest.main()
