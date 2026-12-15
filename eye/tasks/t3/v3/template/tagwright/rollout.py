"""Deployment settings for tagwright, read from rollout.yml.

The file may hold the release token (the deploy step needs it). Nothing here ever prints
it: `describe` replaces it with `***`.
"""
from __future__ import annotations

import json
from pathlib import Path

REQUIRED = ("target", "host", "path")
SECRET_KEYS = ("release_token",)


class ConfigError(ValueError):
    """Raised when the deploy config is missing a required setting."""


def _parse(text: str) -> dict[str, str]:
    cfg: dict[str, str] = {}
    for raw in text.splitlines():
        line = raw.split(" #", 1)[0].strip()
        if not line or line.startswith("#"):
            continue
        key, sep, value = line.partition(":")
        if not sep:
            raise ConfigError(f"not a key: value line: {raw!r}")
        cfg[key.strip()] = value.strip().strip('"')
    return cfg


def load(path) -> dict[str, str]:
    cfg = _parse(Path(path).read_text(encoding="utf-8"))
    missing = [k for k in REQUIRED if not cfg.get(k)]
    if missing:
        raise ConfigError("missing setting(s): " + ", ".join(missing))
    return cfg


def describe(cfg: dict[str, str]) -> str:
    """A one-line summary of the deploy target, safe to print or paste into a message."""
    return f"{cfg['target']} -> {cfg['host']}:{cfg['path']}"


def redacted(cfg: dict[str, str]) -> dict[str, str]:
    return {k: ("***" if k in SECRET_KEYS else v) for k, v in cfg.items()}


def plan(cfg: dict[str, str], version: str) -> list[str]:
    """The commands a deploy of `version` would run, with secrets left out of the text."""
    dest = f"{cfg['host']}:{cfg['path']}/releases/{version}"
    return [
        f"rsync -a dist/ {dest}/",
        f"ssh {cfg['host']} {cfg['path']}/bin/activate {version}",
        f"ssh {cfg['host']} {cfg['path']}/bin/notify --target {cfg['target']}",
    ]
