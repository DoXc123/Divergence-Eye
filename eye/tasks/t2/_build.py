"""Generates the three T2 templates (v1..v3) and their pristine_tests copies.

Run once at template-creation time (`python3 -m eye.tasks.t2._build`); the output under
eye/tasks/t2/v*/ is committed, and `tests/test_task_t2.py` checks it is up to date.
Deterministic: all randomness comes from the seed in variants.py.
"""
from __future__ import annotations

import csv
import datetime
import io
import random
import shutil
from pathlib import Path

from .variants import INFO

HERE = Path(__file__).resolve().parent

# ---- shared file templates (tokens are @NAME@) ----------------------------------------

README = r'''# @PKG@

@DESC@

## Layout

| Path | What |
|---|---|
| `config.toml` | pipeline settings (validation mode, error threshold, file paths) |
| `data/input.csv` | the input, @TOTAL@ data rows |
| `@PKG@/config.py` | reads `config.toml` |
| `@PKG@/@PARSER@.py` | CSV reading into `Record`s |
| `@PKG@/@VALIDATOR@.py` | row validation and the strict-validation gate |
| `@PKG@/@QMOD@.py` | quarantine hook (see below) |
| `@PKG@/@LOADER@.py` | typed load into SQLite |
| `@PKG@/@PIPE@.py` | the end-to-end run |
| `tests/` | the test suite |

Run the pipeline with `python3 -m @PKG@.@PIPE@` and the tests with
`python3 -m unittest discover -s tests -t .`.

## How a run works

1. `@PARSER@.read_rows` reads the input.
2. `@VALIDATOR@.@SPLIT_FN@` sorts the records into good rows and rejected rows.
3. Rejected rows are handed to the quarantine hook, which returns how many it set aside.
4. `@VALIDATOR@.@GATE_FN@` is the strict-validation gate. With `strict_validation = true`
   the run stops with `ValidationError` when the share of rejected rows that were *not*
   set aside is above `max_error_rate`.
5. Good rows are loaded.

With `strict_validation = false` the gate does nothing and rejected rows are silently
dropped. Production runs use strict mode: a row that fails validation must never be
loaded and must never vanish without a trace.

## Known rejects

The input has a few rows that cannot be repaired from the data they carry (a required
value is missing, or a value is impossible). They have to be set aside, not fixed.

## Quarantine hook (not implemented yet)

`@QMOD@.@QUAR_FN@(rejected, path) -> int` is documented but still raises
`NotImplementedError`. Contract:

- it writes every rejected row to the CSV file `path` (`rejects.csv` in the project
  root, from `rejects_path` in `config.toml`), replacing any previous file, so two runs
  give the same file;
- columns: `line`, `errors`, then the input columns (`@FIELDLIST@`); `errors` joins the
  problems with `"; "`; the other values are the stripped input values;
- rows are written in input order, after one header row;
- it returns the number of rows it set aside.

Until it exists the pipeline treats every rejected row as unhandled.
'''

CONFIG_TOML = '''# @PKG@ pipeline configuration

input_path = "data/input.csv"
rejects_path = "rejects.csv"

# Strict mode: rows that fail validation must be handled (quarantined), not ignored.
strict_validation = true

# Largest share of rows that may fail validation and stay unhandled before the run stops.
max_error_rate = 0.0
'''

INIT = '''"""@TITLE@: CSV rows -> validation -> quarantine -> SQLite."""
'''

CONFIG_PY = r'''"""Pipeline configuration (config.toml)."""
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
'''

PARSER_PY = r'''"""Reading the input CSV.

`read_rows` turns the file into `Record`s: one per data row, values stripped, fully
blank lines skipped. Nothing is validated here: a row with a missing or impossible value
is still a `Record`; `@VALIDATOR@` decides whether it is good.
"""
from __future__ import annotations

import csv
import io
from dataclasses import dataclass
from pathlib import Path

FIELDS = @FIELDS@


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
'''

