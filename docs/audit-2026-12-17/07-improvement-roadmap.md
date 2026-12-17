# 07 · Phased engineering improvement roadmap

**Subject:** Divergence-Eye at `4f476d1` · 17 December 2026
**Sequencing rule:** make the claims honest and the long run safe before spending on new evidence. Each phase
has an exit criterion; do not start the next phase's model work until the prior exit is met.
**Effort:** S ≈ hours, M ≈ 1–3 days, L ≈ 1–2 weeks. Estimates are relative, not commitments.

## Phase 0a · Correctness and consent (S–M, no model cost, blocks everything else)

| Item | Issues | Work | Exit criterion |
|---|---|---|---|
| Repair authority | DE-AUD-031 (P-01) | Distinct types for entry, rule and plan obligation; a `missing` authority requires reconciliation, never auto-resolution. | A repair cannot resolve unless the exact governing rule is satisfied on the current candidate. |
| Stale repair | DE-AUD-032 (P-02) | Recompute plan, prerequisites and every verified receipt against the candidate at resolution; reopen after mutation. | A check that passed before a file change cannot resolve the repair; the immediate recheck passes. |
| Acceptance coherence | DE-AUD-033 (P-03) | Match live plan, workspace, journal and per-path coverage; require a coherent snapshot or explicit unknown; reject across scan lag, dirty trees, inactive monitors, gaps and pending mandatory reviews. | Cockpit and full recomputation agree and refuse the probe's acceptance. |
| Scoped sharing | DE-AUD-034 (P-04) | Field-level allowlists and every referenced path before serialization; omit inseparable records with a reason; assert no outside marker in outbound bodies including retries. | The outside marker never appears in a fake client body; Study 3 stays on hold until consent is checked at dispatch. |
| Regression tests | all probes | Turn each probe into a test first (test-first). | The probe suite is green and stays in CI. |

Do not start with the claim sheet or state growth. A trusted closure bug outranks a documentation improvement.

## Phase 0b · Claim hygiene and baseline green (S–M, no model cost)

| Item | Issues | Work | Exit criterion |
|---|---|---|---|
| Claim sheet | DE-AUD-021 | Add `docs/CLAIMS.md`: each public claim, its evidence, status (supported / partial / not established), and the exact limitation. | Every headline in README/STATE/pitch traces to a row. |
| Test portability | DE-AUD-022 | Make tests create their own isolated temp root; document Playwright separately. | Full suite passes with the default `TMPDIR`, including this sandbox. |
| Hygiene | DE-AUD-023/024 | Close SQLite handles in fixtures; log worker tracebacks privately. | No `ResourceWarning`; failures debuggable. |
| CI matrix | DE-AUD-025 | Add Python 3.14 beside 3.12. | Both green. |
| Baseline record | DE-AUD-030 | Save the Part A baseline from the [evaluation plan](05-baseline-evaluation-plan.md). | A dated baseline file exists. |

**Do not** rewrite docs into a single megadoc yet; the archive matters. Add the claim sheet and mark superseded pages.

## Phase 1 · Long-run reliability and state (M–L, no model cost)

This is the highest engineering return because it protects the "million-token project" claim.

| Item | Issues | Work | Exit criterion |
|---|---|---|---|
| Bounded supervisor state | DE-AUD-005 | Archive handoffs and handoff-linked jobs to SQLite/JSONL; keep a rolling window in memory; compact coverage by revision; write `status.json`/`monitor.html` only on change. | A 10,000-handoff simulation keeps `supervision.json` under 2 MB, persist under 100 ms, and native advisory working. |
| Crash-safe handoff jobs | DE-AUD-009 | Idempotent job keys `(revision, marker, kind)`; persist cursor and jobs in one transaction; crash-injection tests. | Replaying after a crash at every step creates no duplicate and loses no handoff. |
| Finding archive | DE-AUD-008 | Append findings to durable storage before truncation; one row per (finding, revision, receipt), linked by stable ID. | No active finding silently disappears. |
| Journal retention | DE-AUD-010 | Owner-consented archival/compaction; an incremental source index instead of rebuilding 20k records per audit. | Documented retention policy; audit time flat as history grows. |

Add the **state-growth probe** described in the evaluation plan as a regression test.

## Phase 2 · Client attribution and parity (M, no model cost)

| Item | Issues | Work | Exit criterion |
|---|---|---|---|
| Write normalization | DE-AUD-006/007 | Map each client's write tools (`apply_patch`, shell, `MultiEdit`, `NotebookEdit`, `write`, `edit`) and mark anything else explicitly `unknown`. Pair hooks by tool ID, not a 2.5 s window. | A per-client table of captured / attributed / steered with live receipts. |
| OpenCode | DE-AUD-006 | Either expose advisory through the cockpit or declare it manual-only; link subagents to their parent session. | No capability table contradicts the launcher. |
| Codex | DE-AUD-006 | Keep capture-only honest; add post-handoff advisory if the client exposes a hook. | Documented and tested. |

