# Do two outside models agree with our scores?

**Status: marks fixed before the first review.** No result may be cited until this folder reports one. Each reviewer's first call records this file's digest in `plan-<reviewer>.json`. The plan was not committed first.
Harness: [tools/mixed_review.py](../../../tools/mixed_review.py)

## Why

One vendor's model (Savant) wrote every register in the [lifecycle trial](../../../docs/REGISTER-LIFECYCLE-EVALUATION-2026-12-18.md), and our own code scored them. This asks two models from other vendors to judge the same registers: Claude Sonnet 5.5 and GPT-6.2 Sol.

## Design

- **Cases:** all 23 matched projects, with ten rules each, for whole history and for the 200k reader with search. That is 460 judgments per reviewer. When the [second-schema check](../second-schema-2026-12-19/PLAN.md) ends, its valid arms are reviewed the same way and reported separately.
- **What a reviewer sees:** every message that sets, changes, ends, questions or declines a rule, in order and word for word, and the rules each register has in force. The filler conversation is left out.
- **Blind:** registers carry shuffled letters. The packet holds no arm name, no answer key and no score. A reviewer first writes what is in force on each topic, then judges each register.
- **Independent:** each reviewer runs in a fresh session without tools or project settings, and never sees the other's answer.
- **Resolution:** a rule counts as right only when **both** reviewers say it is right. There is no third reviewer.

## Marks

1. **The result holds** if, counting only rules both reviewers call right, whole history leads by at least 8 points over all rules and by at least 15 of the 23 late reverts. Our code gave 11.7 points and 19.
2. **Our scorer is sound** if each reviewer matches it on at least 95% of the 460 right-or-wrong judgments.

Every disagreement is listed. Agreement between the reviewers is reported as a percentage and as Cohen's kappa.

## Limits

The reviewers check the scoring, not the reading. The registers still come from Savant and the projects from one generator. Reviewers see only the messages that matter, so this does not test finding them. They are models, not people.