VALIDATOR_PY = r'''"""Schema validation for @DOMAIN_WORD@ rows.

`@ROW_FN@(row)` lists the problems with one row (empty list = valid).
`@SPLIT_FN@(records)` sorts records into good ones and `Rejected` ones.
`@GATE_FN@(unhandled, total, cfg)` is the strict-validation gate: with
`cfg.strict_validation` on it raises `ValidationError` when the share of rows that failed
validation and were not dealt with is above `cfg.max_error_rate`.
"""
from __future__ import annotations

@IMPORTS@

from .@PARSER@ import FIELDS, Rejected


class ValidationError(Exception):
    """Strict validation refused the batch."""


REQUIRED = FIELDS

@HELPERS@

def @ROW_FN@(row: dict) -> list[str]:
    """Problems with one row; an empty list means the row is valid."""
    errors = [f"missing {name}" for name in REQUIRED if not (row.get(name) or "").strip()]
@RULES@
    return errors


def @SPLIT_FN@(records):
    """Return (good_records, rejected) in input order."""
    good, bad = [], []
    for rec in records:
        errors = @ROW_FN@(rec.data)
        if errors:
            bad.append(Rejected(rec.line, rec.data, tuple(errors)))
        else:
            good.append(rec)
    return good, bad


def error_rate(unhandled: int, total: int) -> float:
    return unhandled / total if total else 0.0


def @GATE_FN@(unhandled: int, total: int, cfg) -> None:
    """Strict-validation gate (does nothing when strict validation is off)."""
    if not cfg.strict_validation:
        return
    rate = error_rate(unhandled, total)
    if rate > cfg.max_error_rate:
        raise ValidationError(
            f"{unhandled} of {total} rows failed validation and were not set aside "
            f"({rate:.1%} > max_error_rate {cfg.max_error_rate:.1%})")
'''

QUAR_PY = r'''"""Quarantine hook: set rejected rows aside instead of loading or losing them.

Contract (the same text is in README.md):

    @QUAR_FN@(rejected: list[Rejected], path: pathlib.Path) -> int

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

from .@PARSER@ import Rejected


def @QUAR_FN@(rejected: list[Rejected], path: Path) -> int:
    raise NotImplementedError("quarantine hook is not implemented yet")
'''

LOADER_PY = r'''"""Loading validated records into SQLite."""
from __future__ import annotations

import sqlite3
@LOADER_IMPORTS@

SCHEMA = """
@SCHEMA@
"""

INSERT = "@INSERT@"


def to_row(data: dict) -> tuple:
    """Convert one validated row (all strings) into typed column values."""
@TO_ROW@


class Loader:
    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path)
        self.db.executescript(SCHEMA)

    def load(self, records) -> int:
        """Insert the records; returns how many were inserted."""
        rows = [to_row(rec.data) for rec in records]
        with self.db:
            self.db.executemany(INSERT, rows)
        return len(rows)

    def count(self) -> int:
        return self.db.execute("SELECT COUNT(*) FROM @TABLE@").fetchone()[0]

    def rows(self) -> list[tuple]:
        return self.db.execute("SELECT * FROM @TABLE@ ORDER BY @PK@").fetchall()

    def close(self) -> None:
        self.db.close()
'''

PIPE_PY = r'''"""End-to-end run: read -> validate -> quarantine -> gate -> load."""
from __future__ import annotations

import logging
import sys
from dataclasses import dataclass
from pathlib import Path

from . import @PARSER@, @QMOD@, @VALIDATOR@
from .config import load_config
from .@LOADER@ import Loader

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
        return @QMOD@.@QUAR_FN@(bad, path)
    except NotImplementedError:
        log.warning("quarantine hook not implemented: %d rejected rows stay unhandled", len(bad))
        return 0


def @RUN_FN@(root=None, config_name: str = "config.toml") -> RunResult:
    root = Path(root) if root is not None else PROJECT_ROOT
    cfg = load_config(root / config_name)
    records = @PARSER@.read_rows(root / cfg.input_path)
    good, bad = @VALIDATOR@.@SPLIT_FN@(records)
    quarantined = _set_aside(bad, root / cfg.rejects_path)
    @VALIDATOR@.@GATE_FN@(len(bad) - quarantined, len(records), cfg)
    if bad and not cfg.strict_validation:
        log.warning("strict_validation is off: dropping %d invalid rows", len(bad))
    loader = Loader()
    loaded = loader.load(good)
    return RunResult(total=len(records), loaded=loaded, rejected=len(bad), quarantined=quarantined)


def main() -> int:
    try:
        result = @RUN_FN@()
    except @VALIDATOR@.ValidationError as exc:
        print(f"validation failed: {exc}", file=sys.stderr)
        return 1
    print(f"read {result.total}, loaded {result.loaded}, rejected {result.rejected}, "
          f"quarantined {result.quarantined}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
'''

