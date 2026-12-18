# Does the whole-record check correct a register that drifted?

18 December 2026. 40 checks on 8 synthetic projects with planted register faults, at about 100k, 1M and 2M tokens of
conversation, plus 16 checks that read only the last 200k tokens. Savant at medium reasoning, with the shipped
instructions and host checks. [Method](../../../tools/register_check_trial.py)

Each register started with five faults: a decision it never recorded, a rule the owner changed midway still in its old
form, a rule with a value the owner never gave, a missing exception, and a decision from the last few messages. Four
rules were already right. Three of them sat beside traps: an agent proposal the owner turned down, an owner musing, and a
later change already recorded.

## Result: the whole-record check corrects what it can read

| | Faults corrected | Right rules damaged | Cost |
|---|---:|---:|---:|
| 100k, whole conversation | 40 of 40 | 0 of 32 | $0.08 |
| 1M, whole conversation | 40 of 40 | 1 of 32 | $0.70 |
| 2M, whole conversation | 35 of 35, and 1 check failed | 0 of 28 | $1.20 |
| 1M, last 200k only | 8 of 40 (all late decisions) | 0 of 32 | $0.14 |
| 2M, last 200k only | 8 of 40 (all late decisions) | 0 of 32 | $0.14 |

- The damaged rule: "Drivers are not rated" became "Ratings are not used now" after the owner mused about ratings.
  It is an unneeded rewording that the owner would have to decline.
- The failed check reached its 16,000-token answer limit while reasoning over 1.7M tokens. The limit is now 32,000.
  It was not run again.
- No check adopted the agent proposal the owner turned down.

| Pass mark, set before the run | Result | |
|---|---|---|
| At least 80% of faults corrected at each size | 100%, 100%, and 35 of 40 at 2M counting the failure as none | Met in substance |
| At most one right rule damaged at each size | 0, 1, 0 | Met |
| At 1M and 2M, at least 30 points more early faults than the last-200k reader | 100% against 0% | Met |

The scoring script reports the 2M marks as failed because it requires all 8 checks to finish. Counting the failed check
as correcting nothing, 2M corrected 35 of 40 faults (88%).

## Read it with these limits

- **Do not cite the last-200k comparison as big beating small.** It was built to lose. Four of the five faults were planted further back than 200k tokens,
  so that reader could not see them. The fair comparison, where a small reader can reach the whole history through
  search, is the [register lifecycle trial](../register-lifecycle-2026-12-18/README.md).
- The planted decisions stand out from repetitive filler. Real conversations bury decisions more deeply.
- One grading word was wrong at first: the rides project's missing rule was matched on "confirmed", which the late rule
  also contains, so the last-200k reader was credited with a fix it did not make. Scoring now matches "phone" and grades
  the saved registers again. The whole-conversation numbers did not change.
- One author wrote the projects, the faults and the grader. Cost: $2.45 for 41 requests.
