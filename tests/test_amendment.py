"""A scoped amendment is frozen, attributable and inert until exact approval."""
import json
from pathlib import Path
import tempfile
import unittest

from eye import mission, project_amendment, project_files, register
from tests.test_mission import milestone
from tests.test_registry import KEEP, book, entry


class Amendments(unittest.TestCase):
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
        self.finding = dict(id="F-test", rule="retention", path="keep.txt",
                            message="The invoice was deleted.", quote="invoice", evidence="working tree",
                            revision=self.key, at="2026-12-16T00:00:00+00:00",
                            guard={"keep.txt": project_files.identity(snapshot["keep.txt"])},
                            events=[dict(id=7, session="fixture")],
                            receipt=dict(job="job-1", candidate="c" * 64, through=9))
        (self.root / ".eye/supervision.json").write_text(json.dumps(dict(findings=[self.finding])))
        self.decision = entry("DEC-2", 2, "retention", "Voiding keeps the history.",
                              kind="decision", scope=["keep.txt"], supersedes=["REQ-1"])
        self.exception = entry("EXC-1", 2, "retention", "Drafts may be deleted today.",
                               kind="exception", scope=["keep.txt"])

    def project(self):
        return self.enterContext(mission.project(self.root))

    def test_proposal_is_frozen_bound_and_inert(self):
        project = self.project()
        result = project_amendment.propose(project, "F-test", self.decision, rationale="Owner asked")
        saved = json.loads(Path(result["path"]).read_text())
        self.assertEqual(mission.digest(saved), result["proposal"])
        self.assertEqual((saved["version"], result["base"]), (2, self.key))
        self.assertEqual([item["id"] for item in saved["registry"]["entries"]], ["REQ-1", "DEC-2"])
        self.assertEqual(result["registry"]["added"][0]["id"], "DEC-2")
        self.assertTrue(any("Added rule DEC-2" in line for line in result["changes"]))
        self.assertEqual(project.plan()["version"], 1)
        again = project_amendment.propose(project, "F-test", self.decision, rationale="Owner asked")
        self.assertEqual(again["proposal"], result["proposal"])
        self.assertEqual(len(project_amendment.proposals(project)), 1)

    def test_competing_proposals_and_the_winner_keeps_the_old_snapshot(self):
        project = self.project()
        first = project_amendment.propose(project, "F-test", self.decision)
        second = project_amendment.propose(project, "F-test", self.exception)
        self.assertNotEqual(first["proposal"], second["proposal"])
        self.assertEqual({row["state"] for row in project_amendment.proposals(project)}, {"pending"})
        winner = project_amendment.load(project, second["proposal"])
        project.approve(winner, second["proposal"])
        states = {row["proposal"]: row["state"] for row in project_amendment.proposals(project)}
        self.assertEqual(states, {first["proposal"]: "superseded", second["proposal"]: "active"})
        old = json.loads(project.db.execute("SELECT body FROM plans WHERE version=1").fetchone()[0])
        view = register.project(old["registry"], at=1, targets=["keep.txt"])
        self.assertEqual(view["rules"][0]["entries"][0]["id"], "REQ-1")

    def test_declining_or_a_failed_approval_leaves_the_proposal_intact(self):
        project = self.project()
        result = project_amendment.propose(project, "F-test", self.decision)
        with self.assertRaisesRegex(ValueError, "changed"):
            project.approve(project_amendment.load(project, result["proposal"]), "0" * 64)
        self.assertEqual(project.plan()["version"], 1)
        self.assertTrue(Path(result["path"]).is_file())
        self.assertEqual(project_amendment.proposals(project)[0]["state"], "pending")

    def test_declining_is_recorded_and_leaves_the_plan_active(self):
        project = self.project()
        result = project_amendment.propose(project, "F-test", self.decision)
        declined = project_amendment.decline(project, result["proposal"], note="Not this direction")
        self.assertEqual(declined["state"], "declined")
        self.assertEqual(declined["responses"][0]["note"], "Not this direction")
        self.assertEqual(project.plan()["version"], 1)

    def test_cockpit_approves_or_declines_a_frozen_proposal(self):
        from eye import project_board

        board = project_board.Board(self.root, "codex", None)
        with mission.project(self.root) as project:
            first = project_amendment.propose(project, "F-test", self.decision)
            second = project_amendment.propose(project, "F-test", self.exception)
        self.assertEqual({row["state"] for row in board.snapshot()["proposals"]}, {"pending"})
        declined = board.proposal(dict(operation="decline", id=first["proposal"], note="Later"))
        self.assertEqual(declined["state"], "declined")
        approved = board.proposal(dict(operation="approve", id=second["proposal"]))
        self.assertEqual((approved["state"], approved["version"], approved["duplicate"]),
                         ("active", 2, False))
        with self.assertRaisesRegex(ValueError, "already approved"):
            board.proposal(dict(operation="approve", id=second["proposal"]))
        with self.assertRaisesRegex(ValueError, "Next plan version"):
            board.proposal(dict(operation="approve", id=first["proposal"]))
        state = board.snapshot()
        self.assertEqual(state["plan"]["version"], 2)
        states = {row["proposal"]: row["state"] for row in state["proposals"]}
        self.assertEqual(states, {first["proposal"]: "superseded", second["proposal"]: "active"})

    def test_a_stale_finding_cannot_originate_an_amendment(self):
        (self.root / "keep.txt").write_text("changed after review")
        project = self.project()
        with self.assertRaisesRegex(ValueError, "fresh review"):
            project_amendment.propose(project, "F-test", self.decision)


if __name__ == "__main__":
    unittest.main()