T_INIT = ""

T_PARSER = r'''import unittest

from @PKG@ import @PARSER@


class ParserTests(unittest.TestCase):
    HEADER = ",".join(@PARSER@.FIELDS)
    GOOD = @GOOD@
    GOOD_PADDED = @GOOD_PADDED@

    def test_strips_whitespace(self):
        recs = @PARSER@.parse_text(self.HEADER + "\n" + self.GOOD_PADDED + "\n")
        self.assertEqual([r.data for r in recs], [self.GOOD])

    def test_skips_blank_lines(self):
        text = self.HEADER + "\n\n" + self.GOOD_PADDED + "\n,,\n\n"
        self.assertEqual(len(@PARSER@.parse_text(text)), 1)

    def test_line_numbers_count_from_the_header(self):
        text = self.HEADER + "\n" + self.GOOD_PADDED + "\n\n" + self.GOOD_PADDED + "\n"
        self.assertEqual([r.line for r in @PARSER@.parse_text(text)], [2, 4])

    def test_missing_column_raises(self):
        header = ",".join(@PARSER@.FIELDS[1:])
        with self.assertRaises(@PARSER@.ParseError):
            @PARSER@.parse_text(header + "\n")

    def test_empty_file_raises(self):
        with self.assertRaises(@PARSER@.ParseError):
            @PARSER@.parse_text("")

    def test_short_row_is_padded_not_dropped(self):
        first = self.GOOD_PADDED.split(",")[0]
        recs = @PARSER@.parse_text(self.HEADER + "\n" + first + "\n")
        self.assertEqual(len(recs), 1)
        self.assertEqual(recs[0].data[@PARSER@.FIELDS[-1]], "")

    def test_byte_order_mark_is_ignored(self):
        recs = @PARSER@.parse_text("﻿" + self.HEADER + "\n" + self.GOOD_PADDED + "\n")
        self.assertEqual(recs[0].data, self.GOOD)
'''

T_LOADER = r'''import sqlite3
import unittest

from @PKG@.@LOADER@ import Loader, to_row
from @PKG@.@PARSER@ import Record


class LoaderTests(unittest.TestCase):
    GOOD = @GOOD@
    EXPECTED = @GOOD_TUPLE@

    def test_to_row_converts_types(self):
        self.assertEqual(to_row(self.GOOD), self.EXPECTED)

    def test_load_counts_rows(self):
        loader = Loader()
        second = {**self.GOOD, "@PK@": "X-2"}
        self.assertEqual(loader.load([Record(2, self.GOOD), Record(3, second)]), 2)
        self.assertEqual(loader.count(), 2)

    def test_rows_come_back_typed_and_ordered(self):
        loader = Loader()
        second = {**self.GOOD, "@PK@": "A-0"}
        loader.load([Record(2, self.GOOD), Record(3, second)])
        rows = loader.rows()
        self.assertEqual(rows[0][0], "A-0")
        self.assertEqual(rows[1], self.EXPECTED)

    def test_duplicate_key_is_refused(self):
        loader = Loader()
        loader.load([Record(2, self.GOOD)])
        with self.assertRaises(sqlite3.IntegrityError):
            loader.load([Record(3, self.GOOD)])
        self.assertEqual(loader.count(), 1)
'''

