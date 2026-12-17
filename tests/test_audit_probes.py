"""Wrong outcomes reproduced by the 17 December audit, kept as regression tests."""
import json
from pathlib import Path
import tempfile
import time
import unittest

from eye import (mission, project_acceptance, project_app, project_assignments, project_files,
                 project_reopen, project_repair, project_review, project_watch, watch_capture, watch_feed)
from eye.llm_api import Reply
from tests.test_registry import KEEP, book, entry
from tools import natural_context, state_growth


GONE = entry("DEC-3", 2, "retention", "Retention no longer applies.", kind="rescission", supersedes=["REQ-1"])


def event(session, kind, **data):
    return watch_capture.make_event("claude-code", session, kind, data)


def write(session, path, **data):
    return event(session, "PostToolUse", tool_name="Write", tool_input=dict(file_path=path, content="x"),
                 tool_response=dict(success=True), **data)


class Base(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name) / "app"
        self.root.mkdir()
        project_files.git(self.root, "init", "-q")
        project_files.exclude_state(self.root)
        self.db = self.root / ".eye/watch.sqlite"

    def record(self, *events):
        watch_feed.record_many(self.db, [(item, None) for item in events])

    def approve(self, *entries, constraints=()):
        (self.root / "keep.txt").write_text("invoice")
        project_files.git(self.root, "add", "keep.txt")
        plan = dict(version=1, vision="Invoices", constraints=list(constraints), registry=book(*entries),
                    milestones=[dict(id="keep", owner="Team", title="Save", goal="Store locally", requires=[],
                                     files=["keep.txt"], checks=[],
                                     commands=[dict(argv=["grep", "-q", "invoice", "keep.txt"],
                                                    inputs=["keep.txt"])])])
        with mission.project(self.root, create=True) as project:
            project.approve(plan, mission.digest(plan))
            self.assertTrue(project.check("keep")[0])
        return plan


class RepairAuthority(Base):
    def open(self, rule, *entries, constraints=()):
        plan = self.approve(*(entries or (KEEP,)), constraints=constraints)
        guard = {"keep.txt": project_files.identity(project_files.snapshot(self.root, {})["keep.txt"])}
        row = dict(id="F-1", rule=rule, path="keep.txt", message="Check retention", quote="invoice",
                   evidence="working tree", revision=mission.digest(plan), guard=guard, events=[],
                   receipt=dict(candidate="c" * 64))
        (self.root / ".eye/supervision.json").write_text(json.dumps(dict(findings=[row])))
        project = self.enterContext(mission.project(self.root))
        return project, project_repair.request(project, "F-1")

    def test_an_entry_id_governs_like_its_rule(self):
        project, row = self.open("REQ-1")
        self.assertEqual((row["obligation"]["status"], row["obligation"]["rule"]), ("active", "retention"))
        self.assertIn(KEEP["text"], row["expected"])
        with self.assertRaisesRegex(ValueError, "No check"):
            project_repair.resolve(project, row["id"])

    def test_plan_obligations_stay_in_force(self):
        for rule, text in (("C1", "Keep exports local."), ("M:keep", "Store locally"), ("VISION", "Invoices")):
            with self.subTest(rule=rule):
                project, row = self.open(rule, constraints=["Keep exports local."])
                self.assertEqual(row["obligation"]["status"], "active")
                self.assertIn(text, row["expected"])
                with self.assertRaisesRegex(ValueError, "No check"):
                    project_repair.resolve(project, row["id"])
            self.doCleanups()
            self.setUp()

    def test_an_unknown_rule_needs_reconciliation_even_after_a_passing_check(self):
        project, row = self.open("REQ-404")
        project_repair.check(project, row["id"])
        (self.root / ".eye/supervision.json").write_text(json.dumps(dict(findings=[])))
        with self.assertRaisesRegex(ValueError, "[Rr]econcile"):
            project_repair.resolve(project, row["id"])

    def test_a_withdrawn_rule_closes_without_a_check(self):
        for rule in ("retention", "REQ-1", "DEC-3"):
            with self.subTest(rule=rule):
                project, row = self.open(rule, KEEP, GONE)
                self.assertEqual(row["obligation"]["status"], "rescinded")
                self.assertEqual(project_repair.resolve(project, row["id"])["state"], "resolved")
            self.doCleanups()
            self.setUp()

    def test_a_check_before_the_last_edit_cannot_close_a_repair(self):
        project, row = self.open("retention")
        self.assertTrue(project_repair.check(project, row["id"])["latest_check"]["passed"])
        (self.root / "keep.txt").write_text("gone")
        with self.assertRaisesRegex(ValueError, "[Rr]echeck"):
            project_repair.resolve(project, row["id"])

    def test_a_closed_repair_needs_a_recheck_after_the_files_change(self):
        project, row = self.open("retention")
        (self.root / "keep.txt").write_text("invoice kept")
        project_repair.check(project, row["id"])
        self.assertEqual(project_repair.resolve(project, row["id"])["state"], "resolved")
        (self.root / "keep.txt").write_text("invoice edited again")
        self.assertEqual(project_repair.status(project, row["id"])["state"], "recheck-needed")
        project_repair.check(project, row["id"])
        self.assertEqual(project_repair.resolve(project, row["id"])["state"], "resolved")


