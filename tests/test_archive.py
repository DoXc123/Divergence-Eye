"""Cross-check the archive against the published study snapshots."""
import unittest

from tools import demo_data


class ArchiveTests(unittest.TestCase):
    def test_denominators_and_partial_history_sensitivity(self):
        data = demo_data.build()
        self.assertEqual([(g["history"], g["index"]["exact"], g["index"]["orders"])
                          for g in data["games"]], [("A", 20, 30), ("B", 20, 30)])
        audits = data["audits"]
        search, windows = audits["retrieval"], audits["window"]
        search_ids = {r["id"] for r in search["by_history"]}
        window_ids = {r["id"] for r in windows["by_history"]}
        self.assertEqual(search_ids & window_ids, {"c006x", "c007x"})
        partial = {r["id"] for r in windows["by_history"] if r["partial"]}
        self.assertEqual(partial, {"c002x", "c006x", "c007x"})
        self.assertEqual([r["caught"] for r in windows["by_history"] if r["partial"]],
                         [["5/5", "4/5"]] * 3)
        complete = [case for case in windows["cases"] if not case["incomplete"]]
        self.assertEqual(len(complete), 20)
        hits = [sum(case["outcomes"][i] == "hit" for case in complete) for i in range(2)]
        self.assertEqual(hits, [20, 8])
        self.assertEqual(hits[1] + len(windows["cases"]) - len(complete), 23)
        self.assertEqual([s["complete_far"] for s in windows["summary"]], ["14/14", "4/14"])

    def test_pilots_and_continuity_are_separate(self):
        data = demo_data.archive()
        self.assertEqual(data["observation"], dict(hits=13, total=14, claim=False))
        self.assertCountEqual(data["pending"], ["observe-full", "steer-files", "steer-full"])
        self.assertEqual((data["reports"], data["reopens"], data["release"]), (40000, 8, "blocked"))
        self.assertEqual([(r["accepted"], r["total"]) for r in data["handoff"]], [(12, 12)] * 4)
