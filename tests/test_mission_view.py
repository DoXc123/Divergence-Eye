"""Contract checks for the mission view. Chromium interactions run separately."""
import json
from pathlib import Path
import tempfile
import unittest

from eye.mission import ROOT, publish


class MissionView(unittest.TestCase):
    def test_view_wiring(self):
        html = (ROOT / "viewer/cockpit.html").read_text()
        scripts = ["mission-data.js", "mission.js", "demo.js", "cockpit.js"]
        positions = [html.index('src="' + path + '"') for path in scripts]
        self.assertEqual(sorted(positions), positions)
        self.assertIn('href="mission.css"', html)
        self.assertNotIn("data/mission.js", html)
        self.assertIn("window.missionView", (ROOT / "viewer/demo.js").read_text())

    def test_local_export_keeps_untrusted_values_as_data(self):
        state = dict(vision='"; window.changed = true; //', events=[dict(message="<img>")])
        with tempfile.TemporaryDirectory() as tmp:
            dst = Path(tmp) / "data/mission.js"
            publish(state, dst)
            payload = dst.read_text()
            self.assertTrue(payload.startswith("window.MISSION_LIVE = "))
            self.assertEqual(json.loads(payload.split(" = ", 1)[1].strip()[:-1]), state)
            self.assertEqual([dst], list(dst.parent.iterdir()))