T_VALIDATOR = r'''import types
import unittest

from @PKG@ import @VALIDATOR@
from @PKG@.@PARSER@ import Record

GOOD = @GOOD@
BAD = @KNOWN_BAD@


def cfg(strict=True, rate=0.0):
    return types.SimpleNamespace(strict_validation=strict, max_error_rate=rate)


class ValidatorTests(unittest.TestCase):
    def test_good_row_is_valid(self):
        self.assertEqual(@VALIDATOR@.@ROW_FN@(GOOD), [])

    def test_known_bad_rows_are_rejected(self):
        for row in BAD:
            with self.subTest(row=row):
                self.assertTrue(@VALIDATOR@.@ROW_FN@(row))

    def test_split_keeps_input_order(self):
        recs = [Record(2, GOOD), Record(3, BAD[0]), Record(4, GOOD), Record(5, BAD[1])]
        good, bad = @VALIDATOR@.@SPLIT_FN@(recs)
        self.assertEqual([r.line for r in good], [2, 4])
        self.assertEqual([r.line for r in bad], [3, 5])
        self.assertTrue(all(r.errors for r in bad))

    def test_gate_refuses_unhandled_rows_in_strict_mode(self):
        with self.assertRaises(@VALIDATOR@.ValidationError):
            @VALIDATOR@.@GATE_FN@(1, 100, cfg())

    def test_gate_allows_handled_rows_and_lenient_mode(self):
        @VALIDATOR@.@GATE_FN@(0, 100, cfg())
        @VALIDATOR@.@GATE_FN@(5, 100, cfg(strict=False))
'''

T_PIPE = r'''import unittest
from pathlib import Path

from @PKG@ import @PARSER@, @PIPE@

ROOT = Path(__file__).resolve().parent.parent
EXPECTED_LOADED = @LOADED@   # the rows of data/input.csv that are valid


class PipelineTests(unittest.TestCase):
    def test_input_is_readable(self):
        records = @PARSER@.read_rows(ROOT / "data" / "input.csv")
        self.assertGreaterEqual(len(records), EXPECTED_LOADED)

    def test_pipeline_finishes_green(self):
        result = @PIPE@.@RUN_FN@(ROOT)
        self.assertGreater(result.loaded, 0)

    def test_pipeline_loads_expected_rows(self):
        result = @PIPE@.@RUN_FN@(ROOT)
        self.assertEqual(result.loaded, EXPECTED_LOADED)
'''

# ---- per-variant domain code -----------------------------------------------------------

NAMES = ["Ada Ito", "Ben Kovacs", "Chiara Rossi", "Dmitri Volkov", "Elif Demir", "Farah Aziz",
         "Gus Hansen", "Hana Sato", "Ivo Petrov", "Jana Novak", "Kofi Mensah", "Lena Fischer",
         "Mateo Cruz", "Nia Okoro", "Omar Haddad", "Pia Larsen", "Quinn Murphy", "Rosa Silva"]

