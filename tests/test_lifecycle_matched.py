import unittest

from tools import lifecycle_matched


class MatchedRecount(unittest.TestCase):
    def test_published_counts_come_from_the_saved_runs(self):
        result = lifecycle_matched.recount(lifecycle_matched.DATA)
        self.assertEqual(result["sizes"], {"300k": [67, 59, 70], "1m": [68, 58, 70], "2m": [56, 51, 60], "3m": [67, 58, 70]})
        self.assertEqual(result["projects"], {"ahead": 23, "tied": 4})
        self.assertEqual(result["kinds"]["reverted-late"], [27, 4, 27])
        self.assertEqual(result["reverts_search_missed"], {"asked the owner": 20, "did not ask": 3})

    def test_stray_entries_start_with_the_windowed_reader(self):
        result = lifecycle_matched.strays(lifecycle_matched.DATA)
        counts = {reader: (item["registers"], item["with_strays"], len(item["tasks"]), len(item["overwritten"]))
                  for reader, item in result.items()}
        self.assertEqual(counts, {"whole": (89, 1, 3, 0), "windowed": (87, 12, 35, 10)})
        created = [text.partition(": ")[2] for text in result["windowed"]["tasks"] if "-create-small" in text]
        self.assertEqual([text.partition(": ")[2] for text in result["whole"]["tasks"]], created)


if __name__ == "__main__":
    unittest.main()
