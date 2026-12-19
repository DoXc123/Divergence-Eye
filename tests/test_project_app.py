import argparse
from contextlib import nullcontext, redirect_stdout
from http.client import IncompleteRead
import io
import json
import os
from pathlib import Path
import shlex
from subprocess import CompletedProcess
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
from urllib.error import URLError

from eye import (claude_watch, mission, mission_control, project_advice, project_app, project_board, project_checks,
                 project_files, project_history, project_live, project_measure, project_planner, project_review, project_settings,
                 project_repair, project_watch, watch_feed)
from eye.llm_api import Reply, ToolCall, Usage
from tests import outside


class ProjectAppTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = project_files.workspace(Path(temporary.name) / "app", init=True)
        self.folder = self.root / ".eye"
        self.path = self.root / "main.js"
        self.path.write_text("export const region = 'local';\n", encoding="utf-8")
        project_files.git(self.root, "add", "main.js")
        self.plan = dict(version=1, vision="Export records locally", constraints=["Keep exports in region local."],
                         milestones=[dict(id="export", title="Export", owner="developer",
                                          goal="Export to the local region", requires=[], files=["main.js"], checks=[],
                                          commands=[dict(argv=["true"], inputs=["main.js"])])],
                         policy=dict(check_hashes={}, pause_tasks=[], review_microusd=1_000_000))
        with mission.project(self.root, create=True) as project:
            project.approve(self.plan, mission.digest(self.plan))

    def test_git_index_shell_changes_deletions_and_ignored_files(self):
        project_files.exclude_state(self.root)
        project_files.git(self.root, "check-ignore", "-q", "--", ".eye/mission.sqlite")
        before = project_files.snapshot(self.root, {})
        self.path.write_text("export const region = 'foreign';\n", encoding="utf-8")
        project_files.git(self.root, "add", "main.js")
        self.path.write_text("export const region = 'local';\n", encoding="utf-8")
        (self.root / ".gitignore").write_text("*.tmp\n", encoding="utf-8")
        (self.root / "ignore.tmp").touch()
        (self.root / "new.js").touch()
        (self.root / "__pycache__").mkdir()
        (self.root / "__pycache__" / "main.cpython-312.pyc").touch()
        link = self.root / "link"
        link.symlink_to(self.path)
        after = project_files.snapshot(self.root, before)
        changes = project_files.changes(before, after)
        self.assertEqual(changes["main.js"]["before"]["work"], changes["main.js"]["after"]["work"])
        self.assertNotEqual(changes["main.js"]["before"]["index"], changes["main.js"]["after"]["index"])
        self.assertNotIn(".eye", after)
        self.assertNotIn("ignore.tmp", after)
        self.assertIn("new.js", after)
        self.assertNotIn("__pycache__/main.cpython-312.pyc", after, "untracked caches are not project changes")
        self.assertIsNone(project_files.text(self.root, "link", after["link"]))
        self.path.unlink()
        self.assertEqual(project_files.snapshot(self.root, after)["main.js"]["kind"], "missing")

    def test_monitoring_only_names_no_client_and_says_what_still_runs(self):
        self.assertIsNone(project_app.engine_label(argparse.Namespace(monitor_only=True, client="claude-code")))
        self.assertEqual(project_app.engine_label(argparse.Namespace(monitor_only=False, client="codex")), "codex")
        text = project_app.banner(self.root, {"client": None})
        self.assertIn("no coding client", text)
        self.assertIn("Local monitoring and approved checks still run", text)
        self.assertNotIn("no coding client", project_app.banner(self.root, {"client": "codex"}))
        monitor = project_watch.Supervisor(self.root)
        monitor.scan()
        self.assertIsNone(monitor.latest["client"])
        self.assertEqual(monitor.latest["capture"], "Local file monitoring only")
        attached = project_watch.Supervisor(self.root, engine="codex")
        attached.scan()
        self.assertEqual(attached.latest["capture"], "No client hooks captured this run")

    def test_monitor_reopens_verification_for_shell_edit_and_toggles_measurement(self):
        with mission.project(self.root) as project:
            self.assertTrue(project.check("export")[0])
        monitor = project_watch.Supervisor(self.root, protected=["main.js"])
        monitor.scan()
        log = self.folder / "measurements.jsonl"
        self.assertFalse(log.exists())
        project_measure.set_enabled(self.folder, True)
        self.path.write_text("export const region = 'foreign';\n", encoding="utf-8")
        monitor.scan()
        self.assertEqual(monitor.latest["milestones"][0]["status"], "stale")
        self.assertEqual(monitor.latest["findings"][0]["status"], "Active")
        self.assertEqual(monitor.latest["changes"][0]["events"], [])
        recorded = log.read_text(encoding="utf-8")
        metric = json.loads(recorded)
        self.assertEqual(metric["kind"], "observation")
        self.assertEqual(metric["hook_correlated"], 0)
        self.assertNotIn("foreign", recorded)
        project_measure.set_enabled(self.folder, False)
        self.path.write_text("export const region = 'local';\n", encoding="utf-8")
        monitor.scan()
        self.assertEqual(log.read_text(encoding="utf-8"), recorded)
        self.assertEqual(monitor.latest["findings"][0]["status"], "Active")

    def test_a_review_that_never_gets_an_answer_stops_and_lets_the_others_through(self):
        with mission.project(self.root) as project:
            plan = project.plan()
            plan["policy"]["review_microusd"] = 1_000_000
            plan["version"] += 1
            project.approve(plan, mission.digest(plan))
        sent = []

        def client(messages, **options):
            text = messages[-1]["content"]
            sent.append([name for name in ("stuck.js", "fine.js") if name in text])
            if "stuck.js" in text:
                raise TimeoutError("Savant request exceeded 120 seconds")
            return Reply(text='{"findings":[]}')

        monitor = project_watch.Supervisor(self.root, allowed=["*"], client=client)
        monitor.scan()

        def rounds(count):
            for _ in range(count):
                monitor.retry_after = 0
                monitor.scan()
                for _ in range(200):
                    if monitor.flight is None or not monitor.messages.empty():
                        break
                    time.sleep(0.01)
            monitor.scan()

        for name in ("stuck.js", "fine.js"):
            (self.root / name).write_text("let a = 1;\n", encoding="utf-8")
        rounds(10)
        self.assertEqual(sum("stuck.js" in names for names in sent), project_watch.REVIEW_TIMEOUTS)
        self.assertEqual(monitor.latest["coverage"]["fine.js"]["outcome"], "content reviewed")
        self.assertEqual(monitor.latest["coverage"]["stuck.js"]["outcome"], "skipped")
        self.assertIn("did not answer", monitor.latest["coverage"]["stuck.js"]["reason"])
        # A new version of the file is a new request.
        (self.root / "stuck.js").write_text("let a = 2;\n", encoding="utf-8")
        rounds(1)
        self.assertEqual(sum("stuck.js" in names for names in sent), project_watch.REVIEW_TIMEOUTS + 1)

    def test_git_cleanup_leaves_the_project_records_alone(self):
        project_files.exclude_state(self.root)
        project_files.exclude_state(self.root)
        who = ["-c", "user.name=T", "-c", "user.email=t@example.invalid"]
        project_files.git(self.root, "add", ".")
        project_files.git(self.root, *who, "commit", "-qm", "Start")
        for command in (["clean", "-fdxq"], [*who, "stash", "-aq"]):
            (self.root / "scratch.txt").write_text("x\n", encoding="utf-8")
            project_files.git(self.root, *command)
            self.assertFalse((self.root / "scratch.txt").exists())
            with mission.project(self.root) as project:
                self.assertEqual(project.plan()["vision"], self.plan["vision"])
        self.assertNotIn(b".eye", project_files.git(self.root, "status", "--porcelain").stdout)

    def test_protected_files_that_git_ignores_are_reported_and_never_reviewed(self):
        (self.root / ".gitignore").write_text("private/\n.env\n", encoding="utf-8")
        (self.root / "private").mkdir()
        (self.root / "private/a.json").write_text("1\n", encoding="utf-8")
        (self.root / "private/b.json").write_text("1\n", encoding="utf-8")
        protected = [".env", "private/a.json"]
        monitor = project_watch.Supervisor(self.root, protected=protected, allowed=["*"])
        monitor.scan()
        self.assertEqual(monitor.latest["findings"], [])
        (self.root / ".env").write_text("KEY=1\n", encoding="utf-8")
        for name in ("a", "b"):
            (self.root / f"private/{name}.json").write_text("22\n", encoding="utf-8")
        monitor.scan()
        self.assertEqual({(row["path"], row["message"], row["status"]) for row in monitor.latest["findings"]},
                         {(".env", "Added", "Active"), ("private/a.json", "Changed", "Active")})
        self.assertFalse({".env", "private/a.json"} & set(monitor.pending))
        # A relaunch compares with the saved state, so a write in between is still reported.
        (self.root / ".env").unlink()
        again = project_watch.Supervisor(self.root, protected=protected, allowed=["*"])
        again.scan()
        self.assertEqual({row["message"] for row in again.latest["findings"]
                          if row["path"] == ".env" and row["status"] == "Active"}, {"Removed or now ignored"})

    def test_model_review_reads_only_scoped_files_and_requires_a_real_quote(self):
        before = project_files.snapshot(self.root, {})
        (self.root / "config.js").write_text("const endpoint = 'elsewhere';\n", encoding="utf-8")
        (self.root / ".env").write_text("TOP_SECRET=never-send\n", encoding="utf-8")
        self.path.write_text("export const region = 'foreign';\n", encoding="utf-8")
        after = project_files.snapshot(self.root, before)
        changed = project_files.changes(before, after)
        rounds = []

        def fake(messages, **opts):
            encoded = json.dumps(messages)
            self.assertNotIn("never-send", encoded)
            self.assertNotIn('"path":".env"', encoded)
            rounds.append(len(messages))
            if len(rounds) == 1:
                self.assertIn("Keep exports in region local.", encoded)
                self.assertIn("region = 'foreign'", encoded)
                number = opts["reserve"](b"fixture", 100)
                opts["settle"](number, Usage(in_tok=150, out_tok=65), 0.1)
                return Reply(text="", tool_calls=(
                    ToolCall("read", "read_file", '{"path":"config.js"}'),
                    ToolCall("secret", "read_file", '{"path":".env"}'),
                ), finish="tool_calls")
            self.assertIn("Path unavailable", encoded)
            item = json.loads(messages[-2]["content"])
            self.assertEqual(item["path"], "config.js")
            return Reply(text=json.dumps(dict(findings=[
                dict(rule="C1", evidence=item["id"], quote="elsewhere", message="External endpoint."),
                dict(rule="C1", evidence=item["id"], quote="invented", message="Made up."),
            ])), finish="stop")

        result = project_review.review(self.root, self.plan, after, changed, ["*"], fake)
        self.assertEqual([finding["path"] for finding in result.findings], ["config.js"])
        self.assertEqual(result.content, {"config.js", "main.js"})
        self.assertEqual(result.metadata_only, set())

    def test_workspace_review_finishes_without_tools_after_an_oversized_tool_round(self):
        before = project_files.snapshot(self.root, {})
        self.path.write_text("export const region = 'foreign';\n", encoding="utf-8")
        after = project_files.snapshot(self.root, before)
        changed = project_files.changes(before, after)
        calls = []

        def fake(messages, **options):
            calls.append(options)
            if len(calls) == 1:
                return Reply(text="", tool_calls=tuple(
                    ToolCall(str(index), "read_file", '{"path":"main.js"}') for index in range(5)))
            self.assertIsNone(options["tools"])
            if len(calls) == 3:
                self.assertEqual(options["response_format"], project_review.VERDICT_FORMAT)
                raise ValueError("No answer, so the finding stays")
            self.assertEqual(options["response_format"], project_review.FINDING_FORMAT)
            packet = json.loads(messages[1]["content"])
            source = next(item for item in packet["evidence"] if item["kind"] == "working tree")
            return Reply(text=json.dumps(dict(findings=[
                dict(rule="C1", evidence=source["id"], quote="foreign", message="Exports use the foreign region."),
            ])))

        fake.supports_response_format = True
        outcome = project_review.review(self.root, self.plan, after, changed, ["main.js"], fake)
        self.assertEqual([item["path"] for item in outcome.findings], ["main.js"])
        self.assertEqual((len(calls), outcome.withdrawn), (3, []))

    def test_a_second_look_withdraws_only_what_it_answers_clearly(self):
        before = project_files.snapshot(self.root, {})
        self.path.write_text("export const region = 'foreign';\n", encoding="utf-8")
        after = project_files.snapshot(self.root, before)
        changed = project_files.changes(before, after)
        for verdict, kept in (("breaks", 1), ("follows", 0), ("unproven", 0), ("other", 1), (None, 1)):
            def fake(messages, **options):
                packet = json.loads(messages[1]["content"])
                if options.get("response_format") == project_review.VERDICT_FORMAT:
                    self.assertEqual(packet["claims"][0]["rule"], "C1")
                    self.assertIn("foreign", packet["code"][0]["text"])
                    self.assertIn("C1", packet["approved_obligations"])
                    rows = [dict(claim=1, does="Exports foreign.", case="", verdict=verdict)] if verdict else []
                    return Reply(text=json.dumps(dict(verdicts=rows)))
                source = next(item for item in packet["evidence"] if item["kind"] == "working tree")
                return Reply(text=json.dumps(dict(findings=[
                    dict(rule="C1", evidence=source["id"], quote="foreign", message="Wrong region.")])))

            fake.supports_response_format = True
            result = project_review.review(self.root, self.plan, after, changed, ["main.js"], fake)
            self.assertEqual((len(result.findings), len(result.withdrawn)), (kept, 1 - kept), verdict)
            if not kept:
                self.assertEqual(result.withdrawn[0]["reason"], "Exports foreign.")

    def test_review_stales_if_repository_changes_during_request(self):
        monitor = project_watch.Supervisor(self.root, allowed=["*"])
        monitor.scan()
        self.path.write_text("export const region = 'foreign';\n", encoding="utf-8")
        monitor.scan()
        key = mission.digest(self.plan)
        job = monitor.enqueue("review", key, "workspace changes")
        monitor.flight = (job, monitor.files, {"main.js": {"after": None}}, 0)
        monitor.messages.put((True, project_review.ReviewResult(
            [dict(path="main.js", rule="C1", message="Wrong region")], {"main.js"}, set())))
        self.path.write_text("export const region = 'local';\n", encoding="utf-8")
        monitor.scan()
        self.assertIn("became stale", monitor.latest["review"])
        self.assertEqual(monitor.latest["findings"], [])

    def test_registry_review_escalates_to_reopened_sources(self):
        from tests.test_registry import KEEP, book

        scoped = dict(KEEP, scope=["tests/"])
        plan = dict(self.plan, version=2, registry=book(scoped))
        with mission.project(self.root) as project:
            project.approve(plan, mission.digest(plan))
        seen = {}

        def fake(messages, **options):
            seen.update(json.loads(messages[-1]["content"]))
            return Reply(text='{"findings":[]}')

        monitor = project_watch.Supervisor(self.root, allowed=["*"], client=fake)
        monitor.scan()
        watch_feed.record(self.folder / "watch.sqlite",
                          dict(session="s1", event="PostToolUse", agent="parent",
                               data=dict(file_path="main.js",
                                         tool_response="region evidence for reopened review")), None)
        self.path.write_text("export const region = 'foreign';\n", encoding="utf-8")
        monitor.scan()
        result = monitor.messages.get(timeout=5)
        monitor.messages.put(result)
        monitor.scan()
        conversation = seen.get("conversation") or []
        self.assertTrue(any(row["id"].startswith(("watch:", "mission:")) for row in conversation))
        job = next(item for item in monitor.jobs if item["kind"] == "review")
        self.assertTrue(job["conversation"]["reopened"]["supplied"])
        contract = job["contract"]
        self.assertEqual((contract["mode"], contract["plan"], contract["registry_boundary"]),
                         ("register+reopen", mission.digest(plan), 1))
        self.assertEqual(contract["watermark"], monitor.cursor)
        self.assertEqual(contract["scope"], ["*"])
        self.assertTrue(contract["request"])
        self.assertIsInstance(contract["rules"], list)
        self.assertTrue(contract["sources"])
        self.assertIsNotNone(contract["candidate"])

    def test_incomplete_reopened_evidence_queues_an_audit(self):
        from tests.test_registry import KEEP, book

        scoped = dict(KEEP, scope=["tests/"])
        plan = dict(self.plan, version=2, registry=book(scoped))
        with mission.project(self.root) as project:
            project.approve(plan, mission.digest(plan))

        def fake(messages, **options):
            return Reply(text='{"findings":[]}')

        monitor = project_watch.Supervisor(self.root, allowed=["*"], client=fake)
        monitor.scan()
        self.path.write_text("export const region = 'foreign';\n", encoding="utf-8")
        partial = dict(selected=[dict(id="watch:99", source="watch", seq=99, event="PostToolUse",
                                     task="", paths=["main.js"], text="reopened evidence")],
                       omitted=["watch:100"], explicit_missing=[], partial=False, complete=False,
                       spans=[], capture_gaps=[])
        with patch.object(project_watch.project_reopen, "select", return_value=partial):
            monitor.scan()
            result = monitor.messages.get(timeout=5)
            monitor.messages.put(result)
            monitor.scan()
        audits = [job for job in monitor.jobs if job["kind"] == "audit"
                  and job["reason"] == "incomplete reopened evidence"]
        self.assertEqual(len(audits), 1)

    def test_stale_review_is_kept_as_history_and_a_fresh_one_is_queued(self):
        monitor = project_watch.Supervisor(self.root, allowed=["*"])
        monitor.scan()
        key = mission.digest(self.plan)
        job = monitor.enqueue("review", key, "workspace changes")
        monitor.flight = (job, monitor.files, {"main.js": {"after": None}}, 0)
        monitor.messages.put((True, project_review.ReviewResult(
            [dict(path="main.js", rule="C1", message="Old region finding")], {"main.js"}, set())))
        with mission.project(self.root) as project:
            revised = dict(self.plan, version=2)
            project.approve(revised, mission.digest(revised))
        monitor.scan()
        self.assertEqual(job["historical"]["findings"][0]["message"], "Old region finding")
        self.assertEqual(job["historical"]["revision"], key)
        self.assertEqual(monitor.latest["findings"], [])
        fresh = [item for item in monitor.jobs if item["kind"] == "review"
                 and item["revision"] == mission.digest(revised) and item["state"] == "pending"]
        self.assertEqual(len(fresh), 1)

    def test_publishes_review_navigable_to_a_git_edit_and_records_latency(self):
        project_measure.set_enabled(self.folder, True)

        def fake(messages, **opts):
            packet = json.loads(messages[-1]["content"])
            evidence = next(item for item in packet["evidence"] if item["kind"] == "working tree")
            return Reply(text=json.dumps(dict(findings=[
                dict(rule="C1", evidence=evidence["id"], quote="'foreign'", message="Changed the region."),
            ])))

        monitor = project_watch.Supervisor(self.root, allowed=["main.js"], client=fake)
        monitor.scan()
        self.path.write_text("export const region = 'foreign';\n", encoding="utf-8")
        monitor.scan()
        result = monitor.messages.get(timeout=5)
        monitor.messages.put(result)
        monitor.scan()
        self.assertEqual(monitor.latest["findings"][0]["path"], "main.js")
        self.assertEqual(monitor.latest["findings"][0]["status"], "Active")
        self.assertEqual(monitor.pending, {})
        records = [json.loads(line) for line in (self.folder / "measurements.jsonl").read_text().splitlines()]
        review = next(row for row in records if row["kind"] == "review")
        self.assertEqual(review["outcome"], "published")
        self.assertGreaterEqual(review["oldest_change_to_finding_s"], 0)
        (self.root / "unrelated.js").write_text("export const other = 1;\n", encoding="utf-8")
        monitor.scan()
        self.assertEqual(monitor.latest["findings"][0]["status"], "Active")

    def test_opted_in_review_cites_only_conversation_linked_to_the_candidate(self):
        database = self.folder / "watch.sqlite"
        watch_feed.record(database, dict(session="target", event="UserPromptSubmit", agent="parent",
                                         data={"prompt": "The original workflow only exports locally."}), None)
        watch_feed.record(database, dict(session="other", event="UserPromptSubmit", agent="parent",
                                         data={"prompt": "Exclude this unrelated session."}), None)

        def fake(messages, **opts):
            packet = json.loads(messages[-1]["content"])
            self.assertEqual([row["id"] for row in packet["conversation"]], ["H1"])
            evidence = next(row for row in packet["evidence"] if row["kind"] == "working tree")
            return Reply(text=json.dumps(dict(findings=[
                dict(rule="C1", evidence=evidence["id"], quote="'foreign'", message="Changed the export region.",
                     history=[dict(id="H1", quote="only exports locally")]),
                dict(rule="C1", evidence=evidence["id"], quote="'foreign'", message="Unsupported finding.",
                     history=[dict(id="H2", quote="Exclude this unrelated session")]),
            ])))

        monitor = project_watch.Supervisor(self.root, allowed=["main.js"], client=fake, review_history=True)
        monitor.scan()
        self.path.write_text("export const region = 'foreign';\n", encoding="utf-8")
        watch_feed.record(database, dict(session="target", event="PostToolUse", agent="parent",
                                         data=dict(tool_name="Write", tool_input=dict(file_path=str(self.path)),
                                                   tool_response=dict(success=True))), None)
        monitor.scan()
        result = monitor.messages.get(timeout=5)
        self.assertTrue(result[0], result[1])
        monitor.messages.put(result)
        monitor.scan()
        [finding] = monitor.latest["findings"]
        self.assertEqual(finding["history"], [dict(id="H1", quote="only exports locally")])
        self.assertEqual(finding["receipt"]["through"], 3)
        self.assertEqual(finding["receipt"]["candidate"], monitor.latest["jobs"][-1]["candidate"])
        self.assertEqual(monitor.latest["jobs"][-1]["conversation"]["supplied"], ["H1"])
        self.assertEqual(monitor.latest["jobs"][-1]["conversation"]["mode"], "retrieval")
        project_watch.save_json(monitor.request_path, dict(id="deeper-review"))
        monitor.scan()
        deeper = monitor.messages.get(timeout=5)
        self.assertTrue(deeper[0], deeper[1])
        monitor.messages.put(deeper)
        monitor.scan()
        self.assertEqual(monitor.latest["jobs"][-1]["conversation"]["mode"], "history")
        watch_feed.record(database, dict(session="target", event="UserPromptSubmit", agent="parent",
                                         data={"prompt": "A later decision is outside the checkpoint."}), None)
        prior = project_history.snapshot(database, 3, {"main.js": {"events": [{"session": "target", "id": 3}]}})
        self.assertEqual([row["id"] for row in prior], ["H1"])
        monitor.close()

    def test_review_waits_for_matching_edit_completion_when_snapshot_arrives_first(self):
        database = self.folder / "watch.sqlite"
        def capture(event, **data):
            watch_feed.record(database, dict(session="target", event=event, agent="parent",
                                             received_at=time.time(), data=data), None)

        capture("UserPromptSubmit", prompt="The export region must stay local.")
        edit = dict(tool_name="Edit", tool_use_id="write-1", tool_input=dict(file_path=str(self.path)))
        def review(messages, **opts):
            packet = json.loads(messages[-1]["content"])
            self.assertEqual([row["id"] for row in packet["conversation"]], ["H1"])
            return Reply(text='{"findings":[]}')

        monitor = project_watch.Supervisor(self.root, allowed=["main.js"], client=review, review_history=True)
        monitor.scan()
        capture("PreToolUse", **edit)
        self.path.write_text("export const region = 'foreign';\n", encoding="utf-8")
        monitor.scan()
        self.assertIsNone(monitor.flight)
        self.assertEqual(monitor.pending["main.js"]["events"], [])
        capture("PostToolUse", **edit, tool_response={"success": True})
        monitor.scan()
        event = monitor.pending["main.js"]["events"][0]
        self.assertEqual(event["id"], 3)
        result = monitor.messages.get(timeout=5)
        self.assertTrue(result[0], result[1])
        monitor.messages.put(result)
        monitor.scan()
        self.assertEqual(monitor.latest["jobs"][-1]["capture_through"], 3)

    def test_savant_rechecks_unstructured_findings_with_a_json_schema(self):
        before = project_files.snapshot(self.root, {})
        self.path.write_text("export const region = 'foreign';\n", encoding="utf-8")
        after = project_files.snapshot(self.root, before)
        changed = project_files.changes(before, after)
        with patch.object(project_review.Savant, "__call__", side_effect=[
                Reply(text="The edit needs follow-up."), Reply(text='{"findings":[]}')]) as ask:
            result = project_review.review(self.root, self.plan, after, changed, ["main.js"], project_review.Savant("test"))
        self.assertEqual(result.content, {"main.js"})
        self.assertIsNone(ask.call_args_list[-1].kwargs["tools"])
        self.assertEqual(ask.call_args_list[-1].kwargs["response_format"], project_review.FINDING_FORMAT)

    def test_adaptive_interview_resume_and_independent_critique(self):
        folder = self.folder / "planning"
        folder.mkdir()
        replies = iter([
            Reply(text='{"question":"How long must exports be kept?"}'),
            Reply(text='{"done":true}'),
        ])
        draft = {key: value for key, value in self.plan.items() if key != "policy"}
        revised = dict(draft, constraints=["Keep exports in region local for 14 days."])

        def interviewer(messages, *, limit):
            return next(replies)

        drafts = iter([draft, revised])
        prompts = []

        def architect(messages, *, limit):
            prompts.append(messages[-1]["content"])
            return Reply(text=json.dumps(next(drafts)))

        def critic(messages, *, limit):
            self.assertIn("14 days", messages[-1]["content"])
            return Reply(text='{"issues":["Record the 14-day retention in the plan."]}')

        responses = iter(["A local export service", "/quit"])
        result = project_planner.interview(folder, interviewer, architect, critic,
                                           read=lambda _: next(responses), write=lambda _: None)
        self.assertIsNone(result)
        result = project_planner.interview(folder, interviewer, architect, critic,
                                           read=lambda _: "14 days", write=lambda _: None)
        self.assertEqual(result["constraints"], revised["constraints"])
        self.assertIn("Record the 14-day retention", prompts[1])

    def test_planning_timeout_retries_and_resumes_saved_answers(self):
        proposal = {key: value for key, value in self.plan.items() if key != "policy"}
        responses = iter(["Yes"])
        output = []
        attempts = []

        def unavailable(messages, *, limit):
            attempts.append(messages[-1]["content"])
            raise TimeoutError("slow stream")

        with patch.object(project_planner, "MAX_QUESTIONS", 1):
            with self.assertRaisesRegex(project_planner.PlanningTimeout, "resume from your saved progress"):
                project_planner.interview(self.folder, None, unavailable, None,
                                          read=lambda _: next(responses), write=output.append)
        self.assertEqual(len(attempts), 2)
        self.assertEqual(attempts[0], attempts[1])
        self.assertIn("Retrying once", " ".join(output))
        state = project_planner.saved_interview(self.folder / "interview.json")
        self.assertTrue(state["complete"])
        self.assertEqual([item["answer"] for item in state["answers"]], ["Yes"])

        result = project_planner.interview(
            self.folder, None, lambda _, **kwargs: Reply(text=json.dumps(proposal)),
            lambda _, **kwargs: Reply(text='{"issues":[]}'), read=lambda _: next(responses), write=output.append,
        )
        self.assertEqual(result, proposal)

    def test_planning_retries_truncated_stream_with_a_larger_output_limit(self):
        project_measure.set_enabled(self.folder, True)
        path = self.folder / "interview.json"
        state = dict(complete=True, question=None, answers=[dict(question="What should it do?", answer="Export locally")])
        project_planner.save(path, state)
        proposal = {key: value for key, value in self.plan.items() if key != "policy"}
        responses = iter([
            ("length", '{"version":'),
            ("stop", json.dumps(proposal)),
            ("stop", '{"issues":[]}'),
        ])
        requests = []

        def connect(request, *, timeout):
            requests.append(json.loads(request.data))
            finish, content = next(responses)
            chunks = [dict(choices=[dict(delta=dict(content=content), finish_reason=finish)]),
                      dict(choices=[], usage=dict(prompt_tokens=21, completion_tokens=1_000))]
            response = [f"data: {json.dumps(chunk)}\n".encode() for chunk in chunks]
            return nullcontext(response + [b"data: [DONE]\n"])

        client = project_review.Savant("test")
        output = []
        with patch.object(project_review.urllib.request, "urlopen", side_effect=connect):
            result = project_planner.interview(self.folder, None, client, client, write=output.append)
        self.assertEqual(result, proposal)
        self.assertEqual(project_planner.saved_interview(path)["answers"], state["answers"])
        self.assertEqual([body["max_tokens"] for body in requests], [20_000, 32_000, 20_000])
        self.assertEqual(requests[0]["messages"], requests[1]["messages"])
        self.assertIn("20,000-token output limit", " ".join(output))
        records = [json.loads(line) for line in (self.folder / "measurements.jsonl").read_text().splitlines()]
        self.assertEqual([record["finish_reason"] for record in records if record["kind"] == "planning_model"],
                         ["length", "stop", "stop"])

    def test_planning_reports_an_interrupted_stream_as_a_provider_failure(self):
        stop = b'data: {"choices":[{"delta":{"content":"{}"},"finish_reason":"stop"}]}\n'

        def disconnected():
            yield stop
            raise IncompleteRead(b"")

        client = project_review.Savant("test")
        responses = [nullcontext([stop]), nullcontext(disconnected())]
        with patch.object(project_review.urllib.request, "urlopen", side_effect=responses) as connect:
            with self.assertRaisesRegex(project_planner.PlanningResponseError,
                                        "ended before its completion marker.*resume from your saved progress"):
                project_planner.draft(client, [], self.folder, write=lambda _: None)
        self.assertEqual([json.loads(call.args[0].data)["max_tokens"] for call in connect.call_args_list],
                         [20_000, 20_000])

    def test_codex_planning_selects_models_and_resumes_saved_answers(self):
        folder = self.folder / "codex-planning"
        project_measure.set_enabled(folder, True)
        answers = [dict(question="What should it do?", answer="Export locally")]
        project_planner.save(folder / "interview.json", dict(complete=False, question=None, answers=answers))
        proposal = {key: value for key, value in self.plan.items() if key != "policy"}
        revised = dict(proposal, constraints=["Keep exports in region local for 14 days."])
        replies = iter([{"done": True}, proposal, {"issues": ["Add the 14-day retention limit."]}, revised])
        parser = argparse.ArgumentParser()
        project_app.arguments(parser.add_subparsers(dest="command"))
        args = parser.parse_args(["start", "--planning-client", "codex", "--model", "interviewer-model",
                                  "--planner-model", "architect-model", "--critic-model", "reviewer-model"])

        def codex(command, *, cwd, env, input, **options):
            self.assertNotEqual(Path(cwd), self.root)
            self.assertNotIn("SUBQ_API_KEY", env)
            self.assertEqual(command[-1], "-")
            self.assertIn("Export locally", input)
            self.assertNotIn("Export locally", " ".join(command))
            events = [dict(type="item.completed", item=dict(type="agent_message", text=json.dumps(next(replies)))),
                      dict(type="turn.completed", usage=dict(input_tokens=42, output_tokens=10))]
            return CompletedProcess(command, 0, stdout="\n".join(map(json.dumps, events)))

        with patch.object(sys.stdin, "isatty", return_value=True), patch("builtins.input", return_value="y") as consent, \
             patch.object(project_app.shutil, "which", return_value="/bin/codex"), \
             patch.object(project_review, "model_key") as subq_key, \
             patch.object(project_planner.subprocess, "run", side_effect=codex) as run, patch("builtins.print"):
            self.assertEqual(project_app.plan_interactively(folder, args), revised)
        self.assertIn("OpenAI", consent.call_args.args[0])
        subq_key.assert_not_called()
        models = [call.args[0][-2] for call in run.call_args_list]
        self.assertEqual(models, ["interviewer-model", "architect-model", "reviewer-model", "architect-model"])
        records = [json.loads(line) for line in (folder / "measurements.jsonl").read_text().splitlines()]
        usage = [record for record in records if record["kind"] == "planning_model"]
        self.assertEqual([record["model"] for record in usage], models)
        self.assertTrue(all("estimated_microusd" not in record for record in usage))
        self.assertEqual(project_planner.saved_interview(folder / "interview.json")["answers"], answers)

    def test_planning_request_can_stream_past_review_deadline(self):
        chunks = [b'data: {"choices":[{"delta":{"content":"ok"},"finish_reason":"stop"}]}\n',
                  b'data: [DONE]\n']
        planning = project_review.Savant("test", timeout=project_planner.REQUEST_TIMEOUT,
                                         socket_timeout=project_planner.SOCKET_TIMEOUT)
        with patch.object(project_review.urllib.request, "urlopen") as connect:
            connect.return_value.__enter__.return_value.__iter__.return_value = chunks
            with patch.object(project_review.time, "monotonic", side_effect=[0, 61, 62]):
                self.assertEqual(planning([]).text, "ok")
            self.assertEqual(connect.call_args.kwargs["timeout"], project_planner.SOCKET_TIMEOUT)
            with patch.object(project_review.time, "monotonic", side_effect=[0, 61]):
                with self.assertRaisesRegex(TimeoutError, "exceeded 60 seconds"):
                    project_review.Savant("test")([])
        with patch.object(project_review.urllib.request, "urlopen", side_effect=URLError(TimeoutError())):
            with self.assertRaisesRegex(TimeoutError, "connection timed out"):
                planning([])

    def test_cockpit_records_acceptance_with_its_evidence(self):
        board = project_board.Board(self.root, "codex", None)
        row = board.acceptance(dict(decision="defer", reason="Wait for the next handoff"))
        self.assertEqual(row["decision"], "defer")
        state = board.snapshot()
        self.assertEqual(state["acceptance"]["decision"], "defer")
        self.assertEqual(state["acceptance"]["freshness"]["state"], "unverified")
        self.assertEqual(set(state["capabilities"]), {"claude-code", "codex", "opencode"})

    def test_cockpit_stop_closes_the_session(self):
        board = project_board.Board(self.root, "codex", None)
        with patch.object(project_app, "stop_supervisor", return_value=self.root) as stop:
            self.assertEqual(board.stop({}), self.root)
            stop.assert_called_once_with(self.root)
        with patch.object(project_app, "stop_supervisor", return_value=None):
            with self.assertRaisesRegex(ValueError, "No supervised session"):
                board.stop({})

    def test_one_supervisor_lock_and_supported_launch_commands(self):
        with patch.dict(os.environ, {"XDG_STATE_HOME": str(self.root / ".state")}):
            with project_app.local_supervisor(self.root) as run:
                self.assertEqual(project_app.active_workspace(), self.root)
                self.assertEqual(project_app.lock_path().read_text(encoding="utf-8").splitlines(),
                                 [run, str(self.root), str(os.getpid())])
                with self.assertRaisesRegex(ValueError, "already active"):
                    with project_app.local_supervisor(self.root):
                        self.fail("A second supervisor took the same lock")
            with project_app.local_supervisor(self.root):
                pass
        with patch.object(project_app, "command_line",
                          return_value=["python", "-m", "eye", "start", "--project", str(self.root)]):
            self.assertTrue(project_app.supervisor_command(os.getpid(), self.root))
            self.assertFalse(project_app.supervisor_command(os.getpid(), self.root.parent))
        with patch.object(project_app, "command_line", return_value=["python", "-m", "unittest"]):
            self.assertFalse(project_app.supervisor_command(os.getpid(), self.root))

    def test_stop_interrupts_the_active_supervisor(self):
        state_home = self.root.parent / "host-state"
        env = dict(os.environ, XDG_STATE_HOME=str(state_home),
                   PYTHONPATH=str(Path(__file__).resolve().parents[1]))
        # A shell makes its background jobs ignore Ctrl+C, and the child would inherit that from the test run.
        script = ("import signal, sys, time\n"
                  "from pathlib import Path\n"
                  "from eye import project_app\n"
                  "signal.signal(signal.SIGINT, signal.default_int_handler)\n"
                  "with project_app.local_supervisor(Path(sys.argv[1])):\n"
                  "    print('ready', flush=True)\n"
                  "    try:\n"
                  "        time.sleep(60)\n"
                  "    except KeyboardInterrupt:\n"
                  "        pass\n")
        child = subprocess.Popen([sys.executable, "-c", script, str(self.root)], env=env,
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

        def cleanup():
            if child.poll() is None:
                child.kill()
            child.wait()
            child.stdout.close()
            child.stderr.close()
        self.addCleanup(cleanup)
        self.assertEqual(child.stdout.readline().strip(), "ready")
        with patch.dict(os.environ, {"XDG_STATE_HOME": str(state_home)}), \
                patch.object(project_app, "supervisor_pid", return_value=child.pid):
            self.assertEqual(project_app.active_workspace(), self.root)
            with self.assertRaisesRegex(ValueError, "not"):
                project_app.stop_supervisor(self.root.parent / "elsewhere")
            self.assertEqual(project_app.stop_supervisor(self.root), self.root)
            self.assertIsNone(project_app.active_workspace())
        child.wait(timeout=5)
        self.assertEqual(child.returncode, 0)
        with patch.dict(os.environ, {"XDG_STATE_HOME": str(state_home)}):
            self.assertIsNone(project_app.stop_supervisor())
        self.assertEqual(set(project_app.CLIENTS), {"claude-code", "codex", "opencode"})
        settings = dict(planning_client="subq", review_scope="custom", remote=True,
                        share=["main.js"], steer=True)
        with self.assertRaisesRegex(ValueError, "unavailable for this coding client"):
            project_board.configuration(dict(settings, client="codex"))
        with self.assertRaisesRegex(ValueError, "require Savant review"):
            project_board.configuration(dict(settings, client="claude-code", remote=False, share=[]))
        self.assertTrue(project_board.configuration(dict(settings, client="claude-code"))["steer"])
        settings["client"] = "claude-code"
        self.assertFalse(project_board.configuration(settings)["live_review"], "off unless it is asked for")
        with self.assertRaisesRegex(ValueError, "requires Savant review and related conversations"):
            project_board.configuration(dict(settings, live_review=True))
        live = project_board.configuration(dict(settings, live_review=True, review_history=True))
        self.assertTrue(live["live_review"])
        self.assertFalse(live["big_check"], "the whole-record check is off unless it is asked for")
        with self.assertRaisesRegex(ValueError, "whole conversation requires Savant review and related"):
            project_board.configuration(dict(settings, big_check=True))
        self.assertTrue(project_board.configuration(dict(settings, big_check=True, review_history=True))["big_check"])
        self.assertIn("--plugin-dir", project_app.client_command("claude-code", "claude", False))
        self.assertEqual(project_app.client_command("codex", "codex", True),
                         ["codex", "--no-daemon", project_app.START_PROMPT])
        self.assertEqual(project_app.client_command("opencode", "opencode", True), ["opencode"])

    def test_finding_id_stays_with_the_finding_across_revisions(self):
        monitor = project_watch.Supervisor(self.root)
        finding = dict(rule="C1", path="main.js", message="Check region", quote="local",
                       evidence="working tree")
        monitor.add_finding(finding, {"main.js": {}}, "a" * 64)
        ident = monitor.findings[0]["id"]
        self.assertTrue(ident.startswith("F-"))
        monitor.add_finding(dict(finding, receipt=dict(job="later")), {"main.js": {}}, "b" * 64)
        self.assertEqual(len(monitor.findings), 1)
        self.assertEqual(monitor.findings[0]["id"], ident)
        self.assertEqual(monitor.findings[0]["revision"], "b" * 64)
        monitor.add_finding(dict(finding, message="Different region"), {"main.js": {}}, "c" * 64)
        self.assertNotEqual(monitor.findings[1]["id"], ident)

    def test_claude_project_advisory_delivers_once_in_the_same_turn(self):
        database = self.folder / "watch.sqlite"
        events = [
            dict(session="fixture", event="UserPromptSubmit", agent="parent", data={"prompt": "Do the task"}),
            dict(session="fixture", event="PostToolUse", agent="parent",
                 data=dict(tool_name="Edit", tool_input={"file_path": str(self.path)}, tool_response="ok")),
        ]
        for event in events:
            watch_feed.record(database, event, None)
        monitor = project_watch.Supervisor(self.root)
        monitor.scan()
        with mission.project(self.root) as project:
            state = project.snapshot()
        monitor.add_finding(dict(rule="C1", path="main.js", message="Check region", quote="local",
                                 evidence="working tree", events=[dict(id=2, session="fixture")]),
                            {"main.js": project_files.identity(monitor.files["main.js"])}, state["plan_hash"])
        monitor.dismissed = [monitor.findings[0]["id"]]
        monitor.publish(state, "Watching")
        self.assertIsNone(project_advice.take(self.root, database, "fixture"), "a dismissed note is not sent on")
        monitor.dismissed = []
        monitor.publish(state, "Watching")
        self.assertIn("main.js", project_advice.take(self.root, database, "fixture"))
        self.assertIsNone(project_advice.take(self.root, database, "fixture"))

    def test_native_repair_delivery_is_separate_from_acknowledgement(self):
        database = self.folder / "watch.sqlite"
        watch_feed.record(database, dict(session="fixture", event="UserPromptSubmit", agent="parent",
                                        data={"prompt": "Do the task"}), None)
        monitor = project_watch.Supervisor(self.root)
        monitor.scan()
        with mission.project(self.root) as project:
            state = project.snapshot()
        snapshot = project_files.snapshot(self.root, {})
        monitor.add_finding(dict(rule="C1", path="main.js", message="Check region", quote="local",
                                 evidence="working tree", events=[dict(id=1, session="fixture")]),
                            {"main.js": project_files.identity(snapshot["main.js"])}, state["plan_hash"])
        monitor.publish(state, "Watching")
        with mission.project(self.root) as project:
            repair = project_repair.request(project, monitor.findings[0]["id"])
        saved = project_watch.read_json(self.folder / "supervision.json")
        saved["findings"] = []
        project_watch.save_json(self.folder / "supervision.json", saved)
        message = project_advice.take(self.root, database, "fixture")
        self.assertIn(repair["id"], message)
        self.assertIn("Expected behavior", message)
        with mission.project(self.root) as project:
            row = project_repair.record(project, repair["id"])
            self.assertEqual((row["state"], len(row["deliveries"]), len(row["acknowledgements"])),
                             ("delivered", 1, 0))
            project_repair.acknowledge(project, repair["id"], actor="fixture", note="Seen in session")
        self.assertIsNone(project_advice.take(self.root, database, "fixture"))

    def test_live_rule_precedes_edit_and_snap_evidence_reaches_claude(self):
        database = self.folder / "watch.sqlite"
        revision = mission.digest(self.plan)
        requests = []

        def capture(name, data, session="live"):
            watch_feed.record(database, dict(session=session, event=name, agent="parent",
                                            received_at=time.time(), data=data), None)

        def savant(messages, **options):
            requests.append((messages[1]["content"], options["prompt_cache_key"]))
            rule = dict(rule="C1", path="main.js", expected="Keep exports local in production",
                        exception="Preview exports can use sandbox", json_field="", json_value="",
                        history=[dict(id="H1", quote="Production exports stay local"),
                                 dict(id="H2", quote="Preview exports can use sandbox")])
            return Reply(text=json.dumps(dict(rules=[rule, dict(rule, path=".env"),
                                                     dict(rule, history=[dict(id="H9", quote="forged")])])))

        def snap(state, questions, **options):
            self.assertEqual(list(questions), ["R0"])
            self.assertEqual(state["rules"]["R0"]["exception"], "Preview exports can use sandbox")
            return {"R0": dict(type="choice", confidence=0.99,
                               choice="drift_E1" if "foreign" in state["excerpts"]["E1"] else "consistent")}

        regular = lambda *args, **kwargs: self.fail("Unexpected deeper review")
        monitor = project_watch.Supervisor(self.root, allowed=["main.js"], client=regular,
                                           review_history=True, live_clients=(savant, snap))

        def wait_for_result():
            end = time.monotonic() + 2
            while monitor.live.queue.empty() and time.monotonic() < end:
                time.sleep(0.005)
            self.assertFalse(monitor.live.queue.empty())
            monitor.scan(start_jobs=False)

        def edit(region):
            self.path.write_text(f"export const region = '{region}';\n", encoding="utf-8")
            capture("PostToolUse", dict(tool_name="Edit", tool_input={"file_path": str(self.path)}, tool_response="ok"))
            monitor.scan()
            wait_for_result()

        capture("UserPromptSubmit", {"prompt": "Production exports stay local"}, "old")
        capture("UserPromptSubmit", {"prompt": "Preview exports can use sandbox"})
        with patch.object(project_live, "FAST_SECONDS", 10):
            monitor.scan()
            wait_for_result()
            self.assertEqual(monitor.latest["live_review"]["rules"], 1)
            with mission.project(self.root) as project:
                self.assertTrue(project.check("export")[0])
                prior = project.verification_receipts(1)["export"]["seq"]
            edit("foreign")
            self.assertEqual(project_advice.acceptance(self.root, revision, ["main.js"]), {"main.js": "drift"})
            with mission.project(self.root) as project:
                self.assertEqual(project.snapshot()["milestones"][0]["status"], "stale")
            hook = dict(hook_event_name="PostToolUse", cwd=str(self.root), session_id="live",
                        tool_name="Read", tool_input={"file_path": str(self.path)})
            with patch.dict(os.environ, {"DIVERGENCE_EYE_PROJECT_STEER": "1"}), patch("builtins.print") as sent:
                self.assertTrue(claude_watch.capture_and_steer(hook, self.root, database))
                output = json.loads(sent.call_args.args[0])["hookSpecificOutput"]["additionalContext"]
            self.assertIn("Keep exports local in production", output)
            self.assertIn("Rule C1 in plan v1, approved by the project owner on 20", output)
            self.assertNotIn("The owner's words", output)
            self.assertIn("region = 'foreign'", output)
            self.assertIn('"conversation": ["H1", "H2"]', output)
            self.assertIsNone(project_advice.take(self.root, database, "live"))

            edit("local")
            self.assertEqual(project_advice.acceptance(self.root, revision, ["main.js"]), {"main.js": "consistent"})
            self.assertEqual(monitor.latest["findings"][0]["status"], "Stale")
            with mission.project(self.root) as project:
                self.assertTrue(project.check("export")[0])
                self.assertGreater(project.verification_receipts(1)["export"]["seq"], prior)

            edit("foreign")
            capture("UserPromptSubmit", {"prompt": "Review the exception before reporting"}, "new")
            self.assertIsNone(project_advice.take(self.root, database, "live"))
            self.assertEqual(project_advice.acceptance(self.root, revision, ["main.js"]), {"main.js": "stale"})
            monitor.scan()
            wait_for_result()
        self.assertIn("Production exports stay local", requests[0][0])
        self.assertEqual(requests[0][1], requests[1][1])

    def test_only_exact_unconditional_json_obligations_run_locally(self):
        obligation = 'Set "region": "local".'
        plan = dict(self.plan, constraints=[obligation])
        rule = dict(rule="C1", path="main.js", expected=obligation, exception="", history=[],
                    json_field="region", json_value='"local"')
        [verified] = project_live.validate_rules({"rules": [rule]}, plan, ["main.js"], [])
        self.assertEqual(project_live.json_decision(verified, '{"region": "local"}'), ("consistent", None))
        self.assertEqual(project_live.json_decision(verified, '{"region": "foreign"}'),
                         ("drift", '"region": "foreign"'))
        self.assertIsNone(project_live.json_decision(verified, '{"region": "local", "region": "foreign"}'))
        conditional = 'For production only, ' + obligation
        [conditional_rule] = project_live.validate_rules({"rules": [rule]},
                                                         dict(plan, constraints=[conditional]), ["main.js"], [])
        self.assertNotIn("json", conditional_rule)

    def test_ready_claude_stop_advisory_defers_handoff_once(self):
        database = self.folder / "watch.sqlite"
        monitor = project_watch.Supervisor(self.root, auto_check=True)
        monitor.scan()
        self.path.write_text("export const region = 'foreign';\n", encoding="utf-8")
        for event, data in [
            ("UserPromptSubmit", {"prompt": "Preserve the local region."}),
            ("PostToolUse", dict(tool_name="Edit", tool_input={"file_path": str(self.path)}, tool_response="ok")),
        ]:
            watch_feed.record(database, dict(session="fixture", event=event, agent="parent", data=data), None)
        monitor.scan()
        with mission.project(self.root) as project:
            state = project.snapshot()
        monitor.add_finding(dict(rule="C1", path="main.js", message="Changed region", quote="foreign",
                                 evidence="working tree", events=[dict(id=2, session="fixture")]),
                            {"main.js": project_files.identity(monitor.files["main.js"])}, state["plan_hash"])
        monitor.publish(state, "Watching")
        stop = dict(hook_event_name="Stop", cwd=str(self.root), session_id="fixture")
        with patch.dict(os.environ, {"DIVERGENCE_EYE_PROJECT_STEER": "1"}), patch("builtins.print") as output:
            self.assertTrue(claude_watch.capture_and_steer(stop, self.root, database))
            self.assertEqual(json.loads(output.call_args.args[0])["decision"], "block")
            monitor.scan(start_jobs=False)
            self.assertEqual(monitor.handoffs, [])
            output.reset_mock()
            self.assertTrue(claude_watch.capture_and_steer(dict(stop, stop_hook_active=True), self.root, database))
            output.assert_not_called()
        monitor.scan(start_jobs=False)
        [handoff] = monitor.handoffs
        self.assertEqual(handoff["hook"], 4)
        self.assertEqual(len(handoff["warnings_delivered"]), 1)
        self.assertIsNotNone(handoff["verification"])

    def test_final_handoff_persists_both_jobs_before_they_start_and_resumes(self):
        def fake(messages, **opts):
            saved = project_watch.read_json(self.folder / "supervision.json")
            self.assertEqual(saved["cursor"], 1)
            self.assertNotIn("pending", {job["state"] for job in saved["jobs"]})
            return Reply(text='{"findings":[]}')

        monitor = project_watch.Supervisor(self.root, allowed=["main.js"], client=fake, auto_check=True)
        monitor.scan()
        self.path.write_text("export const region = 'other';\n", encoding="utf-8")
        watch_feed.record(self.folder / "watch.sqlite", dict(session="final", event="Stop", agent="parent", data={}), None)
        monitor.scan(draining=True, start_jobs=False)
        saved = project_watch.read_json(monitor.path)
        self.assertEqual([job["state"] for job in saved["jobs"]], ["pending", "pending"])
        resumed = project_watch.Supervisor(self.root, allowed=["main.js"], client=fake, auto_check=True)
        resumed.close()
        self.assertEqual([job["state"] for job in resumed.jobs], ["completed", "completed"])
        self.assertEqual(resumed.jobs[1]["result"]["checks"][0]["executed"][0]["argv"], ["true"])
        self.assertEqual(resumed.latest["milestones"][0]["receipt"]["inputs"], ["main.js"])
        self.assertEqual(len(resumed.handoffs), 1)

    def test_interrupted_review_retains_and_links_unsettled_reservation(self):
        reserved, release = threading.Event(), threading.Event()
        self.addCleanup(release.set)

        def fake(messages, **opts):
            opts["reserve"](b"fixture", 100)
            reserved.set()
            release.wait(5)
            return Reply(text='{"findings":[]}')

        monitor = project_watch.Supervisor(self.root, allowed=["main.js"], client=fake)
        monitor.scan()
        self.path.write_text("export const region = 'other';\n", encoding="utf-8")
        monitor.scan()
        self.assertTrue(reserved.wait(5))
        with patch.object(project_watch, "SHUTDOWN_SECONDS", 0):
            monitor.close()
        self.assertEqual(monitor.jobs[0]["state"], "interrupted")
        self.assertEqual(monitor.latest["unsettled"][0]["job"], monitor.jobs[0]["id"])
        release.set()
        monitor.messages.get(timeout=5)
        with mission.project(self.root) as project:
            [reservation] = mission_control.unsettled(project)
            mission_control.settle(project, reservation["id"], 10, None, None, note="confirmed provider receipt")
            self.assertEqual(mission_control.unsettled(project), [])

    def test_running_check_survives_supervisor_exit_and_reports_completion(self):
        release = self.folder / "release"
        self.addCleanup(release.touch)
        [step] = self.plan["milestones"]
        revised = dict(self.plan, version=2, milestones=[dict(
            step, commands=[dict(argv=["sh", "-c", "while [ ! -f .eye/release ]; do sleep 0.02; done"],
                                 inputs=["main.js"])])])
        with mission.project(self.root) as project:
            project.approve(revised, mission.digest(revised), accept_removals=True)
        monitor = project_watch.Supervisor(self.root, auto_check=True)
        monitor.scan()
        self.path.write_text("updated\n", encoding="utf-8")
        watch_feed.record(self.folder / "watch.sqlite", dict(session="final", event="Stop", agent="parent", data={}), None)
        with patch.object(project_watch, "SHUTDOWN_SECONDS", 0):
            monitor.close()
        self.assertEqual(monitor.jobs[-1]["state"], "running")
        resumed = project_watch.Supervisor(self.root, auto_check=True)
        resumed.scan()
        self.assertIsNone(resumed.check_process)
        release.touch()
        self.assertEqual(monitor.check_process.wait(timeout=5), 0)
        state = project_watch.monitor_status(self.folder / "status.json")
        self.assertEqual(state["jobs"][-1]["state"], "completed")
        # A supervisor can exit after importing the worker result and before publishing status.
        resumed.finish_checks()
        result_path = project_checks.result_path(self.folder, resumed.jobs[-1]["id"])
        self.assertFalse(result_path.exists())
        state = project_watch.monitor_status(self.folder / "status.json")
        self.assertEqual(state["jobs"][-1]["state"], "completed")
        resumed.scan()
        self.assertEqual(resumed.jobs[-1]["state"], "completed")
        self.assertEqual(len([row for row in resumed.jobs[-1]["transitions"] if row["state"] == "running"]), 1)

    def test_review_coverage_counts_excerpts_and_preserves_unreviewed_paths(self):
        monitor = project_watch.Supervisor(self.root)
        monitor.scan()
        self.path.write_text("x" * (project_files.TEXT_BYTES + 1), encoding="utf-8")
        private = self.root / "unshared.js"
        private.write_text("example\n", encoding="utf-8")
        monitor.scan()
        self.assertEqual(monitor.latest["coverage_counts"]["skipped"], 2)

        def fake(messages, **opts):
            packet = json.loads(messages[-1]["content"])
            self.assertEqual([(row["path"], row["kind"]) for row in packet["evidence"]],
                             [("main.js", "observed change")])
            return Reply(text='{"findings":[]}')

        resumed = project_watch.Supervisor(self.root, allowed=["main.js"], client=fake)
        resumed.scan()
        result = resumed.messages.get(timeout=5)
        resumed.messages.put(result)
        resumed.scan()
        self.assertIsNone(resumed.flight)
        self.assertEqual(resumed.latest["coverage"]["main.js"]["outcome"], "metadata only")
        self.assertEqual(resumed.latest["coverage"]["unshared.js"]["outcome"], "skipped")
        self.assertEqual(set(resumed.pending), {"main.js", "unshared.js"})

    def test_routine_review_splits_scoped_jobs_when_over_budget(self):
        for name in ("second.js", "third.js"):
            (self.root / name).write_text("export const region = 'local';\n", encoding="utf-8")
        files = project_files.snapshot(self.root, {})
        changed = {name: dict(before=None, after=project_files.identity(files[name]), events=[])
                   for name in ("main.js", "second.js", "third.js")}
        seen = {}

        def fake(messages, **options):
            seen["packet"] = json.loads(messages[-1]["content"])
            return Reply(text='{"findings":[]}', finish="stop", usage=Usage(in_tok=10, out_tok=1))

        def measure(packet, limit=project_review.ROUTINE_INPUT_TOKENS):
            count = len(packet["evidence"])
            used = 100 if count > 2 else 10
            return dict(limit=50, used=used, complete=used <= 50, over=max(0, used - 50),
                        parts=dict(instructions=1, register=1, obligations=1, evidence=used,
                                   conversation=0, other=0),
                        evidence_items=count, conversation_items=0)

        with patch.object(project_review, "measure_packet", side_effect=measure):
            result = project_review.review(self.root, self.plan, files, changed, ["*"], fake)
        self.assertTrue(result.budget["deferred"])
        self.assertTrue(result.budget["complete"])
        self.assertLessEqual(len(seen["packet"]["evidence"]), 2)

    def test_routine_review_reports_an_unavoidable_over_budget_packet(self):
        files = project_files.snapshot(self.root, {})
        changed = {"main.js": dict(before=None, after=project_files.identity(files["main.js"]), events=[])}
        over = dict(limit=1, used=10, complete=False, over=9,
                    parts=dict(instructions=1, register=1, obligations=1, evidence=7,
                               conversation=0, other=0),
                    evidence_items=1, conversation_items=0)
        with patch.object(project_review, "measure_packet", return_value=over):
            with self.assertRaisesRegex(project_review.ReviewBudgetError, "exceeds its 1-token budget"):
                project_review.review(self.root, self.plan, files, changed, ["*"], lambda *a, **k: None)

    def test_supervisor_queues_a_split_review(self):
        monitor = project_watch.Supervisor(self.root, allowed=["*"])
        monitor.scan()
        job = monitor.enqueue("review", mission.digest(self.plan), "workspace changes")
        monitor.flight = (job, monitor.files, {"main.js": {"after": None}}, 0)
        monitor.messages.put((True, project_review.ReviewResult(
            [], {"main.js"}, set(), budget=dict(limit=50, used=10, complete=True, over=0,
                                              deferred=["main.js"], parts={}, evidence_items=1,
                                              conversation_items=0))))
        monitor.scan()
        split = [item for item in monitor.jobs if item["reason"] == "routine budget split"]
        self.assertEqual(len(split), 1)
        self.assertTrue(split[0]["split"])
        self.assertEqual(split[0]["paths"], ["main.js"])

    def test_cli_status_checks_heartbeat_and_the_supervisor_lock(self):
        path = self.folder / "status.json"
        project_watch.save_json(path, {"health": "Watching"})
        self.assertEqual(project_app.monitor_status(path)["health"], "Stale")
        with patch.dict(os.environ, {"XDG_STATE_HOME": str(self.root / ".state")}):
            with project_app.local_supervisor(self.root) as run:
                project_watch.save_json(path, dict(health="Watching", run=run, heartbeat=time.time()))
                self.assertEqual(project_app.monitor_status(path)["health"], "Watching")
            self.assertEqual(project_app.monitor_status(path)["health"], "Stale")

    def test_cockpit_client_argument_preselects_over_a_saved_preference(self):
        with patch.dict(os.environ, XDG_STATE_HOME=str(self.root.parent / "host-state")):
            board = project_board.Board(self.root, "codex", None)
            board.save_preferences(dict(client="codex"))
            board = project_board.Board(self.root, "opencode", None)
            self.assertEqual(board.snapshot()["preferences"]["client"], "opencode")
            board.save_preferences(dict(client="claude-code"))
            self.assertEqual(board.snapshot()["preferences"]["client"], "claude-code")

    def test_plain_open_goes_straight_to_the_board_without_starting_or_replacing_a_plan(self):
        nested = self.root / "src"
        nested.mkdir()
        args = argparse.Namespace(project=nested, client=None, no_client=False, goal=None, check=None,
                                  interview=False, no_cockpit=False, no_browser=False, cockpit_port=0)
        with patch.object(project_board, "serving", return_value=nullcontext(None)) as serve, \
                patch.object(project_app, "start") as start, patch("builtins.input", side_effect=AssertionError), \
                patch.object(project_app.shutil, "which", return_value=None), redirect_stdout(io.StringIO()):
            self.assertEqual(project_app.open_project(args), 0)
        board = serve.call_args.args[0]
        self.assertEqual(board.root, self.root)
        self.assertTrue(board.inline and serve.call_args.kwargs["open"])
        self.assertEqual(board.snapshot()["preferences"]["client"], "local")
        self.assertEqual(board.plan()["revision"], mission.digest(self.plan))
        start.assert_not_called()

    def test_guided_local_launch_requires_git_consent_and_leaves_agent_preferences_alone(self):
        root = self.root.parent / "plain"
        root.mkdir()
        (root / "main.py").touch()
        with patch.dict(os.environ, XDG_STATE_HOME=str(self.root.parent / "state")):
            board = project_board.Board(root, None, None, inline=True)
            saved = dict(client="codex", remote=True, review_history=True, share=["main.py"])
            board.save_preferences(saved)
            config = dict(client="local", planning_client="subq", starter=True, goal="Check the CLI", check="true")
            with self.assertRaisesRegex(ValueError, "initialize Git"):
                board.launch(config, manual=True)
            self.assertFalse((root / ".git").exists())
            command = shlex.split(board.launch(dict(config, init_git=True), manual=True))
            self.assertEqual(command[command.index("--client") + 1], "local")
            self.assertNotIn("--remote-review", command)
            self.assertEqual(project_watch.read_json(project_settings.preferences_path(root)), saved)
            with self.assertRaisesRegex(ValueError, "coding assistant"):
                board.launch(dict(config, remote=True, share=["main.py"]), manual=True)

    def test_open_builds_start_command_from_cockpit_preferences(self):
        preferences = dict(client="opencode", planning_client="codex", measure=False, remote=True,
                           share=["src/"], review_history=True, auto_check=True, steer=True, protect=["config/"])
        argv = project_app.open_start_argv(self.root, "opencode", preferences)
        self.assertEqual(argv[:5], ["start", "--project", str(self.root), "--client", "opencode"])
        self.assertEqual(argv[argv.index("--planning-client") + 1], "codex")
        for flag in ("--no-measure", "--remote-review", "--share=src/", "--review-history",
                     "--auto-check", "--protect=config/"):
            self.assertIn(flag, argv)
        self.assertIn("--steer", argv)
        self.assertNotIn("--steer", project_app.open_start_argv(self.root, "codex", preferences))
        self.assertNotIn("--live-review", argv)
        live = project_app.open_start_argv(self.root, "opencode", dict(preferences, live_review=True))
        self.assertIn("--live-review", live)
        self.assertNotIn("--live-review", project_app.open_start_argv(
            self.root, "opencode", dict(preferences, live_review=True, review_history=False)))
        self.assertNotIn("--big-check", argv)
        self.assertIn("--big-check", project_app.open_start_argv(self.root, "opencode", dict(preferences, big_check=True)))
        self.assertNotIn("--big-check", project_app.open_start_argv(
            self.root, "opencode", dict(preferences, big_check=True, review_history=False)))

    def test_local_open_skips_client_and_saved_remote_settings(self):
        args = argparse.Namespace(project=self.root, client=None, no_client=False, goal=None, check=None,
                                  interview=False, no_cockpit=True, no_browser=True)
        prefs = dict(remote=True, share=["src/"], review_history=True, steer=True, big_check=True, live_review=True)
        with patch.object(project_app, "active_workspace", return_value=None), \
                patch.object(project_app, "has_plan", return_value=True), \
                patch.object(project_watch, "read_json", return_value=prefs), \
                patch.object(project_app.shutil, "which", return_value=None), \
                patch.object(project_app, "start", return_value=0) as start, redirect_stdout(io.StringIO()):
            for explicit in (False, True):
                args.no_client = explicit
                args.client = "codex" if explicit else None
                self.assertEqual(project_app.open_project(args), 0)
                parsed = start.call_args.args[0]
                self.assertTrue(parsed.monitor_only)
                self.assertIsNone(parsed.client)
                self.assertFalse(any((parsed.remote_review, parsed.review_history, parsed.share,
                                      parsed.steer, parsed.live_review, parsed.big_check)))
            self.assertTrue(prefs["remote"])
            args.interview = True
            with self.assertRaisesRegex(ValueError, "planning service"):
                project_app.open_project(args)

    def test_open_uses_only_installed_clients(self):
        with patch.dict(os.environ, XDG_STATE_HOME=str(self.root.parent / "host-state")), \
                patch.object(project_app.shutil, "which",
                             side_effect=lambda name: "/bin/" + name if name == "opencode" else None):
            self.assertEqual(project_app.choose_client(self.root, "opencode"), "opencode")
            self.assertEqual(project_app.choose_client(self.root, None), "opencode")
            with self.assertRaisesRegex(ValueError, "Install codex"):
                project_app.choose_client(self.root, "codex")

    def test_open_finds_the_project_around_a_folder_and_asks_before_starting_one(self):
        nested = self.root / "src" / "deep"
        nested.mkdir(parents=True)
        fresh = self.root.parent / "fresh"
        fresh.mkdir()
        with redirect_stdout(io.StringIO()) as said:
            self.assertEqual(project_app.open_root(nested), self.root)
        self.assertIn(str(self.root), said.getvalue())
        with patch.object(sys.stdin, "isatty", return_value=False), self.assertRaisesRegex(ValueError, "Run git init"):
            project_app.open_root(fresh)
        with patch.object(sys.stdin, "isatty", return_value=True), patch("builtins.input", return_value="n"), \
                self.assertRaisesRegex(ValueError, "project folder first"):
            project_app.open_root(fresh)
        self.assertFalse((fresh / ".git").exists())
        with patch.object(Path, "home", return_value=fresh), patch.object(sys.stdin, "isatty", return_value=True), \
                self.assertRaisesRegex(ValueError, "project folder first"):
            project_app.open_root(fresh)
        self.assertFalse((fresh / ".git").exists(), "the home folder never becomes a project")
        with patch.object(sys.stdin, "isatty", return_value=True), patch("builtins.input", return_value=""):
            self.assertEqual(project_app.open_root(fresh), fresh.resolve())
        self.assertTrue((fresh / ".git").is_dir())

    def test_open_asks_two_questions_once_and_needs_no_planning_service(self):
        root = project_files.workspace(self.root.parent / "first run", init=True)
        (root / "tests").mkdir()
        (root / "tests" / "test_main.py").write_text("import unittest\n")
        args = argparse.Namespace(command="open", project=root, client="claude-code", goal=None, check=None,
                                  interview=False, no_client=False, no_cockpit=True, no_browser=True)
        answers = iter(["", "npm test && true", "Add an export button", ""])
        started = []
        with patch.dict(os.environ, XDG_STATE_HOME=str(self.root.parent / "host-state")), \
                patch.object(project_app.shutil, "which", side_effect=lambda name: "/bin/" + name), \
                patch.object(project_app, "start", side_effect=lambda parsed: started.append(parsed) or 0), \
                patch.object(project_review, "model_key", side_effect=ValueError("No API key")), \
                redirect_stdout(io.StringIO()):
            with patch.object(sys.stdin, "isatty", return_value=False), self.assertRaisesRegex(ValueError, "--goal"):
                project_app.open_project(args)
            with patch.object(sys.stdin, "isatty", return_value=True), \
                    patch("builtins.input", side_effect=lambda prompt: next(answers)):
                self.assertEqual(project_app.open_project(args), 0)
                self.assertEqual(project_app.open_project(args), 0, "the second run asks nothing")
            with self.assertRaisesRegex(ValueError, "already has an approved plan"):
                project_app.open_project(argparse.Namespace(**dict(vars(args), goal="Other", check="true")))
        self.assertEqual([item.begin for item in started], [True, False])
        with mission.project(root) as project:
            [step] = project.plan()["milestones"]
        self.assertEqual(step["goal"], "Add an export button")
        self.assertEqual(step["commands"][0]["argv"], ["python3", "-m", "unittest", "discover", "-s", "tests"])

    def test_suggested_check_matches_the_project(self):
        for name, text, expected in (("pyproject.toml", "[tool.pytest.ini_options]\n", "python3 -m pytest"),
                                     ("test_app.py", "", "python3 -m unittest"),
                                     ("Makefile", "all:\n\ntest: all\n", "make test"),
                                     ("Makefile", "testing:\n", ""), ("notes.md", "pytest", "")):
            with self.subTest(name=name, text=text), tempfile.TemporaryDirectory() as folder:
                (Path(folder) / name).write_text(text)
                self.assertEqual(project_board.suggested_check(Path(folder)), expected)

    def test_stop_recognises_a_session_started_with_open(self):
        for args, expected in ((["open", "--project", str(self.root)], True),
                               (["open", f"--project={self.root / 'src'}"], True),
                               (["start", "--project", str(self.root / "src")], False),
                               (["open", "--project", str(self.root.parent)], False)):
            with self.subTest(args=args), patch.object(project_app, "command_line",
                                                       return_value=["python", "-m", "eye", *args]):
                self.assertEqual(project_app.supervisor_command(os.getpid(), self.root), expected)

    def test_stale_reason_names_a_changed_workspace_file(self):
        with mission.project(self.root) as project:
            self.assertTrue(project.check("export")[0])
        (self.root / "unrelated.js").write_text("export const other = 1;\n", encoding="utf-8")
        with mission.project(self.root) as project:
            reason = mission.task(project.snapshot(), "export")["reason"]
        self.assertIn("unrelated.js", reason)

    def test_starting_approves_the_budget_shown_beside_ai_review(self):
        with mission.project(self.root) as project:
            plan = dict(project.plan())
            plan.pop("policy", None)
            plan["version"] += 1
            project.approve(plan, mission.digest(plan), accept_removals=True)
        board = project_board.Board(self.root, "codex", None)
        data = dict(client="codex", planning_client="subq", remote=True, review_scope="plan", allowance="0")
        with patch.dict(os.environ, {"XDG_STATE_HOME": str(self.root.parent / "host-state")}), \
                patch.object(project_board, "terminal_command", return_value=["true"]), \
                patch.object(project_board.Board, "check_installation"):
            with self.assertRaisesRegex(ValueError, "review budget above"):
                board.launch(data)
            board.launch(dict(data, allowance="2"))
            board.launching.child.wait(timeout=5)
            board.launching.directory.cleanup()
        self.assertEqual(board.plan()["limit"], 2_000_000)

    def test_cockpit_dismiss_merges_review_note_requests(self):
        board = project_board.Board(self.root, "codex", None)
        board.dismiss({"finding": "F-" + "a" * 12})
        board.dismiss({"finding": "F-" + "b" * 12})
        request = project_watch.read_json(self.folder / "dismiss-request.json")
        self.assertEqual(request["findings"], ["F-" + "a" * 12, "F-" + "b" * 12])
        with self.assertRaisesRegex(ValueError, "Choose a review note"):
            board.dismiss({"finding": "nope"})

    def test_dismissed_finding_stops_counting_as_active(self):
        def fake(messages, **opts):
            packet = json.loads(messages[-1]["content"])
            evidence = next(item for item in packet["evidence"] if item["kind"] == "working tree")
            return Reply(text=json.dumps(dict(findings=[
                dict(rule="C1", evidence=evidence["id"], quote="'foreign'", message="Changed the region."),
            ])))

        monitor = project_watch.Supervisor(self.root, allowed=["main.js"], client=fake)
        monitor.scan()
        self.path.write_text("export const region = 'foreign';\n", encoding="utf-8")
        monitor.scan()
        result = monitor.messages.get(timeout=5)
        monitor.messages.put(result)
        monitor.scan()
        [finding] = monitor.latest["findings"]
        self.assertEqual(finding["status"], "Active")
        project_watch.save_json(monitor.dismiss_path, dict(id="request", findings=[finding["id"]]))
        monitor.scan()
        self.assertEqual(monitor.latest["findings"][0]["status"], "Dismissed")

    def test_plan_can_opt_out_of_the_whole_workspace_fingerprint(self):
        with mission.project(self.root) as project:
            plan = dict(project.plan(), version=2,
                        policy=dict(project.plan()["policy"], workspace_check=False))
            project.approve(plan, mission.digest(plan))
            self.assertTrue(project.check("export")[0])
            monitor = project_watch.Supervisor(self.root, protected=["another.js"])
            monitor.scan()
            (self.root / "another.js").write_text("export const other = 1;\n", encoding="utf-8")
            monitor.scan()
            self.assertEqual(monitor.latest["findings"][0]["path"], "another.js")
            self.assertEqual(mission.task(project.snapshot(), "export")["status"], "verified")
            with self.assertRaisesRegex(ValueError, "workspace_check"):
                plan = dict(plan, version=3, policy=dict(plan["policy"], workspace_check="no"))
                project.approve(plan, mission.digest(plan))

    def test_plan_drift_names_missing_files_and_close_matches(self):
        (self.root / "src").mkdir()
        (self.root / "src/missing.py").write_text("value = 1\n", encoding="utf-8")
        plan = dict(self.plan, milestones=[dict(self.plan["milestones"][0],
                                               files=["main.js", "missing.py"])])
        [missing] = project_board.plan_missing(self.root, plan)
        older = dict(plan, milestones=[{key: value for key, value in step.items() if key != "commands"}
                                      for step in plan["milestones"]])
        self.assertEqual(project_board.plan_missing(self.root, older), [missing])
        self.assertEqual(missing["path"], "missing.py")
        self.assertIn("src/missing.py", missing["similar"])

    def test_second_cockpit_reuses_the_running_url(self):
        with patch.dict(os.environ, XDG_STATE_HOME=str(self.root.parent / "host-state")):
            first = project_board.cockpit_guard(self.root)
            try:
                folder = project_settings.home() / "cockpit"
                url = folder / f"{mission.digest(str(self.root))}.cockpit.url"
                mission.atomic(url, "http://127.0.0.1:1234/#token\n")
                output = io.StringIO()
                with redirect_stdout(output):
                    self.assertIsNone(project_board.cockpit_guard(self.root))
                self.assertIn("http://127.0.0.1:1234/#token", output.getvalue())
            finally:
                first.close()
            second = project_board.cockpit_guard(self.root)
            second.close()

    def test_cockpit_applies_live_settings_and_revokes_inflight_scope(self):
        sent, release = threading.Event(), threading.Event()
        self.addCleanup(release.set)

        def fake(messages, **options):
            sent.set()
            release.wait(5)
            return Reply(text='{"findings":[]}')

        state_home = self.root.parent / "host-state"
        with patch.dict(os.environ, XDG_STATE_HOME=str(state_home)), \
                patch.object(project_review, "model_key", return_value="fake-key"), \
                patch.object(project_review, "Savant", return_value=fake), \
                project_app.local_supervisor(self.root) as run:
            monitor = project_watch.Supervisor(self.root, run=run, engine="codex")
            monitor.scan()
            board = project_board.Board(self.root, "codex", None)
            config = dict(client="codex", planning_client="subq", measure=True, remote=True,
                          auto_check=True, protect=["main.js"], review_scope="plan")
            board.apply(config)
            self.path.write_text("updated\n", encoding="utf-8")
            monitor.scan()
            self.assertTrue(sent.wait(5))
            status = board.snapshot()
            self.assertTrue(status["status"]["measurements"])
            self.assertTrue(status["status"]["settings"]["auto_check"])
            self.assertEqual(status["status"]["settings"]["share"], ["main.js"])
            self.assertEqual(status["status"]["settings"]["applied"], board.last_settings)
            self.assertEqual(status["status"]["findings"][0]["rule"], "Protected path")
            self.assertFalse(project_settings.session_path(run).is_relative_to(self.root))
            board.apply(dict(config, remote=False))
            monitor.scan()
            self.assertTrue(monitor.review_stop.is_set())
            release.set()
            deadline = time.monotonic() + 5
            while monitor.flight and time.monotonic() < deadline:
                monitor.scan()
                time.sleep(.01)
            self.assertIsNone(monitor.flight)
            self.assertFalse(monitor.latest["remote"])
            self.assertIn("main.js", monitor.pending)
            self.assertEqual(monitor.jobs[0]["state"], "interrupted")

    def test_cockpit_approves_allowance_before_scaffold_tests_exist(self):
        [step] = self.plan["milestones"]
        plan = dict(self.plan, version=2, milestones=[dict(step, checks=["tests/test_future.py"])])
        del plan["policy"]
        with mission.project(self.root) as project:
            project.approve(plan, mission.digest(plan), accept_removals=True)
        board = project_board.Board(self.root, "codex", None)
        state_home = self.root.parent / "host-state"
        with patch.dict(os.environ, XDG_STATE_HOME=str(state_home)):
            with project_app.local_supervisor(self.root) as run:
                project_watch.save_json(self.folder / "status.json",
                                        dict(health="Watching", run=run, heartbeat=time.time()))
                board.allowance(dict(allowance="1.25", revision=mission.digest(plan)))
                self.assertEqual(board.plan()["limit"], 0)
                self.assertEqual(board.snapshot()["pending_allowance"]["micros"], 1_250_000)
            with patch.object(project_board, "terminal_command", return_value=["true"]), \
                    patch.object(project_board.shutil, "which", return_value="codex"):
                board.launch(dict(client="codex", planning_client="subq"))
                board.launching.child.wait(timeout=5)
                board.launching.directory.cleanup()
            self.assertFalse(project_settings.allowance_path(self.root).exists())
            with self.assertRaisesRegex(ValueError, "plan changed"):
                board.allowance(dict(allowance="1", revision=mission.digest(plan)))
        self.assertEqual(board.plan()["limit"], 1_250_000)
        self.assertEqual(board.plan()["version"], 3)
        with mission.project(self.root) as project:
            self.assertEqual(project.plan()["milestones"], plan["milestones"])

    def test_cockpit_revise_plan_opens_the_base_revision_session(self):
        board = project_board.Board(self.root, "codex", None)
        data = dict(client="codex", planning_client="subq", model="", measure=False, auto_check=False,
                    remote=False, review_history=False, steer=False, protect=[], share=[],
                    review_scope="plan", allowance="0")
        with patch.dict(os.environ, {"XDG_STATE_HOME": str(self.root.parent / "host-state")}):
            revised = board.launch(dict(data, revise=True), manual=True)
            replanned = board.launch(dict(data, revise=True, replan_finding="F-1"), manual=True)
            plain = board.launch(dict(data, revise=False), manual=True)
        self.assertIn("--revise", revised)
        self.assertNotIn("--begin", revised)
        self.assertIn("--replan-finding=F-1", replanned)
        self.assertNotIn("--revise", plain)
        self.assertIn("--begin", plain)

    def test_revise_approval_uses_the_active_snapshot_as_the_planning_base(self):
        args = argparse.Namespace(revise=True, plan=None, approve=None, review_budget_usd=0)
        seen = {}

        def fake(folder, options, base=None, seed=None):
            seen.update(base=base, seed=seed)
            return None

        with patch.object(project_app, "plan_interactively", side_effect=fake):
            self.assertIsNone(project_app.approve_plan(self.root, args))
        self.assertEqual(seen["base"], self.plan)
        self.assertIsNone(seen["seed"])

    def test_replan_approval_seeds_the_interview_from_the_finding(self):
        args = argparse.Namespace(revise=True, plan=None, approve=None, review_budget_usd=0,
                                  replan_finding="F-1")
        seen = {}
        seed = dict(finding="F-1", original_expected="old", current_expected="now")

        def fake(folder, options, base=None, seed=None):
            seen.update(base=base, seed=seed)
            return None

        with patch.object(project_app, "plan_interactively", side_effect=fake), \
                patch.object(project_repair, "replan_seed", return_value=seed) as build:
            self.assertIsNone(project_app.approve_plan(self.root, args))
        build.assert_called_once()
        self.assertEqual(seen["base"], self.plan)
        self.assertEqual(seen["seed"], seed)

    def test_browser_lists_visible_folders_and_rejects_files(self):
        (self.root / "src").mkdir()
        (self.root / ".hidden").mkdir()
        (self.root / "linked").symlink_to(self.root / "src")
        board = project_board.Board(self.root, "codex", None)
        result = board.browse(str(self.root))
        self.assertEqual(result["folders"], ["src"])
        self.assertEqual(result["path"], str(self.root))
        self.assertEqual(result["parent"], str(self.root.parent))
        self.assertFalse(result["truncated"])
        self.assertEqual(project_board.Board(None, "codex", None).browse()["path"], str(Path.home()))
        with self.assertRaises(ValueError):
            board.browse(str(self.path))
        with self.assertRaises(ValueError):
            board.browse("bad\x00path")

    def test_opencode_setup_installs_its_plugin_outside_git(self):
        target = self.root / ".opencode/plugins/divergence-eye.js"
        target.parent.mkdir(parents=True)
        existing = target.with_name("divergence-eye.json")
        existing.write_text("owner settings")
        project_app.opencode_setup(self.root)
        self.assertEqual(existing.read_text(), "owner settings")
        source = mission.ROOT / "plugins/opencode/divergence-eye.js"
        self.assertEqual(target.read_text(encoding="utf-8"), source.read_text(encoding="utf-8"))
        settings = json.loads((self.folder / "opencode.json").read_text(encoding="utf-8"))
        self.assertEqual(settings, dict(workspace=str(self.root), state=str(self.root / ".eye/watch.sqlite"),
                                        repo=str(mission.ROOT), python=sys.executable, steer=False))
        project_app.opencode_setup(self.root)
        exclude = (self.root / ".git/info/exclude").read_text(encoding="utf-8").splitlines()
        self.assertEqual(exclude.count("/.opencode/plugins/divergence-eye.js"), 1)
        self.assertEqual(project_app.client_command("opencode", "/bin/opencode", True), ["/bin/opencode"])

    def test_setup_without_planning_service_saves_an_approved_check(self):
        root = project_files.workspace(self.root.parent / "new project", init=True)
        (root / "main.py").write_text("value = 1\n")
        (root / "secret.env").write_text("secret=test\n")
        (root / ".local").mkdir()
        (root / ".local" / "config.yaml").write_text("test-config: private\n")
        (root / "vendor").mkdir()
        (root / "vendor" / "package.js").write_text("export const value = 2;\n")
        board = project_board.Board(root, "codex", None)
        self.assertTrue(board.snapshot()["can_set_up"])
        config = dict(client="codex", planning_client="subq", starter=True, goal="Preserve the expected value",
                      check="python3 -m unittest")
        with patch.dict(os.environ, XDG_STATE_HOME=str(self.root.parent / "state")), \
                patch.object(project_review, "model_key", side_effect=ValueError("No API key")):
            command = shlex.split(board.launch(config, manual=True))
        self.assertIn("--begin", command)
        with mission.project(root) as project:
            [step] = project.plan()["milestones"]
            self.assertEqual(step["files"], ["main.py"])
            self.assertEqual(step["commands"][0]["argv"], ["python3", "-m", "unittest"])
            self.assertEqual(project.snapshot()["milestones"][0]["status"], "ready")
        self.assertFalse(board.snapshot()["can_set_up"])

    def test_workspace_starts_a_project_in_place_and_keeps_nested_folders_in_their_parent(self):
        folder = self.root.parent / "new project"
        folder.mkdir()
        (folder / "main.py").write_text("value = 1\n", encoding="utf-8")
        self.assertEqual(project_files.workspace(folder, init=True), folder.resolve())
        self.assertTrue((folder / ".git").is_dir())
        nested = folder / "nested"
        nested.mkdir()
        with self.assertRaisesRegex(ValueError, "Choose a Git working-tree root"):
            project_files.workspace(nested, init=True)
        self.assertFalse((nested / ".git").exists())
        self.assertTrue(project_files.creatable(folder))
        self.assertFalse(project_files.creatable(nested))

    def test_the_first_python_check_is_not_spoiled_by_its_own_cache_files(self):
        with outside.folder() as folder:
            root = Path(folder).resolve()
            project_files.git(root, "init", "-q")
            (root / "calc.py").write_text("def add(a, b):\n    return a + b\n", encoding="utf-8")
            (root / "test_calc.py").write_text(
                "import unittest\nimport calc\n\n\nclass T(unittest.TestCase):\n    def test_add(self):\n"
                "        self.assertEqual(calc.add(1, 2), 3)\n", encoding="utf-8")
            with patch.dict(os.environ):
                os.environ.pop("PYTHONDONTWRITEBYTECODE", None)
                command = f"{shlex.quote(sys.executable)} -m unittest"
                project_app.save_starter_plan(root, project_app.starter_plan(root, "Add numbers", command))
                with mission.project(root) as project:
                    self.assertEqual(project.check("first-assignment"), (True, "1 verification command(s) passed"))
                    (root / "calc.py").write_text("def add(a, b):\n    return a - b\n", encoding="utf-8")
                    passed, reason = project.check("first-assignment")
            self.assertFalse(passed)
            self.assertIn("exited with status 1", reason)
            self.assertFalse((root / "__pycache__").exists())

    def test_setup_command_starts_a_new_project_folder(self):
        root = self.root.parent / "cli project"
        root.mkdir()
        (root / "main.py").write_text("value = 1\n", encoding="utf-8")
        args = argparse.Namespace(command="setup", project=root, goal="Preserve the value",
                                  check="python3 -m unittest")
        self.assertEqual(project_app.run(args, None), 0)
        self.assertTrue((root / ".git").is_dir())
        with mission.project(root) as project:
            [step] = project.plan()["milestones"]
            self.assertEqual(step["files"], ["main.py"])

    def test_cockpit_can_start_a_new_project_folder(self):
        root = self.root.parent / "cockpit project"
        root.mkdir()
        (root / "main.py").write_text("value = 1\n", encoding="utf-8")
        board = project_board.Board(root, "codex", None)
        self.assertTrue(board.snapshot()["can_set_up"])
        config = dict(client="codex", planning_client="subq", starter=True, goal="Preserve the value",
                      check="python3 -m unittest")
        with patch.dict(os.environ, XDG_STATE_HOME=str(self.root.parent / "state")), \
                patch.object(project_review, "model_key", side_effect=ValueError("No API key")):
            command = shlex.split(board.launch(config, manual=True))
        self.assertTrue((root / ".git").is_dir())
        self.assertIn("--begin", command)
        with mission.project(root) as project:
            [step] = project.plan()["milestones"]
            self.assertEqual(step["commands"][0]["argv"], ["python3", "-m", "unittest"])

    def test_terminal_runs_with_cockpit_path_after_a_terminal_resets_it(self):
        terminal = self.root / "test-terminal"
        terminal.write_text('#!/bin/sh\nPATH=/usr/bin:/bin exec "$@"\n', encoding="utf-8")
        terminal.chmod(0o700)
        helper = self.root / "check-launch-path"
        helper.write_text("#!/bin/sh\nexit 23\n", encoding="utf-8")
        helper.chmod(0o700)
        with patch.dict(os.environ, {"PATH": f"{self.root}:/usr/bin:/bin"}):
            launch = project_board.TerminalLaunch(["check-launch-path"], [str(terminal)])
        self.addCleanup(launch.directory.cleanup)
        self.assertEqual(launch.child.wait(timeout=5), 23)
        self.assertIn("Divergence-Eye exited with status 23", launch.error(preparing=False))

    def test_terminal_proxy_success_without_wsl_start_is_not_a_session(self):
        launch = project_board.TerminalLaunch(["false"], ["true"])
        self.addCleanup(launch.directory.cleanup)
        self.assertEqual(launch.child.wait(timeout=5), 0)
        self.assertIsNone(launch.error(preparing=False))
        with patch.object(project_board.time, "monotonic", return_value=launch.deadline + 1):
            self.assertIn("terminal did not report back", launch.error(preparing=False))

    def test_windows_terminal_launch_names_the_tab_for_its_project(self):
        project = Path("/tmp/France demo; other")
        title = project_board.terminal_title(project)
        with (
            patch.dict(os.environ, WSL_DISTRO_NAME="Ubuntu"),
            patch.object(project_board.shutil, "which", return_value="/usr/bin/wt.exe"),
        ):
            command = project_board.terminal_command(["/bin/sh", "/tmp/start"], None, title)
        self.assertIn("--suppressApplicationTitle", command)
        self.assertEqual(command[command.index("--title") + 1], "France demo_ other · Divergence-Eye")
        self.assertEqual(command[-3:], ["--exec", "/bin/sh", "/tmp/start"])

    def test_manual_launch_keeps_current_settings_and_shell_quotes_paths(self):
        root = self.root.parent / "other workspace; 'draft'"
        with patch.dict(os.environ, {"XDG_STATE_HOME": str(self.root / ".eye" / "state")}), \
                patch.object(project_board.project_review, "model_key", side_effect=ValueError("No API key")), \
                patch.object(project_board.shutil, "which", return_value=None):
            board = project_board.Board(root, "codex", None)
            command = board.launch(
                dict(client="codex", planning_client="subq", measure=True, protect=["config/local settings"]),
                manual=True,
            )
            preferences = board.snapshot()["preferences"]
            self.assertTrue(preferences["measure"])
            live = board.launch(dict(client="claude-code", planning_client="subq", remote=True, review_history=True,
                                     live_review=True, big_check=True, share=["main.js"], allowance="1"),
                                manual=True)
        self.assertNotIn("--live-review", command)
        self.assertNotIn("--big-check", command)
        self.assertIn("--big-check", shlex.split(live))
        self.assertIn("--live-review", shlex.split(live))
        argv = shlex.split(command)
        self.assertEqual(argv[argv.index("--project") + 1], str(root))
        self.assertIn("--measure", argv)
        self.assertIn("--protect=config/local settings", argv)
        self.assertIsNone(board.launching)

    def test_command_receipt_reopens_for_a_git_visible_undeclared_override(self):
        [step] = self.plan["milestones"]
        revised = dict(self.plan, version=2, milestones=[dict(
            step, commands=[dict(argv=["test", "!", "-f", "settings.override"], inputs=["main.js"])])])
        with mission.project(self.root) as project:
            project.approve(revised, mission.digest(revised), accept_removals=True)
            self.assertTrue(project.check("export")[0])
            self.assertEqual(mission.task(project.snapshot(), "export")["status"], "verified")
            (self.root / "settings.override").write_text("example\n", encoding="utf-8")
            state = project.snapshot()
            self.assertEqual(mission.task(state, "export")["status"], "stale")
            receipt = project.verification_receipts(state["version"])["export"]
            self.assertEqual(receipt["inputs"], ["main.js"])
            self.assertTrue(receipt["git_workspace"])
            self.assertFalse(project.check("export")[0])

    def test_claude_shell_edit_between_polls_gets_same_turn_advice(self):
        monitor = project_watch.Supervisor(self.root)
        monitor.scan()
        database = self.folder / "watch.sqlite"
        payload = dict(cwd=str(self.root), session_id="shell")
        claude_watch.capture(dict(payload, hook_event_name="UserPromptSubmit", prompt="Edit"), self.root, database)
        payload.update(tool_name="Bash", tool_use_id="one",
                       tool_input=dict(command="sed -i 's/^old$/new/' main.js && git diff && python3 check.py"))
        claude_watch.capture(dict(payload, hook_event_name="PreToolUse"), self.root, database)
        self.path.write_text("new\n")
        monitor.scan()
        self.assertFalse(monitor.latest["changes"][-1]["events"])
        claude_watch.capture(dict(payload, hook_event_name="PostToolUse", tool_response=dict(interrupted=False)),
                             self.root, database)
        monitor.scan()
        refs = monitor.latest["changes"][-1]["events"]
        self.assertEqual(refs, [dict(id=3, session="shell", agent="parent")])
        with mission.project(self.root) as project:
            state = project.snapshot()
        monitor.add_finding(dict(rule="C1", path="main.js", message="Check region", quote="new",
                                 evidence="working tree", events=refs),
                            {"main.js": project_files.identity(monitor.files["main.js"])}, state["plan_hash"])
        monitor.publish(state, "Watching")
        self.assertIn("main.js", project_advice.take(self.root, database, "shell"))
        self.assertIsNone(project_advice.take(self.root, database, "shell"))

    def test_shell_attribution_requires_literal_local_completed_edit(self):
        data = dict(tool_name="Bash", cwd_relative="src", tool_response=dict(interrupted=False))
        event = dict(source="claude-code", event="PostToolUse", data=data)
        command = "sed -i 's/a/b/' main.js"
        for cmd in ("false && " + command, command + " other", command + ".bak*", command + " > out",
                    "sed -i 's/a/b/' ../../outside", "sed -i 's/a/b/' $file", "cat main.js"):
            data["tool_input"] = dict(command=cmd)
            self.assertEqual(project_watch.edited_paths(event, self.root), [], cmd)
        data["tool_input"] = dict(command=command)
        self.assertEqual(project_watch.edited_paths(event, self.root), ["src/main.js"])
        diff = dict(changedFiles=[str(self.path), "../outside", "/outside", "second.js", "second.js", None])
        data["tool_response"]["bashEditDiff"] = diff
        self.assertEqual(project_watch.edited_paths(event, self.root), ["main.js", "second.js"])
        diff["changedFiles"] = []
        self.assertEqual(project_watch.edited_paths(event, self.root), [])
        for response in ({}, dict(interrupted=True), dict(interrupted=False, exitCode=1)):
            data["tool_response"] = response
            self.assertEqual(project_watch.edited_paths(event, self.root), [])

    def test_codex_patch_attribution_links_each_changed_path_to_handoff(self):
        monitor = project_watch.Supervisor(self.root)
        monitor.scan()
        self.path.write_text("updated\n", encoding="utf-8")
        (self.root / "new.js").write_text("added\n", encoding="utf-8")
        database = self.folder / "watch.sqlite"
        watch_feed.record(database, dict(source="codex", session="codex/test", event="PostToolUse", agent="parent",
                                         data=dict(tool_name="apply_patch", tool_response="Exit code: 0\nOutput:\n"
                                                   "Success. Updated the following files:\nM main.js\nA new.js\n")), None)
        watch_feed.record(database, dict(session="codex/test", event="Stop", agent="parent", data={}), None)
        monitor.scan()
        self.assertEqual(set(monitor.handoffs[0]["paths"]), {"main.js", "new.js"})
        self.assertEqual([row["events"][0]["id"] for row in monitor.latest["changes"]], [1, 1])
