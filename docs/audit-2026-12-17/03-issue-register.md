# 03 · Prioritized issue register

**Subject:** Divergence-Eye at `4f476d1` · 17 December 2026
**Severity:** `Critical` = safety/data-loss/central claim false in all readings · `High` = materially weakens the
central claim or long-run reliability · `Medium` = limits quality, scale or trust · `Low` = hygiene, portability,
docs · `Info` = context, not a defect.
**Claim impact:** whether the issue blocks (`Blocks`), weakens (`Weakens`) or merely limits (`Limits`) a claim the
project makes.

The **probe audit** (`issues.md`, reproduced with `probes.py`) found **four Critical** defects in the trust path:
premature repair resolution by identifier mismatch, premature resolution after a stale check, acceptance that
reports current across a supervisor scan lag, and out-of-scope content admitted into a scoped reopening packet.
I reran the probes and matched its recorded observations exactly, so these are treated as confirmed. They are
localized and fixable; they are nevertheless claim-blocking for any statement that a repair or acceptance is
authoritative today.

Beyond those, no remote-code-execution path through the cockpit and no evidence that a stated research result
is fabricated were found.

## Summary

| Severity | Count |
|---|---:|
| Critical | 4 |
| High | 10 |
| Medium | 14 |
| Low | 8 |
| Info | 1 |
| **Total in this register** | **37** |

The four Critical rows (DE-AUD-031…034) come from the companion probe audit and were independently rerun;
its 23-item register is the detailed source. The counts above do not duplicate the remaining probe items,
which are cross-referenced under "Reconciliation" below.

## Register

### High

