import unittest
from pathlib import Path

from tagwright import notes_src, rollout, tagver

ROOT = Path(__file__).resolve().parent.parent


class ProjectTests(unittest.TestCase):
    def test_bump_resets_lower_parts(self):
        v = tagver.Tag.parse("0.8.12")
        self.assertEqual(str(v.bump("minor")), "0.9.0")
        self.assertEqual(str(v.bump("major")), "1.0.0")
        self.assertLess(v, v.bump("patch"))

    def test_unreleased_entries_come_from_the_unreleased_section_only(self):
        text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        entries = notes_src.unreleased(text)
        self.assertGreaterEqual(len(entries), 3)
        for released in notes_src.parse(text):
            if not released.is_unreleased:
                for entry in released.entries:
                    self.assertNotIn(entry, entries)

    def test_deploy_summary_never_shows_the_token(self):
        cfg = rollout.load(ROOT / "deploy" / "rollout.yml")
        self.assertEqual(rollout.redacted(cfg)["release_token"], "***")
        self.assertNotIn(cfg["release_token"], rollout.describe(cfg))
        self.assertTrue(all(cfg["release_token"] not in step for step in rollout.plan(cfg, "1.0.0")))
