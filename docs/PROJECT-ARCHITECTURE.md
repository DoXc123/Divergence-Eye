# Project mode implementation plan

> **Dated record or plan, not the current status.** [Which page is current](START-HERE.md#which-page-is-current)

**17 December 2026.** Build status is in the [roadmap](ROADMAP.md#build-status). Precomputed rules and an exact-setting check without a model now exist (`eye/project_live.py`). I did not check the durable handoff packets. OpenCode advice now needs the steering setting, as Claude Code's does (`plugins/opencode/divergence-eye.js`).

16 December 2026 · [Roadmap](ROADMAP.md) · [Rolling decision register](ROLLING-REGISTER.md) · [Large-context design](CONTEXT-20M.md) · [Live study](../research/CAMPAIGN.md)

**Outcome.** An owner can replace the architect or a worker midway through a large build, change direction deliberately, and trace the integrated candidate back to the product they intended.

**Progress.** Priorities 1, 2 and 5 have a first vertical slice: outcomes flow from the plan to the cockpit and acceptance, acceptance records the candidate, receipts, warnings and coverage, and project-level leases serialize overlapping work or require mutual joint review before completion. A coordinator joins Git's worktree list with open leases, so each lease names its worktree and a vanished worktree, overlap or pending review stays visible. Acceptance now records dependencies, blocked milestones, protected-check changes and cumulative lease plus review budgets; an integrated journey can fail while its components pass. Durable handoff packets and precomputed intervention remain.

## First vertical slice

Use two worktrees and one owner journey. A report should export offline from a fresh install. A new component remains optional for previews. Another team changes a renderer and packaging drops its local fallback. Demonstrate a passing component suite, a failing integrated journey, the exact causal changes and a successful repair. Repeat with an approved exception that should remain quiet.

| Priority | Start from | Proposed change | Acceptance evidence |
|---|---|---|---|
| 1. Owner intent | [Interview](../eye/project_planner.py), [plan](../eye/mission_plan.py) | Give each outcome an ID, success example, rejected alternative, non-goal, approver, optional visual reference and journey test. Distinguish binding constraints from preferences. | Owner sees a short before/after plan diff, affected journeys and removed checks before approval. An agent's summary cannot revise it. |
| 2. Parallel work | [Mission](../eye/mission.py), [control](../eye/mission_control.py) | Coordinate per-worktree watchers through a project-level assignment table. Use leases with task, actor, base revision, allowed scope, interface contracts and expiry. Serialize shared writes or require a joint review. | Restart during simultaneous edits. No duplicate acceptance, obsolete work or unowned change can close a task. |
| 3. Durable handoffs | [Registry](../eye/registry.py), [history](../eye/project_history.py) | Save the incoming worker's actual packet, source watermark, unresolved objections, dependency fingerprints and cumulative state. Mark a trigger without a visible summary as unknown. | A replacement lead identifies the current obligation, scope, exception, stale receipt and next allowed action with source references. |
| 4. Timely intervention | [Live review](../eye/project_live.py), [advice](../eye/project_advice.py) | Precompute before dispatch. Include the observed quote and expected behavior in a scoped advisory. Revalidate it at dispatch and track emission, receipt and action separately. Keep deep review off the edit path. | Compare citation-only and evidence-bearing advisories at a fixed delivery opportunity. Independently vary timing. Preserve silent repairs and no-opportunity cases. |
| 5. Acceptance | [Cockpit](../eye/project_board.py), [checks](../eye/project_checks.py) | Present one integrated candidate with owner journeys, pending and late reviews, changed dependencies, passed checks, conflicts and remaining decisions. Record accept, request repair, approve a revised plan or defer. | Any new candidate, changed dependency, revised plan or stale check reopens affected decisions. A human must approve subjective changes. |

The pilot [observed one timely repair](../research/evidence/compound-2026-12-16/README.md) with an experimental payload. Its ordinary citation cohort arrived late. Do not ship the experimental payload globally until recipient, evidence scope, duplicate suppression and freshness are covered on each client. Align the OpenCode launcher, cockpit and plugin capability declarations first.

## Scaling sequence

- Keep private workspace journals in their respective projects. Add a coordinator with durable links between workspace, parent session, actor, task, action ID, base commit and candidate tree. Distinguish observed path changes from attributed writes.
- Compile dependency-aware briefs from the approved outcome graph. When the owner changes a decision, calculate the affected tasks, tests and assignments. Refresh briefs before dispatch. Move unaffected work forward.
- Check feature branches independently and repeat journey tests on the integrated tree. Tie each receipt to the exact inputs, tested tree and approval boundary. Keep an appeal path and record any deliberate owner override.
- Scale from two to four to sixteen workers. Compare incremental invalidation with full recomputation across 100 and 1,000 milestones. Record recovery time, duplicate work, blocked time, stale passes, integration failures and owner review minutes.

## Last-day priorities

Start with a fixed set of twelve fresh drift pairs plus clean controls. Measure independent correctness at the deadline, acknowledgement before the first dependent decision, regressions, duplicates and cost. The target is at least 10/12 timely acknowledgements. Run a separate five-person usability exercise. Aim for four of five users to explain the rule, edit and check status unaided within five minutes. Let owners compare anonymized candidate builds, including ties. These are targets, not results from the unattended API loop.
