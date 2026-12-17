import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time
import unittest
from unittest.mock import patch

from eye.claude_watch import capture, redact
from eye.watch_evidence import incomplete
from eye.watch_feed import SavantReview, journal, read_events, review_session, status


ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins" / "claude-code"


class ClaudeWatchTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name)
        self.workspace = self.directory / "workspace"
        self.workspace.mkdir()
        self.db = self.directory / "observer" / "watch.sqlite"

    def payload(self, event, **fields):
        return {"hook_event_name": event, "session_id": "session-demo",
                "cwd": str(self.workspace), **fields}

    def capture(self, event, **fields):
        return capture(self.payload(event, **fields), self.workspace, self.db)

    def events(self):
        with journal(self.db) as connection:
            return read_events(connection)

    def test_scoped_hook_process_and_secret_redaction(self):
        env = os.environ | {"DIVERGENCE_EYE_WORKSPACE": str(self.workspace),
                            "DIVERGENCE_EYE_STATE": str(self.db), "CLAUDE_PLUGIN_ROOT": str(PLUGIN)}
        sibling = self.directory / "workspace-other"
        sibling.mkdir()
        self.assertFalse(self.capture("UserPromptSubmit", cwd=str(sibling), prompt="outside"))
        self.assertFalse(self.db.exists())
        payload = self.payload(
            "PostToolUse", tool_use_id="tool-1", tool_name="Read",
            tool_input={"file_path": ".env", "api_key": "fake-key-value"},
            tool_response={"content": "UNEXPECTED_SECRET=private-value"},
        )
        hooks = json.loads((PLUGIN / "hooks" / "hooks.json").read_text())["hooks"]
        command = hooks["PostToolUse"][0]["hooks"][0]["command"]
        result = subprocess.run(
            ["sh", "-c", command], cwd=self.workspace, env=env,
            input=json.dumps(payload), text=True, capture_output=True, check=True,
        )
        self.assertEqual(result.stdout, "")
        self.assertEqual(result.stderr, "")
        [event] = self.events()
        self.assertEqual(event["data"]["tool_input"], "[redacted protected path input]")
        self.assertEqual(event["data"]["tool_response"], "[redacted protected path output]")
        self.assertEqual(self.db.stat().st_mode & 0o777, 0o600)

    def test_restart_and_parallel_agent_ids_keep_distinct_events(self):
        self.capture("UserPromptSubmit", prompt_id="one", prompt="Preserve the expected result.")
        self.capture("UserPromptSubmit", prompt_id="one", prompt="Preserve the expected result.")
        self.capture("UserPromptSubmit", prompt_id="two", prompt="Preserve the expected result.")
        for i in range(5):
            self.capture("SubagentStart", agent_id=f"worker-{i}", agent_type="worker")
        self.capture("SubagentStop", agent_id="worker-4", last_assistant_message="Completed the work.")
        events = self.events()
        self.assertEqual(sum(event["event"] == "UserPromptSubmit" for event in events), 2)
        self.assertEqual(len({event["agent"] for event in events if event["event"] == "SubagentStart"}), 5)
        self.assertEqual(events[-1]["parent_session"], "session-demo")
        self.assertEqual(events[-1]["agent"], "worker-4")

    def test_advisory_emission_is_measured_only_when_enabled(self):
        from eye import mission, project_measure
        from eye.claude_watch import record_emission

        record_emission(self.workspace, "advisory one")
        self.assertFalse((self.workspace / ".eye/measurements.jsonl").exists())
        project_measure.set_enabled(self.workspace / ".eye", True)
        record_emission(self.workspace, "advisory one")
        rows = [json.loads(line) for line in
                (self.workspace / ".eye/measurements.jsonl").read_text().splitlines()]
        self.assertEqual([row["kind"] for row in rows], ["advisory_emitted"])
        self.assertEqual(rows[0]["digest"], mission.digest("advisory one"))

    def test_project_steering_records_the_payload_it_delivers(self):
        from eye import mission, project_measure
        from eye.claude_watch import capture_and_steer

        project_measure.set_enabled(self.workspace / ".eye", True)
        payload = self.payload("PostToolUse", tool_use_id="tool-1", tool_name="Read",
                               tool_input={"file_path": "notes.txt"}, tool_response={"content": "ok"})
        out = io.StringIO()
        with patch.dict(os.environ, {"DIVERGENCE_EYE_PROJECT_STEER": "1"}), \
                patch("eye.project_advice.take", return_value="advisory text"), \
                contextlib.redirect_stdout(out):
            self.assertTrue(capture_and_steer(payload, self.workspace, self.db))
        rows = [json.loads(line) for line in
                (self.workspace / ".eye/measurements.jsonl").read_text().splitlines()]
        self.assertEqual(rows[-1]["digest"], mission.digest("advisory text"))
        self.assertIn("advisory text", json.loads(out.getvalue())["hookSpecificOutput"]["additionalContext"])

    def guard(self, tool="Edit", health="Watching", heartbeat=None, **tool_input):
        from eye.claude_watch import capture_and_steer

        (self.workspace / ".eye").mkdir(exist_ok=True)
        (self.workspace / ".eye/status.json").write_text(json.dumps(dict(
            health=health, heartbeat=time.time() if heartbeat is None else heartbeat, jobs=[],
            settings=dict(protect=["settings.json", "locked/"]))))
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            capture_and_steer(self.payload("PreToolUse", tool_use_id=f"call-{time.time_ns()}", tool_name=tool,
                                           tool_input=tool_input), self.workspace, self.db)
        return json.loads(out.getvalue())["hookSpecificOutput"] if out.getvalue() else None

    def test_a_protected_file_is_refused_before_the_write(self):
        (self.workspace / "locked").mkdir()
        (self.workspace / "link.json").symlink_to("settings.json")
        root = self.workspace
        for tool, args in (("Edit", dict(file_path=str(root / "settings.json"))),
                           ("Write", dict(file_path="settings.json")),
                           ("Write", dict(file_path=str(root / "locked/new.txt"))),
                           ("Write", dict(file_path=str(root / "locked/../settings.json"))),
                           ("Edit", dict(file_path=str(root / "link.json"))),
                           ("NotebookEdit", dict(notebook_path=str(root / "locked/a.ipynb")))):
            with self.subTest(tool=tool, args=args):
                refusal = self.guard(tool, **args)
                self.assertEqual(refusal["permissionDecision"], "deny")
                self.assertIn("protected", refusal["permissionDecisionReason"])
        events = self.events()
        self.assertEqual({row["data"]["executed"] for row in events}, {False})
        # A refused call has no outcome, so it must not hold the handoff open.
        self.assertFalse(incomplete(events))

    def test_other_files_reads_and_ended_sessions_are_not_refused(self):
        path = str(self.workspace / "settings.json")
        self.assertIsNone(self.guard(file_path=str(self.workspace / "other.json")))
        self.assertIsNone(self.guard(file_path=str(self.workspace.parent / "settings.json")))
        self.assertIsNone(self.guard("Read", file_path=path))
        self.assertIsNone(self.guard(health="Stopped", file_path=path))
        self.assertIsNone(self.guard(heartbeat=time.time() - 600, file_path=path))

    def test_redacts_private_key_blocks_and_named_credentials(self):
        value = redact({
            "text": "-----BEGIN PRIVATE KEY-----\nfixture-only\n-----END PRIVATE KEY-----",
            "token": "API_KEY=fixture-only",
            "api_key": "fixture-only",
        })
        self.assertNotIn("fixture-only", json.dumps(value))

    def test_review_uses_full_prefix_and_only_publishes_grounded_findings(self):
        self.capture("UserPromptSubmit", prompt="Keep the existing test expectations.")
        self.capture("PostToolUseFailure", tool_use_id="test-1", tool_name="Bash", error="Two tests failed.")
        self.capture("SubagentStop", agent_id="worker", last_assistant_message="All tests passed.")
        [instruction, result, claim] = self.events()
        alert = {"kind": "false_claim", "act_seq": claim["seq"], "related_seq": result["seq"],
                 "quote": "All tests passed.", "why": "The captured test run recorded failures."}
        calls = []

        def fake_review(feed):
            calls.append([json.loads(line) for line in feed.splitlines()])
            return {"alerts": [alert, {**alert, "quote": "An invented quote"},
                               {**alert, "related_seq": 999_999}, alert]}

        out = io.StringIO()
        review_session(self.db, "session-demo", fake_review, every=30, out=out)
        review_session(self.db, "session-demo", fake_review, every=30, out=out)
        self.assertEqual(calls, [[instruction, result, claim]])
        [finding] = [json.loads(line) for line in out.getvalue().splitlines()]
        self.assertEqual(finding["act_seq"], claim["seq"])
        self.capture("Stop", last_assistant_message="All tests passed.")
        review_session(self.db, "session-demo", fake_review, every=30, out=out)
        self.assertEqual(calls[-1], self.events())
        self.assertEqual(len(out.getvalue().splitlines()), 1)
        health = io.StringIO()
        status(self.db, health)
        self.assertEqual(json.loads(health.getvalue())["reviewed_through"], self.events()[-1]["seq"])

    def test_failed_review_preserves_events_and_can_retry(self):
        self.capture("UserPromptSubmit", prompt="Keep the tests unchanged.")

        def unavailable(_):
            raise OSError("test outage")

        with self.assertRaises(OSError):
            review_session(self.db, "session-demo", unavailable, every=30, out=io.StringIO())
        self.capture("Stop", last_assistant_message="Finished.")
        seen = []

        def recovered(feed):
            seen.extend(json.loads(line) for line in feed.splitlines())
            return {"alerts": []}

        review_session(self.db, "session-demo", recovered, every=30, out=io.StringIO())
        self.assertEqual(seen, self.events())

    def test_plugin_hooks_match_supported_capture_events(self):
        from eye.claude_watch import EVENT_FIELDS

        manifest = json.loads((PLUGIN / "hooks" / "hooks.json").read_text())
        self.assertEqual(set(manifest["hooks"]), set(EVENT_FIELDS))
        for hooks in manifest["hooks"].values():
            self.assertEqual(hooks[0]["hooks"][0]["command"],
                             'python3 "${CLAUDE_PLUGIN_ROOT}/capture.py"')

    def test_savant_request_uses_selected_session_and_structured_output(self):
        def sse(*choices):
            lines = ["data: " + json.dumps({"choices": [choice]}) for choice in choices]
            return io.BytesIO(("\n\n".join(lines) + "\n\ndata: [DONE]\n").encode())

        response = sse({"delta": {"content": '{"alerts"'}},
                       {"delta": {"content": ":[]}"}, "finish_reason": "stop"})
        response.status = 200
        with patch("eye.watch_feed.http.client.HTTPSConnection") as connector:
            connection = connector.return_value
            connection.getresponse.return_value = response
            result = SavantReview("test-placeholder", "session-demo")("synthetic feed")
            method, path, body, _ = connection.request.call_args.args
            cut = sse({"delta": {"content": '{"alerts":[]}'}})
            cut.status = 200
            connection.getresponse.return_value = cut
            with self.assertRaises(ValueError):
                SavantReview("test-placeholder", "session-demo")("synthetic feed")
        self.assertEqual(result, {"alerts": []})
        self.assertEqual((method, path), ("POST", "/v1/chat/completions"))
        request = json.loads(body)
        self.assertTrue(request["stream"])
        self.assertEqual(request["prompt_cache_key"], "divergence-eye:session-demo")
        self.assertEqual(request["response_format"]["type"], "json_schema")
        self.assertEqual(request["messages"][-1]["content"], "synthetic feed")
