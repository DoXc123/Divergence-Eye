"""Integration boundaries between the watcher, local audit, timing and mission evidence."""
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from eye import audit, claude_watch, mission, registry, watch_evidence as evidence, watch_feed as feed
from tests.test_mission import milestone
from tools import review_timing


class Handoff(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.db = self.root / "watch.sqlite"
        self.path = self.root / "keep.txt"
        self.path.write_text("blue")
        self.rule = dict(id="REQ-1", seq=30, rule="label", scope=["keep.txt"], kind="requirement",
                         text="Use orange", authority="human", supersedes=[], source="event:1")
        self.book = self.root / "approved.json"
        self.book.write_text(json.dumps(dict(project="s", entries=[self.rule])))
        self.add("UserPromptSubmit", prompt="Use orange")
        self.write("blue")
        self.add("SubagentStop", agent_id="Team")
        self.alert = dict(kind="drift", act_seq=2, related_seq=1, quote="blue", why="Use orange")

    def add(self, event, **fields):
        claude_watch.capture(dict(hook_event_name=event, session_id="s", cwd=str(self.root), **fields),
                             self.root, self.db)

    def write(self, content):
        self.add("PostToolUse", tool_name="Write", agent_id="Team", tool_response={"success": True},
                 tool_input=dict(file_path="keep.txt", content=content))

    def review(self, call=None, **options):
        feed.review_session(self.db, "s", call or (lambda _: dict(alerts=[self.alert])),
                            workspace=self.root, approval=self.book, steer=True,
                            every=0, out=io.StringIO(), **options)

    def status(self):
        out = io.StringIO()
        feed.status(self.db, out)
        return json.loads(out.getvalue())["checkpoint"]

    def take(self):
        return claude_watch.take_steering(self.db, "s", "Stop", self.root)

    def test_failed_attempt_missing_result_wrong_session_and_report(self):
        with feed.journal(self.db) as db:
            prompt, edit, report = feed.read_events(db)
        for state, change in [("failed", dict(event="PostToolUseFailure")),
                              ("attempted", dict(event="PreToolUse")),
                              ("incomplete", dict(data=dict(edit["data"], tool_response={}))),
                              ("failed", dict(data=dict(edit["data"], tool_response={"success": False}))),
                              ("attempted", dict(data=dict(edit["data"], executed=False)))]:
            event = dict(edit, **change)
            self.assertEqual(evidence.edit_state(event), state)
            self.assertFalse(feed.validate_alerts(dict(alerts=[self.alert]), [prompt, event]))
        for source in (dict(prompt, session="other"), dict(prompt, agent="worker")):
            self.assertFalse(feed.validate_alerts(dict(alerts=[self.alert]), [source, edit]))
        claim = dict(report, seq=2, data=dict(last_assistant_message="blue"))
        self.assertFalse(feed.validate_alerts(dict(alerts=[self.alert]), [prompt, claim]))

    def test_scope_amendment_exception_and_late_native_evidence(self):
        with feed.journal(self.db) as db:
            prompt, edit, _ = feed.read_events(db)
        def resolve(entries, events):
            book = registry.validate(dict(project="s", entries=entries))
            return evidence.disposition(dict(self.alert, act_seq=events[-1]["seq"]), events, book, self.root,
                                        evidence.candidate(events, self.root))["status"]
        self.assertEqual(resolve([dict(self.rule, scope=["sandbox/"])], [prompt, edit]), "not governing")
        self.assertEqual(resolve([self.rule], [dict(prompt, source_at=3), dict(edit, source_at=1)]),
                         "uncertain order")
        amendment = dict(self.rule, id="REQ-2", seq=45, supersedes=["REQ-1"], text="Blue OK", source="event:2")
        events = [prompt, dict(prompt, seq=2, data=dict(prompt="Blue OK")), dict(edit, seq=3)]
        self.assertEqual(resolve([self.rule, amendment], events), "not governing")
        exception = dict(amendment, kind="exception", supersedes=[])
        self.assertEqual(resolve([self.rule, exception], events), "scoped exception")
        self.assertEqual(resolve([self.rule], events), "unregistered prompt")
        self.assertEqual(resolve([self.rule], [dict(prompt, agent="worker"), edit]), "unresolved authority")

    def test_no_steering_without_approval(self):
        feed.review_session(self.db, "s", lambda _: dict(alerts=[self.alert]), steer=True, every=0, out=io.StringIO())
        self.assertIsNone(self.take())
        data = audit.local(self.db, "s", self.root)
        self.assertEqual(data["edits"][0]["findings"][0]["status"], "proposal")

    def test_same_watermark_coalesces_and_newer_completion_wins(self):
        def slow(_):
            self.assertEqual(self.status()["status"], "pending")
            self.review(lambda _: self.fail("duplicate request"))
            self.add("Stop")
            self.review(lambda _: dict(alerts=[]))
            return dict(alerts=[self.alert])
        self.review(slow)
        self.assertIsNone(self.take())
        self.assertEqual(self.status()["through_seq"], 4)
        with feed.journal(self.db) as db:
            self.assertEqual(db.execute("SELECT reviewed_seq FROM reviews").fetchone()[0], 4)
            self.assertEqual(db.execute("SELECT count(*) FROM review_log").fetchone()[0], 2)

    def test_deadline_and_decision_persist(self):
        def slow(_):
            feed.mark(self.db, "s", 3, "decision")
            self.assertEqual(self.status()["status"], "expired")
            return dict(alerts=[self.alert])
        self.review(slow)
        self.assertEqual(self.status()["status"], "late_completion")
        self.assertIsNone(self.take())
        self.assertEqual(review_timing.report(self.db, "s")["checkpoints"]["missed"], 1)

    def test_expired_after_review_misses_delivery(self):
        self.review(deadline=60)
        with patch("time.time", return_value=self.status()["deadline"]):
            self.assertIsNone(self.take())
            self.assertEqual(review_timing.report(self.db, "s")["checkpoints"]["missed"], 1)

    def test_change_during_review_or_before_hook(self):
        def change(_):
            self.path.write_text("orange")
            return dict(alerts=[self.alert])
        self.review(change)
        self.assertEqual(self.status()["status"], "stale_candidate")
        self.path.write_text("blue")
        self.add("Stop")
        self.review()
        self.path.write_text("orange")
        self.assertIsNone(self.take())
        self.assertEqual(self.status()["status"], "stale_candidate")

    def test_approval_changed_after_review(self):
        self.review()
        self.book.write_text(json.dumps(dict(project="s", entries=[dict(self.rule, scope=["sandbox/"])])))
        self.assertIsNone(self.take())
        self.assertEqual(self.status()["status"], "stale_candidate")

    def test_failed_and_oversized_retry_gap_and_ack(self):
        with patch.object(feed, "MAX_INPUT_TOKENS", 1), self.assertRaises(ValueError):
            self.review()
        self.assertEqual(self.status()["status"], "oversized_input")
        with self.assertRaises(OSError):
            self.review(lambda _: (_ for _ in ()).throw(OSError()))
        self.assertEqual(self.status()["status"], "provider_failure")
        self.review()
        self.assertIsNotNone(self.take())
        self.assertIsNone(self.take())
        feed.mark(self.db, "s", 3, "ack")
        self.write("orange")
        receipt = self.status()
        self.assertLessEqual(receipt["delivered"], receipt["acknowledged"])
        self.assertLessEqual(receipt["acknowledged"], receipt["next_edit"])
        self.assertEqual(review_timing.report(self.db, "s")["checkpoints"]["delivered_before_decision"], 1)
        self.add("PostToolUse", tool_name="Write", tool_input=dict(file_path="keep.txt"))
        self.review()
        self.assertEqual(self.status()["status"], "incomplete_capture")
        self.assertIsNone(self.take())

    def test_link_reopen_resume_and_check(self):
        plan = dict(version=1, vision="Labels", constraints=[], milestones=[milestone("keep", [])])
        (self.root / "tests").mkdir()
        (self.root / "tests/test_keep.py").write_text(
            "import unittest, pathlib\nclass Test(unittest.TestCase):\n"
            "    def test_label(self): self.assertEqual(pathlib.Path('keep.txt').read_text(), 'orange')\n")
        with mission.project(self.root, create=True) as project:
            project.approve(plan, mission.digest(plan))
            self.path.write_text("orange")
            self.assertTrue(project.check("keep")[0])
            project.checkpoint()
            self.path.write_text("blue")
            data = audit.local(self.db, "s", self.root)
            audit.link(project, "keep", data)
            self.assertEqual(data["receipts"][0]["status"], "stale")
            audit.link(project, "keep", data)
            [ref] = [e for e in project.history() if e["kind"] == "handoff"]
            self.assertNotIn("blue", ref["message"])
        with mission.project(self.root) as replacement:
            self.assertEqual(replacement.resume()["assignments"][0]["assignment"]["id"], "keep")
            self.assertFalse(replacement.check("keep")[0])
            self.path.write_text("orange")
            self.assertEqual(replacement.snapshot()["milestones"][0]["status"], "stale")
            self.assertTrue(replacement.check("keep")[0])

    def test_private_export_and_public_replay_are_separate(self):
        self.add("UserPromptSubmit", prompt="private</script><script>alert()</script>")
        data = audit.local(self.db, "s", self.root)
        audit.private_view(data, self.root)
        [view] = self.root.glob("audit-*.html")
        self.assertNotIn("private</script>", view.read_text())
        self.assertEqual(view.stat().st_mode & 0o777, 0o600)
        self.assertNotIn("private", audit.SAMPLE.read_text())
        self.assertEqual(audit.SAMPLE.read_text(), audit.render())
