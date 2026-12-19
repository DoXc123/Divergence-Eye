"""A repair request is bound, delivered, acknowledged and checked separately."""
import json
from pathlib import Path
import tempfile
import unittest

from eye import mission, project_files, project_repair
from tests.test_mission import milestone
from tests.test_registry import KEEP, VOID, book


class RepairFixture(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = project_files.workspace(Path(folder.name) / "app", init=True)
        (self.root / "tests").mkdir()
        (self.root / "keep.txt").write_text("invoice")
        (self.root / "tests/test_keep.py").write_text(
            "import unittest\nclass Test(unittest.TestCase):\n    def test_artifact(self):\n"
            "        self.assertEqual(1, 1)\n")
        self.plan = dict(version=1, vision="Invoices", constraints=[], registry=book(KEEP),
                         milestones=[milestone("keep", [])])
        self.key = mission.digest(self.plan)
        with mission.project(self.root, create=True) as project:
            project.approve(self.plan, self.key)
        snapshot = project_files.snapshot(self.root, {})
        self.finding = dict(
            id="F-test", rule="retention", path="keep.txt", message="The invoice was deleted.",
            quote="invoice", evidence="working tree", revision=self.key, at="2026-12-16T00:00:00+00:00",
            guard={"keep.txt": project_files.identity(snapshot["keep.txt"])},
            events=[dict(id=7, session="fixture")], receipt=dict(job="job-1", candidate="c" * 64, through=9),
        )
        self.save(self.finding)

    def save(self, *findings):
        (self.root / ".eye/supervision.json").write_text(json.dumps(dict(findings=list(findings))))

    def project(self):
        return self.enterContext(mission.project(self.root))


class Repairs(RepairFixture):
    def test_request_binds_the_finding_revision_candidate_and_recipient(self):
        project = self.project()
        row = project_repair.request(project, "F-test")
        self.assertEqual((row["finding"], row["revision"], row["candidate"]), ("F-test", self.key, "c" * 64))
        self.assertEqual(row["recipient"], "Team")
        self.assertEqual(row["paths"], ["keep.txt", "tests/test_keep.py"])
        self.assertEqual(row["check_files"], ["tests/test_keep.py"])
        self.assertEqual(row["source_events"], [7])
        self.assertIn("Issued invoices survive deletion requests.", row["brief"])
        self.assertIn("The invoice was deleted.", row["brief"])
        again = project_repair.request(project, "F-test")
        self.assertEqual(again["id"], row["id"])
        self.assertEqual(len(project_repair.records(project)), 1)

    def test_delivery_and_acknowledgement_are_separate_records(self):
        project = self.project()
        row = project_repair.request(project, "F-test")
        with self.assertRaisesRegex(ValueError, "delivery"):
            project_repair.acknowledge(project, row["id"], actor="Team")
        delivered = project_repair.deliver(project, row["id"], channel="manual", actor="owner",
                                           reference="cockpit")
        self.assertEqual((delivered["state"], len(delivered["deliveries"]),
                          len(delivered["acknowledgements"])), ("delivered", 1, 0))
        acknowledged = project_repair.acknowledge(project, row["id"], actor="Team", note="Seen")
        self.assertEqual((acknowledged["state"], len(acknowledged["deliveries"]),
                          len(acknowledged["acknowledgements"])), ("acknowledged", 1, 1))
        again = project_repair.deliver(project, row["id"], channel="native", actor="session")
        self.assertEqual((len(again["deliveries"]), len(again["acknowledgements"])), (2, 1))
        with self.assertRaisesRegex(ValueError, "native or manual"):
            project_repair.deliver(project, row["id"], channel="email", actor="owner")

    def test_resolution_needs_a_fresh_passing_check_and_a_re_evaluated_obligation(self):
        project = self.project()
        row = project_repair.request(project, "F-test")
        with self.assertRaisesRegex(ValueError, "No check"):
            project_repair.resolve(project, row["id"])
        checked = project_repair.check(project, row["id"])
        self.assertTrue(checked["latest_check"]["passed"])
        self.assertFalse(checked["resolvable"])
        self.assertIn("still active", " ".join(checked["reasons"]))
        with self.assertRaisesRegex(ValueError, "still active"):
            project_repair.resolve(project, row["id"])
        self.save()
        current = project_repair.status(project, row["id"])
        self.assertFalse(current["finding_present"])
        self.assertTrue(current["resolvable"])
        resolved = project_repair.resolve(project, row["id"])
        self.assertEqual(resolved["state"], "resolved")
        self.assertEqual(resolved["resolution"]["checked"]["passed"], True)

    def test_a_new_revision_makes_the_old_brief_stale(self):
        project = self.project()
        row = project_repair.request(project, "F-test")
        revised = dict(self.plan, version=2)
        project.approve(revised, mission.digest(revised))
        current = project_repair.status(project, row["id"])
        self.assertTrue(current["stale"])
        self.assertFalse(current["resolvable"])
        with self.assertRaisesRegex(ValueError, "plan changed"):
            project_repair.check(project, row["id"])

    def test_replan_seed_keeps_the_original_and_current_rule(self):
        project = self.project()
        seed = project_repair.replan_seed(project, "F-test")
        self.assertIn("Issued invoices survive deletion requests.", seed["original_expected"])
        self.assertEqual(seed["original_expected"], seed["current_expected"])
        revised = dict(self.plan, version=2, registry=book(KEEP, VOID))
        project.approve(revised, mission.digest(revised))
        seed = project_repair.replan_seed(project, "F-test")
        self.assertIn("Issued invoices survive deletion requests.", seed["original_expected"])
        self.assertIn("An issued invoice may be voided.", seed["current_expected"])
        self.assertNotEqual(seed["original_revision"], seed["current_revision"])

    def test_owner_can_defer_or_dispute_without_closing(self):
        project = self.project()
        row = project_repair.request(project, "F-test")
        deferred = project_repair.defer(project, row["id"], actor="owner", note="Wait for policy")
        self.assertEqual(deferred["state"], "deferred")
        self.assertEqual(deferred["decisions"][0]["note"], "Wait for policy")
        disputed = project_repair.dispute(project, row["id"], actor="owner", note="Owner disagrees",
                                         counterevidence="The invoice was archived")
        self.assertEqual(disputed["state"], "disputed")
        self.assertEqual(disputed["decisions"][-1]["counterevidence"], "The invoice was archived")
        reopened = project_repair.reopen(project, row["id"], note="Review the new evidence")
        self.assertEqual(reopened["state"], "requested")

    def test_cockpit_lists_and_requests_repairs(self):
        from eye import project_board

        board = project_board.Board(self.root, "codex", None)
        self.assertEqual(board.snapshot()["repairs"], [])
        created = board.repair(dict(operation="request", finding="F-test"))
        self.assertEqual(created["finding"], "F-test")
        self.assertEqual(board.snapshot()["repairs"][0]["id"], created["id"])
        board.repair(dict(operation="deliver", id=created["id"], channel="manual", actor="owner"))
        shown = board.repair(dict(operation="show", id=created["id"]))
        self.assertEqual(len(shown["deliveries"]), 1)
        deferred = board.finding(dict(operation="defer", id=created["id"], note="Hold for owner"))
        self.assertEqual(deferred["state"], "deferred")


if __name__ == "__main__":
    unittest.main()
