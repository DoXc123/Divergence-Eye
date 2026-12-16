"""Background audits are scheduled for named risks or an explicit clean sample."""
import json
from pathlib import Path
import tempfile
import time
import unittest

from eye import mission, project_files, project_watch, watch_feed
from tests.test_mission import milestone
from tests.test_registry import KEEP, book


class Audits(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = project_files.workspace(Path(folder.name) / "app", init=True)
        (self.root / "tests").mkdir()
        (self.root / "main.js").write_text("export const region = 'local';\n")
        (self.root / "other.txt").write_text("other")
        (self.root / "tests/test_keep.py").write_text(
            "import unittest\nclass Test(unittest.TestCase):\n    def test_artifact(self):\n"
            "        self.assertEqual(1, 1)\n")
        self.plan = dict(version=1, vision="Exports", constraints=[], registry=book(KEEP),
                         milestones=[milestone("keep", [])])
        self.plan["milestones"][0].update(files=["main.js"], checks=["tests/test_keep.py"])
        self.key = mission.digest(self.plan)
        with mission.project(self.root, create=True) as project:
            project.approve(self.plan, self.key)
        database = self.root / ".eye/watch.sqlite"
        for seq in range(1, 4):
            watch_feed.record(database, dict(session="s1", event="PostToolUse", agent="parent",
                                            data=dict(file_path="main.js",
                                                      tool_response=f"invoice audit evidence {seq}")), None)
        self.monitor = project_watch.Supervisor(self.root, protected=["main.js"], audit_budget=100_000)
        self.monitor.cursor = 3

    def clear_findings(self):
        self.monitor.findings = []

    def test_named_risks_trigger_a_handoff_audit(self):
        self.monitor.add_finding(dict(rule="retention", path="main.js", message="Still open"),
                                 {}, self.key)
        self.assertEqual(self.monitor.audit_reason(["main.js"], self.key),
                         "unresolved finding at handoff")
        self.clear_findings()
        self.assertEqual(self.monitor.audit_reason(["main.js"], self.key), "protected path changed")
        self.assertEqual(self.monitor.audit_reason(["tests/test_keep.py"], self.key, self.plan),
                         "acceptance input changed")
        self.assertIsNone(self.monitor.audit_reason(["other.txt"], self.key))

    def test_configured_sample_includes_clean_handoffs(self):
        self.monitor.handoffs = [dict()] * 3
        self.assertIsNone(self.monitor.audit_reason(["other.txt"], self.key))
        self.monitor.audit_sample = True
        self.assertEqual(self.monitor.audit_reason(["other.txt"], self.key),
                         "configured clean-handoff sample")
        self.monitor.handoffs.append(dict())
        self.assertIsNone(self.monitor.audit_reason(["other.txt"], self.key))

    def test_queued_audit_freezes_its_packet_and_reports_omissions(self):
        self.monitor.audit_budget = 150
        job = self.monitor.enqueue_audit(self.key, "owner requested audit")
        self.assertEqual((job["kind"], job["audit"]["budget"]), ("audit", 150))
        self.assertFalse(job["audit"]["complete"])
        self.assertTrue(job["audit"]["omitted"])
        self.assertTrue(job["audit"]["spans"])
        self.assertLessEqual(job["audit"]["bytes"], 150)
        self.assertEqual(self.monitor.enqueue_audit(self.key, "owner requested audit")["id"], job["id"])
        self.monitor.audit_budget = 100_000
        whole = self.monitor.enqueue_audit(self.key, "wide audit")
        self.assertTrue(whole["audit"]["complete"])
        self.assertEqual(whole["audit"]["omitted"], [])

    def test_owner_request_chooses_audit_or_review(self):
        path = self.root / ".eye/review-request.json"
        path.write_text(json.dumps(dict(id="one", audit=True)))
        self.assertEqual(self.monitor.handle_request(self.key)["kind"], "audit")
        path.write_text(json.dumps(dict(id="two")))
        self.assertEqual(self.monitor.handle_request(self.key)["kind"], "review")
        self.assertIsNone(self.monitor.handle_request(self.key))

    def test_handoff_records_the_scheduled_audit(self):
        event = dict(seq=1, session="s1", event="Stop", received_at=time.time(), data={})
        self.monitor.capture_handoff(event, ["main.js"], self.key, self.plan)
        handoff = self.monitor.handoffs[-1]
        self.assertTrue(handoff["audit"])
        job = next(item for item in self.monitor.jobs if item["id"] == handoff["audit"])
        self.assertEqual(job["reason"], "protected path changed")
        self.assertEqual(job["handoff"], 1)


if __name__ == "__main__":
    unittest.main()
