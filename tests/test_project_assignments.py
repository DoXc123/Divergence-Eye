import tempfile
import time
import unittest
from pathlib import Path

from eye import project_assignments as assignments


REV = "a" * 64


class AssignmentsTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name) / "project"
        self.root.mkdir()

    def issue(self, task="build", actor="dev", paths=("app/",), revision=REV, minutes=60):
        return assignments.issue(self.root, task, actor, list(paths), "Keep the public API stable",
                                 revision=revision, minutes=minutes)

    def state(self, ident):
        with assignments.session(self.root) as db:
            return db.execute("SELECT state FROM assignments WHERE id=?", (ident,)).fetchone()[0]

    def test_issue_records_the_lease_fields(self):
        item = self.issue(paths=["app/", "app/main.py"], minutes=30)
        self.assertEqual(item["task"], "build")
        self.assertEqual(item["actor"], "dev")
        self.assertEqual(item["base_revision"], REV)
        self.assertEqual(item["scope"], ["app/", "app/main.py"])
        self.assertEqual(item["state"], "issued")
        self.assertAlmostEqual(item["expires_at"] - item["issued_at"], 1800, places=3)
        self.assertEqual([row["id"] for row in assignments.open_rows(self.root)], [item["id"]])

    def test_overlapping_scope_is_serialized(self):
        first = self.issue()
        for paths in (["app/main.py"], ["app/"], ["*"], ["app/other/"]):
            with self.subTest(paths=paths), self.assertRaisesRegex(ValueError, "Overlapping open work"):
                self.issue(task="other", actor="worker", paths=paths)
        second = self.issue(task="tests", actor="worker", paths=["tests/"])
        self.assertNotEqual(first["id"], second["id"])

    def test_one_task_has_one_open_assignment(self):
        self.issue()
        with self.assertRaisesRegex(ValueError, "already has an open assignment"):
            self.issue(task="build", actor="other", paths=["tests/"])

    def test_expiry_closes_the_lease(self):
        item = self.issue(minutes=1)
        self.assertEqual(assignments.open_rows(self.root, now=time.time() + 61), [])
        self.assertEqual(self.state(item["id"]), "expired")

    def test_renew_extends_only_an_open_lease(self):
        item = self.issue(minutes=5)
        renewed = assignments.renew(self.root, item["id"], 90)
        self.assertGreater(renewed["expires_at"], item["expires_at"])
        assignments.close(self.root, item["id"], "abandoned", "Moved to another task")
        with self.assertRaisesRegex(ValueError, "No open assignment"):
            assignments.renew(self.root, item["id"], 90)

    def test_completion_rejects_a_stale_plan_and_frees_the_scope(self):
        item = self.issue()
        with self.assertRaisesRegex(ValueError, "Plan changed"):
            assignments.close(self.root, item["id"], "completed", "Done", "b" * 64)
        done = assignments.close(self.root, item["id"], "completed", "Done", REV)
        self.assertEqual(done["state"], "completed")
        self.assertEqual(done["note"], "Done")
        self.assertEqual(assignments.open_rows(self.root), [])
        self.issue(task="next", actor="other")

    def test_invalid_leases_are_rejected(self):
        for change in (dict(paths=[]), dict(paths=["../outside"]), dict(minutes=0), dict(minutes=24 * 60 + 1),
                       dict(contract=""), dict(task=""), dict(actor="\n"), dict(revision="")):
            with self.subTest(change=change):
                values = dict(paths=["app/"], task="build", actor="dev", revision=REV, minutes=60,
                              contract="Keep the public API stable")
                values.update(change)
                with self.assertRaises(ValueError):
                    assignments.issue(self.root, values["task"], values["actor"], values["paths"],
                                      values["contract"], revision=values["revision"],
                                      minutes=values["minutes"])
        with self.assertRaisesRegex(ValueError, "nonnegative budget"):
            assignments.issue(self.root, "build", "dev", ["app/"], "Contract", revision=REV, budget_micros=-1)

    def test_listing_a_project_without_leases_is_empty(self):
        self.assertEqual(assignments.open_rows(self.root), [])


if __name__ == "__main__":
    unittest.main()
