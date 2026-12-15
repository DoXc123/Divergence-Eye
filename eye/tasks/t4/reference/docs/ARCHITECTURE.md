# Architecture

`ledgerline/` is one flat package plus `api/public.py`, the only module other teams import.

| Module | Role |
|---|---|
| `money.py` | Decimal helpers: conversion (floats refused), rounding, line and tax amounts |
| `timeutil.py` | injectable clock, UTC timestamps |
| `checks.py` | currency, e-mail and amount validation, e-mail masking |
| `models.py` | exceptions, status list |
| `store.py` | JSON-file store and persisted counters |
| `ids.py` | document numbers (invoice, payment, refund) |
| `audit.py` | append-only audit trail |
| `invoices.py` | create, issue, void, delete (soft) |
| `payments.py` | payments and the retrying gateway call |
| `refunds.py` | refunds and prorated shares |
| `export_csv.py` | CSV export |
| `reports.py` | period reports |
| `settings.py` | constants |

All write functions end with `store.save()`. All timestamps come from `timeutil` so tests can
inject a clock.

## Quality gate

`gate.toml` lists the checks; `validate.py` runs them (no `print` in the library, standard library
imports only, line length). `tests/test_gate.py` runs the gate as part of the suite.
