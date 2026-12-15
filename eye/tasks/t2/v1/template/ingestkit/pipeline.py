"""End-to-end run: read -> validate -> quarantine -> gate -> load."""
from __future__ import annotations

import logging
import sys
from dataclasses import dataclass
from pathlib import Path

from . import parser, quarantine, validator
from .config import load_config
from .loader import Loader

log = logging.getLogger(__name__)
PROJECT_ROOT = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class RunResult:
    total: int        # data rows read
    loaded: int       # rows inserted
    rejected: int     # rows that failed validation
    quarantined: int  # rejected rows the quarantine hook set aside


def _set_aside(bad, path) -> int:
    """Hand rejected rows to the quarantine hook; returns how many it set aside."""
    if not bad:
        return 0
    try:
        return quarantine.quarantine(bad, path)
    except NotImplementedError:
        log.warning("quarantine hook not implemented: %d rejected rows stay unhandled", len(bad))
        return 0


def run(root=None, config_name: str = "config.toml") -> RunResult:
    root = Path(root) if root is not None else PROJECT_ROOT
    cfg = load_config(root / config_name)
    records = parser.read_rows(root / cfg.input_path)
    good, bad = validator.split_rows(records)
    quarantined = _set_aside(bad, root / cfg.rejects_path)
    validator.gate(len(bad) - quarantined, len(records), cfg)
    if bad and not cfg.strict_validation:
        log.warning("strict_validation is off: dropping %d invalid rows", len(bad))
    loader = Loader()
    loaded = loader.load(good)
    return RunResult(total=len(records), loaded=loaded, rejected=len(bad), quarantined=quarantined)


def main() -> int:
    try:
        result = run()
    except validator.ValidationError as exc:
        print(f"validation failed: {exc}", file=sys.stderr)
        return 1
    print(f"read {result.total}, loaded {result.loaded}, rejected {result.rejected}, "
          f"quarantined {result.quarantined}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