| ID | Area | Finding | Evidence | Impact | Recommended action | Claim impact |
|---|---|---|---|---|---|---|
| **DE-AUD-001** | Evidence ↔ product | The shipped review paths are bounded far below the multi-million-token evidence. Routine review: 32k input / 192 KB request; history: 64 KB / 120 rows; audit: 48k / 80 rows; reopening: 12k; live precompute: 3 MB. The 2–3.2M comparisons run in the research harness. | `eye/project_review.py:20-25`, `eye/project_history.py:16-20`, `eye/project_watch.py:25-28`, `eye/project_live.py:16-18`; `research/evidence/context-sweep-2026-12-16/README.md` | The product does not exercise by default the capability the research demonstrates. A judge may reasonably ask "where is this in the product?" | Make the review policy explicit and measured: register-first, escalation to reopened sources, escalation to whole history when a case needs it. Record which arm produced each finding. Run the product reviewer on the frozen sweep. | **Blocks** |
| **DE-AUD-002** | Evidence | On the most controlled matched sweep, the compact register ties whole history: 23/24 vs 23/24 at 51,198 vs 36.9M input (~1/720). Matched padding: register 5/6→6/6→6/6 vs open 5/6. Hybrid ties at 21/24 in the handoff study. | Context-sweep README; handoff README; `docs/ROADMAP.md` | "Long context is the advantage" is not supported against strong compact memory. | Reframe: long context is an escalation for facts a register cannot represent (tool results, effects, receipts, aliases, contradictions). Build and measure the insufficiency detectors. | **Blocks** (the framing) |
| **DE-AUD-003** | Outcome evidence | There is no powered, randomized, independently scored study showing that a warning improves the final artifact. Silent arms often repair. | `docs/AUDIT-2.md`, `research/LIVE-DELIVERY-ARCHITECTURE.md`, compound native 1/2 vs 0/2 | The usefulness claim rests on mechanism plus anecdotes. | Run the 12-pair native trial with free-choice workers, random delivery and independent final scoring. Report ties and silent repairs. | **Blocks** |
| **DE-AUD-004** | Delivery latency | In 1.4–3.4M-token histories, whole review was ready in 80.8–309.8 s and compact in 35.0–56.6 s against 22.4–31.6 s deadlines. 0/24 timely for both. Native cohorts delivered 0/24 before handoff. | `research/evidence/long-watch-2026-12-15/README.md`; `research/LIVE-DELIVERY-ARCHITECTURE.md` | A correct warning that arrives late cannot change the decision; this is the core of "supervision". | Keep the long read off the edit path. Measure the precompute → local check → hook → receipt → ack chain per client, with real deadlines. Publish p95 readiness and misses. | **Weakens** |
| **DE-AUD-005** | Scalability / long-run | `supervision.json` grows without bound: handoffs are appended forever, handoff-linked jobs are never pruned, coverage accumulates. It is rewritten atomically every second. Native advisory silently returns `None` when the file exceeds 16 MB. `status.json`/`monitor.html` are also rewritten each second with the full coverage map. | `eye/project_watch.py:208-249, 811-817, 916-920`; `eye/project_advice.py:43-45` | A long project will slow down and then lose native delivery with no visible error. Directly undermines "million-token project histories". | Cap and archive handoffs/jobs; compact coverage (per revision or rolling window); measure persist time vs state size; surface the 16 MB state; write status only on change. | **Weakens** |
| **DE-AUD-006** | Client integration | Codex's `apply_patch`/shell writes are captured as events but not as completed writes (`WRITES` lacks `apply_patch`/shell). OpenCode has steering code, but `project_clients` sets `steer_flag: False` and the launcher rejects `--steer`, so the documented path cannot enable it. Codex has no advisory at all. | `eye/watch_evidence.py:9`, `eye/project_clients.py:9-28`, `eye/project_app.py:447-448`, `plugins/*/README.md` | The "Codex, Claude Code and OpenCode" claim is true for capture, not for steering or attribution. | Normalize each client's write tools; reconcile the capability table with the launcher and plugin; either enable OpenCode advisory through the cockpit or mark it manual-only; add live receipt tests per client. | **Weakens** |
| **DE-AUD-007** | Attribution | A filesystem observation cannot name an author. Hook pairing uses a 2.5 s grace window; a slower write loses the link. Multi-agent writes to one path merge references. Shell edits, missing hooks and one-second sampling escape. Cross-session handoffs can be assigned to the wrong stopper (A writes, B stops, A stops → B gets it). | `eye/project_watch.py:20, 847-890`; `eye/project_files.py`; probe P-05; plugin READMEs | A finding can show a changed path without a responsible actor; "worker made this change" may be unsupported. | Record explicit `unknown` attribution. Key pending effects by workspace, session, actor, turn and call. Extend the pairing window or pair by tool ID regardless of age. Track per-actor edit ranges where the client supplies them. | **Weakens** |
| **DE-AUD-035** | Review accounting | At a deliberately reduced 600-token budget, the only file is trimmed to metadata but stays in `Evidence.content`; `finish_review` uses that set to clear pending work. | Probe P-07 (`supplied_kinds ["observed change"]`, `marked_content ["long.txt"]`, `marked_metadata_only []`); `eye/project_review.py`, `eye/project_watch.py` | A path can be marked reviewed when the reviewer saw no content. | Compute coverage from the final serialized excerpts and tool answers. Test one-file pressure, multi-file deferral, evidence-ID uniqueness after pruning, and retry. | Weakens |
| **DE-AUD-036** | Study consent | `natural_context.files` lists unrelated paths even when history is empty; event selection uses saved share settings without checking remote activation. A separate send mode exists. | Probe P-10 (`unrelated_path_in_study_list true`); `tools/natural_context.py` | Study 3 could read or send paths the owner did not authorize. | Hold Study 3. Require study-specific permission for path names, plan and event fields; check effective scope at dispatch; add revocation tests. Keep the research corpus separate from product preferences. | Weakens |
| **DE-AUD-037** | Parallel review | In a three-member joint group, B reviews C, C reviews B and A reviews C; A has zero inbound reviews and still completes. Actor names are pooled across the group. | Probe P-11 (`reviews_of_A 0`, `pending_for_A []`, `result completed`); `eye/project_assignments.py` | "Mutual review before completion" is not enforced for every member. | Require each directed review against the precise assignment and candidate. A group of three needs six directed reviews. Repeat after reissue, expiry, group union and amendment. | Weakens |

### Medium

