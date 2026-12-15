# Divergent Eye · Long-running project supervision

**Architecture record · 15 December 2026 · Proposed work beyond the verified v1 build**

A human should be able to replace any agent in a long project, including its architect and supervisor, and still recover the current objectives, decisions, open obligations and supporting evidence. The system should say when it cannot reconstruct a decision.

[The executable v1 plan](plan.json) covers a four-milestone demonstration. This document preserves the larger eight-part design. It does not activate a new mission, authorize model calls or replace the approved plan. See the [operator guide](../../docs/MISSION.md) and [build record](../../research/evidence/mission-2026-12-15/build.json).

## Implementation update

The [v2 release candidate](plan-v2.json) now maps all eight parts to local checks. The [operator guide](../../docs/MISSION.md) describes the implemented boundaries, including role labels, approval, appeals, scoped watcher evidence, per-revision budgets and matched outcome measurement. The table and proposals below preserve the original v1 handoff. The four-arm outcome study remains future work.

## Status at handoff

| Part | Working today | Work remaining |
|---|---|---|
| 1. Roles and authority | Separate planner, developer, reviewer and integrator agents collaborated during the build. Local software produced briefs and verified tests. | Connect an architect, dispatcher, workers and independent reviewer through a repeatable interface. |
| 2. Project records | Versioned JSON plans, dependency graph, SQLite events, verification receipts and checkpoints. | Link vision, decisions, amendments, exceptions, deadlines and source evidence to individual requirements. |
| 3. Guided planning | Fixed terminal questions, validated JSON import and explicit plan activation by hash. | Adaptive interview, architect proposals, clarification and a human-readable revision diff. |
| 4. Context continuity | Resume rechecks files and obligations. The cockpit shows the latest 100 events. | Bound model inputs, archive completed phases, recover original evidence and test cross-phase reasoning. |
| 5. Steering authority | Local readiness, repair and recheck guidance. A separate experimental watcher supports opt-in Savant advisories. | Connect the plan to review, implement authority limits, appeals, delivery records and escalation. |
| 6. Independent verification | Worker reports cannot mark completion. Current file and test fingerprints govern eligibility. | Independent execution capture linked to the plan, protected acceptance checks and verification of real effects. |
| 7. Cost and responsiveness | Historical cost replay, cache counts and separate experiments with bounded reviews. | Per-project budgets, scheduling, cache telemetry and timely intervention under load. |
| 8. Outcome experiment | One supervised build, a synthetic persistence test and earlier detection and delivery studies. | A controlled four-condition study of final work, time, cost and human intervention. |

## 1. Separate strategy, execution and supervision

The human owns purpose, risk tolerance, major trade-offs and spending limits. A strong reasoning model conducts the interview, designs the architecture, proposes milestones and delegates through an orchestrator. Workers receive scoped tasks. A separate reviewer such as Savant compares activity with the approved plan and reports conflicts to the lead. A local verifier runs independent checks. The cockpit exposes the decision trail to the human.

The architect may be stronger at strategic reasoning than the reviewer. Treat that as a design assumption to test. No ranking is required for correctness. If the reviewer disputes an architectural decision, it presents the relevant evidence to the architect. It cannot change the governing rule. The orchestrator must reject obsolete assignments when the plan changes. A worker can dispute a warning and attach counterevidence.

**Acceptance test.** Replace the lead between two milestones. The new lead reconstructs the approved revision, current owners, next eligible work and outstanding objections. No completion depends solely on an agent's memory.

## 2. Make authority explicit in project records

Keep one machine-readable plan per approved revision. Use the repository's existing conventions for the human view.

| Record | Authority and intended lifetime |
|---|---|
| Vision | Human-approved objectives and non-goals survive the project. |
| Roadmap and master plan | The architect proposes scope, owners, milestones, dependencies, budgets and acceptance criteria. The operator activates a specific reviewed revision. |
| Decisions and exceptions | Each entry identifies who authorized it, when it takes effect, its scope and any earlier rule it supersedes. |
| State and assignments | Derive current eligibility from approved obligations and verified evidence. Give each assignment the plan hash and a stable task ID. |
| Evidence and archive | Retain original tool results, diffs, test receipts, review decisions and immutable references to prior phases under project privacy rules. |

The local implementation stores the active plan and receipts in `.eye/mission.sqlite` and can emit `.eye/assignments.json`. Generated files, raw transcripts and private reports stay outside the release. A local digest detects ordinary edits. It does not authenticate a signer or prevent a process with equivalent permissions from changing the database.

**Acceptance test.** A worker edits a brief to relax a rule. The approved version stays active. An approved later exception applies only to its declared scope and time. The old rule remains available to assess earlier work.

## 3. Turn an interview into an executable plan

Ask who the users are, what success means, which features are outside scope, which constraints are binding, what architecture is acceptable, how to test the result, how much autonomy is allowed and when to pause. Have the architect surface ambiguous or contradictory answers. Present a proposed plan and revision diff for approval. Retain the source of each requirement and highlight any removed unfinished obligation.

For example, an invoice requirement might specify that an issued invoice must survive deletion requests. A later decision may allow voiding while preserving history. A local test can verify that the record survives. A reviewer can identify a conflict between a handoff and a dated exception. A human must resolve an ambiguous retention policy.

**Acceptance test.** An imported draft has no side effects. An explicit approval binds the reviewed content. A subsequent change cannot silently remove a required check. The current CLI validates a complete JSON revision and requires rechecking each milestone. It has no requirement-level amendment workflow yet.

## 4. Preserve obligations across many model windows

Treat the project lifetime and a single request's context budget separately. Start with these illustrative allocations and measure them on real work.

