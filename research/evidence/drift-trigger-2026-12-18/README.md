# When to check the register against the whole conversation

18 December 2026. **Keep the message score advisory.** On the held-out families, a threshold of 4 with the count backstop cut the median wait from 28 to 14 messages and from 6,675 to 3,293 tokens. It raised the number of checks from 1,931 to 2,785 over the same conversations, an increase of 44%. Every tested combined policy exceeded the allowed check rate. The default `DRIFT_THRESHOLD = None` leaves the handoff and owner-message limits in place.

This was an offline simulation on synthetic, templated conversations. Keyword signals may fit the templates’ phrasing. **These results provide no evidence about real histories.** The separate live triggers for three distinct Savant findings and for a cited owner correction that survives a focused review were added at the owner's request. The simulation contains neither kind of review result and makes no estimate of their cost or accuracy.

## Method

Run from the checkout with Python 3.12. The replay needs no key and makes no model requests.

```sh
python3.12 -B -m tools.drift_trigger_replay --handoffs 10 20
```

[Replay](../../../tools/drift_trigger_replay.py) imports the [lifecycle generator](../../../tools/register_lifecycle_trial.py). Each family runs at 300k, 1M, 2M and 3M, including the final 20% growth. The training families were library, clinic, shop and rides. The held-out families were meters, tickets, backups and payroll. Each split has 16 histories, 288 decisions and 64 decoys.

- Start with an empty register. At each check an ideal reader adds decisions through the current owner message, using the generator's oracle and the real register builder. The scorer sees only the register from the preceding check and new message text. No future decisions enter the index. Checks finish immediately and the simulated register updates without approval delays.
- Count each decision at its owner turn, including the owner's agreement after an agent suggestion. Include initial sets because a register check can recover missing rules. The last two columns also show the median for changes, agreements, exceptions, reverts, withdrawals and late additions alone, excluding the eight ordinary initial sets per history. Rejections, speculation and quoted suggestions never count as decisions.
- Emit a handoff every K agent messages. Counts fire at 8 handoffs or 30 owner messages. Drift accumulates until the threshold. Both fires at the first of those conditions and resets all counters together. The prompt limit always precedes the handoff limit here, so both K values give identical results.
- Measure from the end of the deciding message to the end of the next triggering message, using all messages and the generator's token estimator. Same-message delay is zero. Pool decisions, take the median and nearest-rank p90. Missed decisions have no later check and are excluded from latency. No check is forced at the end. A dash means no observations or no applicable setting.
- Checks per 100,000 tokens divide total checks by total conversation length. This proxy ignores cache hits and the growing cost of each re-read. Empty counts checks with no decision since the preceding check. Decoy counts checks on the decoy owner turn, including coincident count triggers. It measures timing, not causation.

## Choosing the weights

[The scorer](../../../eye/register_drift.py) adds 3 for a revert, 0.4 for the best BM25 match and 2.6 for a change cue within five tokens of the matching key. A matched change therefore has the same weight as a revert alone. The BM25 floor is 1.15 times the IDF of a term unique to one entry. A single generic mention seldom clears it. An explicit warning dispute adds 1.5 and each open question adds 0.5 once new activity arrives. The replay cannot exercise disputes or unclear questions. Only unit tests cover these two signals.

Preliminary training runs tried a fixed 0.25 floor and a match weight as high as 1.0. Frequent incidental overlaps inflated the check rate. With the final length-independent floor scaled to register size, we compared match weights 0.4 and 0.1. Of the settings that at least halved both training medians, 0.4 at threshold 4 cost the fewest checks. We kept that weight for the held-out sweep. A setting could ship enabled only if it halved median delay and cost no more checks per 100k than counts alone.

Drift alone waits a long time for the first check. With no register, there are no matches until a revert can start the process. Thresholds above 3 never start at all. The count backstop avoids this failure, but adding early checks to a nearly regular 30-message schedule usually increases total checks.

## Train

