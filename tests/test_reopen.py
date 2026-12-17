"""Reopening old sources is explicit-first, bounded and honest about omissions."""
import json
from pathlib import Path
import tempfile
import unittest

from eye import mission, project_files, project_reopen, watch_feed
from tests.test_mission import milestone
from tests.test_registry import KEEP, book


class Reopening(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = project_files.workspace(Path(folder.name) / "app", init=True)
        (self.root / "keep.txt").write_text("invoice")
        (self.root / "other.txt").write_text("other")
        self.plan = dict(version=1, vision="Invoices", constraints=[], registry=book(KEEP),
                         milestones=[milestone("keep", [])])
        with mission.project(self.root, create=True) as project:
            project.approve(self.plan, mission.digest(self.plan))
            project.report("keep", "The invoice retention work is in progress.")
        self.database = self.root / ".eye/watch.sqlite"
        entries = [
            dict(session="s1", event="PostToolUse", agent="parent",
                 data=dict(file_path="keep.txt", tool_response="invoice reservation kept")),
            dict(session="s1", event="UserPromptSubmit", agent="parent",
                 data=dict(prompt="private conversation about reservations")),
            dict(session="s1", event="PostToolUse", agent="parent",
                 data=dict(file_path="keep.txt", tool_response="second edit to the invoice")),
            dict(session="s1", event="PostToolUse", agent="parent",
                 data=dict(file_path="other.txt", tool_response="unrelated reservation note")),
        ]
        for event in entries:
            watch_feed.record(self.database, event, None)

    def test_index_uses_existing_ids_and_respects_conversation_consent(self):
        records = project_reopen.build(self.root, self.database)
        ids = [row["id"] for row in records]
        self.assertIn("mission:1", ids)
        self.assertIn("watch:1", ids)
        self.assertNotIn("watch:2", ids)
        with_conv = project_reopen.build(self.root, self.database, include_conversation=True)
        self.assertIn("watch:2", [row["id"] for row in with_conv])
        self.assertEqual(records, project_reopen.build(self.root, self.database))

    def test_explicit_sources_come_first_and_missing_ones_are_reported(self):
        records = project_reopen.build(self.root, self.database)
        result = project_reopen.select(records, explicit=["watch:4", "mission:999"])
        self.assertEqual(result["selected"][0]["id"], "watch:4")
        self.assertEqual(result["explicit_missing"], ["mission:999"])

    def test_lexical_hits_open_neighbours_and_path_aliases(self):
        records = project_reopen.build(self.root, self.database)
        hit = project_reopen.select(records, "reservation", rows=4)
        ids = [row["id"] for row in hit["selected"]]
        self.assertIn("watch:1", ids)
        self.assertIn("watch:3", ids)
        # watch:2 is the neighbouring conversation row, but it is not permitted.
        self.assertNotIn("watch:2", ids)
        alias = project_reopen.select(records, explicit=["watch:3"], rows=4)
        self.assertIn("watch:1", [row["id"] for row in alias["selected"]])

    def test_a_small_budget_reports_omissions_instead_of_pretending(self):
        records = project_reopen.build(self.root, self.database)
        tight = project_reopen.select(records, "invoice", budget=180)
        self.assertFalse(tight["complete"])
        self.assertTrue(tight["omitted"])
        self.assertLessEqual(tight["bytes"], 180)
        whole = project_reopen.select(records, "invoice", budget=100_000)
        self.assertTrue(whole["complete"])

    def test_audit_reports_omitted_spans_and_capture_gaps(self):
        watch_feed.record(self.database, dict(session="s1", event="CaptureGap", agent="parent", data={}), None)
        records = project_reopen.build(self.root, self.database)
        whole = project_reopen.audit(records, budget=100_000)
        self.assertTrue(whole["complete"])
        self.assertEqual(whole["capture_gaps"], ["watch:5"])
        partial = project_reopen.audit(records, budget=300)
        self.assertFalse(partial["complete"])
        self.assertTrue(partial["omitted"])
        self.assertTrue(partial["spans"])
        self.assertEqual(partial["capture_gaps"], ["watch:5"])

    def test_rename_aliases_link_the_old_and_new_path(self):
        rows = [
            dict(id="watch:20", source="watch", seq=20, event="PostToolUse", task="",
                 paths=["reports/old.py"], text="renamed reports/old.py to reports/new.py"),
            dict(id="watch:21", source="watch", seq=21, event="PostToolUse", task="",
                 paths=["reports/new.py"], text="edited the new report"),
        ]
        linked = project_reopen.link(rows)
        result = project_reopen.select(linked, explicit=["watch:20"], rows=5)
        self.assertIn("watch:21", [row["id"] for row in result["selected"]])

    def test_cross_journal_receipt_reference_links_both_records(self):
        rows = [
            dict(id="mission:5", source="mission", seq=5, event="report", task="keep",
                 paths=[], text="The original receipt is watch:30."),
            dict(id="watch:30", source="watch", seq=30, event="Stop", task="",
                 paths=[], text="owner receipt"),
        ]
        linked = project_reopen.link(rows)
        result = project_reopen.select(linked, explicit=["mission:5"], rows=5)
        self.assertEqual([row["id"] for row in result["selected"]], ["mission:5", "watch:30"])

    def test_rule_to_milestone_links_governed_paths_to_their_work(self):
        plan = dict(version=1, vision="Invoices", constraints=[], registry=book(KEEP),
                    milestones=[dict(milestone("keep", []), files=["src/a.py"])])
        rows = [
            dict(id="watch:30", source="watch", seq=30, event="PostToolUse", task="",
                 paths=["src/a.py"], text="edited the governed file"),
            dict(id="mission:7", source="mission", seq=7, event="verified", task="keep",
                 paths=[], text="independent check passed"),
        ]
        linked = project_reopen.link(rows, plan)
        result = project_reopen.select(linked, explicit=["watch:30"], rows=5)
        self.assertIn("mission:7", [row["id"] for row in result["selected"]])

    def test_filters_and_cross_journal_neighbours(self):
        rows = [
            dict(id="mission:1", source="mission", seq=1, at="2026-12-16T00:00:00+00:00",
                 session="", event="approval", task="", paths=[], text="approval"),
            dict(id="watch:1", source="watch", seq=1, at="2026-12-16T00:00:01+00:00",
                 session="s1", event="PostToolUse", task="", paths=["keep.txt"], text="keep edit"),
            dict(id="watch:2", source="watch", seq=2, at="2026-12-16T00:00:02+00:00",
                 session="s2", event="PostToolUse", task="", paths=["other.txt"], text="other edit"),
        ]
        crossed = project_reopen.select(rows, explicit=["mission:1"], rows=5)
        self.assertIn("watch:1", [row["id"] for row in crossed["selected"]])
        one_session = project_reopen.select(rows, explicit=["watch:1", "watch:2"], session="s1", rows=5)
        self.assertEqual(one_session["explicit_missing"], ["watch:2"])
        self.assertEqual([row["id"] for row in one_session["selected"]], ["watch:1"])
        scoped = project_reopen.select(rows, paths=["keep.txt"], rows=5)
        self.assertNotIn("watch:2", [row["id"] for row in scoped["selected"]])

    def test_packet_keeps_register_text_ahead_of_evidence(self):
        records = project_reopen.build(self.root, self.database)
        result = project_reopen.packet(self.plan, records, plan_hash=mission.digest(self.plan),
                                       query="invoice")
        self.assertIn("[REQ-1]", result["rules"])
        self.assertEqual(result["register"]["boundary"], 1)
        self.assertTrue(result["selected"])
        self.assertEqual(result["plan_hash"], mission.digest(self.plan))


if __name__ == "__main__":
    unittest.main()
