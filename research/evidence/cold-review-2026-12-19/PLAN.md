# One long read to create the register, then cheap checks: how accurate is it?

**Status: partly run. [Result](README.md).** Marks were fixed before the first request. `plan.json` records this file's digest, the prompts and the cases before the first call. The plan was not committed first.
Harness: [tools/cold_review.py](../../../tools/cold_review.py)

## Why

This is how Divergence-Eye works on a project that has a long conversation and no list of rules. Savant reads the conversation once and creates a compact register. Later checks use the register alone. Our earlier results tested the two halves apart.

## Design

- **Cases:** eight synthetic projects of about 1.2M tokens. They use the lifecycle trial's generator with a new seed (`cold-2`, the first that gives all eight projects usable values), so values, timing and which rule gets which history are new. Each has ten rules and 20 changes to judge: ten break the owner's decision in force and ten follow it. A wrong value is one the project used to have, or one that was only proposed, where such a value exists.
- **Model:** Savant 1.4, medium reasoning, the same judging prompt and answer format for every reader. Nobody is given a list of rules.

| Reader | Creates a register from | Judges the changes from |
|---|---|---|
| `register` (ours) | The whole conversation in one request, as `eye import` does | That register |
| `windows` | 150K-token parts with search, seeing past values as it goes | That register |
| `whole` | None | The whole conversation, read again for every check |
| `search` | None | Up to 190K tokens found with its own search terms, written in two rounds after reading the changes |
| `recent` | None | The newest 190K tokens |

- **Scoring:** code only. The lifecycle trial's grader scores both registers on ten rules per project. A judgment is right if a breaking change is called breaking or a following change is called following. "Unknown" is wrong. The cited message is right if it is one that set the decision in force.
- **Failures:** a request refused with HTTP 429 gave no answer, so it is sent again after a pause. A dropped connection or cut-off answer is tried once more. A second failure makes all 20 judgments wrong. An empty register is asked for once more, for both readers that create one, as `eye import` does.

## Marks

1. **The register is right:** `register` gets at least 76 of 80 rules right.
2. **Cheap checks lose nothing:** judging from the register gets at most 4 fewer of the 160 judgments right than `whole`, and uses at most 1% of its input tokens for each check.
3. **It beats a shorter reader** only if `register` gets at least 8 more judgments right than that reader and an exact two-sided McNemar test gives p < 0.05 after Holm correction over `windows`, `search` and `recent`. Otherwise we report a tie, or a loss if the other reader is ahead by the same standard.

Caught violations, false alarms, citations, tokens, requests, time and cost are reported for every reader. Spending stops at $5. All results are published.

## Limits

One generator and one model. Judgments within a project are related, so the tests are somewhat generous to whichever reader leads. The search terms are easy to guess, because a change names its topic. Every rule has one breaking and one following change in the same request, so a reader who settles one can often settle the other. The lifecycle trial already suggests that `windows` creates a register almost as well.