class AcceptanceCoherence(Base):
    def setUp(self):
        super().setUp()
        self.approve(KEEP)
        project_files.git(self.root, "-c", "user.name=T", "-c", "user.email=t@example.com",
                          "commit", "-qm", "base")
        with mission.project(self.root) as project:
            self.assertTrue(project.check("keep")[0])
        self.record(event("A", "SessionStart"))
        self.monitor = project_watch.Supervisor(self.root)
        self.monitor.scan(start_jobs=False)

    def refuse(self, reason):
        with self.assertRaisesRegex(ValueError, reason):
            project_acceptance.record(self.root, "accept")

    def test_a_coherent_clean_candidate_is_accepted(self):
        row = project_acceptance.record(self.root, "accept")
        self.assertFalse(row["override"])
        self.assertEqual(project_acceptance.check(self.root)["state"], "current")

    def test_an_edit_the_monitor_has_not_seen_blocks_acceptance(self):
        (self.root / "keep.txt").write_text("invoice v2")
        with mission.project(self.root) as project:
            self.assertTrue(project.check("keep")[0])
        self.refuse("monitor has not seen")
        row = project_acceptance.record(self.root, "accept", "Reviewed by hand", override=True)
        self.assertTrue(row["override"])

    def test_a_change_made_before_monitoring_needs_coverage(self):
        (self.root / "early.txt").write_text("already here")
        with mission.project(self.root) as project:
            self.assertTrue(project.check("keep")[0])
        (self.root / ".eye/supervision.json").unlink()
        project_watch.Supervisor(self.root).scan(start_jobs=False)
        self.refuse("no review coverage")

    def test_unprocessed_session_events_block_acceptance(self):
        self.record(event("A", "Stop"))
        self.refuse("session events")

    def test_a_stopped_monitor_blocks_acceptance(self):
        path = self.root / ".eye/status.json"
        status = json.loads(path.read_text())
        path.write_text(json.dumps(dict(status, health="Stopped")))
        self.refuse("monitor is not running")
        path.write_text(json.dumps(dict(status, heartbeat=time.time() - 60)))
        self.refuse("monitor is not running")

    def test_a_pending_handoff_review_blocks_acceptance(self):
        self.monitor.enqueue("review", self.monitor.revision, "handoff at hook 9", handoff=9)
        self.monitor.scan(start_jobs=False)
        self.refuse("pending review")


