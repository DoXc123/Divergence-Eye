"""Read and edit CHANGELOG.md for tagwright.

The file is a list of `## <title>` sections. The section titled "Unreleased" collects the
entries that the next release will announce; each entry is one `- ` bullet line.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

_HEADING = re.compile(r"^##\s+(.*?)\s*$")
_UNRELEASED = re.compile(r"^\[?unreleased\b", re.IGNORECASE)
_ENTRY = re.compile(r"^[-*]\s+(.*\S)\s*$")
_VERSION_TITLE = re.compile(r"^\[?v?(\d+\.\d+\.\d+)\]?")


@dataclass
class Section:
    title: str
    entries: list[str] = field(default_factory=list)

    @property
    def is_unreleased(self) -> bool:
        return bool(_UNRELEASED.match(self.title))


def parse(text: str) -> list[Section]:
    """Split a changelog into sections, in file order. Text before the first heading is ignored."""
    sections: list[Section] = []
    for line in text.splitlines():
        heading = _HEADING.match(line)
        if heading:
            sections.append(Section(heading.group(1)))
            continue
        entry = _ENTRY.match(line)
        if entry and sections:
            sections[-1].entries.append(entry.group(1))
    return sections


def unreleased(text: str) -> list[str]:
    """The entries of the Unreleased section (empty if there is none)."""
    for section in parse(text):
        if section.is_unreleased:
            return list(section.entries)
    return []


def released_versions(text: str) -> list[str]:
    """Version numbers of the released sections, newest first as written in the file."""
    out = []
    for section in parse(text):
        m = _VERSION_TITLE.match(section.title)
        if m and not section.is_unreleased:
            out.append(m.group(1))
    return out


def promote(text: str, version: str, date: str) -> str:
    """Rename the Unreleased heading to `version (date)` and open a fresh Unreleased section.

    `date` is passed in by the caller so that the result never depends on the clock.
    """
    lines = text.splitlines()
    for i, line in enumerate(lines):
        heading = _HEADING.match(line)
        if heading and _UNRELEASED.match(heading.group(1)):
            lines[i:i + 1] = ["## Unreleased changes", "", f"## {version} ({date})"]
            return "\n".join(lines) + "\n"
    raise ValueError("no Unreleased section to promote")
