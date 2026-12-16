"""Background audits are scheduled for named risks or an explicit clean sample."""
import json
from pathlib import Path
import tempfile
import time
import unittest

from eye import mission, project_files, project_watch, watch_feed
from eye.llm_api import Reply, Usage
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

    def test_audit_execution_validates_sources_and_records_coverage(self):
        def fake(messages, **options):
            packet = json.loads(messages[-1]["content"])
            row = packet["records"][0]
            return Reply(text=json.dumps(dict(findings=[
                dict(rule="REQ-1", evidence=row["id"], quote=row["text"][:8],
                     message="The original record confirms this."),
                dict(rule="REQ-1", evidence="watch:999", quote="not supplied",
                     message="This source does not exist."),
            ])), finish="stop", usage=Usage(in_tok=100, out_tok=20))

        monitor = project_watch.Supervisor(self.root, protected=["main.js"], client=fake,
                                           audit_budget=100_000)
        monitor.cursor = 3
        job = monitor.enqueue_audit(self.key, "owner requested audit")
        monitor.start_audit(self.plan, self.key)
        ok, result = monitor.audit_messages.get(timeout=5)
        self.assertTrue(ok)
        monitor.audit_messages.put((ok, result))
        monitor.finish_audit(self.key, self.plan)
        self.assertEqual(job["state"], "completed")
        self.assertEqual(job["coverage"]["selected"], job["audit"]["selected"])
        self.assertEqual(job["coverage"]["spans"], job["audit"]["spans"])
        self.assertEqual(job["findings"], 1)
        self.assertEqual(len(monitor.findings), 1)
        self.assertEqual(monitor.findings[0]["evidence"], job["audit"]["selected"][0])
        self.assertEqual(monitor.findings[0]["receipt"]["job"], job["id"])
        contract = job["contract"]
        for key in ("trigger", "mode", "plan", "registry_boundary", "candidate", "watermark",
                    "scope", "request", "rules", "sources"):
            self.assertIn(key, contract)
        self.assertEqual((contract["mode"], contract["plan"], contract["registry_boundary"]),
                         ("audit", self.key, 1))
        self.assertEqual(contract["watermark"], 3)
        self.assertEqual(contract["sources"], job["audit"]["selected"])
        self.assertEqual(contract["candidate"], job["coverage"]["packet"])
        self.assertIn("REQ-1", contract["rules"])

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