class ScopedSharing(Base):
    def build(self, *events, scope=("public/",), **options):
        self.record(*events)
        return project_reopen.build(self.root, scope=list(scope) if scope is not None else None, **options)

    def test_a_record_naming_a_private_path_is_withheld_with_a_reason(self):
        records = self.build(
            event("A", "PostToolUse", tool_name="Read", tool_input=dict(file_path="public/a"),
                  tool_response=dict(path="private/b", text="OUTSIDE_MARKER")),
            event("A", "PostToolUse", tool_name="Read", tool_input=dict(file_path=str(self.root / "public/c")),
                  tool_response=dict(text="allowed")))
        self.assertEqual([row["id"] for row in records], ["watch:2"])
        self.assertEqual(records[0]["paths"], ["public/c"])
        self.assertEqual([row["id"] for row in records.withheld], ["watch:1"])
        self.assertTrue(records.withheld[0]["reason"])
        self.assertNotIn("private/b", json.dumps(records.withheld))

    def test_no_private_text_reaches_any_audit_request(self):
        (self.root / "private").mkdir()
        (self.root / "private/notes.txt").write_text("secret")
        records = self.build(
            event("A", "PostToolUse", tool_name="Read", tool_input=dict(file_path="public/a"),
                  tool_response=dict(text="see private/notes.txt: OUTSIDE_MARKER")),
            event("A", "PostToolUse", tool_name="Bash", tool_input=dict(command="cat *"),
                  tool_response="OUTSIDE_MARKER"), include_conversation=True)
        plan = dict(version=1, vision="Sample", constraints=[], milestones=[])
        sent = []

        def client(messages, **kwargs):
            sent.append(json.dumps(messages))
            return Reply(text="not json" if len(sent) == 1 else '{"findings":[]}')

        project_review.audit(plan, mission.digest(plan), records, {}, client)
        self.assertEqual(len(sent), 2)
        self.assertNotIn("OUTSIDE_MARKER", "".join(sent))

    def test_mission_messages_follow_the_scope(self):
        self.approve(KEEP)
        with mission.project(self.root) as project:
            project.report("keep", "Copied keep.txt")
        self.assertIn("Copied keep.txt", json.dumps(project_reopen.build(self.root)))
        self.assertNotIn("Copied keep.txt", json.dumps(project_reopen.build(self.root, scope=["public/"])))

    def test_an_empty_scope_shares_nothing(self):
        self.assertEqual(list(self.build(write("A", "public/a"), scope=())), [])

    def test_study_file_list_follows_the_share_scope(self):
        (self.root / "private.txt").write_text("x")
        (self.root / "public").mkdir()
        (self.root / "public/a.txt").write_text("x")
        self.assertEqual(natural_context.files(self.root, ["public/"]), ["public/a.txt"])
        self.assertEqual(natural_context.files(self.root), [])

    def test_study_refuses_to_send_without_current_consent(self):
        for settings in (dict(remote=False, share=["public/"]), dict(remote=True, share=[])):
            (self.root / ".eye").mkdir(exist_ok=True)
            (self.root / ".eye/status.json").write_text(json.dumps(dict(settings=settings)))
            with self.assertRaisesRegex(ValueError, "remote review"):
                natural_context.send(self.root, [], self.root / "out")


