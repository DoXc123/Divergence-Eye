# Does a register that remembers ended rules keep cheap checks accurate?

**Status: marks fixed before the first request.** No result may be cited until this folder reports one. `plan.json` records this file's digest and the cases before the first call. The plan was not committed first.
Harness: [tools/cold_review_ended.py](../../../tools/cold_review_ended.py)

## Why there is a second test

The [first test](../cold-review-2026-12-19/PLAN.md) failed one of its marks. The register had all 80 rules in force right, but checks from it got 134 of 160 judgments right, and reading everything got 158. Twenty-four of the 26 misses were about rules the owner had set and later withdrawn. In those six projects the new register did not mention them, so the check answered "unknown". In the two projects where the register did record the ending, all eight such judgments were right. On rules still in force, both readers got 126 of 128.

`eye import` now also asks for rules that were set and withdrawn, and shows them to the owner. This is a fix made after seeing that result, so it needs new projects. The first result stays published.

## Design

The same as the first test: eight synthetic projects of about 1.2M tokens, 20 changes each, the same model, prompts, scoring and handling of failures. Two things differ.

- **New projects:** seed `cold-3`, so values, timing and which rule gets which history are new.
- **The register request** carries the added paragraph (`register_check.ENDED`), as `eye import` now sends it.

Only `register` and `whole` run. `windows`, `search` and `recent` are in the first test.

## Marks

1. **The register is right:** at least 76 of 80 rules.
2. **Cheap checks lose nothing:** judging from the register gets at most 4 fewer of the 160 judgments right than `whole`, with at most 1% of its input tokens for each check.

Spending stops at $2.50. The result is published either way.

## Limits

The fix was aimed at one kind of rule that this generator always includes, at two in every ten. A real project may have fewer, so the gain there may be smaller. One generator and one model.
