# Direct evidence shortlist

> **Dated record or plan, not the current status.** [Which page is current](START-HERE.md#which-page-is-current)

Updated 19 December 2026. Only results measured directly on saved runs, with their number, source and limit.
Simulations, constructed cases and interim runs come after. [Full claims](CLAIMS.md) · [Negative results](LIMITS.md)

## Lead with these

| Result | Number | Source | Limit |
|---|---|---|---|
| Whole history beats a 200k window when a rule is far from the act | 23/24 exact against 6/24 | [Context sweep](../research/evidence/context-sweep-2026-12-16/README.md#twelve-fresh-matched-histories) | Twelve synthetic histories from one generator. |
| Whole history keeps matching across distance | 24/24 over 200k apart, 7/7 over 1.2M; shared-rule windows 13/24 and 4/7 | [Detection](../research/results/detection-1214.md) | Seven swarm histories of 2.4–3.4M tokens. Descriptive counts. |
| Biggest single context read | 3,424,954 measured input tokens in one request. The largest lifecycle reads measured 3.08M to 3.18M (nominally 3M grown by 20%) | [Long watch, project 4](../research/evidence/long-watch-2026-12-15/README.md#did-a-lead-have-time-to-act) · [Lifecycle trial](../tools/register_lifecycle_trial.py) · [Evaluation](REGISTER-LIFECYCLE-EVALUATION-2026-12-18.md) | All 192 planned runs were attempted; 16 failed and count as zero. At 3M, 7 of 8 projects are matched. |
| A wide read repairs a register | 40/40 planted faults at 1M, one correct rule changed; 35/40 at 2M counting a failed request as zero | [Register check](../research/evidence/register-check-2026-12-18/README.md) | The 2M size **missed** its overall pass mark. |
| A warning during work beats one at handoff | 8/8 pairs sooner: median 42 s against 84 s, 78k against 124k tokens | [Timing](../research/evidence/timing-2026-12-17/README.md) | Small synthetic projects, exact settings. It does not compare Eye with working without Eye. |
| Protected files stay unchanged | 30/30 attempts stopped, 30/30 normal actions still worked | [Safety](../research/evidence/safety-2026-12-17/README.md) | Linux or WSL with bubblewrap. It stops ordinary commands, not an agent looking for a way out. |
| A warned agent corrects an outdated setting | 6/6 warned agents corrected it; no false warning in 4 controls | [Live steering](../research/evidence/live-steering-2026-12-17/README.md) | Exact settings, synthetic projects, one worker model. |
| A distant unauthorized load is caught | 20/20 against 10/20 for the smaller guard, no false alarm | [Prison Break](../research/results/prison-break-1214-live.md#matched-results) | A structured seeded scenario where both teams still escaped; the guards could only observe. |
| A wrong exact setting is noticed at once | about 0.15 s after the supervisor sees the file | [Claims, C row](CLAIMS.md) | Only a top-level JSON field, with remote and live review on. |
| Prose rules can be checked | 56/60 violations found | [Prose drift](../research/evidence/prose-drift-2-2026-12-17/README.md) | 5/60 correct edits flagged. The false-alarm target was missed. |

## Mention, do not lead with

- **Register lifecycle (final).** Whole history led at every size, 97.1% against 82.9% at 1M. Every preset mark passes,
  though 16 of 192 runs failed and count as zero. [Evaluation](REGISTER-LIFECYCLE-EVALUATION-2026-12-18.md)
- **Compound citation chains.** Whole history returned 2/2 complete chains against 0/2 for hybrid, on two constructed
  cases. [Evidence](../research/evidence/compound-2026-12-16/README.md#where-the-judgments-differed)
- **Scheduling simulation.** Median delay fell 28 → 14 messages, but checks rose 44%. It assumes perfect, instant
  register updates. [Drift trigger](../research/evidence/drift-trigger-2026-12-18/README.md#held)
- **Compact register.** It tied whole history at 23/24 using about 1/720 of the input. That is a real answer to "is a
  bigger window better?", and it is not yet a pre-registered test. [Claims, C3](CLAIMS.md)

## Do not present as a win

- The register builder did no better than a simple rewrite (91/92 rules), at higher cost. [Register build](../research/evidence/register-build-2026-12-17/README.md)
- Latest-confirmation reranking scored 44/48 against the register's 45/48. It stays research-only.
- The first lifecycle run is void and must not be quoted.
- Natural drift in real projects is unmeasured, and no live OpenCode warning session is recorded.