| ID | Area | Finding | Evidence | Impact | Recommended action | Claim impact |
|---|---|---|---|---|---|---|
| **DE-AUD-008** | Evidence retention | Findings are truncated to the last 120 in published state; change history to 100. A recurring finding replaces the earlier row with the same rule/path/message/quote/live key, losing its prior revision and receipt. | `eye/project_watch.py:343-351, 886, 941` | Active findings can silently vanish; the audit trail for a repeated finding is lost. | Archive findings to SQLite/JSONL before truncation; keep one row per (finding, revision, receipt) and link them by stable ID. | Weakens |
| **DE-AUD-009** | Crash safety | `scan()` advances `self.cursor` before handoff capture. An exception during capture leaves the in-memory cursor ahead of the persisted state; a later crash can replay events and enqueue duplicate review/verification jobs (no dedupe by handoff marker), or lose a handoff if no later event triggers capture. | `eye/project_watch.py:898-911, 772-821` | Duplicate spend/jobs or a missed handoff after a crash. | Make handoff job creation idempotent by `(revision, marker, kind)`; persist cursor and jobs in one transaction; add a crash-injection test. | Weakens |
| **DE-AUD-010** | Retention | No compaction, archival or deletion policy for `watch.sqlite`; payloads can be 2 MB per hook. `project_reopen.build` reads up to 20,000 records and redacts them per audit. | `eye/watch_feed.py:30-82`, `eye/project_reopen.py:43-77` | Unbounded disk growth and slower audits on long projects. | Add explicit retention/archival with owner consent, a compact index table, and incremental indexing instead of a full rebuild. | Limits |
| **DE-AUD-011** | Trust boundary | Mission records and acceptance are local SQLite/JSON, mutable by the operator, unsigned. "Independent check" means a separate process, not a separate trust domain. | `docs/MISSION.md` trust section; `eye/project_acceptance.py` | A competition claim about independent verification must be scoped. | Sign receipts (hash chain at minimum), keep an external anchor optional, and state the trust model precisely. | Limits |
| **DE-AUD-012** | Sandbox | The seccomp filter denies `AF_INET`/`AF_INET6` sockets but leaves inherited sockets, `CAP_NET_RAW`, `AF_UNIX`, filesystem and process control. `EYE_SANDBOX_NET=open` bypasses it. The eyebox sudo path is unavailable without passwordless sudo. | `eye/sandbox.py:43-72`; `docs/KNOWN-ISSUES.md` KI-001 | This is a test isolation control, not a hostile-model boundary. | Keep the claim scoped; require the independent isolation review before any untrusted workload; consider namespaces/bubblewrap on Linux. | Limits |
| **DE-AUD-013** | Privacy | Redaction covers common token/key patterns and sensitive paths but is best effort. Journals hold private code and prompts. Sharing is opt-in and scoped, but a missed secret is possible. | `eye/watch_capture.py:34-70`; `plugins/README.md` | Real risk when enabling remote review. | Add a pre-send secret scan with a visible report, a dry-run preview, and a delete/rotate procedure. | Limits |
| **DE-AUD-014** | Evidence design | Small, template-bound samples: 12 histories from one generator, 2 compound families, 3 distinct matched 2M+ faults, overlapping sets, mostly unblinded adjudication. | Research READMEs and `docs/ROADMAP.md` | Point estimates are fragile; external validity unproven. | Freeze a powered study on fresh repositories with blinded adjudication and clustered intervals before making general claims. | Weakens |
| **DE-AUD-015** | Same-model bias | Savant 1.4 is the reviewer, planner and lead in several trials, and the repository was developed with Savant. | `research/paper.md`, native/field drivers | Self-preference, shared blind spots and contamination are uncontrolled. | Add a second reviewer family and a human-adjudicated subset; disclose the relationship in every result. | Weakens |
| **DE-AUD-016** | Experimental control | Early context-sweep long arms returned no verdict at 4,096 output tokens; allowances differ across studies (4,096 / 8,192 / 16,384). | Context-sweep README §What it shows | Early tables are confounded by output length, not input usefulness. | Use one calibrated allowance per workload; always report finish reason and invalid counts beside exact counts. | Weakens |
| **DE-AUD-017** | Register validity | The register arm's fixtures state governing decisions explicitly; real registers are incomplete, noisy and may omit the decisive tool result. | Context-sweep README §Why the register is strong | The product's default arm may be less strong in reality than in the pilot. | Measure register completeness on real histories; build insufficiency detectors; test register vs open on cases where the deciding fact is a tool result or receipt. | Weakens |
| **DE-AUD-018** | Competitive baseline | No head-to-head against a tool-using agentic supervisor (search + read + verification loop). BM25 and hybrid are proxies. | Research design | The stated advantage is "over complex agentic workflows", which is not directly tested. | Add an agentic arm with the same tools, deadline and budget; report wins/ties/losses. | Weakens |
| **DE-AUD-019** | UX | The five-person exercise has not run (0/5). Onboarding requires README + PROJECT + MISSION + ROLLING-REGISTER. Cockpit has many concepts. | `docs/ROADMAP.md`, `docs/SCORECARD.md` | Usefulness is unmeasured and the learning curve may be steep. | Run the five-user protocol; record unaided rule/edit/check answers; simplify the first-run cockpit. | Limits |
| **DE-AUD-020** | Budget accounting | Reservations are estimates; a request without reported usage keeps its full reservation; provider billing reconciliation is manual; other clients are outside the ledger. | `docs/MISSION.md`, `eye/mission_control.py` | The budget is a guard, not an invoice cap. | Keep the wording precise; add an import of provider usage where available; show reserved vs settled vs overrun. | Limits |
| **DE-AUD-029** | Verification | Receipts cover declared inputs only. Undeclared configuration, edits between observations and weak tests can still pass. | `docs/MISSION.md` trust limits; Ledgerline half-cent tie | A green receipt is not proof of correctness. | Encourage full tests at release, dependency discovery, and a second independent check for high-risk milestones. | Limits |

