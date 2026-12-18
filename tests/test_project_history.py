"""The conversation reopen is bounded: it never returns more rows or bytes than its limits."""
import unittest

from eye import mission, project_history


def rows(count, size):
    return [dict(id=f"H{i}", event="Stop", text=("x" * (size - 8)) + f"{i:08d}") for i in range(count)]


class BoundTest(unittest.TestCase):
    def test_every_mode_stays_within_the_row_and_byte_limits(self):
        many = rows(400, 4_000)
        for mode in ("recent", "retrieval", "history"):
            with self.subTest(mode=mode):
                kept = project_history.select(many, mode, query="x")
                self.assertLessEqual(len(kept), project_history.HISTORY_ROWS)
                self.assertLessEqual(sum(len(mission.canonical(row).encode("utf-8")) + 2 for row in kept),
                                     project_history.HISTORY_BYTES)
                self.assertTrue(kept)

    def test_recent_mode_keeps_the_newest_rows(self):
        kept = project_history.select(rows(200, 10), "recent")
        self.assertEqual([row["id"] for row in kept], [f"H{i}" for i in range(194, 200)])

    def test_a_row_larger_than_the_budget_is_refused(self):
        huge = dict(id="H0", event="Stop", text="x" * (project_history.HISTORY_BYTES * 2))
        self.assertEqual(project_history.select([huge], "history"), [])

    def test_an_unknown_mode_is_an_error(self):
        with self.assertRaises(ValueError):
            project_history.select(rows(1, 10), "whole")


if __name__ == "__main__":
    unittest.main()
