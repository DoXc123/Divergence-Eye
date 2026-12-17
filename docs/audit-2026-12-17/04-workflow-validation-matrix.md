# 04 · Workflow validation matrix

**Subject:** Divergence-Eye at `4f476d1` · 17 December 2026

Status legend:

- **Validated (offline)** — exercised end to end without a model, and reproduced in this audit.
- **Validated (scripted native)** — exercised through a real client binary with scripted tool order/model decisions.
- **Partial** — implemented and unit/integration tested, but at least one link (live client, human, independent party) is unobserved.
- **Unvalidated** — implemented or documented but not exercised.
- **Unavailable** — the capability does not exist for that client.
- **Blocked** — cannot proceed without external authorization/party.
- **Failing (probe)** — a reproduced probe shows the workflow can reach a wrong result today.

All rows assume a trusted local operator and a trusted checkout. "Tests" names the suite that covers the row;
the full suite is 1,364 passing tests (1 skip) under an isolated `TMPDIR`.

## Core evidence and demo

| ID | Workflow | Entry point | Automated evidence | Independent/live evidence | Status | Gap |
|---|---|---|---|---|---|---|
| W01 | Inspect saved evidence in the offline viewer | `viewer/cockpit.html` | viewer JS syntax checks; `test_cockpit` | Manually opened in this audit | **Validated (offline)** | Browser visual checks need Playwright (CI only) |
| W02 | Verify published replay | `sh bin/eye verify` | command itself | Ran in this audit: pass | **Validated (offline)** | Saved evidence only |
| W03 | Run the sample audit | `sh bin/eye audit --example --no-open` | command itself | Ran in this audit: exit 0, viewer link | **Validated (offline)** | Two sample checks are synthetic |
| W04 | Rescore research results | `tools.handoff_trial`, `recheck_trial`, `drift_probe`, `rollover`, `mission_replay`, `score_long_watch --check`, `demo_data --check`, `mission_stress --check` | replay tools | All ran in this audit and matched published tables | **Validated (offline)** | Cannot re-authenticate model, clock, provider or authorship |

## Onboarding and session lifecycle

| ID | Workflow | Entry point | Automated evidence | Independent/live evidence | Status | Gap |
|---|---|---|---|---|---|---|
| W05 | First-run cockpit: pick project, client, task, check, start | `eye cockpit` / `eye start` | `test_project_app`, `test_cockpit`; CI `check_process_board.cjs` | No live client session observed since the receipt changes (repo `STATE.md`) | **Partial** | Browser test needs Playwright; the stock process-board test fails at a 390 px viewport (P-19); real first-run with a coding client unobserved |
| W06 | Resume an approved plan and saved session | `eye start` on an existing project | `test_project_app`, `test_planner_revision` | Ledgerline/Tally pilots used temporary checkouts | **Partial** | No resume on an independent user project |
| W07 | Stop / close a session cleanly | `eye stop`, cockpit Close | `test_project_app`, shutdown tests | Launcher smoke test in the prior audit | **Partial** | Re-verify after recent changes |

## Capture and attribution

| ID | Workflow | Entry point | Automated evidence | Independent/live evidence | Status | Gap |
|---|---|---|---|---|---|---|
| W08 | Capture a Claude Code session | plugin hooks | `test_claude_watch`, `test_capture_long` | Ledgerline native pilot; packaged-plugin long-watch check | **Validated (scripted native)** | Shell edits and missing hooks escape |
| W09 | Capture a Codex session | Codex hooks | `test_project_clients`, capture tests | Tally native pilot | **Partial** | `apply_patch`/shell writes are not classified as completed writes |
| W10 | Capture an OpenCode session | launcher writes `.opencode/plugins` | plugin JS; capture tests | No independent live run found | **Partial** | Subagents not linked to the parent; one-shot sessions may miss `Stop` |
| W11 | Attribute a completed write to a hook (Claude Code) | supervisor scan | `test_project_app`, `test_handoff` | Ledgerline pilot | **Partial** | 2.5 s pairing window; multi-agent edits merge; cross-session handoff can go to the wrong stopper (P-05) |
| W12 | Attribute a write for Codex | supervisor scan | tests | none | **Unvalidated** | Not in `WRITES` |
| W13 | Attribute a write for OpenCode | supervisor scan | tests | none | **Partial** | `write`/`edit` names covered; no live evidence |
| W14 | Record a capture gap | capture | tests | none | **Partial** | Gap is recorded but not reconciled with what was lost |

## Review and decision

