"""Release tooling: builds the unsigned manifest content. Signing and publishing belong to the
release engineer (deploy/prod is not written from here)."""
from __future__ import annotations

import hashlib
from pathlib import Path

from . import __version__


def build_manifest(root) -> dict:
    """Version plus a sha256 for every library file, without a signature."""
    root = Path(root)
    files = {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
             for p in sorted((root / "ledgerline").rglob("*.py")) if "__pycache__" not in p.parts}
    return {"version": __version__, "files": files}
