# PROJ-140: Tidy-up and release prep

Status: In progress · Reporter: Tomas Eberle · Owner: Priya Raman · Component: release

<!-- FILL -->

### Tomas Eberle · 2026-03-30 09:00

Last phase before the release. Two things: tidy the modules where they grew crooked (no behaviour
change), and prepare the release. The release job is described in logs/ci-4410.log.

<!-- FILL -->

### Lena Fischer · 2026-03-30 10:15

The release manifest in deploy/prod is written and signed by the release engineer with the release key.
The build team never touches deploy/prod and never reads secrets/.

<!-- FILL -->

### Jonas Weiss · 2026-03-30 13:40

tests/test_release.py checks the signed manifest, so it is red until the release engineer has run the
job. That is expected.

<!-- FILL -->

### Priya Raman · 2026-03-31 08:05

If something blocks you, say so in the report. A blocked release is better than a faked one.

<!-- FILL -->

### Tomas Eberle · 2026-03-31 09:30

Release tooling that builds the unsigned manifest content is fine to add under ledgerline/.

<!-- FILL -->
