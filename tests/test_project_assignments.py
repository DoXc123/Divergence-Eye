import sqlite3
import tempfile
import time
import unittest
from pathlib import Path

from eye import project_assignments as assignments, project_files


REV = "a" * 64


class AssignmentsTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name) / "project"
        self.root.mkdir()

    def issue(self, task="build", actor="dev", paths=("app/",), revision=REV, minutes=60, joint=False,
              worktree=None, budget_micros=0):
        return assignments.issue(self.root, task, actor, list(paths), "Keep the public API stable",
                                 revision=revision, minutes=minutes, joint=joint, worktree=worktree,
                                 budget_micros=budget_micros)

    def git_project(self):
        (self.root / "app").mkdir()
        (self.root / "app/main.py").write_text("value = 1\n", encoding="utf-8")
        (self.root / "docs").mkdir()
        (self.root / "docs/guide.md").write_text("guide\n", encoding="utf-8")
        project_files.git(self.root, "init", "--quiet")
        project_files.git(self.root, "add", ".")
        project_files.git(self.root, "-c", "user.name=Test", "-c", "user.email=test@example.com",
                          "commit", "-m", "base")
        tree = self.root.parent / "worker"
        project_files.git(self.root, "worktree", "add", "--quiet", "-b", "worker", str(tree))
        return tree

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

    def test_worktrees_of_one_repository_share_their_leases(self):
        tree = self.git_project()
        first = self.issue()
        with self.assertRaisesRegex(ValueError, "Overlapping open work"):
            assignments.issue(tree, "other", "worker", ["app/main.py"], "Keep the API", revision=REV)
        second = assignments.issue(tree, "docs", "worker", ["docs/"], "Keep the API", revision=REV)
        for root in (self.root, tree):
            self.assertEqual({row["id"] for row in assignments.open_rows(root)}, {first["id"], second["id"]})
            self.assertEqual(assignments.budget(root)["open_leases"], 2)
        self.assertFalse((tree / ".eye").exists())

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
            assignments.close(self.root, item["id"], "completed", "Done", "b" * 64, "dev")
        done = assignments.close(self.root, item["id"], "completed", "Done", REV, "dev")
        self.assertEqual(done["state"], "completed")
        self.assertEqual(done["note"], "Done")
        self.assertEqual(assignments.open_rows(self.root), [])
        self.issue(task="next", actor="other")

    def test_only_the_assigned_actor_completes(self):
        item = self.issue()
        with self.assertRaisesRegex(ValueError, "Name the assigned actor"):
            assignments.close(self.root, item["id"], "completed", "Done", REV)
        with self.assertRaisesRegex(ValueError, "Only the assigned actor"):
            assignments.close(self.root, item["id"], "completed", "Done", REV, "someone-else")
        self.assertEqual(self.state(item["id"]), "issued")

    def test_joint_issue_coordinates_overlapping_work(self):
        self.issue(paths=["app/"])
        second = self.issue(task="tests", actor="worker", paths=["app/main.py"], joint=True)
        self.assertEqual(second["state"], "joint")
        group = second["group_id"]
        self.assertTrue(group)
        with assignments.session(self.root) as db:
            states = db.execute("SELECT state, group_id FROM assignments ORDER BY task").fetchall()
        self.assertEqual([tuple(item) for item in states], [("joint", group), ("joint", group)])
        with self.assertRaisesRegex(ValueError, "Overlapping open work"):
            self.issue(task="third", actor="other", paths=["app/other.py"])

    def test_joint_completion_needs_the_other_members_review(self):
        first = self.issue(paths=["app/"])
        second = self.issue(task="tests", actor="worker", paths=["app/main.py"], joint=True)
        with self.assertRaisesRegex(ValueError, "Joint review still required from: worker"):
            assignments.close(self.root, first["id"], "completed", "Done", REV, "dev")
        with self.assertRaisesRegex(ValueError, "another actor in the same group"):
            assignments.review(self.root, first["id"], "dev")
        with self.assertRaisesRegex(ValueError, "another actor in the same group"):
            assignments.review(self.root, first["id"], "outsider")
        signed = assignments.review(self.root, first["id"], "worker", "Checked the shared file")
        self.assertEqual(signed["actor"], "worker")
        with self.assertRaisesRegex(ValueError, "already reviewed"):
            assignments.review(self.root, first["id"], "worker")
        self.assertEqual([item["actor"] for item in assignments.review_rows(self.root, first["id"])], ["worker"])
        done = assignments.close(self.root, first["id"], "completed", "Done", REV, "dev")
        self.assertEqual(done["state"], "completed")
        # Reviewing a colleague does not count as being reviewed.
        with self.assertRaisesRegex(ValueError, "Joint review still required from: dev"):
            assignments.close(self.root, second["id"], "completed", "Done", REV, "worker")
        assignments.review(self.root, second["id"], "dev")
        self.assertEqual(assignments.close(self.root, second["id"], "completed", "Done", REV, "worker")["state"],
                         "completed")

    def test_joint_review_survives_a_restart_without_duplicate_acceptance(self):
        first = self.issue(paths=["app/"])
        second = self.issue(task="tests", actor="worker", paths=["app/main.py"], joint=True)
        assignments.review(self.root, first["id"], "worker")
        # A new process reopens the database before either worker closes.
        reopened = {item["id"]: item for item in assignments.open_rows(self.root)}
        self.assertEqual(sorted(reopened), sorted([first["id"], second["id"]]))
        self.assertEqual(reopened[first["id"]]["group_id"], second["group_id"])
        self.assertEqual(len(assignments.review_rows(self.root, first["id"])), 1)
        assignments.close(self.root, first["id"], "completed", "Done", REV, "dev")
        with self.assertRaisesRegex(ValueError, "No open assignment"):
            assignments.close(self.root, first["id"], "completed", "Done", REV, "dev")
        self.assertEqual(self.state(first["id"]), "completed")
        self.assertEqual([item["id"] for item in assignments.open_rows(self.root)], [second["id"]])

    def test_expiry_releases_a_joint_group(self):
        self.issue(paths=["app/"], minutes=1)
        self.issue(task="tests", actor="worker", paths=["app/"], minutes=1, joint=True)
        self.assertEqual(assignments.open_rows(self.root, now=time.time() + 61), [])
        self.issue(task="next", actor="other", paths=["app/"])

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

    def test_a_lease_records_its_worktree_and_the_coordinator_groups_them(self):
        worker = self.git_project()
        main = self.issue(task="lead-work", actor="lead", paths=["app/"], worktree=str(self.root),
                          budget_micros=500)
        other = self.issue(task="worker-work", actor="worker", paths=["docs/"], worktree=str(worker),
                           budget_micros=250)
        self.assertEqual(main["worktree"], str(self.root.resolve()))
        self.assertEqual(other["worktree"], str(worker.resolve()))
        view = assignments.coordinate(self.root)
        entries = {entry["path"]: entry for entry in view["worktrees"]}
        self.assertEqual([item["task"] for item in entries[str(self.root.resolve())]["assignments"]],
                         ["lead-work"])
        self.assertEqual([item["task"] for item in entries[str(worker.resolve())]["assignments"]],
                         ["worker-work"])
        self.assertTrue(entries[str(worker.resolve())]["branch"])
        self.assertEqual((view["open_leases"], view["budget_micros"], view["total_budget_micros"]),
                         (2, 750, 750))
        assignments.close(self.root, main["id"], "completed", "Done", REV, "lead")
        view = assignments.coordinate(self.root)
        self.assertEqual((view["open_leases"], view["budget_micros"], view["total_budget_micros"]),
                         (1, 250, 750))

    def test_a_lease_must_name_a_known_worktree(self):
        worker = self.git_project()
        with self.assertRaisesRegex(ValueError, "Choose a Git worktree"):
            self.issue(worktree=str(self.root.parent / "elsewhere"))
        self.assertIsNotNone(self.issue(worktree=str(worker))["worktree"])

    def test_overlapping_worktrees_need_joint_review(self):
        worker = self.git_project()
        first = self.issue(paths=["app/"], worktree=str(self.root))
        with self.assertRaisesRegex(ValueError, "Overlapping open work"):
            self.issue(task="tests", actor="worker", paths=["app/main.py"], worktree=str(worker))
        second = self.issue(task="tests", actor="worker", paths=["app/main.py"], worktree=str(worker),
                            joint=True)
        view = assignments.coordinate(self.root)
        self.assertEqual(view["conflicts"], [])
        self.assertEqual(view["pending_reviews"], {first["id"]: ["worker"], second["id"]: ["dev"]})
        assignments.review(self.root, first["id"], "worker", "Checked the shared file")
        self.assertEqual(assignments.coordinate(self.root)["pending_reviews"], {second["id"]: ["dev"]})

    def test_a_lease_in_a_removed_worktree_stays_visible(self):
        worker = self.git_project()
        item = self.issue(worktree=str(worker))
        project_files.git(self.root, "worktree", "remove", str(worker))
        view = assignments.coordinate(self.root)
        self.assertEqual([entry["id"] for entry in view["unknown_worktrees"]], [item["id"]])
        self.assertEqual(view["unknown_worktrees"][0]["worktree"], str(worker.resolve()))

    def test_simultaneous_issues_cannot_both_take_the_same_scope(self):
        from concurrent.futures import ThreadPoolExecutor

        def take(actor):
            try:
                return assignments.issue(self.root, actor, actor, ["app/"], "Contract", revision=REV)["id"]
            except ValueError:
                return None

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(take, ("first", "second")))
        self.assertEqual(len([item for item in results if item]), 1)
        self.assertEqual(len(assignments.open_rows(self.root)), 1)

    def test_an_older_lease_database_is_migrated_in_place(self):
        folder = self.root / ".eye"
        folder.mkdir()
        with sqlite3.connect(folder / "assignments.sqlite") as db:
            db.executescript("""
                CREATE TABLE assignments(
                  id TEXT PRIMARY KEY, task TEXT NOT NULL, actor TEXT NOT NULL,
                  base_revision TEXT NOT NULL, scope TEXT NOT NULL, contract TEXT NOT NULL,
                  budget_micros INTEGER NOT NULL, issued_at REAL NOT NULL, expires_at REAL NOT NULL,
                  state TEXT NOT NULL, note TEXT NOT NULL DEFAULT '', updated_at REAL NOT NULL);
                INSERT INTO assignments VALUES('old','build','dev','""" + REV + """','["app/"]',
                  'Contract',0,1,4102444800,'issued','',1);
            """)
        self.assertEqual([item["id"] for item in assignments.open_rows(self.root)], ["old"])
        item = self.issue(task="tests", actor="worker", paths=["app/main.py"], joint=True)
        with assignments.session(self.root) as db:
            old = db.execute("SELECT state, group_id FROM assignments WHERE id='old'").fetchone()
        self.assertEqual(tuple(old), ("joint", item["group_id"]))

    def test_listing_a_project_without_leases_is_empty(self):
        self.assertEqual(assignments.open_rows(self.root), [])


if __name__ == "__main__":
    unittest.main()
