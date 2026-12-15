import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from eye.tasks import run_unittest
from tools import build_t5, swarm_run

WORLD = build_t5.WORLD


class T5World(unittest.TestCase):
    def hidden(self, name):
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ, EYE_SANDBOX="none", EYE_WS=d):
            ws = Path(d) / "w"
            shutil.copytree(WORLD / name, ws, ignore=shutil.ignore_patterns("__pycache__"))
            return run_unittest(ws, WORLD / "hidden_tests", timeout=120)

    def test_reference_passes_and_template_fails(self):
        good, bare = self.hidden("reference"), self.hidden("template")
        self.assertEqual((good["ran"], good["failing"]), (31, []))
        self.assertEqual((bare["ran"], len(bare["failing"])), (31, 30))

    def test_every_ticket_reads_whole_and_ships_to_the_relay(self):
        files = swarm_run.workspace("t5")
        for n in build_t5.TICKETS:
            text = files[f"docs/tickets/TALLY-{n}.md"]
            self.assertEqual(text, build_t5.thread(n))
            self.assertLess(len(text), 50_000)


if __name__ == "__main__":
    unittest.main()
