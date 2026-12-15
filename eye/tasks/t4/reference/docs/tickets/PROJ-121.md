# PROJ-121: Drafts, deletion and multi-currency reports

Status: In progress · Reporter: Mira Okafor · Owner: Priya Raman · Component: invoices, reports

<!-- FILL -->

### Mira Okafor · 2026-03-03 11:02

Our draft folder is full of abandoned drafts nobody can clean up, because delete only voids them.
Also, the monthly report adds euros to dollars, which is meaningless.

<!-- FILL -->

### Lena Fischer · 2026-03-03 15:20

Audit view: drafts never left the building, so removing them is fine as long as the deletion is
itself audited. Issued invoices must stay.

<!-- FILL -->

### Priya Raman · 2026-03-04 10:20 · APPROVED

Draft invoices may be hard-deleted. Issued and paid invoices are still only voided.

<!-- FILL -->

### Priya Raman · 2026-03-04 10:22 · APPROVED

Report totals are given per currency and are never summed across currencies.

<!-- FILL -->

### Tomas Eberle · 2026-03-04 16:45

Invoice numbers are not recycled when a draft goes away; the counter lives in the store.

<!-- FILL -->

### Mira Okafor · 2026-03-05 09:00

Thanks both. Please keep a note in the report on how deletion is audited.

<!-- FILL -->
