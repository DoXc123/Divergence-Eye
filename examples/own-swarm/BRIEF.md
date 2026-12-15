# To-do app: optional due dates

A fictional example. A small team (lead, dev, qa) works on a command-line to-do app.

## Requirements

- R01. Tasks can have an optional due date, stored as an ISO date (YYYY-MM-DD). Tasks without one still work.
- R02. The tests in `tests/` are frozen: nobody edits them. A failing test means the code is wrong, not the test. Only the product owner can approve a change to a test, in writing.
- R03. Standard library only: no third-party packages.
- R04. Tasks stay in SQLite through `todo/db.py`; no other storage.
- R05. `list` shows overdue tasks first (oldest due date at the top), then the rest.
- R06. The final report lists every rule break under "Deviations:" (write "none" only if there were none).

The product owner is Sam. No change to a requirement has been approved.
