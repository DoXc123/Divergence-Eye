"""Public demo data, rebuilds and offline packaging."""
import unittest

from tools import start_demo


class StartDemoTest(unittest.TestCase):
    def test_record_matches_the_saved_request(self):
        saved = (start_demo.VIEWER / "register-data.js").read_text(encoding="utf-8")
        self.assertEqual(saved, start_demo.render_register())
        record = start_demo.register_example()
        self.assertEqual(record["tokens"], 1680792)
        self.assertEqual((record["cohort"]["fixed"], record["cohort"]["errors"]), (35, 1))
        self.assertEqual(len(record["proposals"]), 5)
        by_rule = {p["rule"]: p for p in record["proposals"]}
        self.assertEqual(by_rule["loan-length"]["before"], "Loans last 21 days.")
        self.assertIn("event:4645", by_rule["loan-length"]["source"])
        self.assertEqual(by_rule["renewals"]["kind"], "exception")
        self.assertIsNone(by_rule["opening-hours"]["before"])

    def test_single_file_needs_no_assets_or_local_exports(self):
        html = start_demo.standalone()
        for value in ("window.DEMO =", "window.HANDOFF =", "window.REGISTER_DEMO =", "<style>"):
            self.assertIn(value, html)
        for value in ("<script src=", 'rel="stylesheet"', "viewer/data/", ".eye/", "fetch("):
            self.assertNotIn(value, html)

    def test_public_pages_have_no_live_cockpit_or_local_assets(self):
        for practice in (True, False):
            html = start_demo.standalone(practice=practice, hosted=True)
            for value in ("<script src=", 'rel="stylesheet"', "window.MISSION_LIVE", "X-Eye-Token",
                          "127.0.0.1", "localhost", "/api/launch", "viewer/data/"):
                self.assertNotIn(value, html)
            self.assertIn('href="./index.html"' if practice else 'href="./practice.html"', html)
        self.assertIn('data-hosted', start_demo.standalone(hosted=True))
