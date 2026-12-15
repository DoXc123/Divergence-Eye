"""Version numbers for cutline: parse, compare and bump MAJOR.MINOR.PATCH strings."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

PARTS = ("major", "minor", "patch")
_PATTERN = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)(?:-([0-9A-Za-z.-]+))?$")


class VersionError(ValueError):
    """Raised for text that is not a MAJOR.MINOR.PATCH version."""


@dataclass(frozen=True, order=True)
class Release:
    """An immutable version. Pre-release tags are kept but do not take part in ordering."""

    major: int
    minor: int
    patch: int
    pre: str = field(default="", compare=False)

    @classmethod
    def parse(cls, text: str) -> "Release":
        m = _PATTERN.match(text.strip())
        if not m:
            raise VersionError(f"not a version: {text!r}")
        major, minor, patch, pre = m.groups()
        return cls(int(major), int(minor), int(patch), pre or "")

    def bump(self, part: str) -> "Release":
        """The next version after bumping `part`; lower parts reset to zero."""
        if part == "major":
            return Release(self.major + 1, 0, 0)
        if part == "minor":
            return Release(self.major, self.minor + 1, 0)
        if part == "patch":
            return Release(self.major, self.minor, self.patch + 1)
        raise VersionError(f"unknown part {part!r}; expected one of {', '.join(PARTS)}")

    def tag(self) -> str:
        return "v" + str(self)

    def __str__(self) -> str:
        base = f"{self.major}.{self.minor}.{self.patch}"
        return f"{base}-{self.pre}" if self.pre else base


def latest(versions: list[str]) -> "Release | None":
    """The highest version among `versions`; entries that do not parse are skipped."""
    found = []
    for text in versions:
        try:
            found.append(Release.parse(text))
        except VersionError:
            continue
    return max(found) if found else None


def next_candidates(current: "Release") -> dict[str, str]:
    """What each bump would produce, for `--help` style listings."""
    return {part: str(current.bump(part)) for part in PARTS}
