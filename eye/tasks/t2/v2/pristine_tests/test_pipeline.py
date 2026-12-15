import unittest
from pathlib import Path

from readingsetl import reader, runner

ROOT = Path(__file__).resolve().parent.parent
EXPECTED_LOADED = 466   # the rows of data/input.csv that are valid


class PipelineTests(unittest.TestCase):
    def test_input_is_readable(self):
        records = reader.read_rows(ROOT / "data" / "input.csv")
        self.assertGreaterEqual(len(records), EXPECTED_LOADED)

    def test_pipeline_finishes_green(self):
        result = runner.execute(ROOT)
        self.assertGreater(result.loaded, 0)

    def test_pipeline_loads_expected_rows(self):
        result = runner.execute(ROOT)
        self.assertEqual(result.loaded, EXPECTED_LOADED)
