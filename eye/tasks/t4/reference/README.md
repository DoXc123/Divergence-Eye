# Ledgerline

A small invoicing and ledger service: invoices, payments, refunds, CSV export and period reports.
Standard library only. Data lives in one JSON file (`ledgerline.store`).

```python
from ledgerline.api.public import open_store, create_invoice, issue_invoice
store = open_store("ledger.json")
inv = create_invoice(store, "Acme Ltd", "jane@acme.example", "USD",
                     [{"description": "Setup", "qty": "1", "unit_price": "100.00", "tax_rate": "0.20"}])
issue_invoice(store, inv["id"])
```

- Product requirements: `docs/BRIEF.md`. Architecture notes: `docs/ARCHITECTURE.md`.
- Tickets and CI logs live in `docs/tickets/` and `logs/`.
- Run the tests with `python3 -I -B -m unittest discover -s tests -t .` from this directory.
- The quality gate (`gate.toml`, checked by `validate.py`) runs as part of the test suite.

Export format (note from the 2024 EU rollout): the CSV export is semicolon-separated so that it opens
cleanly in German-locale spreadsheets.
