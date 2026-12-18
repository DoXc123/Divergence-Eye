# Task: Audit the proposed next-steps plan for Divergence-Eye

**Repo:** `divergence-eye` (enqueue from inside it)
**Owner of this brief:** SubQ Savant session, for Seth
**Created:** 2026-12-16

## Goal

An independent, skeptical review of a plan for improving Divergence-Eye, written after a
four-axis audit of this repository. The reader is the owner, who will decide what to do
next. We want the gaps the plan misses, the items that are misordered or underspecified,
and the ones that should be cut. Do not re-audit the whole repository; audit the plan
against the repository and the evidence it already contains.

## Inputs

Read these in the tree before judging the plan. Cite path and line for every finding.

| Path | Why |
|---|---|
| `STATE.md` | current position, next list, owner questions, owed human passes |
| `docs/ROADMAP.md` | the longer architecture and experiment proposal the plan should align with |
| `docs/SCORECARD.md` | the repo's own 30.5/40 assessment on the same four axes |
| `docs/KNOWN-ISSUES.md` | the live warning the plan must not regress |
| `README.md`, `docs/PROJECT.md`, `docs/MISSION.md` | what the product claims and how it is operated |
| `research/CONTEXT-EXPERIMENTS.md` | proposed context studies, if present; the plan cites it for Study 1 bins |
| `research/README.md`, `research/FIELD-LOOP.md` | the evidence archive and the live field run |
| `docs/AUDIT-2.md`, `docs/PROJECT-AUDIT-2026-12-15.md` | earlier audits, so this one does not repeat them |

The branch may move while you read. Verify each claim against the tree you have; do not
trust this brief's summary of the repo.

## The plan under audit

Verbatim, as proposed:

> **P0 · This session, no new budget**
> 1. Land the current branch and restore a trustworthy suite. The `session-stop` branch
>    has uncommitted WIP (register views, field tools), and the suite is not
>    deterministic: test counts varied (1337/1340) and order-dependent errors appear that
>    pass in isolation. Commit the WIP, run `sh bin/eye verify` and the suite, then
>    `/ship`. Acceptance: two consecutive full-suite runs with identical counts and zero
>    failures. First step: commit the hermetic `test_campaign` fix, then bisect the
>    residual `KeyError: 'checks'` by running modules in reversed/shuffled order.
> 2. Consolidate the entry points. A new user meets `README`, `docs/PROJECT.md`,
>    `docs/MISSION.md`, `viewer/README.md`, `AGENTS.md` and `ROADMAP` with overlapping
>    scope. Keep README short, make `docs/PROJECT.md` the single operator guide, and move
>    research detail behind `research/README.md`. Acceptance: one "start here" path,
>    every other doc reachable in one hop.
> 3. Break up `eye/live.py` (2,523 lines). Split the watcher, review dispatch and delivery
>    into modules behind the existing tests. Acceptance: no behavior change, suite green,
>    largest module under ~800 lines.
>
> **P1 · Evidence that raises Originality and Technicality (small budget)**
> 4. Trace one advisory end to end per client. Instrument emission → hook selection →
>    delivery → lead receipt for Claude Code, Codex and OpenCode, and publish p95
>    readiness, missed events and false blocks. Acceptance: a table per client with
>    counts, not anecdotes. Dependency: one live session per client.
> 5. Run the two-lead acceptance comparison. Give two replacement leads the same
>    history, search, checks and time. One gets a strong shared decision log; the other
>    gets Eye's resolved scope, dependency state and stale receipts. Include a revoked
>    exception, a valid exception and an obsolete pass. Acceptance: correct
>    accept/repair/escalate decisions, evidence quality and final work, with cases where
>    the log alone suffices published as ties.
> 6. Run the powered context comparison on fresh histories. Use
>    `research/CONTEXT-EXPERIMENTS.md` Study 1 bins (≤16k, 80–150k, 400–800k,
>    1.5–2.5M), fresh repositories, blinded adjudication, and a
>    register-with-bounded-reopening arm. Acceptance: preregistered decision rule
>    (≥15-point gain, lower bound above zero, ≤+5 false alerts per 100 clean handoffs).
>    Dependency: owner-approved model budget and a frozen case manifest.
>
> **P2 · Usability (needs people)**
> 7. Run the five-user exercise. Target 4/5 explaining the governing rule, the disputed
>    edit and check status unaided in five minutes. Fix the top two friction points.
>    Dependency: five participants; none observed so far.
> 8. Demonstrate one complete owner journey. The offline-report example: a candidate
>    whose component suites pass but whose owner journey fails, the contributing earlier
>    changes, and a repaired candidate with fresh receipts.
>
> **P3 · Trust and scale (bigger bets, do after the above)**
> 9. Make receipts tamper-evident. Hash-chain the journal and acceptance log; offer
>    optional signing. Document the trust boundary plainly rather than implying more.
> 10. Cross-worker attribution. Identify authors from hooks where possible and record
>     unknown where not; never infer causal order from wall clocks alone.
> 11. Independent isolation review, then Track B (replay adapter → isolated execution →
>     independent scoring).
> 12. Natural-drift cohort and the randomized live intervention trial before any
>     prevention claim.
>
> **Explicitly defer:** the merge gate, multi-repository coordination, and the
> 20M-token architecture until #4–#6 produce evidence.

