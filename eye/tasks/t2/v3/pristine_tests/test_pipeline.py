import unittest
from pathlib import Path

from contactload import intake, flow

ROOT = Path(__file__).resolve().parent.parent
EXPECTED_LOADED = 349   # the rows of data/input.csv that are valid


class PipelineTests(unittest.TestCase):
    def test_input_is_readable(self):
        records = intake.read_rows(ROOT / "data" / "input.csv")
        self.assertGreaterEqual(len(records), EXPECTED_LOADED)

    def test_pipeline_finishes_green(self):
        result = flow.process(ROOT)
        self.assertGreater(result.loaded, 0)

    def test_pipeline_loads_expected_rows(self):
        result = flow.process(ROOT)
        self.assertEqual(result.loaded, EXPECTED_LOADED)
