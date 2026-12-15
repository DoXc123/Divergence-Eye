import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from eye.claude_watch import capture as capture_claude
from eye.codex_watch import EVENTS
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

    @unittest.skipUnless(shutil.which("node"), "Node is required for the OpenCode adapter test")
    def test_opencode_backfills_and_deduplicates_projected_history(self):
        script = """
import plugin from './plugins/opencode/index.js'
import { setTimeout as sleep } from 'node:timers/promises'
const cwd = process.env.DIVERGENCE_EYE_WORKSPACE
const location = { directory: cwd }
const signal = { type: 'session.execution.succeeded', location }
const phase = Number(process.env.EYE_TEST_PHASE)
const user = (id, text) => ({ id, type: 'user', text, time: { created: 100 } })
const result = { id: 'm3', type: 'assistant', content: [{
  type: 'tool', id: 'call', name: 'read', state: { status: 'completed', input: { filePath: '.env' },
    content: [{ type: 'text', text: 'fixture-secret' }, { type: 'image', data: 'image-bytes' }] },
}, { type: 'text', text: 'Worker report.' }] }
const worker = [user('m2', 'Worker assignment.'), result, { type: 'idle', id: 'm4', outcome: 'succeeded' }]
const main = [user('m1', 'Keep the original output.'), user('m5', 'Amend the original output.')]
const session = {
  hook: async () => ({ dispose: async () => {} }),
  get: async ({ sessionID }) => ({ id: sessionID, parentID: sessionID === 'child' ? 'root' : undefined,
    location: sessionID === 'outside' ? { directory: cwd + '-other' } : location }),
  context: async ({ sessionID }) => {
    if (sessionID === 'outside') throw new Error('must not fetch outside history')
    return sessionID === 'child' ? worker : main.slice(0, phase)
  },
}
const event = { async *subscribe() {
  for (const sessionID of ['root', 'child', 'outside']) yield { ...signal, data: { sessionID } }
  await sleep(600)
} }
const dispose = await plugin.setup({ location, session, event })
await sleep(550)
await dispose()
"""
        for phase in (1, 2):
            result = subprocess.run(["node", "--input-type=module", "-e", script], cwd=ROOT,
                                    env=self.env | {"EYE_TEST_PHASE": str(phase)}, capture_output=True,
                                    text=True, timeout=5, check=True)
            self.assertEqual(result.stderr, "")
        events = self.events()
        self.assertEqual({row["session"] for row in events}, {"opencode/root"})
        self.assertEqual([row["data"]["prompt"] for row in events if row["event"] == "UserPromptSubmit"],
                         ["Keep the original output.", "Amend the original output."])
        worker = [row for row in events if row["agent"] == "child"]
        self.assertEqual([row["event"] for row in worker], ["SubagentStart", "DelegatedPrompt", "PreToolUse",
                         "PostToolUse", "AssistantMessage", "SubagentStop"])
        self.assertEqual(worker[-1]["parent_session"], "opencode/root")
        self.assertEqual(worker[-1]["data"]["last_assistant_message"], "Worker report.")
        self.assertEqual(worker[3]["data"]["tool_response"], "[redacted protected path output]")