| K | Policy | Match | Threshold | Msg med | p90 | Token med | p90 | Checks | /100k | Empty | Decoy | Missed | Change med | Tokens |
|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 10 | counts | – | – | 28 | 52 | 6789 | 12640 | 1928 | 6.482 | 1709 | 4 | 1 | 28 | 6789 |
| 20 | counts | – | – | 28 | 52 | 6789 | 12640 | 1928 | 6.482 | 1709 | 4 | 1 | 28 | 6789 |
| 10 | drift | 0.4 | 1 | 1800.0 | 11091 | 459544.5 | 2857144 | 650 | 2.1853 | 598 | 4 | 0 | 385.5 | 97867.5 |
| 10 | drift | 0.4 | 2 | 1800.0 | 11091 | 459544.5 | 2857144 | 402 | 1.3515 | 351 | 2 | 0 | 385.5 | 97867.5 |
| 10 | drift | 0.4 | 3 | 1800.0 | 11091 | 459544.5 | 2857144 | 255 | 0.8573 | 206 | 3 | 0 | 385.5 | 97867.5 |
| 10 | drift | 0.4 | 4 | – | – | – | – | 0 | 0.0 | 0 | 0 | 288 | – | – |
| 10 | drift | 0.4 | 8 | – | – | – | – | 0 | 0.0 | 0 | 0 | 288 | – | – |
| 10 | both | 0.4 | 1 | 4.0 | 30 | 543.0 | 6848 | 8606 | 28.9335 | 8354 | 19 | 0 | 0.0 | 0.0 |
| 10 | both | 0.4 | 2 | 8.0 | 34 | 1391.5 | 7908 | 5324 | 17.8994 | 5079 | 10 | 0 | 0.0 | 0.0 |
| 10 | both | 0.4 | 3 | 12.0 | 44 | 2521.5 | 10117 | 3541 | 11.9049 | 3300 | 3 | 0 | 1.0 | 17.5 |
| 10 | both | 0.4 | 4 | 14 | 44 | 3094 | 10238 | 2962 | 9.9583 | 2726 | 1 | 1 | 8 | 1776 |
| 10 | both | 0.4 | 8 | 24.0 | 50 | 5358.5 | 12346 | 2096 | 7.0468 | 1874 | 1 | 0 | 19.0 | 4350.0 |
| 20 | drift | 0.4 | 1 | 1800.0 | 11091 | 459544.5 | 2857144 | 650 | 2.1853 | 598 | 4 | 0 | 385.5 | 97867.5 |
| 20 | drift | 0.4 | 2 | 1800.0 | 11091 | 459544.5 | 2857144 | 402 | 1.3515 | 351 | 2 | 0 | 385.5 | 97867.5 |
| 20 | drift | 0.4 | 3 | 1800.0 | 11091 | 459544.5 | 2857144 | 255 | 0.8573 | 206 | 3 | 0 | 385.5 | 97867.5 |
| 20 | drift | 0.4 | 4 | – | – | – | – | 0 | 0.0 | 0 | 0 | 288 | – | – |
| 20 | drift | 0.4 | 8 | – | – | – | – | 0 | 0.0 | 0 | 0 | 288 | – | – |
| 20 | both | 0.4 | 1 | 4.0 | 30 | 543.0 | 6848 | 8606 | 28.9335 | 8354 | 19 | 0 | 0.0 | 0.0 |
| 20 | both | 0.4 | 2 | 8.0 | 34 | 1391.5 | 7908 | 5324 | 17.8994 | 5079 | 10 | 0 | 0.0 | 0.0 |
| 20 | both | 0.4 | 3 | 12.0 | 44 | 2521.5 | 10117 | 3541 | 11.9049 | 3300 | 3 | 0 | 1.0 | 17.5 |
| 20 | both | 0.4 | 4 | 14 | 44 | 3094 | 10238 | 2962 | 9.9583 | 2726 | 1 | 1 | 8 | 1776 |
| 20 | both | 0.4 | 8 | 24.0 | 50 | 5358.5 | 12346 | 2096 | 7.0468 | 1874 | 1 | 0 | 19.0 | 4350.0 |
| 10 | drift | 0.1 | 1 | 1813 | 11091 | 462357 | 2857144 | 209 | 0.7027 | 162 | 2 | 1 | 389 | 98411 |
| 10 | drift | 0.1 | 2 | 1911.5 | 11091 | 488834.0 | 2857144 | 115 | 0.3866 | 73 | 2 | 2 | 391.5 | 98556.0 |
| 10 | drift | 0.1 | 3 | 1813 | 11091 | 462357 | 2857144 | 85 | 0.2858 | 45 | 0 | 1 | 389 | 98411 |
| 10 | drift | 0.1 | 4 | – | – | – | – | 0 | 0.0 | 0 | 0 | 288 | – | – |
| 10 | drift | 0.1 | 8 | – | – | – | – | 0 | 0.0 | 0 | 0 | 288 | – | – |
| 10 | both | 0.1 | 1 | 12 | 44 | 2645 | 10601 | 3006 | 10.1062 | 2770 | 2 | 1 | 0 | 0 |
| 10 | both | 0.1 | 2 | 16 | 48 | 3344 | 11548 | 2281 | 7.6688 | 2048 | 0 | 1 | 2 | 34 |
| 10 | both | 0.1 | 3 | 16 | 48 | 3479 | 11698 | 2177 | 7.3191 | 1946 | 0 | 1 | 8 | 1480 |
| 10 | both | 0.1 | 4 | 24.0 | 51 | 5377.0 | 12552 | 2044 | 6.872 | 1819 | 1 | 0 | 18.0 | 4285.0 |
| 10 | both | 0.1 | 8 | 30 | 52 | 6830 | 12513 | 1933 | 6.4988 | 1714 | 3 | 1 | 30 | 6910 |
| 20 | drift | 0.1 | 1 | 1813 | 11091 | 462357 | 2857144 | 209 | 0.7027 | 162 | 2 | 1 | 389 | 98411 |
| 20 | drift | 0.1 | 2 | 1911.5 | 11091 | 488834.0 | 2857144 | 115 | 0.3866 | 73 | 2 | 2 | 391.5 | 98556.0 |
| 20 | drift | 0.1 | 3 | 1813 | 11091 | 462357 | 2857144 | 85 | 0.2858 | 45 | 0 | 1 | 389 | 98411 |
| 20 | drift | 0.1 | 4 | – | – | – | – | 0 | 0.0 | 0 | 0 | 288 | – | – |
| 20 | drift | 0.1 | 8 | – | – | – | – | 0 | 0.0 | 0 | 0 | 288 | – | – |
| 20 | both | 0.1 | 1 | 12 | 44 | 2645 | 10601 | 3006 | 10.1062 | 2770 | 2 | 1 | 0 | 0 |
| 20 | both | 0.1 | 2 | 16 | 48 | 3344 | 11548 | 2281 | 7.6688 | 2048 | 0 | 1 | 2 | 34 |
| 20 | both | 0.1 | 3 | 16 | 48 | 3479 | 11698 | 2177 | 7.3191 | 1946 | 0 | 1 | 8 | 1480 |
| 20 | both | 0.1 | 4 | 24.0 | 51 | 5377.0 | 12552 | 2044 | 6.872 | 1819 | 1 | 0 | 18.0 | 4285.0 |
| 20 | both | 0.1 | 8 | 30 | 52 | 6830 | 12513 | 1933 | 6.4988 | 1714 | 3 | 1 | 30 | 6910 |

