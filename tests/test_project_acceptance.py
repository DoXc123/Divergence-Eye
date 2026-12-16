import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from eye import mission, project_acceptance, project_files, watch_feed


class AcceptanceTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = project_files.workspace(Path(temporary.name) / "app", init=True)
        (self.root / "main.js").write_text("export const region = 'local';\n", encoding="utf-8")
        project_files.git(self.root, "add", "main.js")
        self.plan = dict(
            version=1, vision="Export records locally", constraints=["Keep exports local."],
            milestones=[dict(id="export", title="Export", owner="developer", goal="Export locally",
                             requires=[], files=["main.js"], checks=[],
                             commands=[dict(argv=["true"], inputs=["main.js"])])],
            policy=dict(check_hashes={}, pause_tasks=[], review_microusd=0))
        with mission.project(self.root, create=True) as project:
            project.approve(self.plan, mission.digest(self.plan))
            self.assertTrue(project.check("export")[0])

    def test_accept_requires_resolved_evidence_or_an_explained_override(self):
        with self.assertRaisesRegex(ValueError, "Resolve or override"):
            project_acceptance.record(self.root, "accept")
        with self.assertRaisesRegex(ValueError, "Explain why"):
            project_acceptance.record(self.root, "accept", override=True)
        row = project_acceptance.record(self.root, "accept", "Owner accepts the local candidate.", override=True)
        self.assertTrue(row["override"])
        self.assertEqual(project_acceptance.load(self.root)["digest"], row["digest"])
        self.assertEqual(project_acceptance.read(self.root)["freshness"]["state"], "unverified")

    def test_non_accept_decisions_require_a_reason(self):
        with self.assertRaisesRegex(ValueError, "Explain what should change"):
            project_acceptance.record(self.root, "repair", "")
        row = project_acceptance.record(self.root, "repair", "Restore the local fallback first")
        self.assertEqual(row["decision"], "repair")
        self.assertEqual(row["reason"], "Restore the local fallback first")
        with self.assertRaisesRegex(ValueError, "Choose accept"):
            project_acceptance.record(self.root, "approve", "Not a decision")

    def test_a_changed_candidate_makes_the_saved_acceptance_stale(self):
        row = project_acceptance.record(self.root, "accept", "Owner accepts the local candidate.", override=True)
        self.assertEqual(row["evidence"]["changes"]["paths"], ["main.js"])
        self.assertEqual(project_acceptance.check(self.root)["state"], "current")
        (self.root / "main.js").write_text("export const region = 'remote';\n", encoding="utf-8")
        result = project_acceptance.check(self.root)
        self.assertEqual(result["state"], "stale")
        self.assertIn("candidate", result["changed"])
        (self.root / "notes.txt").write_text("next handoff\n", encoding="utf-8")
        result = project_acceptance.check(self.root)
        self.assertIn("changes", result["changed"])
        self.assertEqual(result["current"]["changes"], dict(paths=["main.js", "notes.txt"], total=2))

    def test_declared_outcomes_are_traced_to_verified_milestones(self):
        with mission.project(self.root) as project:
            plan = project.plan()
            updated = dict(plan, version=2, outcomes=[
                dict(id="offline", statement="Reports export without a network",
                     success="Export with networking unavailable", counterexample="Download fonts",
                     non_goals=[], approver="owner"),
                dict(id="preview", statement="Preview stays optional",
                     success="Preview can be left off", counterexample="Preview becomes required",
                     non_goals=[], approver="owner")],
                milestones=[dict(plan["milestones"][0], outcomes=["offline"])])
            project.approve(updated, mission.digest(updated))
            self.assertTrue(project.check("export")[0])
        row = project_acceptance.evidence(self.root)
        self.assertEqual(row["outcomes"]["served"], {"offline": ["export"], "preview": []})
        issues = project_acceptance.blockers(row)
        self.assertFalse(any("outcome offline" in issue for issue in issues))
        self.assertIn("outcome preview has no verified milestone", issues)

    def test_recording_a_decision_does_not_write_receipts(self):
        (self.root / "main.js").write_text("export const region = 'remote';\n", encoding="utf-8")
        with mission.project(self.root) as project:
            before = len(project.history())
            state, _ = project.evaluate()
            self.assertEqual(state["milestones"][0]["status"], "stale")
        project_acceptance.record(self.root, "defer", "Wait for a fresh check")
        with mission.project(self.root) as project:
            self.assertEqual(len(project.history()), before)

    def test_live_status_reports_plan_candidate_and_missing_supervision(self):
        row = project_acceptance.record(self.root, "accept", "Owner accepts the local candidate.", override=True)
        self.assertEqual(project_acceptance.freshness(row, None),
                         dict(state="unverified", changed=[], reason="Supervisor not running"))
        status = dict(health="Watching", revision=row["evidence"]["plan"], candidate="different",
                      milestones=[], findings=[], coverage={})
        self.assertIn("candidate", project_acceptance.freshness(row, status)["changed"])

    def test_capture_gaps_and_unreviewed_paths_stay_visible(self):
        database = self.root / ".eye" / "watch.sqlite"
        with sqlite3.connect(database) as db:
            db.executescript(watch_feed.SCHEMA)
            db.execute("INSERT INTO events(session, source_id, payload) VALUES ('s', '1', ?)",
                       (json.dumps({"event": "CaptureGap"}),))
        row = project_acceptance.evidence(self.root)
        self.assertEqual(row["watermark"]["capture_gaps"], 1)
        self.assertIsNone(row["coverage"])
        self.assertIsNone(row["findings"])
        issues = project_acceptance.blockers(row)
        self.assertTrue(any("capture gap" in issue for issue in issues))
        self.assertTrue(any("coverage unavailable" in issue for issue in issues))


if __name__ == "__main__":
    unittest.main()
