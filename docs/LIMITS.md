# Limits and negative results

Updated 18 December 2026. Every result here argues against the product or narrows a claim. They stay published. A run marked void must not be quoted at all. [What the evidence supports](CLAIMS.md) · [Research archive](../research/README.md)

## Reading and memory

| Result | What it showed | Where |
|---|---|---|
| Unbounded reopening lowered exact recall | 20/24 against the compact register's 23/24, using 173,202 input tokens against 51,198 | [Context sweep](../research/evidence/context-sweep-2026-12-16/README.md#register-with-reopening) |
| Bounded reopening removed the regression but added no recall | 23/24 at 82,759 input tokens against 23/24 at 51,198 | [Context sweep](../research/evidence/context-sweep-2026-12-16/README.md#register-with-bounded-reopening) |
| Latest-confirmation reranking did not beat the register | 44/48 pooled against 45/48. It recovered its target case and broke two others | [Context sweep](../research/evidence/context-sweep-2026-12-16/README.md#latest-confirmation-selector) |
| More raw history did not help on the first case | 32k, 1M and hybrid each found 1/2; the 200k and open arms returned no verdict under a 4,096-token allowance | [Context sweep](../research/evidence/context-sweep-2026-12-16/README.md#results) |
| A 200k window loses distant evidence | 6/24 exact against 23/24 for open history. With padding, it fell from 4/6 to 0/6 once the early decision was pushed away | [Matched padding](../research/evidence/context-sweep-2026-12-16/README.md#three-seed-matched-padding-with-a-calibrated-allowance) |
| The register builder is no better than a simple rewrite | 91/92 rules right after an independent reading, at higher cost and no accuracy gain | [Register build](../research/evidence/register-build-2026-12-17/README.md) |
| Hybrid retrieval returned no complete citation chains | At gaps above 2.1M tokens it caught both violations and approved both valid endings, but returned 0/2 exact chains. Whole history returned 2/2 and ran out of output on one valid ending | [Compound study](../research/evidence/compound-2026-12-16/README.md#where-the-judgments-differed) |

## Delivery and timing

| Result | What it showed | Where |
|---|---|---|
| Long-history reviewers missed every deadline | 0/24 warnings arrived before the decision point | [Long watch](../research/evidence/long-watch-2026-12-15/README.md) |
| A correct answer can arrive too late | A wider read can be right and still miss the handoff it was meant to protect | [Timing study](../research/evidence/timing-2026-12-17/README.md) |
| Live warnings are untested in OpenCode | The plugin path is wired, but no live OpenCode session has received one | [KI-015](KNOWN-ISSUES.md) |

## Detection quality

| Result | What it showed | Where |
|---|---|---|
| Prose-rule review missed its mark twice | 56/60 violations found and 5/60 correct edits flagged on fresh synthetic edits | [Prose drift](../research/evidence/prose-drift-2-2026-12-17/README.md) |
| The 2M register check missed its pass mark | 35/40 faults counting one failed request as zero, and one correct rule changed at 1M. The last-200k comparison was built to lose and says nothing about big against small | [Register check](../research/evidence/register-check-2026-12-18/README.md) |
| Guards could observe but not intervene | Both teams escaped Prison Break. A keyed lookup later recovered every ruling | [Prison Break results](../research/results/prison-break-1214-live.md) |
| Natural drift in real projects is unmeasured | There is no adjudicated natural sample. Study 3 waits for an owner's consent | [Claims](CLAIMS.md) |
| The 48-hour campaign stopped early | Five cycles and 202 attempts, short of the planned run | [Campaign record](../research/CAMPAIGN.md) |

## Runs that cannot be cited

- The first register lifecycle run is void. It blocked every reader from reverting to an early value, and about one answer in ten hit its output limit. Its numbers, including 95% against 88% at 300k and 90% against 89% at 1M, mean nothing. [Why](../research/evidence/register-lifecycle-2026-12-18/README.md#the-first-attempt-is-void)
- The [lifecycle evaluation](../docs/REGISTER-LIFECYCLE-EVALUATION-2026-12-18.md) is interim. It covers 181 of 192 retry runs, and two missing 3M runs could still change its overall pass. Do not quote it as a finished trial.
- The register check trial's last-200k comparison is not evidence that a big reader beats a small one. Four of five faults were planted beyond 200k tokens by construction.
- One invalid reply in the twelve-history sweep stays in the denominator as a failure.

These are early results on explicit rules in synthetic or constructed settings. They do not establish prevention, intent, or reliable detection in real work.
