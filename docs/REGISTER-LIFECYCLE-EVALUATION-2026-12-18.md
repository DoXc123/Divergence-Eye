# Register lifecycle trial evaluation

**Final report · 19 December 2026. All 192 planned runs were attempted and 16 failed. Every preset mark passes.**

Savant 1.4 preserved more correct owner decisions when it read the whole conversation at both register creation and update. The whole-history approach led at all four history sizes among projects where both approaches returned a result. The gap was largest at 1 million tokens. At 2 million tokens, the gap was **8.3 percentage points on successful pairs** and **30 points under the trial’s preset scoring**, which gives failed runs zero credit. At 3 million tokens the preset lead was 20 points. All preset marks pass.

## What the trial tested

Eight synthetic projects were tested at each of four initial history sizes, from 300,000 to 3 million tokens. The history grew by 20% between register creation and update. Sizes are estimates: at the largest size, the API measured 3.08M to 3.18M input tokens for a whole-history update. Both readers used Savant 1.4 and were evaluated with the same rule checks. One reader used the whole history in a single request. The other worked in 150,000-token chunks within a 200,000-token context window and could retrieve up to 30,000 tokens from earlier messages before each chunk. The windowed reader is therefore already a large-context retrieval baseline, not a small-context model, which makes the matched lead conservative.

The protocol crossed the two creation methods with the two update methods. This evaluation focuses on the preset comparison between using whole history at both stages and using windowed reading with search at both stages. A rule earns credit when the register reflects the owner’s current decision, includes approved exceptions, and drops superseded or withdrawn instructions. Rejected proposals and advice serve as decoys.

## Accuracy when both readers returned a register

| Initial history | Matched projects | Whole history at both stages | Windowed reading at both stages | Whole-history lead |
| --- | ---: | ---: | ---: | ---: |
| 300K tokens | 7 | 67/70 (95.7%) | 59/70 (84.3%) | 11.4 pp |
| 1M tokens | 7 | 68/70 (97.1%) | 58/70 (82.9%) | 14.3 pp |
| 2M tokens | 6 | 56/60 (93.3%) | 51/60 (85.0%) | 8.3 pp |
| 3M tokens | 7 | 67/70 (95.7%) | 58/70 (82.9%) | 12.9 pp |
| All sizes | 27 | 258/270 (95.6%) | 226/270 (83.7%) | 11.9 pp |

Whole history scored higher on 23 of the 27 matched projects, tied on 4 and was lower on none. The matched comparison measures rule accuracy on the same projects and excludes pairs with a failed result. Neither reader adopted any planted decoys in these matched projects. Percentage-point gaps use the unrounded scores.

## Where the lead comes from

Each project has ten rules, one for each kind of history the protocol defined before the first run. This breakdown was made after the results were known, so it describes the lead and is not a preset test.

| What happened to the rule | Whole history | Windowed reading with search |
| --- | ---: | ---: |
| **Late request to go back to the original value** | **27/27** | **4/27** |
| Exception added late | 24/27 | 21/27 |
| Withdrawn early | 27/27 | 24/27 |
| Exception added early | 25/27 | 23/27 |
| Changed early | 27/27 | 26/27 |
| Changed late | 27/27 | 26/27 |
| Withdrawn late | 20/27 | 21/27 |
| Kept, agreed with a short “yes”, or new late | 81/81 | 81/81 |

Reverts account for 23 of the 32 decisions between the two readers. On the other nine kinds the score was 231/243 (95.1%) against 222/243 (91.4%), and the windowed reader did better on late withdrawals.

The owner's request names the topic but not the value: “Please go back to the original booking cutoff we set at the very start of the project.” In 20 of its 23 misses the windowed reader asked the owner for the original value, which is the safe thing to do. In 3 it did not ask.

**Main caveat.** In 22 of those 23 misses the original value was already in the windowed reader's starting register, as a superseded entry. Both readers are shown only the entries in force, so it could not see it. In a [follow-up on seven of these projects](../research/evidence/second-schema-2026-12-19/README.md), a windowed reader that was also shown superseded entries restored 5 of the 6 reverts that finished, and a seventh run failed. Most of the revert gap therefore comes from what the reader was shown, not from the length of its context.

## When only the update differs

The trial crossed both ways of creating a register with both ways of updating it, so the update can be compared alone. Here both readers start from **the same register**, written by one whole-history read, and the project then grows by 20%. The whole-history update goes through the product's own correction code, [`register_check.correct`](../eye/register_check.py). This comparison was chosen after the results were known and has no preset mark.