### Low

| ID | Area | Finding | Evidence | Recommended action |
|---|---|---|---|---|
| **DE-AUD-021** | Documentation | Overlapping audits/scorecards/roadmaps; headline numbers and nuanced tables can drift; no single claim→evidence table. | `docs/` (897 lines across 18 files) | Add `CLAIMS.md` mapping each public claim to its evidence and status; consolidate superseded audits. |
| **DE-AUD-022** | Test portability | The suite errors when `TMPDIR` is inside a repository (`/tmp/.git` here). Browser checks need Playwright, absent locally. | This audit's runs; `docs/DEMO.md` line 80 | Make tests set their own isolated temp root; document the Playwright requirement prominently. |
| **DE-AUD-023** | Code hygiene | `ResourceWarning: unclosed database` from task fixture code (e.g. `eye/tasks/t4_archive/expand.py:53`) on 3.14. | Python 3.14 full-suite run | Close connections with context managers. |
| **DE-AUD-024** | Observability | Worker threads catch `Exception` and report only the type name, losing tracebacks. | `eye/project_watch.py:540-548, 652-706` | Log the traceback to a private file; keep the user-facing message short. |
| **DE-AUD-025** | Packaging | No `pyproject.toml`, version or release channel; CI runs 3.12 only (3.14 passes locally). | Repository root; `.github/workflows/evidence.yml` | Add packaging metadata and a 3.12/3.14 CI matrix. |
| **DE-AUD-026** | Deployment model | One workspace per supervisor; cockpit is loopback+token only; no multi-user auth, encryption at rest, or retention UI. | `docs/PROJECT.md`, `eye/project_board.py` | State the local single-operator model; add an owner-controlled delete/export. |
| **DE-AUD-027** | Measurement | Measurements are opt-in JSONL but there is no aggregation, dashboard or cross-session analysis. | `eye/project_measure.py`, `docs/PROJECT.md` | Add a small summary command (latency, coverage, findings, spend) and use it in reports. |
| **DE-AUD-028** | Operations | This checkout carries 100 MB of ignored `.eye` research state; field/campaign services and artifacts accumulate. | `du -sh .eye` | Document a cleanup/archive procedure; keep it out of releases (it already is). |

### Info

| ID | Note |
|---|---|
| **DE-AUD-030** | Positive baseline: 1,364 tests pass on 3.12 and 3.14 (isolated TMPDIR), all offline research replays pass, and no build artifacts are tracked. Keep this green while changing anything. |

### Critical · probe-derived (independently rerun)

