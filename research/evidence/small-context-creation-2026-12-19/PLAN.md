# Is a register created with a small context worse?

**Status: paused before any request. The owner considers 32K too small, so this design may still change.** No result may be cited until this folder reports one. `plan.json` records this file's digest and the cases. The plan was not committed first.
Harness: [tools/small_context_creation.py](../../../tools/small_context_creation.py)

## What was known before

The whole-history side is not new. In the [cold review](../cold-review-2026-12-19/PLAN.md), Savant created registers for these eight projects in one read each and got 80 of 80 rules right. In the [lifecycle trial](../../../docs/REGISTER-LIFECYCLE-EVALUATION-2026-12-18.md), registers that a 200K reader created and kept up were worse, 226 against 258 of 270, but creation alone was a tie, 253 against 249 of 261. Those histories were scored before the late changes and reversals arrived. Here each register is created from a history that already contains them. So this test was chosen knowing that the whole read does well, and only the short readers can still surprise.

## Design

Eight synthetic projects of about 1.2M tokens (seed `cold-2`), ten rules each, some changed, reversed, excepted or withdrawn late. Every reader starts with no register, reads every message once, and uses Savant 1.4 with medium reasoning, the same register instructions and the same host checks.

| Reader | Sees at one time |
|---|---|
| `whole` (saved) | The whole conversation |
| `short-200k` | 150K tokens, the register so far, and up to 30K found with its own searches of earlier messages |
| `short-32k` | 20K tokens, the register so far, and up to 5K found with its own searches |

This varies how much one model sees. It does not test another, smaller model. One run per project. A refused request is sent again, another failure once more, and then the project scores zero.

## Scoring and marks

The lifecycle trial's grader, code only: a rule is right if the register states its current value and exceptions and nothing outdated.

For each short reader: **the small context creates a worse register** if it gets at least 5 points fewer rules right than `whole`, and an exact two-sided sign test over the eight projects gives p < 0.05. Otherwise it is a tie. Entries nobody decided and placeholders are reported too. Failed projects are also reported separately, so that a gap made of failures is visible. Spending stops at $4. All results are published.
