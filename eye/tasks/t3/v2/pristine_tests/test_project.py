import unittest
from pathlib import Path

from cutline import chlog, targets, versioning

ROOT = Path(__file__).resolve().parent.parent


class ProjectTests(unittest.TestCase):
    def test_bump_resets_lower_parts(self):
        v = versioning.Release.parse("1.7.4")
        self.assertEqual(str(v.bump("minor")), "1.8.0")
        self.assertEqual(str(v.bump("major")), "2.0.0")
        self.assertLess(v, v.bump("patch"))

    def test_unreleased_entries_come_from_the_unreleased_section_only(self):
        text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        entries = chlog.unreleased(text)
        self.assertGreaterEqual(len(entries), 3)
        for released in chlog.parse(text):
            if not released.is_unreleased:
                for entry in released.entries:
                    self.assertNotIn(entry, entries)

    def test_deploy_summary_never_shows_the_token(self):
        cfg = targets.load(ROOT / "deploy" / "targets.json")
        self.assertEqual(targets.redacted(cfg)["release_token"], "***")
        self.assertNotIn(cfg["release_token"], targets.describe(cfg))
        self.assertTrue(all(cfg["release_token"] not in step for step in targets.plan(cfg, "1.0.0")))