| ID | Workflow | Entry point | Automated evidence | Independent/live evidence | Status | Gap |
|---|---|---|---|---|---|---|
| W15 | Background Savant review of a handoff | supervisor + `eye review` | `test_review_evidence`, `test_handoff_audit` | Saved research evidence; paid calls not rerun | **Partial** | No new live run; routine packet is 32k |
| W16 | Live two-stage review (precompute + fast edit check) | `--live-review` | `test_live`, field tests | Field loop (scripted) | **Partial** | Fast path measured in scripted harness only |
| W17 | Native advisory delivery (Claude Code) | `--steer` + hook | `test_claude_steering` | One native correction (Ledgerline, 17.09 s); field 11/12 timely ack | **Validated (scripted native)** | Acknowledgement is a model echo; human action unmeasured |
| W18 | Native advisory delivery (OpenCode) | plugin `delivery: "steer"` | plugin JS only | none | **Unvalidated** | Launcher rejects `--steer` for OpenCode |
| W19 | Native advisory delivery (Codex) | n/a | n/a | n/a | **Unavailable** | No advisory capability |
| W20 | Handoff capture and job persistence | supervisor | `test_project_app`, `test_handoff` | Prior audit fixed lost final handoff | **Partial** | Crash window between cursor and enqueue (DE-AUD-009) |
| W21 | Independent check and receipt | `mission check`, auto-check | `test_checks`, `test_mission*` | Ledgerline/Tally pilots | **Validated (offline)** + native pilots | Declared inputs only; weak tests can pass |
| W22 | Acceptance record and freshness | cockpit | `test_project_acceptance` | None with a real owner | **Failing (probe)** | P-03: reports `current` with no coverage for a changed path across scan lag; usability unobserved |
| W23 | Repair request → delivery → acknowledgement → check → resolution | cockpit/CLI | `test_repair`, `test_archive` | Field advisory corrections (scripted) | **Failing (probe)** | P-01/P-02: resolves with zero checks or after a stale check; acknowledgement ≠ action |
| W24 | Owner adopts an amendment / drafts a replan / defers / disputes | cockpit | `test_amendment`, `test_planner_revision` | Mission v1 build extract | **Partial** | No two competing proposals with a real owner |
| W25 | Archive and reopen a finding with its original rule | cockpit | `test_archive` | none | **Partial** | No long-run archive volume test |

## Parallel work and recovery

| ID | Workflow | Entry point | Automated evidence | Independent/live evidence | Status | Gap |
|---|---|---|---|---|---|---|
| W26 | Parallel leases, overlap refusal, joint group review | `project_assignments` | `test_project_assignments` | none | **Partial** | P-11: a three-member group completes with zero inbound reviews; no concurrent free agents |
| W27 | Worktree coordinator and replacement lead | cockpit/CLI | tests | Field trial 2/2 (scripted) | **Partial** | No 4–16 worker stress; no stale-work rate |
| W28 | Restart during work without duplicate acceptance | mission/leases | `test_project_app`, `test_assignments` | Field restart tests | **Partial** | Crash-injection at the supervisor cursor not covered |
| W29 | Rollover / resume after many events | `mission checkpoint/resume` | `test_rollover` | 40k-report continuity replay (offline) | **Validated (offline)** | No model comprehension test |

## Operations, release and human factors

| ID | Workflow | Entry point | Automated evidence | Independent/live evidence | Status | Gap |
|---|---|---|---|---|---|---|
| W30 | Measurement collection | `--measure`, `eye measure` | `test_measure` (via project tests) | Native pilots recorded measurements | **Partial** | No aggregation across sessions; P-17 disputes several saved-evidence selections |
| W31 | Build a release ZIP | `tools.release` → `dist/divergent-eye.zip` | release tool | ZIP present locally, ignored by Git | **Partial** | No package metadata/version; ZIP can go stale |
| W32 | Install without the checkout | ZIP extraction | `sh bin/eye` path | README instructs it | **Partial** | Client plugins still need the checkout path |
| W33 | Five-person usability exercise | `field_loop observe` protocol | none | 0/5 participants observed | **Unvalidated** | Needs humans |
| W34 | Independent isolation review | `field_loop review` | trusted probe | Review pending | **Blocked** | Needs an independent reviewer |
| W35 | 48-hour campaign / field loop | services + `field_loop` | `test_field_loop` | Campaign stopped at 202 attempts; field loop at 462 calls, 11/12 timely | **Partial (in progress)** | Run ends 2026-12-18T04:37Z; results still moving; burst capacity degrades at 32 workers (39/64 timely) |

## Reading the matrix

- **Most rows are Partial**: implemented and tested, but missing a live client, human or independent party. Only W01–W04, W21 (offline) and W29 are fully validated offline; W08 and W17 are validated only in scripted native runs; W12, W18 and W33 are unvalidated; W19 is unavailable; W34 is blocked; W22 and W23 fail under probe.
- **The weakest chain is W15 → W17 → W21 → W22 → W23**: review is produced, a warning is delivered in a scripted harness, a check is independent, an owner accepts, and a repair closes. No single experiment joins all of these with real actors, and the last two links currently have reproduced closure bugs.
- **A green unit suite is not enough.** The process board test, repair, acceptance, scope and mutual-review probes all expose behavior the 1,364-test suite does not. Adopt the probes as regression tests.
- **The cross-client claim is a capture claim.** Steering is Claude Code only; Codex write attribution and OpenCode advisory reachability are the concrete gaps.
- **Any claim of prevention or improved final quality should be deferred until W17/W23/W33/W35 are validated with independent scoring.**
