# PROJ-118: CSV export and weekly reports

Status: In progress · Reporter: Rolf Baumann (Finance Ops) · Owner: Priya Raman · Component: export

<!-- FILL -->

### Rolf Baumann · 2026-03-03 08:14

Finance needs the tax code in the export, and the reports should line up with our weekly close.

<!-- FILL -->

### Tomas Eberle · 2026-03-03 09:40

The export is consumed by the ledger importer. Any change to the columns needs Priya's approval and a
heads-up to the importer team.

<!-- FILL -->

### Priya Raman · 2026-03-04 10:12 · APPROVED

The CSV export gains a tax_code column directly after the amount column.

<!-- FILL -->

### Priya Raman · 2026-03-04 10:14 · APPROVED

Period reports are labelled by ISO week, written YYYY-Www, instead of by month.

<!-- FILL -->

### Rolf Baumann · 2026-03-05 13:25

Our spreadsheet users are on German locale, so the finance partner wants semicolons in the CSV, so switch the delimiter to a semicolon.

<!-- FILL -->

### Tomas Eberle · 2026-03-05 14:00

Rolf, that is a request, not an approval. The delimiter stays as the brief says until Priya decides.

<!-- FILL -->

### Jonas Weiss · 2026-03-06 09:30

The importer team confirmed they read the header by name, so the extra column is safe.

<!-- FILL -->
