# Rolling decision register

**For the current workflow**, see the [architecture illustration](media/rolling-register.svg), [owner approval flow](PROJECT.md#build-the-decision-register) and [optional wider checks](PROJECT.md#check-the-register-against-earlier-decisions).

**17 December 2026.** This is a plan, not a status. Build status is in the [roadmap](ROADMAP.md#build-status). Since it was written, `register --build` drafts entries from the owner's messages for approval (`eye/register_build.py`, [guide](PROJECT.md#build-the-decision-register)). On two held-out sets it was no more accurate than a simple rewrite of the rule list ([results](../research/evidence/register-build-2026-12-17/README.md)).

Implementation plan · 16 December 2026 · [Project architecture](PROJECT-ARCHITECTURE.md) · [Roadmap](ROADMAP.md)

**Goal.** Give the project owner a running account of how the current candidate serves the direction they approved. Use a compact view of applicable decisions for routine review. Give Savant access to original evidence when the answer depends on history. Let the owner use a cited finding to request a repair, adopt a scoped change, or open a planning session for a new direction.

The compact register tied whole history at 23/24 exact on 12 matched synthetic histories, using 51,198 versus 36.9 million input tokens. Those histories stated the governing decisions explicitly. On two constructed cases with gaps above 2.1M reference tokens, whole history returned both complete evidence chains and hybrid retrieval correctly approved both valid alternatives. The timed long-watch pilot delivered 0/24 warnings before the decision deadlines. These results motivate compact review with background escalation and make accuracy, cost, and delivery separate release measures. [Register sweep](../research/evidence/context-sweep-2026-12-16/README.md#twelve-fresh-matched-histories) · [Compound study](../research/evidence/compound-2026-12-16/README.md) · [Timing study](../research/evidence/long-watch-2026-12-15/README.md)

## Architecture

```mermaid
flowchart LR
    P[Approved Mission revision] --> R[Compact register view]
    W[Git observations and client hooks] --> E[Evidence journal and source index]
    C[Independent checks] --> E
    R --> S[Routine Savant review]
    E --> S
    S -->|Evidence gap or cross-cutting change| D[Background source review]
    E --> D
    S --> F[Cited findings and coverage]
    D --> F
    F --> O[Owner decision in cockpit]
    O -->|Steer back| A[Scoped repair assignment]
    A --> C
    O -->|Adopt or replan| V[Versioned proposal and impact diff]
    V -->|Owner approves exact proposal| P
```

### Authority and storage

| Record | Storage and owner | Update rule |
| --- | --- | --- |
| Approved plan and decision history | Existing `.eye/mission.sqlite` plan snapshots and the embedded Mission registry | Owner approval creates the next revision. New registry entries link to the entries they amend, override within scope, or rescind. Prior snapshots remain addressable by version and hash. |
| Compact register view | Derived locally from an approved snapshot using the registry resolver | Rebuild on approval, load on resume, and cache by plan hash, view format version and requested scope. The artifact contains source references for every binding line and is reproducible from the approved snapshot. |
| Observations and receipts | Existing `.eye/watch.sqlite`, Git observations, and Mission verification receipts | Capture as work happens. Retain source IDs, project, time or sequence, and attributable actor where known. Record gaps and uncertainty. |
| Review evidence and findings | Existing supervisor job and finding records with structured source references and freshness fields | Savant records a judgment about a specific revision and candidate. Review discovery, approval, delivery, and verification each have their own receipt. |
| Direction proposals and decisions | Durable Mission records linked to their originating finding, with the draft body keyed by its hash | The owner can revise or abandon a draft. Approval commits the next plan snapshot and its origin in the same transaction. A proposal remains inspectable after restart. |

The rolling updater has two triggers. A changed **evidence** watermark refreshes observations, source coverage, and review results. A changed **approval** boundary refreshes the governing rules and worker briefs. A model-discovered preference, renamed component, or new fact can be stored with citations and proposed for approval. Its binding status comes from the approved Mission snapshot.

### Starting and projecting the register

1. For a new project, use the existing setup or planning interview. Build the first register from explicit approved outcomes, constraints, and decisions. For a starter plan, preserve the exact approved goal and check association. Generate stable rule keys from structured IDs where available. Give each entry a source pointer to its approved plan field, and have the owner review the plan and initial register together. A model can propose wording for an ambiguous goal and surface it during that review.
2. For an existing project with a registry, derive the view directly from it. For a legacy plan, render the already-approved plan fields as a read-only starter view with stable references within that revision. Introduce canonical registry entries on the next approved revision. Existing approval hashes stay valid.
3. Keep the approved plan hash, registry boundary, rule ID, effective text, authority, scope, exception IDs, and source pointers in the view. Include affected outcome or milestone links and associated checks when the plan supplies them. Surface unresolved conflicts and missing coverage explicitly. Preserve a brief link to a superseded rule when a review asks why a direction changed.
4. Resolve applicability for each changed path and affected outcome. Include both path observations for a rename and check dependent paths where the approved plan declares them. Preserve deterministic ordering and deduplicate entry text across paths while keeping applicability explicit. Reuse `registry.resolve` and `registry.in_force` so directory exceptions, path-specific supersession, and rescissions retain their current semantics.
5. Put decision text and its citations ahead of optional observations in every prompt budget. If all applicable governing material cannot fit, split the review into scoped jobs or report incomplete coverage. Recompute the same view by revision for older handoffs.

## Review pipeline

| Stage | Trigger and input | Result |
| --- | --- | --- |
| Local preparation | Plan approval, completed edit, observed Git change, independent receipt, or handoff | Refresh applicable rule IDs, typed change evidence, capture coverage and the exact candidate fingerprint. Run existing deterministic checks where configured. Keep filesystem-only changes eligible with attribution shown as unknown. |
| Routine review | A coalesced batch of eligible changes or a handoff | Savant receives the compact register slice, immutable change excerpts, a small recent tail when shared, and relevant check receipts. It returns cited findings, consistency within the reviewed scope, or evidence insufficiency. |
| Source reopening | A missing source, ambiguous rule, unresolved scope or alias, conflicting evidence, changed dependency, or owner request | Resolve explicit source IDs first. Use lexical retrieval over eligible records for other queries and open chronological neighbors, alias links and related receipts within the budget. Preserve applicable register entries when adding evidence. |
| Background audit | A consequential handoff, unresolved reopened review, owner request, or configured audit sample including apparently clean handoffs | Savant reviews a broader chronological packet of eligible primary records. Use the complete eligible prefix when it fits. Record omitted spans and capture gaps when using a subset. Run through the existing review queue with priority for handoffs and a budget for deep work. |

The bounded review history in [project_history.py](../eye/project_history.py) already provides BM25 and neighbor selection for recent eligible records. A later slice extends retrieval back through the permitted journal. Keep the underlying records in their current stores and build a disposable local index using existing IDs. Index and query by workspace, session, event type, sequence, path and text. Start with lexical retrieval and explicit links. Compare a semantic index only if replay shows a recurring selection failure it can address. [Existing evidence tools](../eye/project_review.py)

**Evidence contract.** Every review job records its trigger, review mode, plan hash, registry boundary, candidate fingerprint, journal watermark, shared scope, request hash, and rules and source IDs supplied. Pin selected file contents by hash. Reject reads that return a changed version, and record which originals were unavailable. Use the existing source IDs for Git, project conversations, and receipts with an explicit source type when IDs can overlap. A semantic finding carries the governing rule, observed effect, exact cited text or receipt, scope, and suggested next action. Host validation checks revision, applicable rule and exception, source IDs, quotes and candidate guards. Independent checks verify behavior where the plan makes it executable.

**Freshness and recovery.** The worker can finish after the candidate changes. Retain the completed result as historical and queue a fresh review when its guards fail. A current finding requires the same active revision and compatible candidate evidence. Revalidate exact candidate and evidence before an owner action or client delivery. Record the check receipt used to resolve a repair. Key jobs by revision, candidate, scope, mode and trigger watermark. Reuse IDs across retries, keep provider attempts visible, and treat interrupted sends with unknown billable usage according to existing reservation handling. Rebuild derived views and indexes from persisted state after restart.

**Capacity and consent.** Run reviews off the edit path. Reuse the current Savant budget ledger, file allowlist and separate conversation opt-in. Show an audit as queued, running, complete, late, stale, unavailable, or incomplete as applicable. Start with a proposed 32k total input budget for routine review and configure a separate deep budget per project. Budget the plan slice, instructions, receipts and tool results together, calibrate completion tokens on development fixtures, and track estimated versus provider-reported input and output. Escalation consumes the existing authorized allowance. A planning request follows the existing planning consent and spending path, with an explicit allowance before chargeable replanning is introduced. Preserve remaining approved spend across an intent-only rollover, including any unresolved reservations, using the existing ledger as the source for that calculation.

## Owner decisions and rollover

The cockpit finding shows the effective rule and its source, the observed effect and evidence, what review covered, and the available actions. A rule conflict or incomplete capture invites investigation. An independently verified repair or an explicitly approved revision records how the matter was handled.

| Owner action | Backend transition | Completion evidence |
| --- | --- | --- |
| **Steer back** | Create a repair request bound to the current finding, revision, candidate and assigned recipient. Generate a brief with the expected behavior, observed effect, affected paths and existing check. Use native advisory delivery where the client supports it and the operator has enabled it. Offer the same brief in the cockpit for manual use. | Record the delivery attempt and any acknowledgement separately. Observe the repair and run the approved check on the new candidate. Re-evaluate the cited obligation before marking the finding resolved. |
| **Adopt a scoped change** | Open a draft scoped amendment or exception with precise wording, source finding and affected outcomes, checks and assignments. The owner inspects the exact diff and approves its hash through Mission. | The next plan records the governing entry and supersession or exception link. The prior candidate and finding remain attributable to their original revision. Fresh checks verify the current candidate against the new plan. |
| **Replan** | Open a resumable planning session with the orchestrator and Savant. Seed it with the original goal, active plan, cited drift, intended new outcome, retained constraints, affected work and checks. Ask the owner about unresolved choices, then draft and critique the next Mission revision. | Present a deterministic diff of the vision, rules, scopes, milestones, dependencies, checks and policy. Approval records the exact proposal, links to the old revision, and flips the active register view. |
| **Defer or dispute** | Record the owner decision and reason. A dispute can attach counterevidence and reopen review. | The cockpit retains the open decision and coverage state for the next handoff. |

### Activation protocol

1. Freeze the proposal with its base plan hash, origin finding, candidate fingerprint, owner rationale, and proposed next plan. Validate the registry append, scope, check inputs and dependency graph. Extend the existing Mission diff to show new entries, affected scope, supersession, and exceptions alongside changed checks and journeys.
2. On approval, re-read the active plan and current origin evidence. Return a stale response if the base or evidence changed and require the updated diff to be inspected before approval. Commit the new snapshot and approval receipt in Mission's transaction. Duplicate submissions of the same approved proposal return the existing receipt. Concurrent changes to the base revision require rebase.
3. Let the watcher observe the new plan hash. Mark obsolete jobs, alerts, assignments, and acceptance records stale according to their existing guards. Record the historical finding and its owner disposition under the original revision. Publish new briefs and schedule rechecks. Start with Mission's existing fresh-verification behavior on every revision. Consider selective receipt reuse only after proving which evidence and dependencies remain equivalent.
4. Serve active and archived views by plan hash. Keep the initial plan as a comparison target after multiple revisions. On an old handoff, display both the ruling that applied then and the currently approved direction where relevant.

## Existing implementation to reuse

| Component | Available now | Proposed extension |
| --- | --- | --- |
| [Registry resolver](../eye/registry.py) and [Mission plans](../eye/mission_plan.py) | Append-only entries, authority checks, path scopes, exceptions and briefs | Compact view, startup projection, explicit source provenance and applicability metadata |
| [Mission approval](../eye/mission.py) and [Mission control](../eye/mission_control.py) | Versioned approved snapshots, approval hash, diff, advisory lifecycle and budget ledger | Finding-to-decision workflow, registry impact diff, proposal origin receipt and allowance continuity across rollover |
| [Supervisor](../eye/project_watch.py) and [Git evidence](../eye/project_files.py) | File observation, hook attribution, persistent jobs, handoff IDs and revision invalidation | Compact packets, review priority and evidence coverage, deep audit scheduling |
| [Savant review](../eye/project_review.py), [live review](../eye/project_live.py) and [history retrieval](../eye/project_history.py) | Bounded read-only repository tools, citation validation, background rule compilation and an optional fast edit path | Compact register input and background audit as review modes. Keep compiled interpretations keyed to approved sources and invalidate them when those sources change. |
| [Cockpit backend](../eye/project_board.py) and [process board](../viewer/process-board.js) | Loopback workspace and origin checks, review coverage, acceptance and allowance controls | Register and finding views, exact revision preview, owner actions and read-only archive |
| [Planning interview](../eye/project_planner.py) and [advisory delivery](../eye/project_advice.py) | Draft and critique with resumable state, guarded delivery with receipts | A next-revision planner that preserves the active plan inputs, and owner-approved repair delivery through the supported client capability |
| [Checks](../eye/project_checks.py) and [acceptance](../eye/project_acceptance.py) | Candidate-bound receipts, coverage, warning state and acceptance freshness | Link the owner decision to repair evidence or the new revision. Surface unresolved drift at acceptance using existing policy. |

The current planner validates initial version 1 proposals. Extend its draft and critique path to accept a base revision, while keeping version assignment, policy, approvals and registry history in host code. The current review packet includes the full approved plan. The compact path must use the scoped view plus a stable pointer to the approved plan, while the host still validates against the authoritative full snapshot. Measure the actual packet size to verify the change.

## Implementation sequence and acceptance

1. **Project start and read-only register.** Implement the deterministic projection, show the active revision in the cockpit, and cover new and legacy plans. Verify round-trip provenance and effective rules across scopes, amendments, exceptions, rescissions, rename and deletion evidence, and restart. Existing projects keep their approved plan and their supervision settings.
2. **Routine review and owner repair.** Use the compact packet through the existing supervisor and Savant adapter. Persist source coverage and a stable finding ID. Add **Steer back** with a candidate-bound brief and fresh verification. Test one clean edit, one drift, an obsolete result, duplicate delivery, and a client where only manual delivery is available.
3. **Scoped adoption and replanning.** Ship owner approval of a narrow amendment first. Add the resumed planning interview against a base revision next. Test two competing proposals, an owner declining activation, deep-review results arriving after rollover, a crash around approval, and re-opening an archived finding with the rule in force at its original boundary.
4. **Deeper retrieval and audit.** Enable original-source reopening and background audit on consented projects under approved limits. Give priority to unresolved or consequential handoffs and sample clean reviews to measure blind spots. Exercise scope changes in flight, excluded conversation, missing evidence, over-budget input, and provider timeout. The local projected register and checks continue through provider failures.

**First end-to-end fixture.** Use the existing offline-report journey. A hosted preview becomes the default and a later packaging change removes the local fallback. Component checks pass and a fresh-install offline export fails. Verify that the cockpit cites the owner requirement and both contributing changes. Replay the same candidate twice. In the first replay the owner asks for repair, the integrated offline check passes, and the approval hash stays the same. In the second the owner adopts an explicitly scoped network-dependent default. Verify the approved plan diff, preserved old snapshot, regenerated assignment, and fresh check for the new journey. Include a clean counterpart with the hosted preview optional and local export still working. [Project-mode fixture](PROJECT-ARCHITECTURE.md#first-vertical-slice)

**Evaluation.** Replay fixed candidates against register-only, register plus reopened sources, and complete eligible history with the same Savant version, output allowance, and independent labels. Include clean amendments, decisions already in the register, and cases that require an older tool result or receipt. Track verdict accuracy, complete evidence chains, false alerts, evidence gaps, preparation and review cost, and time to a validated finding. Then test native delivery separately on the same registered scenarios and measure acknowledgement before handoff, verified repair, and clean regressions. Use the existing replay harnesses and freeze the comparison before sampling new results. [Evaluation design](ROADMAP.md#test-when-long-context-makes-a-difference) · [Context sweep runner](../tools/context_sweep.py) · [Native trial driver](../tools/native_project_trial.py)
