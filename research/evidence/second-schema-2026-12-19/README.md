# Does the revert result depend on the answer format or on hidden history?

**Partly run. Mark 1 is open, mark 2 was not met.** [Plan, marks and amendment](PLAN.md) · [Harness](../../../tools/second_schema_trial.py)

In the [lifecycle trial](../../../docs/REGISTER-LIFECYCLE-EVALUATION-2026-12-18.md#where-the-lead-comes-from), whole history restored the original value after 27 of 27 late "go back to the original" requests, and a 200K reader with search after 4 of 27. (When this test was planned, 23 projects had finished and the counts were 23 and 4.) This repeats seven of those projects at 1M tokens with a new answer format, and with a short reader that can see each rule's past values.

| Reader | Late reverts right | Rules right | Runs that failed |
|---|---:|---:|---|
| Whole history, new format, no starting register | 6 of 7 | 61 of 70 | None. `meters` returned an empty list, so it scores 2 of 10 |
| 200K with search, original format | 1 of 7 | 53 of 70 | `rides`: connection dropped |
| 200K with search **and past values** | **5 of 7** | 54 of 70 | `backups`: connection dropped |
| 200K with search, new format, repaired | 0 of 3 so far | 17 of 30 so far | `rides`: rate limit |

Failed runs count as zero, as planned. On finished runs alone, the reader with past values restored **5 of 6** and got 54 of 60 rules right.

**What this means**

- **Past values explain most of the revert gap.** The short reader missed the original value mainly because it was not shown it. The preset mark needed 6 of 7 and one run failed, so the mark was not met, but we do not rest anything on that. Do not cite 27 against 4 as proof that reverts need a long context.
- **The new format did not change the whole-history result** in six projects. In the seventh the model returned nothing. `eye import` now asks again after an empty answer.
- **Mark 1 is open.** It compares against the repaired arm, which has three of its seven runs.

**What went wrong.** The first version of the new-format short reader lost unchanged rules because of a bug in our harness. Its runs are void and kept in `runs/`. The repaired arm stopped at a rate limit that our own parallel job helped to cause.

Seven projects from one generator, one model, one run per arm, and cases whose earlier result we had seen.

```sh
python3 -m tools.second_schema_trial score
```