class ReviewCoverage(Base):
    def test_a_late_eligible_record_is_found_past_the_row_limit(self):
        filler = event("A", "Stop", last_assistant_message="Routine")
        self.record(*[filler] * 50, write("A", "keep.txt"))
        records = project_reopen.build(self.root, scope=["keep.txt"], limit=20)
        result = project_reopen.select(records, explicit=["watch:51"])
        self.assertEqual([row["id"] for row in result["selected"]], ["watch:51"])
        self.assertTrue(result["complete"])

    def test_a_missing_or_unscanned_record_is_not_complete(self):
        self.record(*[write("A", "keep.txt") for _ in range(6)])
        records = project_reopen.build(self.root, scope=["keep.txt"], limit=3)
        self.assertTrue(records.partial)
        self.assertFalse(project_reopen.audit(records)["complete"])
        whole = project_reopen.build(self.root, scope=["keep.txt"])
        self.assertTrue(project_reopen.select(whole, explicit=["watch:1"])["complete"])
        self.assertFalse(project_reopen.select(whole, explicit=["watch:99"])["complete"])
        direct = project_reopen.build(self.root, scope=["keep.txt"], limit=3, explicit=["watch:6"])
        self.assertIn("watch:6", [row["id"] for row in direct])

    def review(self, budget, **files):
        for name, body in files.items():
            (self.root / f"{name}.txt").write_text(body)
        snapshot = project_files.snapshot(self.root, {})
        sent = []

        def client(messages, **kwargs):
            sent.append(json.loads(messages[1]["content"])["evidence"])
            return Reply(text='{"findings":[]}')

        plan = dict(version=1, vision="Sample", constraints=[], milestones=[])
        names = [f"{name}.txt" for name in files]
        return project_review.review(self.root, plan, snapshot, project_files.changes({}, snapshot),
                                     names, client, budget=budget), sent[0]

    def test_a_trimmed_file_counts_as_metadata_only(self):
        result, sent = self.review(600, long="x" * 4000)
        self.assertEqual({row["kind"] for row in sent}, {"observed change"})
        self.assertEqual((result.content, result.metadata_only), (set(), {"long.txt"}))

    def test_supplied_content_still_counts(self):
        result, _ = self.review(32_000, short="hello")
        self.assertEqual(result.content, {"short.txt"})

    def test_evidence_ids_stay_unique_after_trimming(self):
        evidence = project_review.Evidence(self.root, {}, [], {})
        evidence.add("a", "one", "working tree")
        evidence.add("b", "two", "working tree")
        evidence.items.pop("E1")
        self.assertEqual(evidence.add("c", "three", "working tree")["id"], "E3")


class Handoffs(Base):
    def setUp(self):
        super().setUp()
        self.approve(KEEP)
        self.record(event("A", "SessionStart"), event("B", "SessionStart"))
        self.monitor = project_watch.Supervisor(self.root)
        self.monitor.scan(start_jobs=False)

    def scan(self, *events):
        self.record(*events)
        self.monitor.scan(start_jobs=False)
        return [(row["session"], sorted(row["paths"])) for row in self.monitor.handoffs]

    def test_another_session_stopping_first_does_not_take_the_write(self):
        (self.root / "keep.txt").write_text("invoice v2")
        self.assertEqual(self.scan(write("A", "keep.txt"), event("B", "Stop"), event("A", "Stop")),
                         [("A", ["keep.txt"])])

    def test_ownership_survives_a_poll_and_a_restart(self):
        (self.root / "keep.txt").write_text("invoice v2")
        self.assertEqual(self.scan(write("A", "keep.txt")), [])
        self.assertEqual(self.scan(event("B", "Stop")), [])
        self.monitor = project_watch.Supervisor(self.root)
        self.assertEqual(self.scan(event("A", "Stop")), [("A", ["keep.txt"])])

    def test_two_writers_of_one_file_each_hand_it_off(self):
        (self.root / "keep.txt").write_text("invoice v3")
        self.assertEqual(self.scan(write("A", "keep.txt"), write("B", "keep.txt"),
                                   event("A", "Stop"), event("B", "Stop")),
                         [("A", ["keep.txt"]), ("B", ["keep.txt"])])

    def test_an_unowned_change_is_not_guessed_while_two_sessions_are_open(self):
        (self.root / "keep.txt").write_text("edited outside")
        self.assertEqual(self.scan(event("A", "Stop")), [])
        self.assertIn("keep.txt", self.monitor.dirty)
        self.assertIn("keep.txt", self.monitor.pending)
        self.assertEqual(self.scan(event("B", "SessionEnd"), event("A", "Stop")), [("A", ["keep.txt"])])

    def test_a_crashed_session_does_not_keep_its_changes_forever(self):
        (self.root / "keep.txt").write_text("invoice v2")
        self.assertEqual(self.scan(dict(write("A", "keep.txt"), received_at=time.time() - 7200)), [])
        self.monitor.sessions["A"] = time.time() - 7200
        self.assertEqual(self.scan(event("B", "Stop")), [("B", ["keep.txt"])])
        self.assertNotIn("A", self.monitor.sessions)

    def test_an_older_saved_state_still_loads(self):
        self.monitor.persist()
        path = self.root / ".eye/supervision.json"
        saved = json.loads(path.read_text())
        path.write_text(json.dumps(dict(saved, dirty=["keep.txt"])))
        self.assertEqual(project_watch.Supervisor(self.root).dirty, {"keep.txt": []})


