"""Exact plan settings are checked without a model, and an unusable model answer is reported as one."""
import json
from pathlib import Path
import time
import unittest

from eye import mission, project_files, project_live, project_watch, watch_feed
from eye.llm_api import Reply
from tests import outside

FILE = "settings/app.json"
SETTING = 'Set "region": "eu-west".'


def plan(*constraints, files=(FILE,)):
    return dict(version=1, vision="Finish the settings.", constraints=list(constraints),
                milestones=[dict(id="app", title="App", owner="lead", requires=[], checks=[], goal="Finish.",
                                 files=list(files), commands=[dict(argv=["true"], inputs=list(files))])],
                policy=dict(check_hashes={}, pause_tasks=[], review_microusd=100_000))


class LiveRules(unittest.TestCase):
    def setUp(self):
        folder = outside.folder()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name) / "repo"
        self.path = self.root / FILE
        self.path.parent.mkdir(parents=True)
        self.write(region="unset", format="default")
        project_files.git(self.root, "init", "-q")
        project_files.exclude_state(self.root)
        project_files.git(self.root, "add", ".")
        project_files.git(self.root, "-c", "user.name=T", "-c", "user.email=t@example.invalid", "commit", "-qm", "s")
        self.requests = []

    def write(self, **data):
        self.path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

    def capture(self, event, data):
        watch_feed.record(self.root / ".eye/watch.sqlite", dict(
            session="s", event=event, agent="parent", received_at=time.time(), data=data), None)

    def monitor(self, approved, *rules):
        with mission.project(self.root, create=True) as project:
            project.approve(approved, mission.digest(approved))

        def savant(messages, **options):
            self.requests.append((messages[1]["content"], options["response_format"]))
            return Reply(text=json.dumps(dict(rules=list(rules))))

        def review(*args, **options):
            return Reply(text='{"findings":[]}')

        monitor = project_watch.Supervisor(self.root, allowed=[FILE], client=review, review_history=True,
                                           live_clients=(savant, None))
        self.addCleanup(monitor.close)
        monitor.scan()  # The starting files are the baseline.
        return monitor

    def edit(self, monitor, **data):
        """Make one edit and return the live outcome for it."""
        self.write(**data)
        self.capture("PostToolUse", dict(tool_name="Edit", tool_input={"file_path": str(self.path)},
                                         tool_response="ok"))
        end = time.monotonic() + 5
        while time.monotonic() < end:
            monitor.scan()
            row = monitor.live.edits.get(FILE)
            if row and row["state"] not in ("pending", "checking"):
                return row["state"]
            time.sleep(0.02)
        self.fail("No live outcome")

    def test_exact_setting_warns_when_the_model_returns_nothing_usable(self):
        garbled = dict(rule=SETTING, path=FILE, expected="", exception="", history=[])
        monitor = self.monitor(plan(SETTING), garbled)
        self.capture("UserPromptSubmit", {"prompt": "Complete the ticket"})
        self.assertEqual(self.edit(monitor, region="us-east", format="default"), "drift")
        [finding] = monitor.findings
        self.assertEqual((finding["rule"], finding["quote"]), ("C1", '"region": "us-east"'))
        self.assertEqual(self.edit(monitor, region="eu-west", format="default"), "consistent")

    def test_a_setting_nobody_has_changed_yet_is_not_drift(self):
        monitor = self.monitor(plan(SETTING))
        self.assertEqual(self.edit(monitor, region="unset", format="compact"), "uncertain")
        self.assertEqual(monitor.findings, [])

    def test_an_owner_message_about_the_setting_goes_to_the_model(self):
        for prompt in ("Keep the region from the ticket", "Use us-east for now", "x [truncated]"):
            self.assertTrue(project_live.raised(dict(field="region", value="eu-west"), "us-east", [prompt]), prompt)
        self.assertFalse(project_live.raised(dict(field="region", value="eu-west"), "us-east", ["Fix regional text"]))
        monitor = self.monitor(plan(SETTING))
        self.capture("UserPromptSubmit", {"prompt": "Use us-east for now"})
        self.assertNotEqual(self.edit(monitor, region="us-east", format="default"), "drift")
        self.assertEqual(monitor.findings, [])

    def test_a_plan_without_usable_rules_says_so(self):
        monitor = self.monitor(plan("Keep exports in Europe."), dict(rule="x", path=FILE, expected="", exception="",
                                                                    history=[]))
        self.assertEqual(self.edit(monitor, region="us-east", format="default"), "no usable rules")
        self.assertEqual(monitor.latest["live_review"]["state"], "no usable rules")

    def test_only_one_unambiguous_json_target_is_checked_locally(self):
        self.assertEqual([rule["rule"] for rule in project_live.plan_rules(plan(SETTING))], ["C1"])
        for case in (plan(SETTING, 'Set "region": "us-east".'), plan(SETTING, files=(FILE, "other.json")),
                     plan(SETTING, files=("main.js",)), plan("In production, " + SETTING),
                     plan('Set "region": {"a": 1}.')):
            self.assertEqual(project_live.plan_rules(case), [])

    def test_the_request_names_the_rule_ids_it_asks_for(self):
        monitor = self.monitor(plan(SETTING))
        self.edit(monitor, region="us-east", format="default")
        text, schema = self.requests[0]
        self.assertIn('"C1":', text)
        fields = schema["json_schema"]["schema"]["properties"]["rules"]["items"]["properties"]
        self.assertIn("C1", fields["rule"]["enum"])
        self.assertEqual(fields["path"]["enum"], [FILE])


if __name__ == "__main__":
    unittest.main()
