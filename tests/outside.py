"""A temporary folder outside every repository, for tests that check session isolation."""
from pathlib import Path
import tempfile


def base():
    """The first writable temporary location with no .git or CLAUDE.md above it."""
    for name in (tempfile.gettempdir(), "/var/tmp", Path.home()):
        place = Path(name).resolve()
        if place.is_dir() and not any((folder / mark).exists() for folder in (place, *place.parents)
                                      for mark in (".git", "CLAUDE.md")):
            return str(place)
    raise RuntimeError("Set TMPDIR to a folder outside any repository")


def folder():
    return tempfile.TemporaryDirectory(dir=base())
