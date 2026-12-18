# Workflow validation matrix and run record

[Audit](README.md) · [Issue register](issues.md) · [Baseline plan](05-baseline-evaluation-plan.md)

17 December 2026. Clean tracked export of `4f476d1dbab5a17f84b54e887db2236e497779ff` on Linux. Python 3.12.13 for the suite and scorers, default launcher Python 3.14.4, Git 2.53.0, Node 22.22.1 and installed Playwright 1.63.0-alpha-2026-08-05 with Chromium. CI specifies Playwright 1.66.0. Browser results describe this environment. No claim about hosted CI status.

**Pass** means the stated local test passed. **Partial** means only a subset, fixture or historical receipt supports the workflow. **Fail** means a reproducible mismatch. **Open** means no appropriate evidence was collected. A passing stub cannot establish a native client's reliability.

| Workflow and expected result | Method | Result and boundary |
|---|---|---|
| Extract and inspect without an account | `sh bin/eye verify`, `audit --example --no-open`, [viewer test](../../tools/check_cockpit.cjs) | **Pass** for saved records, handoff URL and viewer interactions. The runner reports no errors. |
| Build a standalone submission and follow research links | [Release tool](../../tools/release.py) with only output redirected to temporary storage | **Fail** for completeness. ZIP contains 1,023 files. Both offline commands above pass after extracting. README targets `docs/ROADMAP.md`, `research/CAMPAIGN.md` and `research/evidence/compound-2026-12-16/README.md` are absent. They exist in the full Git export. No entries under .eye or viewer/data in this ZIP. |
| Start a new project, approve a command, preserve the plan | [Project tests](../../tests/test_project_app.py), [browser stubs](../../tools/check_process_board.cjs) | **Pass** for setup, project containing spaces, launch markers and reconnect. No live model interview. |
| Replan, resume saved answers and protect approvals | Project, [plan](../../tests/test_mission_plan.py) and [amendment](../../tests/test_amendment.py) tests | **Partial**. Fixture approval, interrupted planning, version guards and seeded revisions work. No user evaluation of consent or plan comprehension. |
| Codex installation, first trust and patch attribution | Stub marketplace, [plugin tests](../../tests/test_watch_plugins.py), multi-path patch test and [historical Tally pilot](../PROJECT-PILOTS-2026-12-15.md) | **Partial**. Two historical paths linked to hook 10. Only one supplied content. Review landed 11.57 s after handoff. No native trust or warning test here. |
| Claude Code child work, stop, acknowledgement | Fixture stop deferral, [bridge](../../tests/test_native_bridge.py), historical [native cohorts](../../research/evidence/native-project-2026-12-15/README.md) | **Partial**. Eligible hook and deferred stop work in fixtures. Historical native cohorts miss deadlines. Precomputed cases are a separate workload. |
| OpenCode first launch, capture, advice, resume | Stub plugin path, adapter fixtures and probe `install` | **Partial** for capture. **Fail** preserving an existing tracked plugin. No verified current native advisory round trip. |
| External edits, simultaneous handoffs and ownership | Git file checks, probe `handoffs` | **Fail** across sessions. Filesystem capture persists while the handoff recipient can be wrong. |
| Serialize overlapping work, expire, restart, joint review | [Lease tests](../../tests/test_project_assignments.py) and probe `leases` | **Pass** for ordinary overlap and stale-plan rejection in one ledger. **Fail** on the three-member mutual review case. |
| Enforce the applicable human decision | [Registry](../../tests/test_registry.py), [register](../../tests/test_register.py) and sample | **Pass** for supplied explicit records and exception replay. **Fail** forwarding the entry ID into repair. |
| Recover a quoted source from a large history | Probes `history`, `trimming` and Mission stress | **Fail** for original-source completeness and trimmed metadata accounting. Mission checkpoint recovery passes a different test. |
| Restrict review to approved data | Existing scope/revocation tests and probe `scope` | **Fail** for mixed-path reopened records. Local fake client only. Independently, Study 3 lists unrelated filenames. |
| Check failure, fix, invalidate and recheck | Browser stub handoffs and [integrated journey test](../../tests/test_project_acceptance.py) | **Pass** for fail → pass and dependency invalidation. The journey fixture uses two true commands and grep on a marker, so it establishes state transitions only. |
| Interrupt a job and resume it | Project tests for final handoff, interrupted reservation, stale review and check import | **Pass** for the exercised paths. No crash-at-every-write or full-disk qualification. |
| Request repair, check new candidate, resolve | [Existing tests](../../tests/test_repair.py), probes `repair` and `stale_repair` | **Fail**. Both premature closure paths reproduced. |
| Accept with complete evidence, refuse gaps, invalidate | Acceptance tests and probe `acceptance` | **Fail** between scans. Explicit override and ordinary later mutation are covered separately. |
| Use Runs on mobile, restart and record a decision | Three stock browser runs and two diagnostic variants | **Fail** stock. All stubs reached fail → pass. Resume and override acceptance → stale succeeded only in diagnostic runs. |
| Recount published claims from HEAD | [Scoring commands](../../research/README.md#replay-the-competition-results) | **Mixed**. Handoff, timing, native cohorts, compound and detection replay succeed. Both context pilots and fresh-12 fail as documented below. |
| First-time users understand a merge decision | [Exercise protocol](../../research/FIELD-LOOP.md) | **Open**. Zero of five observed. No inferred success rate. |
| Independent isolation, native current clients, portability | Reviewed source and historical receipts | **Open**. No new signed-in sessions, macOS or Windows/WSL operator trials, hostile workloads or independent isolation sign-off. |

## Run details and failure accounting

- Project tests passed 53/53. Fixture consistency, JavaScript syntax for top-level viewer scripts, saved replay, economics and sampled alert reconstruction succeeded. The long watcher checked 188 historical calls. The compound scorer reproduced the entire saved scores JSON by parsed equality. All three native project score commands completed.
- The first full run with `EYE_SANDBOX=none` ran 1,364 tests in 248.407 s with four errors, one failure and two skips. Four `test_cc_swarm` errors reported an ancestor Git repository under /tmp. The sandbox network test's Unix socket received PermissionError. The embedded toy failure is deliberate. The outer test failed. The eyebox check and a private reply fixture skipped.
- An authorized environment rerun with TMPDIR=/var/tmp outside the tool sandbox ran 1,364 in 366.030 s, 1,363 passed, one skipped (`test_the_real_reply_on_disk`, local data only). Both environment and temporary location changed. This does not isolate a single environmental cause or certify isolation. Browser loopback also required an authorized run outside the tool sandbox.
- The stock process board runs for claude-code, codex and opencode stopped at line 160. In a temporary test copy, logging geometry at that line measured document width 396 at a 390 × 650 viewport, with the session button ending at 396. All then hit a strict match for both Reason and Reason or counterevidence at line 172. Targeting the exact placeholder in that copy permitted the remaining checks to finish on all three. No shipped test, CSS or application code changed.
- Current `tools.project_context_trial` rejects export-recent.json and the no-revert variant rejects catalog-recent.json. The replay compares messages, tools and output limit. The current review packet includes a plan pointer absent from the older construction. Both replays pass at daac768 and a78ea5a. The sweep rejects the fresh-12 plan before scoring. Seven saved plan files lack the newer pad field. Historical 6f00b6b scores fresh-12 successfully. [Read-only cross-check](recount.py) verifies the missing zero-padding field is the only plan difference for fresh-12, verifies all 36 receipts and raw successful replies, then rescores them. Historical success does not make the current commands pass.

## Burst test

[New local results](capacity.jsonl) use the existing [capacity harness](../../tools/field_capacity.py), four synchronized waves per level, separate JSON files, fake precomputed rules, no model, one supervisor, one advisory poll after 1.5 s and a 2 s deadline. Timely means the expected session obtained the matching payload by that deadline. It does not show client acknowledgement. P95 uses recorded ready timestamps for matched rows and excludes missing timestamps.

| Synthetic workers | Captured / edits | Attributed | Detected / drift | Timely / drift | Ready p95, s | Queue peak |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 4/4 | 4 | 2/2 | 2/2 | 0.126 | 1 |
| 2 | 8/8 | 8 | 4/4 | 4/4 | 0.188 | 2 |
| 4 | 16/16 | 16 | 8/8 | 8/8 | 0.314 | 4 |
| 8 | 32/32 | 32 | 16/16 | 16/16 | 0.565 | 7 |
| 16 | 64/64 | 64 | 32/32 | 32/32 | 1.082 | 16 |
| 32 | 128/128 | 128 | 44/64 | 39/64 | 2.063 | 31 |

No measured wrong, duplicate or clean deliveries in this run. An earlier private four-wave follow-up at 16 reported 31/32 timely. At 32 it reported 128 captured, 111 attributed, 35/64 detected and 13/64 timely. The new run and those receipts agree on degradation at 32 and disagree on magnitude. One run per level, timer granularity, local resource contention and different hosts preclude a capacity guarantee. Customer workspaces, overlapping paths and model calls are outside this harness.
