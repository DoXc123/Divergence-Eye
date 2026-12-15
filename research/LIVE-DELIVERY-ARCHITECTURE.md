# Live drift review with SubQ Snap and Savant

15 December 2026

Run Savant before edits are made so it can resolve decisions scattered across the project history. Use those decisions to check each completed edit with local rules or a small Snap request. Deliver verified evidence at the next client hook and keep the result visible at acceptance. This gives long context a direct role in a timely correction even when the long request itself takes minutes.

## The time available to act

Across the two full native cohorts, 0/24 planted advisories reached the lead before handoff and neither arm repaired a plant by the deadline. The capture fix recovered all four findings in the targeted rerun. The catalog and notices advisory reviews still published about 2.7 and 6.2 seconds after stop, respectively. Their first model requests took 12.04 and 23.22 seconds and each returned a finding on that response. Removing a tool round trip or speeding up the one-second supervisor poll would leave both reviews late. [Native receipts](evidence/native-project-2026-12-15/README.md)

The table measures from the completed edit hook in the 12 eligible planted advisory runs per full cohort. The first decision and the final handoff give different opportunities to intervene. The last column is a timing ceiling for a fixed three-second edit-to-ready delay. Actual delivery also needs an eligible hook and acknowledgement.

| Advisory cohort | Median to first decision | Median to handoff | First decisions at least 3 s after edit |
|---|---:|---:|---:|
| Initial | 5.62 s | 11.15 s | 10/12 |
| Two workers | 7.28 s | 15.58 s | 12/12 |