## Held

| K | Policy | Match | Threshold | Msg med | p90 | Token med | p90 | Checks | /100k | Empty | Decoy | Missed | Change med | Tokens |
|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 10 | counts | – | – | 28.0 | 54 | 6675.0 | 13068 | 1931 | 6.4917 | 1699 | 1 | 4 | 28.0 | 6516.0 |
| 20 | counts | – | – | 28.0 | 54 | 6675.0 | 13068 | 1931 | 6.4917 | 1699 | 1 | 4 | 28.0 | 6516.0 |
| 10 | drift | 0.4 | 1 | 1986.5 | 11461 | 504565.0 | 2943096 | 668 | 2.2457 | 624 | 5 | 0 | 577.5 | 146613.5 |
| 10 | drift | 0.4 | 2 | 1986.5 | 11461 | 504565.0 | 2943096 | 422 | 1.4187 | 379 | 3 | 0 | 577.5 | 146613.5 |
| 10 | drift | 0.4 | 3 | 1986.5 | 11461 | 504565.0 | 2943096 | 284 | 0.9548 | 242 | 1 | 0 | 577.5 | 146613.5 |
| 10 | drift | 0.4 | 4 | – | – | – | – | 0 | 0.0 | 0 | 0 | 288 | – | – |
| 10 | drift | 0.4 | 8 | – | – | – | – | 0 | 0.0 | 0 | 0 | 288 | – | – |
| 10 | both | 0.4 | 1 | 4.0 | 34 | 458.5 | 7886 | 7906 | 26.5785 | 7653 | 18 | 0 | 0.0 | 0.0 |
| 10 | both | 0.4 | 2 | 6.0 | 40 | 1070.0 | 9285 | 4943 | 16.6174 | 4692 | 12 | 0 | 0.0 | 0.0 |
| 10 | both | 0.4 | 3 | 12.0 | 40 | 2549.5 | 9600 | 3329 | 11.1915 | 3088 | 6 | 0 | 0.0 | 0.0 |
| 10 | both | 0.4 | 4 | 14.0 | 44 | 3293.0 | 10697 | 2785 | 9.3626 | 2539 | 7 | 0 | 6.0 | 1056.5 |
| 10 | both | 0.4 | 8 | 28.0 | 50 | 6661.5 | 12510 | 2011 | 6.7606 | 1779 | 1 | 0 | 28.0 | 6530.5 |
| 20 | drift | 0.4 | 1 | 1986.5 | 11461 | 504565.0 | 2943096 | 668 | 2.2457 | 624 | 5 | 0 | 577.5 | 146613.5 |
| 20 | drift | 0.4 | 2 | 1986.5 | 11461 | 504565.0 | 2943096 | 422 | 1.4187 | 379 | 3 | 0 | 577.5 | 146613.5 |
| 20 | drift | 0.4 | 3 | 1986.5 | 11461 | 504565.0 | 2943096 | 284 | 0.9548 | 242 | 1 | 0 | 577.5 | 146613.5 |
| 20 | drift | 0.4 | 4 | – | – | – | – | 0 | 0.0 | 0 | 0 | 288 | – | – |
| 20 | drift | 0.4 | 8 | – | – | – | – | 0 | 0.0 | 0 | 0 | 288 | – | – |
| 20 | both | 0.4 | 1 | 4.0 | 34 | 458.5 | 7886 | 7906 | 26.5785 | 7653 | 18 | 0 | 0.0 | 0.0 |
| 20 | both | 0.4 | 2 | 6.0 | 40 | 1070.0 | 9285 | 4943 | 16.6174 | 4692 | 12 | 0 | 0.0 | 0.0 |
| 20 | both | 0.4 | 3 | 12.0 | 40 | 2549.5 | 9600 | 3329 | 11.1915 | 3088 | 6 | 0 | 0.0 | 0.0 |
| 20 | both | 0.4 | 4 | 14.0 | 44 | 3293.0 | 10697 | 2785 | 9.3626 | 2539 | 7 | 0 | 6.0 | 1056.5 |
| 20 | both | 0.4 | 8 | 28.0 | 50 | 6661.5 | 12510 | 2011 | 6.7606 | 1779 | 1 | 0 | 28.0 | 6530.5 |
