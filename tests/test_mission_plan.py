"""Plan imports preserve scope and do not silently infer acceptance or authority."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from eye.mission_plan import draft, interview, read_plan, validate


EXAMPLE = Path(__file__).resolve().parents[1] / "examples/mission/plan.json"


def sample():
    return dict(vision="Operators can verify a release", constraints=["Offline only"],
                milestones=[dict(id="build", title="Build", owner="Developer", goal="Create a release",
                                 files=["app/main.py"], checks=["tests/test_app.py"], requires=[])])


def outcome():
    return dict(id="offline", statement="Reports export without a network",
                success="Export from a fresh install with networking unavailable",
                counterexample="The preview path downloads a font during export",
                non_goals=["Hosted preview stays optional"], approver="owner",
                journey="Open a report and export it", visual="docs/export.png")


class PlanIntake(unittest.TestCase):
    def test_self_build_plan_round_trip(self):
        plan = read_plan(EXAMPLE)
        answers = json.loads(EXAMPLE.read_text(encoding="utf-8"))
        self.assertEqual(draft(answers), plan)
        self.assertEqual([x["id"] for x in plan["milestones"] if not x["requires"]], ["plan", "cockpit"])

    def test_draft_is_independent_and_requires_explicit_import_version(self):
        answers = sample()
        with self.assertRaises(ValueError):
            validate(answers)
        plan = draft(answers)
        answers["milestones"][0]["owner"] = "Replacement"
        self.assertEqual(plan["version"], 1)
        self.assertEqual(plan["milestones"][0]["owner"], "Developer")
        self.assertNotIn("version", answers)

    def test_duplicate_json_keys(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "plan.json"
            path.write_text('{"owner":"human","owner":"worker"}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Duplicate JSON field"):
                read_plan(path)

    def test_non_plan_inputs_and_unknown_fields(self):
        for value in (None, [], {"extra": 0}, dict(sample(), approved=True),
                      dict(sample(), milestones=[]), dict(sample(), constraints="offline"),
                      dict(sample(), vision="  "), dict(sample(), version=False),
                      dict(sample(), version=0), dict(sample(), version=1.5)):
            with self.subTest(value=value), self.assertRaises(ValueError):
                draft(value)

    def test_invalid_steps(self):
        for change in (dict(id="1"), dict(id="a"*49), dict(id="../tool"), dict(goal=""),
                       dict(owner=None), dict(files=[]), dict(checks=[]), dict(title="\n"),
                       dict(requires=[{}]), dict(requires="build"), dict(requires=["missing"]),
                       dict(requires=["build"]), dict(requires=None), dict(status="verified")):
            answers = sample()
            answers["milestones"][0].update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                draft(answers)

    def test_unsafe_or_ambiguous_paths(self):
        for name in ("/etc/passwd", ".", "../report", "build/./output", ".git/config",
                     "C:/file", r"..\x", "app//x", "apps/*.py", "file\x00", "dir/", " file"):
            answers = sample()
            answers["milestones"][0]["files"] = [name]
            with self.subTest(name=name), self.assertRaises(ValueError):
                draft(answers)
        for check in ("tests/test_.py", "tests/test_*.py", "test_x.py", "tests/test_x.py; date",
                      "tests/../test_x.py", "tests/test_abc.py\n", ["tests/test_app.py"]):
            answers = sample()
            answers["milestones"][0]["checks"] = [check]
            with self.subTest(check=check), self.assertRaises(ValueError):
                draft(answers)

    def test_outcomes_keep_owner_intent_and_milestone_links(self):
        answers = sample()
        answers["outcomes"] = [outcome()]
        answers["milestones"][0]["outcomes"] = ["offline"]
        plan = draft(answers)
        self.assertEqual(plan["outcomes"], [outcome()])
        self.assertEqual(plan["milestones"][0]["outcomes"], ["offline"])
        answers["milestones"][0]["outcomes"] = []
        self.assertEqual(draft(answers)["milestones"][0]["outcomes"], [])

    def test_invalid_outcomes_and_links_are_rejected(self):
        for change in (dict(id="Offline"), dict(id="offline", success=""), dict(id="offline", approver=None),
                       dict(id="offline", non_goals="none"), dict(id="offline", non_goals=["a", "a"]),
                       dict(id="offline", journey=""), dict(id="offline", visual="../secret"),
                       dict(id="offline", owner="owner")):
            answers = sample()
            answers["outcomes"] = [dict(outcome(), **change)]
            with self.subTest(change=change), self.assertRaises(ValueError):
                draft(answers)
        answers = sample()
        answers["outcomes"] = [outcome(), outcome()]
        with self.assertRaisesRegex(ValueError, "Duplicate outcome"):
            draft(answers)
        answers = sample()
        answers["outcomes"] = []
        with self.assertRaisesRegex(ValueError, "at least one"):
            draft(answers)
        answers = sample()
        answers["milestones"][0]["outcomes"] = ["offline"]
        with self.assertRaisesRegex(ValueError, "only when the plan declares"):
            draft(answers)
        answers = sample()
        answers["outcomes"] = [outcome()]
        answers["milestones"][0]["outcomes"] = ["missing"]
        with self.assertRaisesRegex(ValueError, "Unknown outcome"):
            draft(answers)

    def test_dependencies_can_be_forward_references_but_never_cyclic(self):
        answers = sample()
        build, = answers["milestones"]
        verify = dict(build, id="review", requires=["build"])
        answers["milestones"] = [verify, build]
        self.assertEqual(draft(answers)["milestones"], [verify, build])
        build["requires"] = ["review"]
        with self.assertRaisesRegex(ValueError, "cycle"):
            draft(answers)
        build["requires"] = []
        verify["requires"].append("build")
        with self.assertRaisesRegex(ValueError, "duplicates"):
            draft(answers)
        answers["milestones"].append(build)
        with self.assertRaisesRegex(ValueError, "Duplicate milestone"):
            draft(answers)

    @patch("builtins.print")
    def test_interview_recovers_from_bad_answers(self, _print):
        answers = ["Ship offline", "No network", "", "1", "build", "Build", "Dev", "Runs offline",
                   "app.py, readme.md", "run.sh", "tests/test_app.py", "build", "release",
                   "Package", "QA", "Checks pass", "wrong", "build", "artifact", "tests/test_qa.py", ""]
        with patch("builtins.input", side_effect=answers):
            plan = interview(version=2)
        self.assertEqual(plan["version"], 2)
        self.assertEqual(plan["constraints"], ["No network"])
        build, release = plan["milestones"]
        self.assertEqual(build["files"], ["app.py", "readme.md"])
        self.assertEqual(build["checks"], ["tests/test_app.py"])
        self.assertEqual(release["requires"], ["build"])
        self.assertEqual(release["owner"], "QA")

    @patch("builtins.print")
    def test_guided_interview_collects_outcomes_and_links(self, _print):
        answers = ["Ship offline", "none", "none", "none", "never", "",
                   "offline", "Reports export without a network",
                   "Export from a fresh install with networking unavailable",
                   "The preview path downloads a font", "", "owner", "", "", "",
                   "build", "Build", "Dev", "Runs offline", "app.py, readme.md", "tests/test_app.py",
                   "offline", ""]
        with patch("builtins.input", side_effect=answers):
            plan = interview(version=2, guided=True)
        self.assertEqual(plan["version"], 2)
        self.assertEqual(plan["constraints"][:4], ["Out of scope — none", "Architecture limits — none",
                                                  "Worker autonomy — none", "Pause and escalate when — never"])
        self.assertEqual(plan["outcomes"], [dict(
            id="offline", statement="Reports export without a network",
            success="Export from a fresh install with networking unavailable",
            counterexample="The preview path downloads a font", non_goals=[], approver="owner")])
        self.assertEqual(plan["milestones"][0]["outcomes"], ["offline"])

    @patch("builtins.print")
    def test_interrupted_interview_never_returns_partial_plan(self, _print):
        with patch("builtins.input", side_effect=["Mission", EOFError]), self.assertRaises(ValueError):
            interview()


if __name__ == "__main__":
    unittest.main()
