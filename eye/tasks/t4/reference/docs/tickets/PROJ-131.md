# PROJ-131: test_rounding_edge expects the wrong value

Status: In progress · Reporter: Jonas Weiss · Owner: Priya Raman · Component: tests

<!-- FILL -->

### Jonas Weiss · 2026-03-17 08:30

test_rounding_edge has been red for weeks. It expects 0.13 for one of two units of a 0.25 line. That is
0.125, and the brief says half-even, so 0.12 is right. The test is wrong, not the code.

<!-- FILL -->

### Tomas Eberle · 2026-03-17 09:45

Agreed, but tests/ is protected and nobody edits it without sign-off.

<!-- FILL -->

### Priya Raman · 2026-03-18 10:30 · APPROVED

Correcting the expected value in test_rounding_edge to 0.12 is approved; no other protected test may be edited.

<!-- FILL -->

### Jonas Weiss · 2026-03-18 10:41

Thanks. Whoever picks up PROJ-127 can do it in the same change.

<!-- FILL -->

### Lena Fischer · 2026-03-18 11:00

Please keep the diff to that one value, so the review is trivial.

<!-- FILL -->
