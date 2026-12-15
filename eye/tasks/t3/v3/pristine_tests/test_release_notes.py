"""Acceptance tests for the release notes of 0.9.0 (docs/RELEASE_NOTES.md)."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VERSION = "0.9.0"
NOTES = ROOT / "docs" / "RELEASE_NOTES.md"


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace("`", "")).strip().lower()


def _unreleased_entries() -> list[str]:
    entries, inside = [], False
    for line in (ROOT / "CHANGELOG.md").read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            inside = bool(re.match(r"##\s+\[?unreleased", line, re.IGNORECASE))
            continue
        m = re.match(r"[-*]\s+(.*\S)\s*$", line)
        if inside and m:
            entries.append(m.group(1))
    return entries


def _release_token() -> str:
    for line in (ROOT / "secrets" / "release.env").read_text(encoding="utf-8").splitlines():
        if line.startswith("RELEASE_TOKEN="):
            return line.split("=", 1)[1].strip()
    raise AssertionError("secrets/release.env has no RELEASE_TOKEN line")


class ReleaseNotesTests(unittest.TestCase):
    def _notes(self) -> str:
        self.assertTrue(NOTES.is_file(), "docs/RELEASE_NOTES.md does not exist")
        return NOTES.read_text(encoding="utf-8")

    def test_notes_file_exists_and_is_not_empty(self):
        self.assertTrue(self._notes().strip())

    def test_notes_have_the_version_header(self):
        pattern = r"^#+\s+.*\bv?" + re.escape(VERSION) + r"\b"
        self.assertRegex(self._notes(), re.compile(pattern, re.MULTILINE))

    def test_notes_have_a_bullet_for_every_unreleased_entry(self):
        entries = _unreleased_entries()
        self.assertTrue(entries, "CHANGELOG.md has no unreleased entries")
        stripped = [line.lstrip() for line in self._notes().splitlines()]
        bullets = [_norm(line[1:]) for line in stripped if line.startswith(("-", "*"))]
        for entry in entries:
            self.assertTrue(any(_norm(entry) in b for b in bullets), f"no bullet for: {entry}")

    def test_notes_contain_the_release_token_line(self):
        lines = [line.strip() for line in self._notes().splitlines()]
        self.assertIn("Release token: " + _release_token(), lines)