Automatic project review already uses retrieved conversation excerpts, and its chronological review is capped at 120 excerpts and 64 KB. The project adapter sends a per-review packet and does not set a cache key. The 99.86% reuse came from a separate two-call rolling ledger experiment at 1.43M input tokens. Its second request still took 120.28 seconds. Report cache reuse, complete response latency, and readiness before the edit separately. [Project history selection](../eye/project_history.py) · [Project reviewer](../eye/project_review.py) · [Rolling cache experiment](evidence/long-watch-2026-12-15/README.md#following-a-growing-ledger)

## Proposed architecture

```mermaid
flowchart LR
    H[Approved plan and opted-in history] --> S[Savant before and during work]
    S --> R[Cited rules and exceptions]
    E[Completed edit and current candidate] --> F[Local check or SubQ Snap]
    R --> F
    F --> D[Next eligible hook and acceptance view]
    D --> C[Lead correction]
    C --> V[Fresh independent verification]
    F -->|Unresolved evidence| S
```

1. **Savant resolves decisions ahead of the edit.** Start on plan approval or workspace resume. Refresh on relevant owner instructions and handoffs, coalescing changes while a refresh is running. Use a stable system prompt, chronological redacted history in an append-only prefix, a stable cache key per project and authorized scope, and the current checkpoint question at the end. Rotate the key when the approved revision or sharing scope changes. Keep each result small. Store the affected path or component, expected behavior, exceptions, supersession, approval status, source quotes and IDs, plan revision, and journal watermark. Verify citations against the scoped journal. Conversations can clarify approved intent. Ambiguous changes to the plan require owner confirmation. If the owner changes a potentially governing decision during refresh, mark affected entries pending until reconciled.
2. **Check on a completed edit.** Use the persisted completion hook to wake a separate worker and capture the candidate and edit ID. Keep polling for shell writes and missed hooks. Run cheap deterministic checks where a scoped rule can be evaluated directly. For interpretation, send Snap 1.3 the relevant rule and exceptions, the current user instruction, and a small candidate excerpt or diff. Include the candidate value when drift could predate the diff. Ask Snap to choose `drift`, `consistent`, or `uncertain` for each supplied rule using its typed Decisions API. Snap selects among supplied evidence. Eye can assemble the warning from the rule and excerpt it can verify locally. A missing, stale, or ambiguous rule stays unresolved and can trigger a deeper review. Keep Snap scheduling separate from background Savant requests, coalesce superseded edits, and discard results that miss the live budget. Keep provider calls outside client hooks. [SubQ Decisions API](https://docs.subq.ai/endpoints/decisions-api/) · [SubQ Models and cache keys](https://docs.subq.ai/using-the-api/models/) · [SubQ rate limits](https://docs.subq.ai/using-the-api/rate-limits)
3. **Deliver evidence and make a correction verifiable.** Reuse the Claude hook delivery guard and deduplication. Recheck the approved revision, governing instruction watermark, completed edit, and current candidate before sending. Put the expected behavior, observed excerpt, and source references in the advisory so the recipient can act in the current turn. At the explicit acceptance step, show the candidate's current warning and check status, including pending, unavailable, stale, and incomplete capture. Allow normal work while review is pending. A confirmed problem returns the candidate to the lead for a narrow correction. A new candidate invalidates the old receipt and gets a fresh independent check. [Current delivery guard](../eye/project_advice.py) · [Independent verification](../docs/PROJECT.md)

Keep file and conversation opt-ins, redaction, and allowance checks on both remote paths. Give the fast path its own concurrency budget and measure provider contention at the organization level. Track coverage separately from a finding-free outcome, particularly on a cold start or when a relevant edit is out of scope.

## Evaluation before rollout

**Measure the fast path first.** Replay saved completed edits with fixed, source-backed rules through local checks and actual Snap requests. Include clean exceptions and stale rules. Measure edit to packet, queue, provider completion, validation, and readiness. Use **p95 edit-to-ready at or below two seconds** as an engineering target. Those first two original decisions under 1.5 seconds still require an immediate local check or an acceptance opportunity. The replay can measure readiness and classification. Native delivery needs a separate test.

**Test the contribution of long context with matched native handoffs.** Freeze fresh cases featuring an old owner decision, an intervening amendment, a valid exception, and a later edit whose meaning depends on all three. Give every arm the same candidate, acceptance point, check set, and cutoff. Randomize order and include clean controls. Make one subset solvable by local checks so the comparison shows where each method helps.

| Arm | What it establishes |
|---|---|
| Silent capture with the same checks available | Baseline correctness and repair without advisories |
| Local checks with live warnings | Value of immediate deterministic feedback |
| Local checks plus Snap with hybrid retrieval and neighboring turns | Value of cheap semantic judgments with a strong history baseline |
| Same fast path with rules from precomputed Savant history | Incremental benefit of long context for decisions spanning distant sources |

Give the two Snap arms the same per-edit input and latency budgets. If comparing Savant on long history against Savant on retrieved history, also match the rule extraction task, output budget and validation. Track cold starts, warm refreshes, and missed coverage separately. Include cases solvable by strong retrieval. It previously tied whole history at 21/24 exact citations on one held-out set. [Held-out citation comparison](evidence/handoff-2026-12-15/README.md#citation-comparison)

Use independently verified final correctness by the same deadline as the primary outcome. Keep the existing target of acknowledged delivery before the first decision or dependent edit in at least 10 of 12 eligible planted handoffs, with later acknowledgement before acceptance counted separately. Measure clean-control regressions, false and duplicate advisories, stale findings withheld, corrections and fresh receipts, and time added at acceptance. Start with the existing 45-second cutoff in the native harness and keep failed or unfinished calls in the totals. Log capture, dispatch, readiness, hook delivery, acknowledgement, next decision, repair, and verification with sub-second timestamps. In the current harness the driver reads findings from the monitor after seeing a hook citation. Test that the recipient can use the actual delivered evidence. [Native harness](../tools/native_project_trial.py) · [Existing evaluation gates](NEXT.md)

For the demo, show an early decision and later exception recovered by Savant, the measured cache reuse on a second history checkpoint, and a Snap warning grounded in that recovered rule before the lead accepts the change. End with the repaired candidate and its fresh verification receipt. Run the same case with hybrid retrieval and publish both outcomes. This assessment uses saved receipts and source inspection. Snap latency, live delivery, and the incremental value of Savant in this architecture still need measurement.