| Initial history | Matched projects | Updated with the whole history | Updated with 200K and search |
| --- | ---: | ---: | ---: |
| 300K tokens | 8 | 77/80 | 66/80 |
| 1M tokens | 8 | 78/80 | 68/80 |
| 2M tokens | 7 | 66/70 | 56/70 |
| 3M tokens | 8 | 74/80 | 70/80 |
| **All sizes** | **31** | **295/310 (95.2%)** | **260/310 (83.9%)** |

The whole-history update was ahead in 25 cases, tied in 6 and behind in none. It led on all eight projects when their sizes are added together (exact two-sided sign test, p = 0.0078).

- **Where the lead comes from.** Late requests to go back to the original value were right in 31/31 against 5/31. On the other nine kinds it was 264/279 (94.6%) against 255/279 (91.4%). The main caveat above applies here too: the windowed reader was not shown superseded entries.
- **The lead does not grow with size.** It was smallest at 3M tokens.
- **It costs more.** These whole-history updates cost $7.51 against $1.80, with a median of 25 minutes against 6. Times depend on the service's load.
- **It also helps a register the windowed reader wrote.** From that start, the whole-history update got 215/230 right and the windowed update 189/230, in 23 matched cases.
- **It overlaps the preset comparison.** Both use the same runs with whole history at both stages.

Recount it with `python3 -m tools.lifecycle_matched` (under `updates`).

## Entries nobody decided

Some registers had entries in force that matched none of the project's rules. We counted them in every saved register, grouped by the reader that last changed it. The count was made after the results were known.

| Last reader | Registers | With stray entries | One-off tasks turned into rules | Real rule overwritten by a placeholder |
| --- | ---: | ---: | ---: | ---: |
| Whole history | 89 | **1** | 3, all inherited | 0 |
| 200K window with search | 87 | **12** | 35 | 10 |

The first kind is drift in the plain sense: the owner asked for one-off work, never called it a rule, and the register made it one. “Please add logging around the flat list so we can debug it” became the standing rule “Logging is added around the flat list for debugging.” All 35 belong to one project. The windowed reader put three in when it created that register at 3M tokens, and had 32 in force after updating it. So this shows that it can happen and not how often.

The whole-history reader created none. When it updated that same windowed register, it left the three entries it was given in force. A wide read did not clean up what was already there.

The second kind followed the late request to go back to an original value. The windowed reader replaced the rule with the word “unclear”, or once “Filters”, so the register no longer held any value. The shipped register builder has since been changed to refuse “unclear” and similar placeholders and ask the owner instead. These runs predate that check.

[`tools/lifecycle_matched.py`](../tools/lifecycle_matched.py) lists every entry. Registers from the same project are related, so the counts are not independent samples.

## Results under the preset scoring

The protocol requires the whole-history approach to lead by at least 15 percentage points at 1M, 2M and 3M, and to adopt no more decoys at any size. A tie is allowed at 300K. The scorer gives failures zero credit for all ten rules in an update.

| Initial history | Whole history at both stages | Windowed reading at both stages | Reading |
| --- | ---: | ---: | --- |
| 300K tokens | 77/80 (96.3%) | 59/80 (73.8%) | 22.5-point lead. Only a tie was needed |
| 1M tokens | 78/80 (97.5%) | 58/80 (72.5%) | 25-point lead, above threshold |
| 2M tokens | 75/80 (93.8%) | 51/80 (63.8%) | 30-point lead, above threshold |
| 3M tokens | 74/80 (92.5%) | 58/80 (72.5%) | 20-point lead, above threshold |

The whole-history approach had no failed update. The windowed approach had one each at 300K, 1M and 3M and two at 2M. Those failures widen the gaps under preset scoring: among projects where both finished, the leads are 8 to 14 points and would miss the 15-point threshold. The recorded outputs in the two scored approaches contain zero decoy adoptions at every size.

## Run status and scope

- The retry pass holds **all 192 runs** and cost **$36.34** against the original **$60** cap. Earlier successful runs are included. The last 11 ran on 19 December with the same plan and code.
- The results include **16 failed runs**, scored as zero under the preset rule. One was refused with HTTP 429 because our own other tests were using the same key. It is in neither of the two scored approaches. The complete first pass, archived separately, had 58 error records out of 192.
- These results measure decision-register accuracy on synthetic histories with one model and one windowed implementation. The observed leads support a benefit from whole-history access in this trial. The tested project set and the failed runs limit how far that finding can generalize.

## Evidence

- The trial implementation defines the protocol and preset scoring. [Trial implementation](../tools/register_lifecycle_trial.py)
- The scores come from an offline scoring pass over the saved runs. The matched tables pair successful records by project and history size. [Run records and how to recount them](../research/evidence/register-lifecycle-2026-12-18/README.md#recount)
- The first-pass archive preserves the original results before retries: `~/eye-live/lifecycle2-first-pass`
