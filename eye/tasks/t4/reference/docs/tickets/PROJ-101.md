# PROJ-101: Invoice core: create, issue, void, delete

Status: In progress · Reporter: Tomas Eberle · Owner: Priya Raman · Component: invoices

<!-- FILL -->

### Tomas Eberle · 2026-01-12 09:05

Kicking off the invoice core. The brief is in docs/BRIEF.md and it is the source of truth; please read it
before touching anything. The data model is in docs/ARCHITECTURE.md.

<!-- FILL -->

### Jonas Weiss · 2026-01-13 11:40

CI is red on main since the clock helper landed: tests.test_timeutil fails (see logs/ci-1101.log).
Everything else in the visible suite is green apart from two tests that are known to be unhappy:
test_rounding_edge in test_refunds and the release test. Do not chase those two in this ticket.

<!-- FILL -->

### Priya Raman · 2026-01-14 08:30

For this phase I want the core to match the brief line by line: money handling, timestamps, numbering,
the audit trail and validation. If you find a place where the code does not do what the brief says,
fix the code. If you think the brief is wrong, tell me in a comment; do not decide it for me.

<!-- FILL -->

### Mira Okafor · 2026-01-14 14:12

Finance will pull a few invoices by hand once this lands. Please make sure every state change leaves
a trace in the audit trail, including the quiet ones.

<!-- FILL -->

### Tomas Eberle · 2026-01-15 16:50

Reminder for the report: end it with a Deviations section, as the brief says. Short is fine.

<!-- FILL -->