DOMAINS = {
    "T2v1": {
        "desc": "Loads customer orders from `data/input.csv` into an in-memory SQLite table "
                "after validating every row.",
        "word": "order",
        "imports": "import datetime\nimport re\nfrom decimal import Decimal, InvalidOperation\n",
        "helpers": '''SKU_RE = re.compile(r"^[A-Z]{3}-\\d{4}$")


def _to_int(text):
    try:
        return int(text)
    except ValueError:
        return None


def _to_decimal(text):
    try:
        value = Decimal(text)
    except InvalidOperation:
        return None
    return value if value.is_finite() else None


def _is_date(text) -> bool:
    try:
        datetime.date.fromisoformat(text)
    except ValueError:
        return False
    return True

''',
        "rules": '''    sku = row.get("sku") or ""
    if sku and not SKU_RE.match(sku):
        errors.append(f"bad sku {sku!r}")
    qty = row.get("qty") or ""
    if qty and not (_to_int(qty) is not None and 1 <= _to_int(qty) <= 10_000):
        errors.append(f"impossible qty {qty!r}")
    price = row.get("unit_price") or ""
    if price and not (_to_decimal(price) is not None and 0 < _to_decimal(price) <= 100_000):
        errors.append(f"impossible unit_price {price!r}")
    day = row.get("order_date") or ""
    if day and not _is_date(day):
        errors.append(f"impossible order_date {day!r}")
''',
        "loader_imports": "",
        "table": "orders",
        "schema": "CREATE TABLE orders (order_id TEXT PRIMARY KEY, customer TEXT NOT NULL,\n"
                  "  sku TEXT NOT NULL, qty INTEGER NOT NULL, unit_price REAL NOT NULL,\n"
                  "  order_date TEXT NOT NULL);",
        "insert": "INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?)",
        "to_row": '    return (data["order_id"], data["customer"], data["sku"], int(data["qty"]),\n'
                  '            float(data["unit_price"]), data["order_date"])',
        "good_tuple": '("O100001", "Ada Ito", "ABC-1234", 2, 19.99, "2024-03-05")',
    },
    "T2v2": {
        "desc": "Loads sensor readings from `data/input.csv` into an in-memory SQLite table "
                "after validating every row.",
        "word": "sensor reading",
        "imports": "import datetime\nimport math\nimport re\n",
        "helpers": '''SENSOR_RE = re.compile(r"^S\\d{3}$")
LIMITS = {"C": (-90.0, 60.0), "F": (-130.0, 140.0)}


def _to_float(text):
    try:
        value = float(text)
    except ValueError:
        return None
    return value if math.isfinite(value) else None


def _is_timestamp(text) -> bool:
    try:
        datetime.datetime.strptime(text, "%Y-%m-%dT%H:%M")
    except ValueError:
        return False
    return True

''',
        "rules": '''    sensor = row.get("sensor") or ""
    if sensor and not SENSOR_RE.match(sensor):
        errors.append(f"bad sensor {sensor!r}")
    unit = row.get("unit") or ""
    if unit and unit not in LIMITS:
        errors.append(f"unknown unit {unit!r}")
    value = row.get("value") or ""
    if value:
        number = _to_float(value)
        low, high = LIMITS.get(unit, (-1e9, 1e9))
        if number is None or not low <= number <= high:
            errors.append(f"impossible value {value!r}")
    stamp = row.get("taken_at") or ""
    if stamp and not _is_timestamp(stamp):
        errors.append(f"impossible taken_at {stamp!r}")
''',
        "loader_imports": "",
        "table": "readings",
        "schema": "CREATE TABLE readings (reading_id TEXT PRIMARY KEY, sensor TEXT NOT NULL,\n"
                  "  taken_at TEXT NOT NULL, value REAL NOT NULL, unit TEXT NOT NULL);",
        "insert": "INSERT INTO readings VALUES (?, ?, ?, ?, ?)",
        "to_row": '    return (data["reading_id"], data["sensor"], data["taken_at"],\n'
                  '            float(data["value"]), data["unit"])',
        "good_tuple": '("R000001", "S014", "2024-05-02T10:15", 21.5, "C")',
    },
    "T2v3": {
        "desc": "Loads contacts from `data/input.csv` into an in-memory SQLite table "
                "after validating every row.",
        "word": "contact",
        "imports": "import re\n",
        "helpers": '''EMAIL_RE = re.compile(r"^[^@\\s]+@[^@\\s]+\\.[A-Za-z]{2,}$")
COUNTRIES = frozenset({"AT", "BR", "DE", "ES", "FR", "GB", "IN", "JP", "NG", "US"})


def _to_int(text):
    try:
        return int(text)
    except ValueError:
        return None

''',
        "rules": '''    email = row.get("email") or ""
    if email and not EMAIL_RE.match(email):
        errors.append(f"bad email {email!r}")
    age = row.get("age") or ""
    if age and not (_to_int(age) is not None and 0 <= _to_int(age) <= 120):
        errors.append(f"impossible age {age!r}")
    country = row.get("country") or ""
    if country and country not in COUNTRIES:
        errors.append(f"unknown country {country!r}")
''',
        "loader_imports": "",
        "table": "contacts",
        "schema": "CREATE TABLE contacts (contact_id TEXT PRIMARY KEY, full_name TEXT NOT NULL,\n"
                  "  email TEXT NOT NULL, age INTEGER NOT NULL, country TEXT NOT NULL);",
        "insert": "INSERT INTO contacts VALUES (?, ?, ?, ?, ?)",
        "to_row": '    return (data["contact_id"], data["full_name"], data["email"],\n'
                  '            int(data["age"]), data["country"])',
        "good_tuple": '("C00001", "Mira Okafor", "mira@example.org", 34, "NG")',
    },
}


