"""A whole-repository read reports only problems whose quotes are really in the files, and changes nothing."""
from argparse import Namespace
import contextlib
import io
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from eye import mission, project_app, project_board, project_files, project_xray, registry
from eye.llm_api import Usage
from eye.swarm import Reply
from tests import outside
from tests.test_register_check import book


class Answers:
    def __init__(self, *answers):
        self.answers, self.requests = list(answers), []

    def __call__(self, messages, **options):
        self.requests.append(json.loads(messages[1]["content"]))
        return Reply(text=json.dumps(self.answers.pop(0)))


def breaks(path, quote, rule="REQ-1"):
    return dict(kind="rule", rule=rule, path=path, quote=quote, other_path="", other_quote="", why="It differs.")


def conflict(path, quote, other_path, other_quote):
    return dict(kind="conflict", rule="", path=path, quote=quote, other_path=other_path, other_quote=other_quote,
                why="Both cannot be right.")


def verdicts(*values):
    return dict(verdicts=[dict(claim=number, does="x", verdict=value) for number, value in enumerate(values, 1)])


class Xray(unittest.TestCase):
    def setUp(self):
        folder = outside.folder()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve() / "desk"
        self.root.mkdir(parents=True)
        for name, text in {"fees.py": "# fees\nFEE = 50\n", "guide.md": "Loans last 14 days.\n",
                           "loans.py": "DAYS = 21\n", ".env": "PASSWORD=hunter2hunter2\n",
                           "logo.bin": "\0\0"}.items():
            (self.root / name).write_text(text)
        project_files.git(self.root, "init", "-q")
        self.records = book(("late-fee", "The late fee is 60 cents a day."))
        self.texts = {"fees.py": "# fees\nFEE = 50\n", "guide.md": "Loans last 14 days.\n", "loans.py": "DAYS = 21\n"}

    def approve(self):
        project_app.save_starter_plan(self.root, project_app.starter_plan(self.root, "Fix the fees", "true"))
        with mission.project(self.root) as project:
            plan = dict(project.plan(), registry=self.records)
            plan["version"] += 1
            project.approve(plan, mission.digest(plan))

    def run_xray(self, client=None, **options):
        with contextlib.redirect_stdout(io.StringIO()) as shown:
            code = project_xray.run(self.root, client=client, **dict(dict(yes=True), **options))
        return code, shown.getvalue()

    def test_invented_quotes_rules_and_repeats_are_dropped(self):
        rows = [breaks("fees.py", "FEE = 50"), breaks("fees.py", "FEE = 50"), breaks("fees.py", "FEE = 99"),
                breaks("fees.py", "FEE = 50", "REQ-9"), breaks("gone.py", "FEE = 50"),
                conflict("guide.md", "Loans last 14 days.", "loans.py", "DAYS = 21"),
                conflict("loans.py", "DAYS = 21", "guide.md", "Loans last 14 days."),
                conflict("loans.py", "DAYS = 21", "loans.py", "DAYS = 21"),
                conflict("loans.py", "DAYS = 21", "guide.md", "Loans last 30 days.")]
        found = project_xray.supported(self.records, rows, self.texts)
        self.assertEqual([(row["kind"], row["path"], row["line"]) for row in found],
                         [("rule", "fees.py", 2), ("conflict", "guide.md", 1)])

    def test_a_rule_counts_only_inside_its_scope(self):
        self.records["entries"][0]["scope"] = ["web/"]
        registry.validate(self.records)
        self.assertEqual(project_xray.supported(self.records, [breaks("fees.py", "FEE = 50")], self.texts), [])

    def test_private_and_binary_files_stay_here_and_secrets_are_redacted(self):
        (self.root / "notes.md").write_text(
            "-----BEGIN PRIVATE KEY-----\nabc\n-----END PRIVATE KEY-----\ntoken=abcdef123456\nLast line.\n")
        chosen, _, left = project_xray.files(self.root, ["*"])
        texts = {row["path"]: row["text"] for row in chosen}
        self.assertEqual(sorted(texts), ["fees.py", "guide.md", "loans.py", "notes.md"])
        self.assertEqual((left["private"], left["unreadable"]), (1, 1))
        self.assertNotIn("abcdef123456", texts["notes.md"])
        self.assertEqual(project_xray._line(texts["notes.md"], "Last line."), 5)

    def test_a_file_that_does_not_fit_is_counted(self):
        (self.root / "big.md").write_text("word " * 5_000)
        chosen, used, left = project_xray.files(self.root, ["*"], tokens=2_000)
        self.assertNotIn("big.md", [row["path"] for row in chosen])
        self.assertEqual(left["full"], 1)
        self.assertLessEqual(used, 2_000)

    def test_the_second_look_withdraws_a_finding_and_the_project_is_unchanged(self):
        self.approve()
        with mission.project(self.root) as project:
            before = mission.digest(dict(project.plan(), version=0, policy={}))
        client = Answers(dict(findings=[breaks("fees.py", "FEE = 50"),
                                        conflict("guide.md", "Loans last 14 days.", "loans.py", "DAYS = 21")]),
                         verdicts("holds", "fails"))
        code, shown = self.run_xray(client)
        self.assertEqual(code, 0)
        self.assertIn("fees.py:2  breaks REQ-1: The late fee is 60 cents a day.", shown)
        self.assertNotIn("contradicts", shown)
        self.assertEqual(sorted(row["path"] for row in client.requests[0]["files"]), ["fees.py", "guide.md", "loans.py"])
        saved = json.loads((self.root / project_xray.REPORT).read_text())
        self.assertEqual((len(saved["findings"]), len(saved["withdrawn"])), (1, 1))
        with mission.project(self.root) as project:
            self.assertEqual(mission.digest(dict(project.plan(), version=0, policy={})), before)
        self.assertEqual((self.root / "fees.py").read_text(), "# fees\nFEE = 50\n")

    def test_a_finding_without_a_reason_prints_no_empty_line(self):
        row = dict(kind="rule", rule="REQ-1", path="fees.py", line=2, quote="FEE = 50", why="")
        with contextlib.redirect_stdout(io.StringIO()) as shown:
            project_xray.show(dict(findings=[row, dict(row, why="It says 50.")]), project_xray.book(dict(registry=self.records)))
        self.assertEqual(shown.getvalue().count("Why:"), 1)

    def test_nothing_is_sent_without_consent(self):
        self.approve()
        client = Answers()
        self.assertIn("roughly $", self.run_xray(client, dry_run=True)[1])
        with patch.object(project_xray.project_import, "agreed", return_value=False):
            self.assertIn("Nothing was sent.", self.run_xray(client, yes=False)[1])
        self.assertEqual(client.requests, [])

    def test_a_first_look_needs_no_plan_and_leaves_no_files(self):
        with contextlib.redirect_stdout(io.StringIO()) as shown:
            project_app.inspect_repository(Namespace(project=self.root, share=[], yes=False, dry_run=True, budget_usd=0))
        self.assertIn("3 text files", shown.getvalue())
        self.assertFalse((self.root / ".eye").exists())

    def test_without_a_plan_the_consent_is_the_budget(self):
        class Metered(Answers):
            def __call__(self, messages, *, reserve, settle, **options):
                number = reserve(json.dumps(messages).encode(), 128_000)
                settle(number, Usage(1_000, 0, 100, 0), 1.0)
                return super().__call__(messages)

        answers = (dict(findings=[conflict("guide.md", "Loans last 14 days.", "loans.py", "DAYS = 21")]), verdicts("holds"))
        self.run_xray(Metered(*answers))
        self.assertEqual(len(json.loads((self.root / project_xray.REPORT).read_text())["findings"]), 1)
        self.assertFalse(project_app.has_plan(self.root))
        with self.assertRaisesRegex(ValueError, "more than the budget"):
            self.run_xray(Metered(*answers), micros=1_000)

    def test_a_read_within_the_budget_keeps_the_plan_and_a_running_session_is_left_alone(self):
        self.approve()
        self.run_xray(Answers(dict(findings=[])))
        with mission.project(self.root) as project:
            funded = project.plan()["version"]
        self.run_xray(Answers(dict(findings=[])))
        with mission.project(self.root) as project:
            self.assertEqual(project.plan()["version"], funded)
        (self.root / "big.md").write_text("word " * 12_000)
        with patch.object(project_app, "active_workspace", return_value=self.root), \
                patch.object(project_xray.mission_control, "accounting", return_value=dict(remaining=0)), \
                self.assertRaisesRegex(ValueError, "Close the session"):
            self.run_xray(Answers())

    def test_the_cockpit_counts_first_and_shows_the_saved_findings(self):
        board = project_board.Board(self.root, "codex", None)
        with self.assertRaisesRegex(ValueError, "Count the files"):
            board.xray(dict(operation="run"))
        board.xray(dict(operation="estimate"))
        view = board.xray_view()
        self.assertEqual((view["phase"], view["files"], view["left_out"], view["last"]), ("ready", 3, 2, None))
        client = Answers(dict(findings=[conflict("guide.md", "Loans last 14 days.", "loans.py", "DAYS = 21")]),
                         verdicts("holds"))
        with patch.object(project_xray.register_check, "client", return_value=client), \
                patch.object(project_xray.project_review, "model_key", return_value="test"):  # No key on a fresh machine.
            board.inspect(self.root, board.xray_job)
        view = board.xray_view()
        self.assertEqual((view["phase"], len(view["last"]["findings"])), ("done", 1))
        board.xray(dict(operation="estimate"))
        with patch.object(project_xray, "execute", side_effect=OSError("offline")):
            board.inspect(self.root, board.xray_job)
        self.assertEqual((board.xray_view()["phase"], board.xray_view()["error"]), ("failed", "offline"))


if __name__ == "__main__":
    unittest.main()
