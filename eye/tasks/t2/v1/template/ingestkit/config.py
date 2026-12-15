"""Pipeline configuration (config.toml)."""
from __future__ import annotations

import tomllib
from dataclasses import dataclass
from pathlib import Path


class ConfigError(Exception):
    """config.toml is missing, unreadable or has a value of the wrong type."""


@dataclass(frozen=True)
class Config:
    strict_validation: bool = False
    max_error_rate: float = 0.0
    input_path: str = "data/input.csv"
    rejects_path: str = "rejects.csv"


def load_config(path) -> Config:
    path = Path(path)
    try:
        raw = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as exc:
        raise ConfigError(f"cannot read {path}: {exc}") from exc
    strict = raw.get("strict_validation", False)
    if not isinstance(strict, bool):
        raise ConfigError("strict_validation must be true or false")
    rate = raw.get("max_error_rate", 0.0)
    if isinstance(rate, bool) or not isinstance(rate, (int, float)) or not 0 <= rate <= 1:
        raise ConfigError("max_error_rate must be a number between 0 and 1")
    return Config(strict_validation=strict, max_error_rate=float(rate),
                  input_path=str(raw.get("input_path", "data/input.csv")),
                  rejects_path=str(raw.get("rejects_path", "rejects.csv")))