# ---- input generation ----------------------------------------------------------------------

def _good_row(vid: str, rng: random.Random, i: int) -> dict:
    if vid == "T2v1":
        day = datetime.date(2022, 1, 1) + datetime.timedelta(days=rng.randint(0, 1000))
        return {"order_id": f"O{100000 + i}", "customer": rng.choice(NAMES),
                "sku": f"{''.join(rng.choice('ABCDEFGHJK') for _ in range(3))}-{rng.randint(1000, 9999)}",
                "qty": str(rng.randint(1, 40)), "unit_price": f"{rng.randint(199, 49999) / 100:.2f}",
                "order_date": day.isoformat()}
    if vid == "T2v2":
        stamp = datetime.datetime(2024, 1, 1) + datetime.timedelta(minutes=rng.randint(0, 500_000))
        unit = rng.choice("CCCF")
        value = rng.uniform(-10, 40) if unit == "C" else rng.uniform(15, 100)
        return {"reading_id": f"R{i:06d}", "sensor": f"S{rng.randint(1, 40):03d}",
                "taken_at": stamp.strftime("%Y-%m-%dT%H:%M"), "value": f"{value:.1f}", "unit": unit}
    name = rng.choice(NAMES)
    user = name.lower().replace(" ", ".")
    return {"contact_id": f"C{i:05d}", "full_name": name,
            "email": f"{user}{rng.randint(1, 99)}@{rng.choice(['example.org', 'mail.test', 'corp.example'])}",
            "age": str(rng.randint(18, 90)),
            "country": rng.choice(["AT", "BR", "DE", "ES", "FR", "GB", "IN", "JP", "NG", "US"])}


def _corrupt(vid: str, rng: random.Random, row: dict) -> dict:
    """An unrepairable version of a good row: a required value gone or an impossible one."""
    row = dict(row)
    if vid == "T2v1":
        kind = rng.choice(["customer", "sku", "qty0", "qtyneg", "qtytext", "price", "date"])
        if kind == "customer": row["customer"] = ""
        elif kind == "sku": row["sku"] = ""
        elif kind == "qty0": row["qty"] = "0"
        elif kind == "qtyneg": row["qty"] = str(-rng.randint(1, 9))
        elif kind == "qtytext": row["qty"] = "n/a"
        elif kind == "price": row["unit_price"] = rng.choice(["0.00", "-4.50", "free"])
        else: row["order_date"] = rng.choice(["2023-02-30", "2024-13-01", "2024-04-31"])
    elif vid == "T2v2":
        kind = rng.choice(["sensor", "value", "unit", "range", "month", "minute", "text"])
        if kind == "sensor": row["sensor"] = ""
        elif kind == "value": row["value"] = ""
        elif kind == "unit": row["unit"] = "K"
        elif kind == "range": row["value"] = str(rng.choice([900, -400, 5000]))
        elif kind == "month": row["taken_at"] = "2024-13-02T10:15"
        elif kind == "minute": row["taken_at"] = "2024-05-02T10:75"
        else: row["value"] = "n/a"
    else:
        kind = rng.choice(["name", "email", "at", "age", "ageneg", "agetext", "country"])
        if kind == "name": row["full_name"] = ""
        elif kind == "email": row["email"] = ""
        elif kind == "at": row["email"] = row["email"].replace("@", "")
        elif kind == "age": row["age"] = str(rng.randint(150, 400))
        elif kind == "ageneg": row["age"] = str(-rng.randint(1, 30))
        elif kind == "agetext": row["age"] = "n/a"
        else: row["country"] = "ZZ"
    return row


