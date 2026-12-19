# Divergent Eye 2.0 audit · 15 December 2026

> **Dated record or plan, not the current status.** [Which page is current](START-HERE.md#which-page-is-current)

**17 December 2026.** The [readiness audit](audit-2026-12-17/README.md) came after this one. It reproduced four faults in the repair, acceptance and sharing paths that this audit did not find. They are fixed, with tests in `tests/test_audit_probes.py`. What the evidence supports is in [CLAIMS](CLAIMS.md).

**The best-supported use is finding missed instructions and rechecking work after a handoff.** The current evidence does not establish an improvement in the final quality of a team's work.

## What changed when the supervisor was present?

### One task, four fresh Sonnet sessions

The [saved runs](../research/evidence/mission-2026-12-15/handoff-trial.json) cover one synthetic export service. Four independent Claude Code sessions each received the same 17 decisions and a draft of 12 configurations. Nine needed repair. Three were already correct. Each worker read a local file and returned JSON. The orchestrator wrote only data, then ran a separately prepared check for each file. Every arm saw the original decisions, including the rules for when exceptions expire.

| Condition | Added help | Fixed | Preserved | Counted worker tokens | Elapsed seconds |
|---|---|---:|---:|---:|---:|
| A · Standard | None | 9/9 | 3/3 | 9,977 | 13.1 |
| B · Shared memory | Decision IDs grouped by file | 9/9 | 3/3 | 10,404 | 13.8 |
| C · Reactive | Nine failed checks named the affected files | 9/9 | 3/3 | 10,062 | 14.7 |
| D · Plan-aware | Effective rules and exceptions for each file | 9/9 | 3/3 | 12,495 | 12.3 |

The plan-aware worker used about 25% more tokens than standard. All four passed. One session per condition provides no reliable estimate of a speed difference. The 12 rows share a prompt, so they are not independent replications. This is a short-context workflow test. No Savant request was involved.

The schedule used seed 1512 and order B, A, C, D. Limits were 180 seconds and 40,000 tokens per condition, applied at scoring. Counts sum reported input, cache reads, cache creation and output. Elapsed time includes preparation of the worker packet, dispatch and local checks. The budget field for supervisor review excludes worker calls. Listed worker costs are estimates. Synthetic file IDs and hashed checkout identifiers allow comparison without disclosing local paths.

The first attempt stopped during C when the scorer tried to submit an already verified file. The runner now skips the redundant submission and still checks the final file. All four arms restarted with unchanged prompts, inputs and answer key. The table covers only the complete run. The two completed arms in the interrupted attempt also scored 12/12.

Run `python3 -m tools.handoff_trial` to reconstruct the packets and checks, verify the recorded input hashes and rescore the saved answers. This uses the local [mission comparison tool](../tools/mission_compare.py). Replay cannot independently verify a model provider, clock, consumption record or authorship. The [runner](../tools/handoff_trial.py) contains the entire decision log, instructions, helpers and scoring key. It sends nothing.

### When can a cached pass be trusted?

Each of ten synthetic cases starts with an accepted export setting of 14 days. The verifier takes a checkpoint, closes, then resumes after a change or an unchanged handoff. A separate expected result marks four invalid exports and six valid ones. Cases include identical rewrites, a missing file, harmless changes and an override. The same test reads both files in every condition.

| Decision method | Invalid exports allowed | Valid exports held | Rechecks requested |
|---|---:|---:|---:|
| Reuse the old pass | 4/4 | 0/6 | 0/10 |
| Eye tracks the base file only | 1/4 | 0/6 | 5/10 |
| Eye tracks the base and declared override | 0/4 | 0/6 | 7/10 |
| Always rerun the test | 0/4 | 0/6 | 10/10 |

Run `python3 -m tools.recheck_trial` for the [case-by-case replay](../tools/recheck_trial.py). A missing base file can be rejected immediately during a recheck. The counts measure decisions to recheck, not time saved. The undeclared override is a deliberate counterexample. List every input that can change the outcome. Use full tests at release when dependency coverage is uncertain. This exercise measures a local verification mechanism on constructed changes.

## Eight controls reviewed

| Control | Result and boundary |
|---|---|
| Assignments | Blocked handoffs now retain the owner, remedy and reason. A pause previously looked like a dependency wait. Only declared deliverables and checks participate in fingerprints. |
| Authority | The registry resolves scoped changes and exceptions. A proposed partial policy that dropped required fields was already rejected by schema validation. Operator identity remains a trust assumption. |
| Planning | Guided intake produces a draft. Importing JSON bypasses the interview. Inspection now lists warnings a new revision will retire. An operator must still review changed constraints and policies. |
| Continuity | The saved 40,000-report workload resumes at eight boundaries. The [rollover pilot](../research/evidence/mission-2026-12-15/rollover.json) tied at 8/8 for all three methods. Neither tests general reasoning across arbitrary histories. |
| Steering | A worker-facing advisory now requires delivery before acceptance or resolution. A decision can release a pause for repairs. Delivery records cannot prove a recipient read a warning. A lead can propose advice manually. |
| Verification | An explicit tool error could create a false contradiction. It now remains uncertain without a successful write. A pause interrupting a check now leaves stale evidence after resumption. A passing weak test can still miss a real fault. |
| Review budget | Earlier reservations settled after a trial began were counted as new spending. Costs now follow the reservation that started in the trial. A lost response retains its reserved amount. Other model clients have separate accounting. |
| Outcomes | Rechecking an already verified milestone no longer earns new work. The comparison rejects unfinished records and ambiguous start order. It still relies on the operator for truthful resource counts and condition isolation. |

Two read-only Sonnet reviewers inspected the control and scoring code. The integrating agent reproduced issues locally and checked proposed changes. These follow-up changes postdate the archived Savant source review. The [new tests](../tests/test_mission_audit.py) are separate from that candidate's pinned suites. Run `python3 -m unittest tests.test_mission_audit` and `python3 -m tools.build_replay --live` for both sets.

## Follow-up on 15 December

A later Savant review of the steering code raised four issues. The [regression tests](../tests/test_mission_audit.py) now check three related behaviors. A missing write response keeps a scoped claim uncertain even alongside a successful write. A milestone that passes during a trial and loses that pass before the end counts as a regression. If reported usage exceeds a reservation, the ledger preserves the excess and blocks new remote reservations on that revision. This last scenario was simulated locally. No provider overcharge was observed.

The fourth comment concerned the two selective recheck rows above. Replaying the experiment confirmed both results. The override must be declared to reach 0/4. The table now names it explicitly.

## What the long-context evidence supports

The [paired Savant study](../research/results/detection-1214.md) measured detection of single planted violations. Whole-history review caught 19/20 against 10/20 with interactive search across four histories, and 35/35 against 20/35 with shared-rule windows across seven. The two sets overlap. Three window runs were incomplete. Across four complete pairs, distant detections were 14/14 versus 4/14. Include the [token costs](../research/evidence/review-2026-12-14/README.md#cost-of-the-saved-reviewer-calls) and the [masked review limitations](../research/evidence/review-2026-12-14/README.md).

The [warning case](../research/results/swarm-live-1214.md) documents a repair after a warning. Both teams repaired the [invoice fault](../research/results/b30-pilot-1214.md). Temporal order does not establish causation. Avoid claims of general productivity gains, human-level auditing or guaranteed capture.

## Next outcome experiment

Freeze new tasks, acceptance tests, a stronger searchable baseline, a common deadline and the primary measure before dispatch. Include real code edits, competing instructions, omitted dependencies, clean handoffs and a second worker taking over. Randomize which warnings reach the worker. Compare independently verified repairs before the deadline, regressions in correct files, unnecessary interruptions, latency and all model costs. Score per independent task and report missing or late outcomes. Keep planner quality as a separate variable in a later study.
