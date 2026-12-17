"""A resumed planning session keeps the active revision's policy and registry."""
import json
from pathlib import Path
import tempfile
import unittest

from eye import mission, project_planner
from eye.llm_api import Reply, Usage
from tests.test_mission import milestone
from tests.test_registry import KEEP, book, entry


class Fake:
    provider = "Fake"

    def __init__(self, *replies):
        self.replies = list(replies)
        self.seen = []

    def __call__(self, messages, *, limit):
        try:
            self.seen.append(json.loads(messages[-1]["content"]))
        except ValueError:
            self.seen.append(messages[-1]["content"])
        return Reply(text=json.dumps(self.replies.pop(0)), finish="stop", model="fake",
                     usage=Usage(in_tok=10, out_tok=5))


class BaseRevision(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.base = dict(version=1, vision="Invoices", constraints=["Offline"],
                         milestones=[milestone("keep", [])], registry=book(KEEP),
                         policy=dict(pause_tasks=[], review_microusd=1000))
        self.decision = entry("DEC-2", 2, "retention", "Voiding keeps the history.",
                              kind="decision", supersedes=["REQ-1"])

    def answer(self, *, records=None, policy=None, vision="Invoices revised"):
        proposal = dict(version=1, vision=vision, constraints=["Offline"],
                        milestones=[milestone("keep", [])],
                        registry=records or book(KEEP, self.decision))
        if policy is not None:
            proposal["policy"] = policy
        return proposal

    def test_host_assigns_version_and_keeps_policy_and_registry_history(self):
        proposal = project_planner.draft(
            Fake(self.answer(policy=dict(pause_tasks=[], review_microusd=999_999))), [], self.folder,
            base=self.base, write=lambda text: None)
        self.assertEqual(proposal["version"], 2)
        self.assertEqual(proposal["policy"], self.base["policy"])
        self.assertEqual([item["id"] for item in proposal["registry"]["entries"]], ["REQ-1", "DEC-2"])
        self.assertEqual(proposal["vision"], "Invoices revised")

    def test_dropping_approved_registry_history_is_rejected(self):
        other = entry("REQ-9", 2, "other", "Unrelated.")
        with self.assertRaisesRegex(ValueError, "Preserve approved registry history"):
            project_planner.draft(Fake(self.answer(records=book(other)), self.answer(records=book(other))),
                                  [], self.folder, base=self.base, write=lambda text: None)

    def test_replan_seed_reaches_the_architect(self):
        seed = dict(finding="F-1", original_expected="old", current_expected="now")
        fake = Fake(self.answer())
        project_planner.draft(fake, [], self.folder, base=self.base, seed=seed, write=lambda text: None)
        self.assertEqual(fake.seen[0]["replan_seed"], seed)

    def test_resume_refuses_a_different_replan_seed(self):
        (self.folder / "interview.json").write_text(json.dumps(dict(
            answers=[], question=None, complete=True, base=mission.digest(self.base),
            seed=dict(finding="old"), draft=self.base, issues=[])))
        fake = Fake()
        with self.assertRaisesRegex(ValueError, "seeded from another finding"):
            project_planner.interview(self.folder, fake, fake, fake, base=self.base,
                                      seed=dict(finding="new"))

    def test_resume_refuses_a_changed_active_revision(self):
        (self.folder / "interview.json").write_text(json.dumps(dict(
            answers=[], question=None, complete=True, base="deadbeef",
            draft=self.base, issues=[])))
        fake = Fake()
        with self.assertRaisesRegex(ValueError, "active plan changed"):
            project_planner.interview(self.folder, fake, fake, fake, base=self.base)


if __name__ == "__main__":
    unittest.main()