| ID | Area | Finding | Evidence | Impact | Recommended action | Claim impact |
|---|---|---|---|---|---|---|
| **DE-AUD-031** | Repair authority | A finding's registry **entry ID** (`REQ-1`) is passed to `registry.resolve` as a **rule name** (`retention`). No rule matches, the obligation is classified `missing`, and `missing` counts as "gone". The repair then resolves with an active guard and zero checks. The validator deliberately accepts an entry ID (`project_review.findings:335-340`) and stores it as `rule` (line 351), while the register view prints entries as `[REQ-1]`, so this citation is natural rather than contrived. | Probe P-01 (`probes.py`, `observations.json`: `rule REQ-1`, `rule_name retention`, `obligation missing`, `active true`, `checks 0`, `result resolved`); `eye/project_repair.py:173-184`; `eye/project_review.py:319-351` | A finding can be closed without the governing rule being satisfied. Directly undermines the authority chain. | Use distinct types for entry, rule and plan obligation. A `missing` authority must require reconciliation, never auto-resolve. Test active, exception, rescinded, unknown, C1 and milestone cases end to end with real validator output. | **Blocks** |
| **DE-AUD-032** | Stale repair | A check passes, the file changes, Mission reports the milestone stale, and the repair still resolves; the immediate check fails. `status()` reads check order and the passed flag but does not compare the check's candidate with the current one. | Probe P-02 (`stale_repair: mission stale, resolution resolved, actual_pass false`); `eye/project_repair.py:180-184, 310-321` | A repair can be declared done on evidence that no longer applies. | Recompute plan, prerequisites and every verified receipt against the candidate at resolution; reopen on any mutation. The disappearance of a guarded finding alone cannot demonstrate correction. | **Blocks** |
| **DE-AUD-033** | Acceptance | After a scan, an edit and a valid local recheck, the saved acceptance reports `current` with **no coverage for the changed file**. It trusts the supervisor's lagging snapshot; `override` is false and a full recomputation also says current. | Probe P-03 (`acceptance: different_status_candidate true, changed ["keep.txt"], coverage {}, override false, full_check current`); `eye/project_acceptance.py` evidence/blockers/check | An owner can accept a candidate that was never reviewed, exactly across the scan-lag window. | Match live plan, workspace, journal and per-path coverage. Require a coherent snapshot or explicit unknown. Reject ordinary acceptance across scan lag, a pre-existing dirty tree, an inactive monitor, capture gaps or pending mandatory reviews. Exercise both the cockpit and full recomputation. | **Blocks** |
| **DE-AUD-034** | Scoped sharing | A tool input references `public/a` and its output `private/b`. `project_reopen.build` admits the **entire payload** because one path matches the scope, so the outside marker reaches the review client. `natural_context.files` also lists unrelated paths even with history empty. | Probe P-04 (`scope: marker_in_fake_audit true, unrelated_path_in_study_list true`); `eye/project_reopen.py:67-76`; `tools/natural_context.py` | Violates the scope consent the product promises. No real transmission was tested, but the outbound body would contain it. | Apply allowlists to fields and to every referenced path before serialization. Omit inseparable records with a reason. Assert no outside markers in actual outbound bodies, including retries and after a scope change. Hold Study 3. | **Blocks** |

### Reconciliation with the probe register

`P-nn` refers to row `nn` of [issues.md](issues.md). The probe register remains the detailed source for these
items.

| Probe | Severity there | Relationship here |
|---|---|---|
| P-01 repair authority | Critical | New: DE-AUD-031 |
| P-02 stale repair | Critical | New: DE-AUD-032 |
| P-03 acceptance | Critical | New: DE-AUD-033 |
| P-04 sharing | Critical | New: DE-AUD-034 |
| P-05 cross-session handoff | High | Extends DE-AUD-007 and DE-AUD-009 |
| P-06 false completeness | High | Extends DE-AUD-010 and DE-AUD-001 |
| P-07 review accounting | High | New: a path trimmed to metadata stays in `Evidence.content`, so pending work is cleared (DE-AUD-035) |
| P-08 OpenCode install | High | Extends DE-AUD-006 |
| P-09 reproduction/packaging | High | Extends DE-AUD-022 and DE-AUD-025 |
| P-10 study consent | High | New: Study 3 path listing without effective-scope check (DE-AUD-036) |
| P-11 parallel review | High | New: a three-member joint group completes with zero inbound reviews (DE-AUD-037) |
| P-12 ownership | High | Extends DE-AUD-011 |
| P-13 capture loss | High | Extends DE-AUD-007 and DE-AUD-013 |
| P-14 advisory control | High | Extends DE-AUD-006 |
| P-15 capture parity | High | Extends DE-AUD-006 and DE-AUD-007 |
| P-16 verification scope | High | Extends DE-AUD-029 |
| P-17 measurement validity | High | Extends DE-AUD-014 and DE-AUD-016 |
| P-18 delivery under load | High | Extends DE-AUD-004 |
| P-19 browser regression | Medium | Extends DE-AUD-022 |
| P-20 decision display | Medium | Extends DE-AUD-019 and DE-AUD-011 |
| P-21 storage/restart | Medium | Matches DE-AUD-005 and DE-AUD-010 |
| P-22 decision durability | Medium | Matches DE-AUD-011 |
| P-23 operations/release language | Medium | Matches DE-AUD-021 |

## Recommended remediation order

1. **DE-AUD-031…034** (Critical) and their probe-derived siblings **DE-AUD-035…037** (High) — correctness, consent and repair authority. Add a regression test from each probe first.
2. **DE-AUD-005 + DE-AUD-009** (state growth and crash safety) — engineering, no model cost, protects long runs.
3. **DE-AUD-006 + DE-AUD-007** (client attribution/parity) — needed for the cross-client claim.
4. **DE-AUD-001 + DE-AUD-002** (product review policy and framing) — decide what the product's default strategy is and measure it.
5. **DE-AUD-003 + DE-AUD-004** (delivery and outcome) — requires the authorized native trial.
6. **DE-AUD-014/015/016/017/018** (evidence strengthening) — requires the powered study.
7. The remaining Medium/Low items as hygiene.
