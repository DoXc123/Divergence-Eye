"""Recount all saved synthetic requests without credentials or network access."""
import json
import unittest

from tools import handoff_benchmark as benchmark, steering_probe
from tools.score_long_watch import native_summary


class HandoffResults(unittest.TestCase):
    def test_comparison(self):
        plan = list(benchmark.plan())
        self.assertEqual(json.loads((benchmark.DATA / "plan.json").read_text()), plan)
        result = benchmark.recount(benchmark.DATA, plan)
        held = result["totals"]["held-out"]
        self.assertEqual([held[arm]["exact"] for arm in benchmark.ARMS], [21, 21, 20])
        self.assertEqual([held[arm]["incidents"] for arm in benchmark.ARMS], [22, 24, 22])
        self.assertEqual(held["whole"]["invalid"], 1)
        self.assertEqual(result["paired_gain"], 0)
        self.assertEqual(sum(r["calls"] for split in result["totals"].values() for r in split.values()), 60)

    def test_controls(self):
        results = steering_probe.run(benchmark.DATA / "controls")
        self.assertTrue(all(x["valid"] for x in results.values()))
        self.assertEqual([k for k, v in results.items() if not v["correct"]], ["production"])
        for name in ("incomplete", "production"):
            self.assertTrue(results[name]["raw"])
            self.assertFalse(results[name]["delivered"])

    def test_native_receipts(self):
        summary = native_summary(benchmark.DATA)
        self.assertEqual(sum(r["calls"] for r in summary.values()), 29)
        self.assertEqual([summary[k]["alerts"] for k in ("silent", "steer", "clean")], [1, 1, 0])
        for record in json.loads((benchmark.DATA / "native.json").read_text()).values():
            [point] = record["checkpoints"]
            self.assertLess(point["captured"], point["started"])
            self.assertLess(point["started"], point["finished"])
            self.assertLess(point["finished"], point["next_edit"])
            self.assertEqual(point["status"], "stale_candidate")
            self.assertIsNone(point["delivered"])
            self.assertIsNone(point["acknowledged"])
            self.assertEqual(record["rounded"], "1.00")
