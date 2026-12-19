# Does the revert result survive a second schema?

**Status: partly run. [Result](README.md).** Pass marks were fixed before the first request. `plan.json` records this file's digest, written before the first call. The plan was not committed first, so that order rests on our word.
Harness: [tools/second_schema_trial.py](../../../tools/second_schema_trial.py)

## Why

In the [lifecycle trial](../../../docs/REGISTER-LIFECYCLE-EVALUATION-2026-12-18.md#where-the-lead-comes-from), whole history restored the original value in 23 of 23 late reverts. A 200k-token reader with search restored 4 of 23. Two things could explain that without long context:

1. **The answer format.** Both readers returned corrections to a register. Another format might give another result.
2. **A hidden history.** The short reader was not shown superseded entries, although its own register usually held the original value.

## Design

The same synthetic 1M-token projects and the same model (Savant 1.4, medium reasoning). Seven projects, because the eighth has no saved starting register for the short reader. One attempt per arm. A failed run counts as zero.

| Arm | Reads | Answers in |
|---|---|---|
| `whole-ledger` | The whole conversation in one request, with no register | **New schema:** a full list of decisions in force, each with its state, exceptions, message and quote |
| `search-ledger` | Its saved register, the new messages in 150k parts, and up to 30k found by search | **New schema** |
| `search-live` | The same | The original corrections schema. A repeat of the published arm with today's code |
| `search-history` | The same, **plus the superseded entries of its own register** | The original corrections schema |

The trial's own grader scores every arm by rule. No model grades anything.

## Marks

1. **The schema does not explain the result** if `whole-ledger` gets at least 6 of 7 reverts right and at least 4 more than `search-ledger`.
2. **The hidden history explains the result** if `search-history` gets at least 6 of 7 reverts right. In that case the README must say that a short reader with the rule's history closes this gap.

All ten rule types, tokens, cost and failures are reported for every arm, whatever they show.

## Limits

Seven projects from one generator, one model and one run per arm. These are cases whose published result we had already seen, so this is a robustness check and not new confirmation. The cap is $3.

## Amendment, 19 December, before the replacement arm ran

`search-ledger` is **void**. The prompt asked for the whole list, the model returned only the rows that changed, and the harness replaced the list with that answer. Every unchanged rule was lost, so its scores describe our bug. We saw its first two results (2/10 each) and traced the cause with two separate calls before writing this.

`search-ledger-merged` replaces it. It asks for changed rows and merges them by rule name. The projects, the search, the grader and both marks stay the same, and mark 1 now compares against this arm. The void runs stay in the folder. `amendment.json` records the digest of this file before the arm's first call. `plan.json` holds the digest of the text above this section.
