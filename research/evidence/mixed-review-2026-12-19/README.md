# Two outside models agree with our register scores

**Both marks passed.** [Plan and marks](PLAN.md) · [Harness](../../../tools/mixed_review.py) · 19 December 2026

Savant wrote every register in the [lifecycle trial](../../../docs/REGISTER-LIFECYCLE-EVALUATION-2026-12-18.md), and our own code scored them. Here Claude Sonnet 5.5 and GPT-6.2 Sol judged the same registers, without knowing which reader made them and without seeing each other's answers.

| Right, of 270 | Whole history | 200K window with search |
|---|---:|---:|
| Our code | 258 | 226 |
| Sonnet | 258 | 226 |
| Sol | 258 | 227 |
| **Both reviewers** | **258** | **226** |

1. **The result holds: passed.** Counting only rules both call right, whole history leads by 11.9 points and by 23 of 27 late reverts (mark: 8 points and 15 reverts).
2. **Our scorer is sound: passed.** Sonnet matched it on 540 of 540 judgments and Sol on 539 (mark: 95%).

The reviewers agree with each other on 539 of 540 (Cohen's kappa 0.99). The one difference is a late revert in `rides` at 300K. Our code called it missing, Sonnet wrong and Sol right.

The plan named 23 matched projects. Four more finished before the review ended, so this covers all 27.

**What this does not show.** The reviewers checked the scoring and not the reading. They saw only the messages that matter, and they are models, not people. The projects still come from one generator.

```sh
python3 -m tools.mixed_review score
```
