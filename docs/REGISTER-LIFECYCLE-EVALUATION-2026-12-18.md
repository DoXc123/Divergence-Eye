# Register lifecycle trial evaluation

**Interim report · 18 December 2026, rescored at 19:30 CET with 181 of 192 runs**

Savant 1.4 preserved more correct owner decisions when it read the whole conversation at both register creation and update. The whole-history approach led at all four history sizes among projects where both approaches returned a result. The gap was largest at 1 million tokens. At 2 million tokens, the gap was **8.3 percentage points on successful pairs** and **30 points under the trial’s preset scoring**, which gives failed runs zero credit. All preset marks pass on the recorded runs. Eleven runs are missing, and two of them could still change the 3M mark.

## What the trial tested

Eight synthetic projects were tested at each of four initial history sizes, from 300,000 to 3 million tokens. The history grew by 20% between register creation and update. Sizes are estimates: at the largest size, the API measured 3.08M to 3.18M input tokens for a whole-history update. Both readers used Savant 1.4 and were evaluated with the same rule checks. One reader used the whole history in a single request. The other worked in 150,000-token chunks within a 200,000-token context window and could retrieve up to 30,000 tokens from earlier messages before each chunk. The windowed reader is therefore already a large-context retrieval baseline, not a small-context model, which makes the matched lead conservative.

The protocol crossed the two creation methods with the two update methods. This evaluation focuses on the preset comparison between using whole history at both stages and using windowed reading with search at both stages. A rule earns credit when the register reflects the owner’s current decision, includes approved exceptions, and drops superseded or withdrawn instructions. Rejected proposals and advice serve as decoys.

## Accuracy when both readers returned a register

| Initial history | Matched projects | Whole history at both stages | Windowed reading at both stages | Whole-history lead |
| --- | ---: | ---: | ---: | ---: |
| 300K tokens | 5 | 48/50 (96.0%) | 41/50 (82.0%) | 14.0 pp |
| 1M tokens | 7 | 68/70 (97.1%) | 58/70 (82.9%) | 14.3 pp |
| 2M tokens | 6 | 56/60 (93.3%) | 51/60 (85.0%) | 8.3 pp |
| 3M tokens | 5 | 47/50 (94.0%) | 42/50 (84.0%) | 10.0 pp |
| All sizes | 23 | 219/230 (95.2%) | 192/230 (83.5%) | 11.7 pp |

Whole history scored higher on 20 of the 23 matched projects, tied on 3 and was lower on none. The matched comparison measures rule accuracy on the same projects and excludes pairs with a failed or pending result. Neither reader adopted any planted decoys in these matched projects. Percentage-point gaps use the unrounded scores.

## Results under the preset scoring

The protocol requires the whole-history approach to lead by at least 15 percentage points at 1M, 2M and 3M, and to adopt no more decoys at any size. A tie is allowed at 300K. The scorer gives recorded failures zero credit for all ten rules in an update and omits runs awaiting a result from the interim denominator.

| Initial history | Whole history at both stages | Windowed reading at both stages | Interim reading |
| --- | ---: | ---: | --- |
| 300K tokens | 77/80 (96.3%) | 41/50 (82.0%) | Three windowed updates pending |
| 1M tokens | 78/80 (97.5%) | 58/80 (72.5%) | 25-point lead, above threshold |
| 2M tokens | 75/80 (93.8%) | 51/80 (63.8%) | 30-point lead, above threshold |
| 3M tokens | 64/70 (91.4%) | 50/70 (71.4%) | 20-point lead, above threshold so far. One update pending per approach |

All eight projects per approach had recorded results at 1M and 2M. The windowed approach had one failed final update at 1M and two at 2M. Those failures contribute to the larger gaps under preset scoring. At 3M, one windowed update failed and one run per approach is missing, for different projects. If the missing whole-history run scored zero and the missing windowed run scored ten, the 3M lead would fall to 5 points, below the threshold. The marks at 1M and 2M have no missing runs. The recorded outputs in the two scored approaches contain zero decoy adoptions at every size.

## Run status and scope

- The retry pass holds **181 of 192 runs** and cost **$35.09** against the original **$60** cap. Earlier successful runs are included. The trial is not running now. Missing are seven runs at 300K and four at 3M.
- The active results include **12 error records**, scored as zero under the preset rule. The complete first pass, archived separately, had 58 error records out of 192.
- These results measure decision-register accuracy on synthetic histories with one model and one windowed implementation. The observed leads support a benefit from whole-history access in this trial. The tested project set and the unfinished retries limit how far that finding can generalize.

## Evidence

- The trial implementation defines the protocol and preset scoring. [Trial implementation](../tools/register_lifecycle_trial.py)
- The interim scores come from an offline scoring pass over the active saved runs. The matched table pairs successful records by project and history size. Active run records: `~/eye-live/lifecycle2/runs`; watchdog check-ins: `~/eye-live/lifecycle2-checkins.md`
- The first-pass archive preserves the original results before retries: `~/eye-live/lifecycle2-first-pass`