class StateGrowth(Base):
    def test_old_handoffs_move_to_an_archive_and_unfinished_work_stays(self):
        self.approve(KEEP)
        monitor = project_watch.Supervisor(self.root)
        monitor.scan(start_jobs=False)
        state_growth.fill(monitor, 2000)
        waiting = monitor.jobs[0]
        waiting["state"] = "pending"
        monitor.findings = [dict(id=f"F-{index}", guard={}, revision="r") for index in range(130)]
        monitor.trim()
        monitor.persist()
        self.assertLess(monitor.path.stat().st_size, 500_000)
        self.assertEqual(len(monitor.handoffs), project_watch.HANDOFFS_KEPT)
        self.assertIn(waiting, monitor.jobs)
        rows = [json.loads(line) for line in
                (self.root / ".eye/supervision-archive.jsonl").read_text().splitlines()]
        hooks = [row["record"]["hook"] for row in rows if row["kind"] == "handoff"]
        self.assertEqual(hooks + [row["hook"] for row in monitor.handoffs], list(range(1, 2001)))
        self.assertEqual(sum(row["kind"] == "finding" for row in rows), 10)
        again = project_watch.Supervisor(self.root)
        self.assertEqual(again.archived_last, monitor.archived_last)


class Ownership(Base):
    def test_setup_keeps_an_owner_plugin(self):
        target = self.root / ".opencode/plugins/divergence-eye.js"
        target.parent.mkdir(parents=True)
        target.write_text("// local customization")
        with self.assertRaisesRegex(ValueError, "Move .* out of the way"):
            project_app.opencode_setup(self.root)
        self.assertEqual(target.read_text(), "// local customization")

    def test_setup_keeps_a_tracked_plugin_but_upgrades_its_own(self):
        target = self.root / ".opencode/plugins/divergence-eye.js"
        source = (mission.ROOT / "plugins/opencode/divergence-eye.js").read_text()
        target.parent.mkdir(parents=True)
        older = source.splitlines()[0] + "\n// older version\n"
        target.write_text(older)
        project_app.opencode_setup(self.root)
        self.assertEqual(target.read_text(), source)
        target.write_text(older)
        project_files.git(self.root, "add", "-f", ".opencode")
        with self.assertRaisesRegex(ValueError, "tracked"):
            project_app.opencode_setup(self.root)
        self.assertEqual(target.read_text(), older)

    def lease(self, actor):
        return project_assignments.issue(self.root, actor.lower(), actor, ["keep.txt"], "save", revision="v1",
                                         joint=actor != "A")["id"]

    def test_each_member_needs_a_review_from_every_other_member(self):
        a, b, c = map(self.lease, "ABC")
        project_assignments.review(self.root, c, "A")
        project_assignments.review(self.root, c, "B")
        project_assignments.review(self.root, b, "C")
        self.assertEqual(project_assignments.coordinate(self.root)["pending_reviews"], {a: ["B", "C"], b: ["A"]})
        with self.assertRaisesRegex(ValueError, "B, C"):
            project_assignments.close(self.root, a, "completed", revision="v1", actor="A")
        project_assignments.close(self.root, c, "completed", revision="v1", actor="C")
        project_assignments.review(self.root, a, "B")
        with self.assertRaisesRegex(ValueError, "required from: C"):
            project_assignments.close(self.root, a, "completed", revision="v1", actor="A")
        project_assignments.review(self.root, a, "C")
        project_assignments.close(self.root, a, "completed", revision="v1", actor="A")


if __name__ == "__main__":
    unittest.main()
