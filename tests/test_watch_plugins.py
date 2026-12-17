import json
from hashlib import sha256
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from eye.claude_watch import capture as capture_claude
from eye.codex_watch import EVENTS
from eye.opencode_watch import capture as capture_opencode
from eye.watch_evidence import edit_state, matches
from eye.watch_feed import journal, read_events


ROOT = Path(__file__).resolve().parents[1]


class WatchPluginsTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.workspace = Path(temp.name) / "workspace"
        self.workspace.mkdir()
        self.outside = self.workspace.with_name("workspace-other")
        self.outside.mkdir()
        self.db = self.workspace.parent / "watch.sqlite"
        self.env = os.environ | {"DIVERGENCE_EYE_WORKSPACE": str(self.workspace),
                                 "DIVERGENCE_EYE_STATE": str(self.db), "DIVERGENCE_EYE_REPO": str(ROOT)}

    def events(self):
        with journal(self.db) as connection:
            return read_events(connection)

    def test_codex_uses_installed_hooks_and_keeps_source_identity(self):
        plugin = ROOT / "plugins/codex"
        cache = shutil.copytree(plugin, self.workspace.parent / "codex-cache")
        hooks = json.loads((cache / "hooks/hooks.json").read_text())["hooks"]
        self.assertEqual(set(hooks), EVENTS)
        env = self.env | {"PLUGIN_ROOT": str(cache)}

        def hook(event, **payload):
            args = {"hook_event_name": event, "cwd": str(self.workspace), "session_id": "same-id",
                    "turn_id": "t1", **payload}
            return subprocess.run(["sh", "-c", hooks[event][0]["hooks"][0]["command"]], env=env,
                                  cwd=self.workspace, input=json.dumps(args), capture_output=True,
                                  text=True, timeout=5, check=True).stdout

        hook("UserPromptSubmit", cwd=str(self.outside), prompt="outside")
        self.assertFalse(self.db.exists())
        hook("UserPromptSubmit", prompt="Initial requirement.")
        hook("UserPromptSubmit", prompt="Initial requirement.")
        hook("UserPromptSubmit", prompt="Amended requirement.")
        hook("PostToolUse", tool_use_id="spawn", tool_name="spawn_agent",
             tool_response='{"agent_id":"worker-1"}')
        hook("SubagentStart", agent_id="worker-1", agent_type="worker")
        hook("UserPromptSubmit", agent_id="worker-1", prompt="Worker assignment.")
        hook("PostToolUse", agent_id="worker-1", tool_use_id="call-1",
             tool_name="Bash", tool_input={"command": "cat .env"},
             tool_response="fixture-secret")
        hook("SubagentStop", agent_id="worker-1", last_assistant_message="I completed the job.")
        self.assertEqual(json.loads(hook("Stop", last_assistant_message="Done.")), {})
        capture_claude({"hook_event_name": "Stop", "cwd": str(self.workspace), "session_id": "same-id"},
                       self.workspace, self.db)
        *codex, claude = self.events()
        self.assertEqual([row["event"] for row in codex], ["UserPromptSubmit", "UserPromptSubmit",
                         "PostToolUse", "SubagentStart", "DelegatedPrompt", "PostToolUse", "SubagentStop", "Stop"])
        self.assertEqual({row["session"] for row in codex}, {"codex/same-id"})
        self.assertEqual(claude["session"], "same-id")
        self.assertEqual(codex[-2]["parent_session"], "codex/same-id")
        self.assertEqual(codex[2]["data"]["child_agent_id"], codex[4]["agent"])
        self.assertEqual(codex[-3]["data"]["tool_response"], "[redacted protected path output]")

    def test_opencode_plugin_records_prompts_tools_and_stop_once(self):
        envelope = {"cwd": str(self.workspace), "session_id": "ses_1"}
        edit = {"path": str(self.workspace / "main.py"), "oldString": "a", "newString": "b"}
        capture_opencode({**envelope, "hook_event_name": "UserPromptSubmit", "prompt": "Fix it.",
                          "prompt_id": "msg_1"}, self.workspace, self.db)
        capture_opencode({**envelope, "hook_event_name": "PreToolUse", "tool_name": "edit",
                          "tool_use_id": "call_1", "tool_input": edit}, self.workspace, self.db)
        capture_opencode({**envelope, "hook_event_name": "PostToolUse", "tool_name": "edit",
                          "tool_use_id": "call_1", "tool_input": edit, "executed": True,
                          "tool_response": {"metadata": {"files": [{"status": "modified"}]}}},
                         self.workspace, self.db)
        capture_opencode({**envelope, "hook_event_name": "Stop", "prompt_id": "msg_1"}, self.workspace, self.db)
        capture_opencode({**envelope, "hook_event_name": "Stop", "prompt_id": "msg_1"}, self.workspace, self.db)
        capture_opencode({**envelope, "cwd": str(self.outside), "hook_event_name": "UserPromptSubmit",
                          "prompt": "outside", "prompt_id": "msg_2"}, self.workspace, self.db)
        rows = self.events()
        self.assertEqual([row["event"] for row in rows], ["UserPromptSubmit", "PreToolUse", "PostToolUse", "Stop"])
        self.assertEqual({row["session"] for row in rows}, {"opencode/ses_1"})
        self.assertEqual(rows[2]["data"]["tool_use_id"], "call_1")

    def test_opencode_tool_results_count_as_completed_edits(self):
        event = {"event": "PostToolUse", "data": {
            "tool_name": "edit", "executed": True,
            "tool_response": {"metadata": {"files": [{"status": "modified"}]}}}}
        self.assertEqual(edit_state(event), "completed")
        # The exact result OpenCode 2.5.1 returns for a write carries no file metadata.
        event = {"event": "PostToolUse", "source": "opencode", "data": {
            "tool_name": "write", "executed": True,
            "tool_response": {"output": "Wrote file successfully: notes.md",
                              "content": [{"type": "text", "text": "Wrote file successfully: notes.md"}]}}}
        self.assertEqual(edit_state(event), "completed")
        self.assertEqual(edit_state({**event, "source": "claude-code"}), "incomplete")
        event["data"]["tool_response"]["error"] = "disk full"
        self.assertEqual(edit_state(event), "failed")
        (self.workspace / "main.py").write_text("bye\n")
        change = {"seq": 3, "file": sha256(b"bye\n").hexdigest()}
        event = {"seq": 3, "data": {"tool_name": "edit", "tool_input": {"newString": "bye", "oldString": "hi"}}}
        self.assertTrue(matches(event, change, self.workspace, "main.py"))

    def test_opencode_advice_helper_is_silent_without_a_finding(self):
        script = ROOT / "plugins/opencode/advice.py"
        result = subprocess.run([sys.executable, "-B", str(script), "opencode/none"], env=self.env,
                                capture_output=True, text=True, timeout=10)
        self.assertEqual((result.returncode, result.stdout), (0, ""))

    def test_opencode_advice_needs_the_steering_setting(self):
        folder = self.workspace / "stub"
        (folder / "eye").mkdir(parents=True)
        (folder / "eye/__init__.py").write_text("")
        (folder / "eye/watch_feed.py").write_text("def state_path():\n    return None\n")
        (folder / "eye/project_advice.py").write_text("def take(*args):\n    return 'advice'\n")
        for value, expected in (("0", ""), ("1", "advice\n")):
            env = self.env | {"DIVERGENCE_EYE_REPO": str(folder), "DIVERGENCE_EYE_PROJECT_STEER": value}
            result = subprocess.run([sys.executable, "-B", str(ROOT / "plugins/opencode/advice.py"), "opencode/a"],
                                    env=env, capture_output=True, text=True, timeout=10)
            self.assertEqual((result.returncode, result.stdout), (0, expected))

    def test_claude_background_report_cannot_be_a_user_instruction(self):
        envelope = {"cwd": str(self.workspace), "session_id": "session-demo"}
        capture_claude({**envelope, "hook_event_name": "PostToolUse", "tool_name": "Agent",
                        "tool_use_id": "call", "tool_response": {"agentId": "worker"}}, self.workspace, self.db)
        capture_claude({**envelope, "hook_event_name": "UserPromptSubmit",
                        "prompt": "<task-notification>\n<task-id>worker</task-id>\n<tool-use-id>call</tool-use-id>"
                                  "\n<status>completed</status>\n<result>Worker report.</result>\n</task-notification>"},
                       self.workspace, self.db)
        call, report = self.events()
        self.assertEqual(call["data"]["child_agent_id"], report["agent"])
        self.assertEqual(report["event"], "SubagentNotification")
        self.assertEqual(report["data"]["last_assistant_message"], "Worker report.")
        self.assertEqual(report["data"]["tool_use_id"], call["data"]["tool_use_id"])
