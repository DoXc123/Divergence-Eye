"""The native bridge uses the real advisory entry point and keeps receipts apart."""
import json
from pathlib import Path
import sys
import tempfile
import time
import unittest

from eye import mission, project_files, project_repair
from tests.test_mission import milestone
from tests.test_registry import KEEP, book
from tools import native_bridge


class NativeBridge(unittest.TestCase):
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
        with mission.project(self.root, create=True) as project:
            project.approve(self.plan, mission.digest(self.plan))
        snapshot = project_files.snapshot(self.root, {})
        finding = dict(id="F-test", rule="retention", path="keep.txt",
                       message="The invoice was deleted.", quote="invoice", evidence="working tree",
                       revision=mission.digest(self.plan), at="2026-12-16T00:00:00+00:00",
                       guard={"keep.txt": project_files.identity(snapshot["keep.txt"])},
                       events=[dict(id=1, session="fixture")],
                       receipt=dict(job="job-1", candidate="c" * 64, through=9))
        (self.root / ".eye/supervision.json").write_text(json.dumps(dict(findings=[finding])))
        (self.root / ".eye/status.json").write_text(json.dumps(dict(health="Watching", remote=True,
                                                                   heartbeat=time.time(), settings={})))
        with mission.project(self.root) as project:
            self.repair = project_repair.request(project, "F-test")

    def test_delivery_acknowledgement_and_check_are_separate(self):
        code = ("import json,sys\n"
                "message=sys.stdin.read()\n"
                "assert 'Repair' in message\n"
                "print(json.dumps(dict(acknowledged=True, usage=dict(prompt_tokens=3,"
                " completion_tokens=1))))\n")
        result = native_bridge.run(self.root, "session-1", [sys.executable, "-c", code], check=True)
        self.assertTrue(result["acknowledged"])
        self.assertTrue(result["verified_repair"])
        self.assertTrue(result["clean_regression"])
        self.assertEqual(result["delivery"], dict(channel="native", repair=self.repair["id"],
                                                 delivered=True))
        with mission.project(self.root) as project:
            row = project_repair.record(project, self.repair["id"])
        self.assertEqual((len(row["deliveries"]), len(row["acknowledgements"]),
                          row["checks"][-1]["passed"]), (1, 1, True))

    def test_no_client_still_records_delivery_but_not_acknowledgement(self):
        result = native_bridge.run(self.root, "session-1")
        self.assertFalse(result["acknowledged"])
        self.assertFalse(result["verified_repair"])
        self.assertTrue(result["delivery"]["delivered"])
        with mission.project(self.root) as project:
            row = project_repair.record(project, self.repair["id"])
        self.assertEqual((len(row["deliveries"]), len(row["acknowledgements"])), (1, 0))


if __name__ == "__main__":
    unittest.main()
