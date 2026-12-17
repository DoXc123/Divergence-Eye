"""The drift trial must label its edits correctly and never credit the wrong finding."""
import json
import unittest

from eye import mission_plan, registry
from eye.llm_api import Reply
from tools import prose_drift_trial as trial


class ProseDrift(unittest.TestCase):
    def test_labels_name_rules_that_govern_the_file(self):
        for name, broken, total in (("1", 20, 40), ("2", 30, 60)):
            cases = trial.SETS[name]["CASES"]
            self.assertEqual((sum(bool(case["breaks"]) for case in cases), len(cases)), (broken, total))
        self.assertEqual(len({case["name"] for case in trial.CASES}), 100)
        for case in trial.CASES:
            plan = trial.build(case)
            mission_plan.validate(plan)
            book = plan["registry"]
            live = {key for state in registry.in_force(book, at=registry.boundary(book), target="any.py")
                    for key in state["entries"] + state["exceptions"]}
            self.assertLessEqual(set(case["breaks"]), live, case["name"])

    def test_the_shipped_review_sees_the_edit_and_the_register(self):
        seen = []

        def client(messages, **options):
            seen.append(messages[1]["content"])
            packet = json.loads(seen[-1])
            proof = next(row for row in packet["evidence"] if "patient.name" in row["text"])
            return Reply(text=json.dumps(dict(findings=[dict(
                rule="REQ-1", evidence=proof["id"], quote="patient.name", message="Logs a name.")])))

        found, withdrawn = trial.review(trial.CASES[0], client)
        self.assertEqual(withdrawn, [])
        self.assertEqual([row["rule"] for row in found], ["REQ-1"])
        self.assertIn("at most 6 weeks ahead", seen[0])

    def test_fresh_labels_come_from_running_every_check(self):
        data = trial.SETS["2"]
        for case in data["CASES"]:
            self.assertEqual(case["breaks"], data["broken_rules"](case["project"], case["code"]), case["name"])
            self.assertEqual(bool(case["breaks"]), case["intent"], case["name"])
        for project, checks in data["CHECKS"].items():
            for key in checks:
                self.assertTrue(any(key in case["breaks"] for case in data["CASES"] if case["project"] == project),
                                f"{project} {key} is never broken")

    def test_a_wrong_rule_is_not_a_find(self):
        row = lambda name, *rules: dict(case=name, findings=[dict(rule=key) for key in rules], error=None, seconds=1,
                                        usd=0)
        result = trial.score([row("name-in-log", "REQ-4"), row("cancel-too-late", "REQ-2"), row("id-in-log", "REQ-1"),
                              row("own-script")])
        self.assertEqual((result["found"], result["missed"]), (1, ["name-in-log"]))
        self.assertEqual((result["flagged"], result["extra_on_broken"]), (["id-in-log"], {"name-in-log": ["REQ-4"]}))


if __name__ == "__main__":
    unittest.main()