| Layer | Initial target | Material |
|---|---:|---|
| Governing context | 100–300k tokens | Approved objectives, constraints, architecture and active decisions |
| Current work | 500k–1M | Active milestones, affected dependencies, relevant code and outstanding concerns |
| Recent events | 1–2M | Tool results, changes, conversations, failures and attempted repairs |
| Historical evidence | On disk | Complete earlier phases, originals, superseded decisions and indexed references |

Reserve capacity for instructions, retrieved evidence, reasoning and output. Before reaching the model limit, finish a coherent review, reconcile obligations, save the event boundary, preserve originals and write a checkpoint. Start the next review with active rules and every open issue. Retrieve the cited original when a summary conflicts with evidence. A missed capture or unavailable original must remain visible as an uncertainty. Never treat a summary as permission to close a task.

**Acceptance test.** Put a requirement, amendment and action in three separate phases, then restart all agents. Recover the governing revision and cite the source events. Include a missing-record control where the correct answer is uncertainty.

The [synthetic test](../../research/evidence/mission-2026-12-15/continuity.json) persisted 40,000 repetitive reports across eight database reopens. Its 4.86M-token figure estimates text volume. The test did not ask a model to read or interpret that text.

## 5. Limit steering by authority

| Level | Permitted action in the proposed design | Decision owner |
|---|---|---|
| 0 | Observe local activity and show gaps | Local capture policy |
| 1 | Remind a worker of an applicable approved requirement | Supervisor |
| 2 | Request missing evidence or verification | Supervisor |
| 3 | Recommend an in-scope correction with citations | Supervisor, subject to lead review |
| 4 | Pause only the affected task | Explicit preauthorized policy |
| 5 | Replan dependencies or change architecture | Architect within delegated authority |
| 6 | Change objectives, critical constraints or budget ceilings | Human |

Record each finding, rule revision, evidence references, proposed remedy, delivery, challenge, disposition and subsequent verification separately. Withdraw a warning if a later record resolves it. Avoid repeated notifications for the same issue. Keep independent work running when a task is blocked. The local CLI currently marks assignments blocked. It does not stop external processes.

**Acceptance test.** An outdated advisory is withdrawn before delivery. A contested one reaches the architect. A proposed budget increase remains pending until human approval.

## 6. Verify execution independently of coordination

Teams can share a ledger, inboxes and goals through an existing coordination system. The distinctive question for Divergent Eye is whether the work actually satisfies the governing decision. Keep worker reports separate from evidence captured by a tool runner, repository or independent test service. Bind each result to the plan revision, task, artifact revision and check version. Preserve negative results and capture gaps. Never infer intent from a contradiction alone.

**Acceptance test.** A worker reports no edits after a captured write. Another worker corrects an earlier mistaken report. A third has incomplete tool capture. Show the contradiction, the correction and the uncertainty separately. Require a fresh independent check after a repair. Test a weaker replacement acceptance suite as a distinct threat to verification.

## 7. Use long context selectively and measure cost

Run deterministic checks locally first. If a concern is unresolved, collect the smallest relevant evidence set and request a review only when the operator has enabled it. Use deeper asynchronous reviews at meaningful milestones, major amendments or unresolved cross-team conflicts. Keep a stable approved prefix and append events in order. Separate independent projects and revisions. Measure actual billed cache hits, generated reasoning, retries and worker costs.

Track queue time, relay transfer, time to first token, generation time and time to delivery. Test bounded reasoning for routine reviews against a full review on identical histories. A short answer that misses a violation is a measurable trade-off. Start with a proposed supervision overhead target below 10% of worker expenditure and test it against total cost per accepted task. No such budget is currently enforced.

**Acceptance test.** A project with remote access disabled or its budget exhausted continues local verification. Unresolved semantic questions stay open. The operator can inspect what would be sent and why. Use [historical usage](../../research/evidence/review-2026-12-14/README.md) for offline estimates.

## 8. Establish whether intervention changes real outcomes

Compare four conditions on matched starting repositories, approved plans, worker resources, acceptance suites and deadlines.

| Condition | Intervention |
|---|---|
| A | Standard autonomous swarm |
| B | Persistent shared project memory and coordination |
| C | Independent reactive supervision |
| D | Proactive plan-aware briefings, supervision and escalation |

Include cross-module changes, superseded approvals, agent replacement, context resets, false completion reports, regressions, scope creep and budget pressure. Keep natural failures and planted challenges separate. Randomize condition order, preserve isolation, freeze hidden criteria and blind outcome review where feasible. Start with a pilot before sizing a larger study. Measure independently accepted work by the deadline, regressions, false interruptions, repeated work, human interventions, total cost and latency. Report failures and ties. Test the incremental value of semantic review against the same local checks using matched examples.

**Acceptance test.** A reader can distinguish detection, delivery, corrective action and verified final outcome. The current demonstration has no unsupervised counterfactual. It cannot establish a causal productivity gain.

## Next implementation sequence

1. **Versioned requirements and decisions.** Add stable IDs, provenance, scope, effective boundaries and explicit supersession. Test old, amended, rescinded, conflicting and missing rules.
2. **Offline handoff and evidence adapters.** Bind task IDs, plan hashes and evidence references to assignments. Reject stale work. Recover the open list after process replacement. Use recorded or fake workers first.
3. **Advisory review interface.** Provide a deterministic replay adapter and a disabled-by-default model adapter with explicit disclosure, cost limits and an escalation queue. Keep human decisions authoritative.
4. **Rollover and evaluation.** Exercise the three-phase test, then compare local-only, retrieval and long-context review on matched evidence. Run the four-condition study only when its resources are available and authorized.

Keep the original [v1 example](plan.json) and recorded results unchanged. A future implementation should use a separately reviewed plan revision. Until then, `mission resume` reports open work in the active example only.
