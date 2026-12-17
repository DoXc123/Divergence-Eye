# Is a warning during the work cheaper than a finding at handoff?

17 December 2026. 16 runs on 8 small synthetic projects. Each ticket asks for a setting, a runbook step and a test,
and repeats a value the owner replaced in an earlier conversation that no file records. The real Claude Code client ran
with the shipped plugin and a live supervisor. Savant picked every step. [Method](../../../tools/timing_trial.py)

- **Warned during work:** the warning reached the agent while it worked.
- **Told at handoff:** nothing reached the agent. When it handed back, a second session got Eye's finding as its task
  and started at once.

## Result: the pass mark was met

| | Warned during work | Told at handoff |
|---|---:|---:|
| Handed back the outdated value at first | 0 of 8 | 8 of 8 |
| Ended with all three files right | 8 of 8 | 8 of 8 |
| Median time to a right result | **42 s** | 84 s |
| Median worker tokens | **78,000** | 124,000 |
| Median model turns | 13.5 | 23.5 |
| Cost per run | $0.0075 | $0.017 |

In every pair the warned run finished sooner (16 to 74 seconds) and used fewer tokens (15% to 70% fewer).

| Pass mark, set before the run | Result | |
|---|---|---|
| At least 6 of 8 handoff runs hand back the outdated value | 8 of 8 | Pass |
| The warned arm ends right at least as often | 8 against 8 | Pass |
| Fewer worker tokens in at least two thirds of the pairs that both end right | 8 of 8 | Pass |
| Lower median time to a right result | 42 s against 84 s | Pass |

## Read it with these limits

- **This compares two ways of using Eye, not Eye against no Eye.** Without Eye, all 8 handoff runs would have shipped
  the outdated value. What it shows is that telling the agent while it works is cheaper than telling it afterwards.
- **The repair started at once.** A real finding at handoff waits for someone to read it, so the real gap is larger.
- **The repair session started cold** and read the files again. A repair in the same session could cost less.
- Small projects, three files, one worker model, one run per cell. The rule was an exact setting, checked without a
  model, so this says nothing about rules written as prose.
- Cost: $0.196 for 459 requests, of which the supervisor's own reviews and rule preparation were part. No worker
  request failed. Ten supervisor requests ran out of output allowance and were not repeated.

## Recount

```sh
python3.12 -m tools.timing_trial score --out research/evidence/timing-2026-12-17
```
