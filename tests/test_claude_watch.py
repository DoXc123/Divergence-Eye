import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from eye.claude_watch import capture, redact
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
