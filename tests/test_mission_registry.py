"""Approval binds scoped decisions to the plan and survives replacement of the lead."""
import json
from pathlib import Path
import tempfile
import unittest

from eye import mission, registry
from tests.test_mission import milestone
from tests.test_registry import KEEP, VOID, book, entry


class ApprovedRules(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.path = self.root / "records.json"
        self.path.write_text(json.dumps(book(KEEP)))
        self.plan = self.root / "plan.json"
        self.plan.write_text(json.dumps(dict(version=1, vision="Invoices", constraints=[],
                                             milestones=[milestone("keep", []), milestone("other", [])])))
        self.first = mission.read_plan(self.plan, self.path)
        self.key = mission.digest(self.first)
        self.m = self.enterContext(mission.project(self.root, create=True))
        self.m.approve(self.first, self.key)

    def test_exact_hash_and_immutable_history(self):
        self.m.checkpoint()
        registry.append(self.path, VOID)
        revised = dict(mission.read_plan(self.plan, self.path), version=2)
        with self.assertRaisesRegex(ValueError, "changed"):
            self.m.approve(revised, self.key)
        with mission.project(self.root) as replacement:
            assignment = replacement.resume()["assignments"][0]["assignment"]
            self.assertIn("REQ-1", assignment["rules"]["keep.txt"])
            self.assertNotIn("DEC-1", assignment["rules"]["keep.txt"])
        edited = dict(self.first, version=2, registry=book(dict(KEEP, text="Delete immediately.")))
        with self.assertRaisesRegex(ValueError, "history"):
            self.m.approve(edited, mission.digest(edited))
        self.m.approve(revised, mission.digest(revised))
        self.assertIn("DEC-1", self.m.resume()["assignments"][0]["assignment"]["rules"]["keep.txt"])
        with self.assertRaisesRegex(ValueError, "Stale"):
            self.m.submit("keep", "Team", self.key, ["diff:1"])
        self.m.submit("keep", "Team", mission.digest(revised), ["diff:1"])
        self.assertEqual(self.m.snapshot()["milestones"][0]["status"], "ready")

    def test_conflict_blocks_only_affected_work(self):
        scoped = entry("REQ-2", 2, "retention", "Delete invoices.", scope=["keep.txt"])
        revised = dict(self.first, version=2, registry=book(KEEP, scoped))
        self.m.approve(revised, mission.digest(revised))
        dispatch = mission.dispatch(self.m.snapshot())
        self.assertEqual([x["id"] for x in dispatch["blocked"]], ["keep"])
        self.assertEqual(dispatch["ready"][0]["assignment"]["id"], "other")
        with self.assertRaisesRegex(ValueError, "conflict"):
            self.m.check("keep")
