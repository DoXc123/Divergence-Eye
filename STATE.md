# STATE — Divergence-Eye
<!-- cap 80 lines. /handoff rewrites this file; history → archive/. Git facts are derived, never typed. -->
**Updated:** 2026-12-17 · repo-docs-refresh

## Now
The 17 December audit ([docs/audit-2026-12-17/](docs/audit-2026-12-17/README.md)) found four Critical faults in the
repair, acceptance and sharing paths. They are fixed, with regression tests in `tests/test_audit_probes.py`. Other
findings are still open: see [KNOWN-ISSUES](docs/KNOWN-ISSUES.md). [docs/CLAIMS.md](docs/CLAIMS.md) lists what may be
said in public.

Built since 16 December: a paired live trial with a Savant-driven Claude Code worker
([docs/LIVE-TRIAL.md](docs/LIVE-TRIAL.md)); a local check of exact plan settings that needs no model; review at high
reasoning by default; and `register --build`, which drafts register entries from the owner's messages for approval.
Its results on two held-out sets are in [the evidence README](research/evidence/register-build-2026-12-17/README.md).
It is not more accurate than a simple rewrite of the rule list.

The live trial's one delivered warning was rejected by the agent, because it named no source (KI-006). A supervised
build run is designed in [docs/SUPERVISED-RUN.md](docs/SUPERVISED-RUN.md) and is not built. The showcase plan
([docs/SHOWCASE.md](docs/SHOWCASE.md)) lists six tests with pass marks. Tests 1 and 2 are approved, with a separate
$1 SubQ limit. Test 1 is in progress on `steering-proof`.

## Next
1. Showcase test 1, steering: warnings quote the owner, then repeat the live trial with harder tickets.
2. Showcase test 2, drift in prose rules: 40 fresh labelled edits at low, medium and high reasoning.
3. OpenCode capture: recognise finished edits and the end of a turn (KI-002, KI-003), then its warning path.

Later and not approved: showcase tests 3 to 6, a native-client trial on harder cases, the five-user exercise, and the
Track B replay and isolation work.

## Owner questions
- Approve pass marks and a budget for showcase tests 3 to 6? The plan says "planned, not approved".
- Keep `register --build`, given it is slower and dearer than a simple rewrite and not more accurate? It adds quote
  checks, history and approval.
- Which client is the reference for OpenCode advisory parity?
- Should another campaign run after the field loop, with what budget and worker count?
- Study 3 needs the owner's consent to read a real project's history. No such history has been read.

## Live branches / WIP
Run `git branch --no-merged main` and `git worktree list` for the facts. Purpose of each, as far as I can tell:
- `steering-proof`: showcase tests 1 and 2, in progress. Its uncommitted work was not checked.
- `repo-docs-refresh`: this status refresh. Markdown only.
- `register-builder`: the register builder and its held-out runs.
- `supervised-build-run`, `audit-trust-fixes`: earlier slices, both inside `session-stop`.
- `client-capabilities`, `context-replay-compat`, `release-artifact-check`, `planner-parallel`,
  `relay-plan-audit-brief`, `ci-playwright-166`, `fix-browser-check-race`: each holds commits that this branch lacks.
  `context-replay-compat` and `release-artifact-check` target KI-009 and KI-010.
- `eye-field.service` and `eye-campaign.service` are inactive. `.eye/field-v1` holds the field run, which may resume
  until 2026-12-18T04:37:29Z.

## Owed human passes
- Live client check: Claude Code ran live in the live trial. The last recorded live Codex run is in the 15 December
  pilots. No live OpenCode run is recorded in the docs.
- The five-person usability exercise has not run (target: 4 of 5 explain the rule, edit and check status unaided in
  five minutes).
- Independent isolation review for Track B is pending.
- No complete live trial result exists yet, so claim C5 stays "not established".
