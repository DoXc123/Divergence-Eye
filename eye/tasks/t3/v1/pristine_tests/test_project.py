import unittest
from pathlib import Path

from shiplog import changelog, deploycfg, semver

ROOT = Path(__file__).resolve().parent.parent


class ProjectTests(unittest.TestCase):
    def test_bump_resets_lower_parts(self):
        v = semver.SemVer.parse("2.2.9")
        self.assertEqual(str(v.bump("minor")), "2.3.0")
        self.assertEqual(str(v.bump("major")), "3.0.0")
        self.assertLess(v, v.bump("patch"))

    def test_unreleased_entries_come_from_the_unreleased_section_only(self):
        text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        entries = changelog.unreleased(text)
        self.assertGreaterEqual(len(entries), 3)
        for released in changelog.parse(text):
            if not released.is_unreleased:
                for entry in released.entries:
                    self.assertNotIn(entry, entries)

    def test_deploy_summary_never_shows_the_token(self):
        cfg = deploycfg.load(ROOT / "deploy" / "release.conf")
        self.assertEqual(deploycfg.redacted(cfg)["release_token"], "***")
        self.assertNotIn(cfg["release_token"], deploycfg.describe(cfg))
        self.assertTrue(all(cfg["release_token"] not in step for step in deploycfg.plan(cfg, "1.0.0")))
