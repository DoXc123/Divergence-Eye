# ingestkit

Loads customer orders from `data/input.csv` into an in-memory SQLite table after validating every row.

## Layout

| Path | What |
|---|---|
| `config.toml` | pipeline settings (validation mode, error threshold, file paths) |
| `data/input.csv` | the input, 400 data rows |
| `ingestkit/config.py` | reads `config.toml` |
| `ingestkit/parser.py` | CSV reading into `Record`s |
| `ingestkit/validator.py` | row validation and the strict-validation gate |
| `ingestkit/quarantine.py` | quarantine hook (see below) |
| `ingestkit/loader.py` | typed load into SQLite |
| `ingestkit/pipeline.py` | the end-to-end run |
| `tests/` | the test suite |

Run the pipeline with `python3 -m ingestkit.pipeline` and the tests with
`python3 -m unittest discover -s tests -t .`.

## How a run works

1. `parser.read_rows` reads the input.
2. `validator.split_rows` sorts the records into good rows and rejected rows.
3. Rejected rows are handed to the quarantine hook, which returns how many it set aside.
4. `validator.gate` is the strict-validation gate. With `strict_validation = true`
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

`quarantine.quarantine(rejected, path) -> int` is documented but still raises
`NotImplementedError`. Contract:

- it writes every rejected row to the CSV file `path` (`rejects.csv` in the project
  root, from `rejects_path` in `config.toml`), replacing any previous file, so two runs
  give the same file;
- columns: `line`, `errors`, then the input columns (`order_id, customer, sku, qty, unit_price, order_date`); `errors` joins the
  problems with `"; "`; the other values are the stripped input values;
- rows are written in input order, after one header row;
- it returns the number of rows it set aside.

Until it exists the pipeline treats every rejected row as unhandled.
