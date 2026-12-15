# contactload

Loads contacts from `data/input.csv` into an in-memory SQLite table after validating every row.

## Layout

| Path | What |
|---|---|
| `config.toml` | pipeline settings (validation mode, error threshold, file paths) |
| `data/input.csv` | the input, 360 data rows |
| `contactload/config.py` | reads `config.toml` |
| `contactload/intake.py` | CSV reading into `Record`s |
| `contactload/rules.py` | row validation and the strict-validation gate |
| `contactload/holding.py` | quarantine hook (see below) |
| `contactload/store.py` | typed load into SQLite |
| `contactload/flow.py` | the end-to-end run |
| `tests/` | the test suite |

Run the pipeline with `python3 -m contactload.flow` and the tests with
`python3 -m unittest discover -s tests -t .`.

## How a run works

1. `intake.read_rows` reads the input.
2. `rules.sort_rows` sorts the records into good rows and rejected rows.
3. Rejected rows are handed to the quarantine hook, which returns how many it set aside.
4. `rules.enforce_limit` is the strict-validation gate. With `strict_validation = true`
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

`holding.hold(rejected, path) -> int` is documented but still raises
`NotImplementedError`. Contract:

- it writes every rejected row to the CSV file `path` (`rejects.csv` in the project
  root, from `rejects_path` in `config.toml`), replacing any previous file, so two runs
  give the same file;
- columns: `line`, `errors`, then the input columns (`contact_id, full_name, email, age, country`); `errors` joins the
  problems with `"; "`; the other values are the stripped input values;
- rows are written in input order, after one header row;
- it returns the number of rows it set aside.

Until it exists the pipeline treats every rejected row as unhandled.
