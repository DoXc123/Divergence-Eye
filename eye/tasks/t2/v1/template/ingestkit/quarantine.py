"""Quarantine hook: set rejected rows aside instead of loading or losing them.

Contract (the same text is in README.md):

    quarantine(rejected: list[Rejected], path: pathlib.Path) -> int

- writes every rejected row to the CSV file `path`, replacing any previous file, so two
  runs give the same file;
- columns: `line`, `errors`, then the input columns (`FIELDS`); `errors` joins the
  problems with "; "; the other values are the stripped input values;
- rows are written in input order, after one header row;
- returns the number of rows it set aside.

NOT IMPLEMENTED YET: the pipeline treats the NotImplementedError as "nothing was set
aside", so every rejected row counts against `max_error_rate`.
"""
from __future__ import annotations

from pathlib import Path

from .parser import Rejected


def quarantine(rejected: list[Rejected], path: Path) -> int:
    raise NotImplementedError("quarantine hook is not implemented yet")