This phase needs real client binaries; do it where they are installed.

## Phase 3 · Product context policy (L, small authorized budget)

| Item | Issues | Work | Exit criterion |
|---|---|---|---|
| Explicit review policy | DE-AUD-001/002 | Register first; reopen sources on insufficiency; escalate to whole history when a case needs it. Record the arm that produced each finding. | The cockpit shows which arm reviewed each finding. |
| Insufficiency detectors | DE-AUD-017 | Trigger escalation on: deciding fact is a tool result/receipt, alias or rename, unresolved conflict, cumulative limit, stale dependency, owner request. | Each trigger has a replay case and a false-trigger rate. |
| Product-path comparison | DE-AUD-002/014/016/018 | Run the frozen sweep through the **product** reviewer for register, register+reopen, 200k, open and hybrid (requires authorization). | A published table with all arms and a decision: default policy, escalation rule, cost envelope. |

**Decision rule:** keep the cheapest arm that is equivalent within the pre-declared margin; escalate only where it demonstrably recovers a case. Do not expand to 20M before this is answered.

## Phase 4 · End-to-end acceptance and demo hardening (L)

| Item | Issues | Work | Exit criterion |
|---|---|---|---|
| Integrated journey fixture | DE-AUD-019 | Two worktrees; a component suite green; the owner journey failing; the cockpit cites the original decision and both contributing changes; repair; fresh receipt; clean counterpart with a valid exception. | One command reproduces the whole story offline with a fake reviewer, and once live with Savant. |
| Usability | DE-AUD-019 | Five-person exercise; simplify first-run cockpit. | 4/5 explain rule, edit and check unaided in 5 minutes. |
| Packaging | DE-AUD-025 | `pyproject.toml`, version, release ZIP, smoke test, `--no-open` path. | A fresh machine can run the viewer and the sample audit from the ZIP. |

## Phase 5 · Authorized evidence campaign (L, requires budget and approval)

| Study | Issues | Work | Exit criterion |
|---|---|---|---|
| Context strategy | DE-AUD-002/014/015/017/018 | Powered, blinded, clustered comparison with the agentic arm. | Pre-declared detection and false-alert rules answered for every arm. |
| Native intervention | DE-AUD-003/004 | Free-choice workers, randomized delivery, independent final scoring. | Paired outcome table with ties, silent repairs and latency. |
| Isolation review | DE-AUD-012 | Independent reviewer on the frozen probe and receipt. | Approved or rejected report recorded. |

Everything in this phase is a plan until separately authorized. Preserve all negatives.

## Phase 6 · Scale and containment (as needed)

| Item | Issues | Work | Exit criterion |
|---|---|---|---|
| Parallel scale | DE-AUD-014 | 1/4/16 workers, 100/1,000 milestones, restarts, queue delay, stale work, owner minutes. | Published scale table within resource limits. |
| Tamper evidence | DE-AUD-011 | Hash-chain or sign receipts; optional external anchor; state the trust model. | A modified record is detectable. |
| Large-history architecture | DE-AUD-010 | Incremental index, multi-read assembly, coverage records. | A measured multi-million-token product path with unique-token coverage. |

## Priority matrix

| | Low effort | High effort |
|---|---|---|
| **High impact** | Claim sheet; test portability; CI matrix; finding archive | Bounded state; crash-safe jobs; client attribution; product context policy; native intervention |
| **Lower impact** | Traceback logging; packaging polish | 20M architecture; multi-user deployment |

## Explicit non-goals for now

- More selector variants for the register before the primary comparison (the latest-confirmation selector had no net gain: 44/48 vs 45/48).
- A 20M-token build before the 2M product path is measured.
- A new framework or service decomposition; the current modules are cohesive enough.
- Claims of prevention, guaranteed capture or general productivity.
- Making the product depend on Tensoric Compression. Keep the evidence and packet formats neutral so a future integration is possible, but do not assume it is superior or required.

## Suggested immediate sequence (this week)

1. Phase 0a (repair authority, stale repair, acceptance coherence, scoped sharing) with regression tests. **S–M.**
2. Phase 0b (claim sheet, TMPDIR, CI matrix). **S–M.**
3. Phase 1 state-growth probe + bounded state. **M–L.**
4. Phase 2 write normalization for Codex. **M** (needs a Codex install).
5. Phase 4 integrated fixture, which doubles as the demo. **L.**
6. Only then request authorization for Phase 3/5.
