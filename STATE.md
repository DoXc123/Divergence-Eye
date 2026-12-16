# STATE — Divergence-Eye
<!-- cap 80 lines. /handoff rewrites this file; history → archive/. Git facts are derived, never typed. -->
**Updated:** 2026-12-16 · session-stop

## Now
Roadmap Milestone 1 is implemented: client capability table, visible review coverage and an acceptance record bound to plan, candidate, changed paths, receipts, findings and coverage. Plans carry owner outcomes and revisions get a deterministic review. A2 now has expiring leases that serialize overlapping work, joint groups that require mutual review before completion, assigned-actor completion, restart-safe records, and a worktree coordinator that joins Git's worktree list with open leases, pending reviews and promised budget. A3 now records dependencies, blocked milestones, protected-check changes and cumulative lease plus review budgets, and an integrated journey is tested failing while its components pass, then recovering on fresh receipts. The 48-hour campaign stopped early after five cycles and 202 attempts (~$2.87 estimated); the field loop is collecting instead, with its snapshot in [research/FIELD-LOOP.md](research/FIELD-LOOP.md). A twelve-history matched context sweep found open history and the compact register both at 23/24 exact against 6/24 at the 200k cap (+70.8 points, bootstrap 95% [+50, +87.5]). Bounded reopening tied the register at 23/24; unbounded reopening fell to 20/24. A three-seed matched padding sweep at 16,384 output tokens kept open at 5/6 and the register at 5-6/6 while the 200k cut fell 4/6 → 0/6 → 0/6 across the 0.3M, 0.9M and 1.7M bins, with no truncated calls. A latest-confirmation reranking recovered the targeted case-20 citation miss but broke two other cases, netting 44/48 against the register's 45/48 over 24 histories. See [the sweep evidence](research/evidence/context-sweep-2026-12-16/README.md). The natural-history Study 3 harness is built, but my-app currently reports `remote False · share []`, so no natural history may be read or sent. Study 4 still needs a native client and harder cases where the silent arm can fail.

## Next
1. A3: show the integrated journey, blocked milestones, changed checks and budget detail in the cockpit beyond the summary line; add the optional merge gate where the owner grants it.
2. Delivery evidence: with an approved budget, rerun the native trial against the 10/12 timely-acknowledgement target.
3. Usefulness: run the five-user exercise (4 of 5 explain the rule, edit and check status unaided in five minutes).
4. Track B: model-neutral replay adapter, then isolated execution with independent isolation review.
5. Study 3: enable remote review and share scopes for my-app (or supply a consented history), then run `tools.natural_context` with register, 200k and open arms.
6. Study 4: run a native client on harder cases where the silent arm can fail, then score the final candidate independently.
7. When the field loop stops dispatching (2026-12-18T04:37:29Z): freeze evidence, score by family, preserve negatives, rescore the repository.

## Owner questions
- Approve model budget for the live native delivery rerun?
- Should another campaign run after the field loop, and with what budget and worker count?
- Which client should be the reference for OpenCode advisory parity?

## Live branches / WIP
- `session-stop`: A2 worktree coordination, the first A3 acceptance slice and the context sweeps, committed locally.
- background: `eye-field.service` is inactive now; `.eye/field-v1` holds the run that may resume until 2026-12-18T04:37:29Z. `eye-campaign.service` is inactive after stopping early.

## Owed human passes
- Real-client check: the browser check passes for all three client stubs, but no live client session has been observed since the receipt changes.
- Field loop: independent isolation review is pending, and the five-person usability exercise has not run.
- my-app supervisor is Watching with 11/12 milestones verified; `twenty-question-benchmark` is missing `benchmarks/responses/baseline_fr20.jsonl`.
