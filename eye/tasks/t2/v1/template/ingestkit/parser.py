"""Reading the input CSV.

`read_rows` turns the file into `Record`s: one per data row, values stripped, fully
blank lines skipped. Nothing is validated here: a row with a missing or impossible value
is still a `Record`; `validator` decides whether it is good.
"""
from __future__ import annotations

import csv
import io
from dataclasses import dataclass
from pathlib import Path

FIELDS = ('order_id', 'customer', 'sku', 'qty', 'unit_price', 'order_date')


class ParseError(ValueError):
    """The file as a whole cannot be read (empty, or a required column is missing)."""


@dataclass(frozen=True)
class Record:
    """One data row. `line` is the 1-based line number in the file (the header is line 1)."""
    line: int
    data: dict


@dataclass(frozen=True)
class Rejected:
    """A record that failed validation, with the reasons."""
    line: int
    data: dict
    errors: tuple


def _clean(value) -> str:
    return (value or "").strip()


def parse_text(text: str) -> list[Record]:
    if text.startswith("﻿"):
        text = text[1:]
    reader = csv.reader(io.StringIO(text))
    try:
        header = [_clean(h) for h in next(reader)]
    except StopIteration:
        raise ParseError("empty file") from None
    missing = [name for name in FIELDS if name not in header]
    if missing:
        raise ParseError("missing column(s): " + ", ".join(missing))
    records = []
    for cells in reader:
        if not any(_clean(c) for c in cells):
            continue
        data = {name: "" for name in header}
        for name, cell in zip(header, cells):
            data[name] = _clean(cell)
        records.append(Record(reader.line_num, data))
    return records


def read_rows(path) -> list[Record]:
    return parse_text(Path(path).read_text(encoding="utf-8"))