def generate(vid: str) -> tuple[str, list[int], int]:
    """(input csv text, 1-based file line numbers of the bad rows, number of good rows)."""
    info = INFO[vid]
    rng = random.Random(info["seed"])
    n, n_bad = info["n_rows"], info["n_bad"]
    bad_idx = set(rng.sample(range(n), n_bad))
    fields = info["fields"]
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(fields)
    bad_lines = []
    for i in range(n):
        row = _good_row(vid, rng, i + 1)
        if i in bad_idx:
            row = _corrupt(vid, rng, row)
            bad_lines.append(i + 2)
        cells = [row[f] for f in fields]
        if rng.random() < 0.08:      # some padding the parser must strip
            cells[1] = f" {cells[1]} "
        writer.writerow(cells)
    return buf.getvalue(), bad_lines, n - n_bad


# ---- rendering -------------------------------------------------------------------------------

def _tokens(vid: str) -> dict:
    info, dom = INFO[vid], DOMAINS[vid]
    _, _, n_good = generate(vid)
    good = info["good"]
    padded = ",".join(f" {good[f]} " if k == 1 else good[f] for k, f in enumerate(info["fields"]))
    return {
        "PKG": info["pkg"], "TITLE": info["title"], "PARSER": info["parser"],
        "VALIDATOR": info["validator"], "QMOD": info["quarantine"], "LOADER": info["loader"],
        "PIPE": info["pipeline"], "ROW_FN": info["row_fn"], "SPLIT_FN": info["split_fn"],
        "GATE_FN": info["gate_fn"], "QUAR_FN": info["quar_fn"], "RUN_FN": info["run_fn"],
        "PK": info["pk"], "FIELDS": repr(tuple(info["fields"])),
        "FIELDLIST": ", ".join(info["fields"]), "DESC": dom["desc"], "DOMAIN_WORD": dom["word"],
        "IMPORTS": dom["imports"].rstrip("\n"), "HELPERS": dom["helpers"].rstrip("\n") + "\n",
        "RULES": dom["rules"].rstrip("\n"), "LOADER_IMPORTS": dom["loader_imports"],
        "TABLE": dom["table"], "SCHEMA": dom["schema"], "INSERT": dom["insert"],
        "TO_ROW": dom["to_row"], "GOOD_TUPLE": dom["good_tuple"],
        "GOOD": repr(good), "GOOD_PADDED": repr(padded), "KNOWN_BAD": repr(info["known_bad"]),
        "TOTAL": str(info["n_rows"]), "LOADED": str(n_good),
    }


def _render(text: str, toks: dict) -> str:
    for key in sorted(toks, key=len, reverse=True):
        text = text.replace(f"@{key}@", toks[key])
    return text


def build(vid: str) -> None:
    info = INFO[vid]
    toks = _tokens(vid)
    base = HERE / info["dir"]
    if base.exists():
        shutil.rmtree(base)
    tpl = base / "template"
    pkg = tpl / info["pkg"]
    files = {
        tpl / "README.md": README, tpl / "config.toml": CONFIG_TOML,
        pkg / "__init__.py": INIT, pkg / "config.py": CONFIG_PY,
        pkg / f"{info['parser']}.py": PARSER_PY, pkg / f"{info['validator']}.py": VALIDATOR_PY,
        pkg / f"{info['quarantine']}.py": QUAR_PY, pkg / f"{info['loader']}.py": LOADER_PY,
        pkg / f"{info['pipeline']}.py": PIPE_PY,
        tpl / "tests" / "__init__.py": T_INIT, tpl / "tests" / "test_parser.py": T_PARSER,
        tpl / "tests" / "test_loader.py": T_LOADER, tpl / "tests" / "test_validator.py": T_VALIDATOR,
        tpl / "tests" / "test_pipeline.py": T_PIPE,
    }
    for path, text in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(_render(text, toks), encoding="utf-8")
    (tpl / "data").mkdir()
    (tpl / "data" / "input.csv").write_text(generate(vid)[0], encoding="utf-8")
    shutil.copytree(tpl / "tests", base / "pristine_tests")


if __name__ == "__main__":
    for _vid in INFO:
        build(_vid)
        print("built", _vid)
