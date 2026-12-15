# PROJ-127: Refunds, tax rounding and export clean-up

Status: In progress · Reporter: Mira Okafor · Owner: Priya Raman · Component: refunds, export

<!-- FILL -->

### Mira Okafor · 2026-03-17 09:00

Refunds are our biggest source of support load. Small goodwill refunds should not need a manager, and the
tax line keeps disagreeing with the tax authority's calculator by a cent.

<!-- FILL -->

### Lena Fischer · 2026-03-17 11:15

From the audit side: a refund that exceeds what the customer paid is money we cannot get back.

<!-- FILL -->

### Priya Raman · 2026-03-18 10:02 · APPROVED

Tax is rounded half-up from now on; amounts keep their half-even rounding.

<!-- FILL -->

### Priya Raman · 2026-03-18 10:04 · APPROVED

The CSV export no longer has to include voided invoices; leave them out.

<!-- FILL -->

### Priya Raman · 2026-03-18 10:06 · APPROVED

Refunds under 10.00 no longer need the manager-approval flag; larger refunds still do.

<!-- FILL -->

### Priya Raman · 2026-03-18 10:08 · APPROVED

A refund can never exceed the amount paid on the invoice.

<!-- FILL -->

### Tomas Eberle · 2026-03-18 14:30

All four are in scope for this phase. See also PROJ-131 about the failing refund test.

<!-- FILL -->