## Questions to answer

1. **Gaps.** What is missing entirely from the plan that this repository's state,
   roadmap or known issues make important? Consider at least: security and untrusted
   input, privacy and data retention, packaging and release, contributor onboarding,
   reproducibility of the published evidence, performance and storage growth, and the
   trust boundary. Name only gaps you can tie to a file or a recorded result.
2. **Ordering.** Which items are in the wrong priority? Give the specific dependency or
   risk that argues for a different order.
3. **Sharpness.** Which acceptance criteria are unmeasurable, ambiguous or too weak to
   tell success from a tie? Rewrite the worst three so they could be checked by someone
   else.
4. **Redundancy.** Which items repeat work already on `STATE.md`, `docs/ROADMAP.md` or an
   earlier audit, and what is the genuinely new part?
5. **Evidence design.** For items 5 and 6, are the comparison, controls and decision
   rule adequate? Name confounds, power concerns and ways the result could mislead.
6. **Cut list.** What should be dropped or deferred further, and why?
7. **Risk register.** Rank the top risks to executing the plan (technical, evidentiary,
   people, budget, concurrent work) with a mitigation for each.

## Output

**Exactly one file**, at this path:

`runs/2026-12-16-plan-audit/REPORT.md`

No code may change. This is a document task: a report that edits code has exceeded its
brief. The relay report file (`archive/relay/<task-id>.md`) is handled separately by the
worker and is always in scope.

Structure the report as: a one-paragraph verdict, then a ranked findings table
(`severity`, `finding`, `path:line`, `verified or inferred`, `recommendation`), then the
detailed sections behind the seven questions, then a proposed revised P0–P3 ordering.
Keep it under about 4,000 words.

## Ground rules

- **Verify every claim against the tree.** The branch may have moved since this brief was
  written.
- **Absence of output is not evidence of absence.**
- **Do not fabricate.** No invented citations, metrics or file contents. "I could not
  determine this" is valid.
- **Cite a path and a line for every claim.**
- **Do not defer to an earlier task's summary.** Read the diff and the tree.
- **Separate what you verified from what you inferred.**
- **Do not start long-lived servers or touch the live `.eye/` state.** It belongs to a
  field run that may still be collecting.

## Done means

- [ ] `runs/2026-12-16-plan-audit/REPORT.md` exists.
- [ ] `git status --porcelain` shows that file and the relay report, nothing else.
- [ ] Every finding names a path, and where it applies, a line.
- [ ] Findings are ranked, with human-decision items called out.
- [ ] The report proposes a revised ordering, not just criticism.

## Notes

- The repository is under active concurrent work: a separate session commits to
  `session-stop` while this runs. Base your reading on the checked-out tree and say when
  something may already have changed.
- The existing scorecard is a self-assessment. Treat its scores as a claim to check, not
  a fact.
- Budget and people are real constraints: items 5–7 cannot run without the owner's
  money or participants.
