import json
from hashlib import sha256
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

from eye import watch_capture
from eye.claude_watch import capture as capture_claude
from eye.codex_watch import EVENTS
from eye.opencode_watch import capture as capture_opencode
from eye.watch_evidence import edit_state, matches
from eye.watch_feed import journal, read_events


ROOT = Path(__file__).resolve().parents[1]

OPENCODE_PLUGIN_HARNESS = r"""
import { pathToFileURL } from "node:url"
const [plugin, directory] = process.argv.slice(2)
const hooks = {}
const ctx = {
  location: { directory },
  session: {
    hook: async (name, callback) => { hooks[`session:${name}`] = callback },
    prompt: async () => {},
  },
  tool: { hook: async (name, callback) => { hooks[`tool:${name}`] = callback } },
  event: { subscribe: async function* () {} },
}
const module = await import(pathToFileURL(plugin).href)
await module.default.setup(ctx)
await hooks["session:prompt"]({sessionID: "ses_test", messageID: "msg_1", prompt: {text: "Fix it."}})
await hooks["tool:execute.before"]({sessionID: "ses_test", messageID: "msg_1", tool: "edit", id: "call_1",
  input: {path: "main.py"}})
await new Promise(resolve => setTimeout(resolve, 1500))
console.log("opencode plugin harness ok")
"""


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

    @unittest.skipUnless(shutil.which("node"), "node not installed")
    def run_opencode_plugin(self, heartbeat, fake=False):
        plugin = self.workspace / ".opencode/plugins/divergence-eye.js"
        plugin.parent.mkdir(parents=True)
        shutil.copy(ROOT / "plugins/opencode/divergence-eye.js", plugin)
        (self.workspace / ".eye").mkdir()
        (self.workspace / ".eye/status.json").write_text(json.dumps(dict(client="opencode", health="Watching", heartbeat=heartbeat)))
        captured = ""
        with tempfile.TemporaryDirectory() as folder:
            python = sys.executable
            env = {name: value for name, value in os.environ.items() if not name.startswith("DIVERGENCE_EYE_")}
            if fake:
                python = str(Path(folder) / "fake-python")
                Path(python).write_text('#!/bin/sh\ncat >> "$OPENCODE_CAPTURE_LOG"\n'
                                        'printf "\\n" >> "$OPENCODE_CAPTURE_LOG"\n', encoding="utf-8")
                Path(python).chmod(0o700)
                log = Path(folder) / "captures.jsonl"
                env["OPENCODE_CAPTURE_LOG"] = str(log)
            (self.workspace / ".eye/opencode.json").write_text(json.dumps(dict(
                workspace=str(self.workspace), state=str(self.db), repo=str(ROOT), python=python)))
            harness = Path(folder) / "opencode-plugin.mjs"
            harness.write_text(OPENCODE_PLUGIN_HARNESS)
            result = subprocess.run(["node", str(harness), str(plugin), str(self.workspace)],
                                    env=env, capture_output=True, text=True, timeout=30)
            if fake:
                captured = log.read_text(encoding="utf-8")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("opencode plugin harness ok", result.stdout)
        return captured

    def test_opencode_plugin_reads_project_settings_without_launcher_environment(self):
        self.run_opencode_plugin(time.time())
        self.assertEqual([row["event"] for row in self.events()], ["UserPromptSubmit", "PreToolUse"])

    def test_opencode_plugin_batches_events_into_one_collector(self):
        captured = self.run_opencode_plugin(time.time(), fake=True)
        lines = [line for line in captured.splitlines() if line.strip()]
        self.assertEqual(len(lines), 1, captured)
        self.assertEqual([item["hook_event_name"] for item in json.loads(lines[0])],
                         ["UserPromptSubmit", "PreToolUse"])

    def test_opencode_plugin_stays_idle_without_a_live_supervisor(self):
        self.run_opencode_plugin(time.time() - 120)
        self.assertFalse(self.db.exists())

    @unittest.skipUnless(shutil.which("node"), "node not installed")
    def test_opencode_plugin_records_an_edit_before_it_asks_for_advice(self):
        """Through the settings file, as on a shared server, with and without --steer."""
        plugin = self.workspace / ".opencode/plugins/divergence-eye.js"
        plugin.parent.mkdir(parents=True)
        shutil.copy(ROOT / "plugins/opencode/divergence-eye.js", plugin)
        (self.workspace / ".eye").mkdir()
        (self.workspace / ".eye/status.json").write_text(json.dumps(dict(client="opencode", health="Watching", heartbeat=time.time())))
        harness = self.workspace / "steer.mjs"
        harness.write_text(OPENCODE_PLUGIN_HARNESS.replace("prompt: async () => {},",
                                                           "prompt: async (sent) => console.log(`SENT ${sent.text}`),")
                           .replace("await new Promise", """const big = "x".repeat(700_000)
for (const id of ["call_1", "call_2", "call_3", "call_4"])
  await hooks["tool:execute.after"]({sessionID: "ses_test", messageID: "msg_1", tool: "edit", id, status: "completed",
    input: {path: "main.py"}, result: big})
await new Promise""", 1))
        log, fake = self.workspace / "calls.log", self.workspace / "fake-python"
        fake.write_text(f"""#!/bin/sh
case "$2" in
  *advice.py) echo advice >> '{log}'; echo "Divergence-Eye advice $DIVERGENCE_EYE_PROJECT_STEER" ;;
  *) printf 'capture %s\\n' "$(wc -c)" >> '{log}' ;;
esac
""", encoding="utf-8")
        fake.chmod(0o700)
        env = {name: value for name, value in os.environ.items() if not name.startswith("DIVERGENCE_EYE_")}
        for steer in (True, False):
            log.write_text("")
            (self.workspace / ".eye/opencode.json").write_text(json.dumps(dict(
                workspace=str(self.workspace), state=str(self.db), repo=str(ROOT), python=str(fake), steer=steer)))
            result = subprocess.run(["node", str(harness), str(plugin), str(self.workspace)], env=env,
                                    capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr)
            calls = log.read_text().split("\n")[:-1]
            sizes = [int(line.split()[1]) for line in calls if line.startswith("capture")]
            self.assertGreater(sum(sizes), 2_800_000)
            self.assertTrue(all(size < watch_capture.HOOK_LIMIT for size in sizes), sizes)
            self.assertEqual("SENT Divergence-Eye advice 1" in result.stdout, steer)
            if steer:
                self.assertEqual(calls[-1], "advice")
                self.assertLess(calls.count("advice"), 4)
            else:
                self.assertNotIn("advice", calls)

    def test_one_bad_event_does_not_drop_the_rest_of_its_batch(self):
        envelope = {"cwd": str(self.workspace), "session_id": "ses_batch"}
        payloads = [["not an event"], {**envelope, "hook_event_name": "Stop", "prompt_id": "msg_1"}]
        result = subprocess.run([sys.executable, "-B", str(ROOT / "plugins/opencode/capture.py")], env=self.env,
                                input=json.dumps(payloads), capture_output=True, text=True, timeout=10)
        self.assertEqual([row["event"] for row in self.events()], ["Stop"], result.stderr)

    def test_opencode_capture_records_a_batch(self):
        script = ROOT / "plugins/opencode/capture.py"
        envelope = {"cwd": str(self.workspace), "session_id": "ses_batch"}
        payloads = [{**envelope, "hook_event_name": "UserPromptSubmit", "prompt": "One", "prompt_id": "msg_1"},
                    {**envelope, "hook_event_name": "Stop", "prompt_id": "msg_1"}]
        result = subprocess.run([sys.executable, "-B", str(script)], env=self.env,
                                input=json.dumps(payloads), capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual([row["event"] for row in self.events()], ["UserPromptSubmit", "Stop"])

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
