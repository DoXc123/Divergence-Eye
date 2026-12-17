# Does the review find broken rules written in prose?

17 December 2026. Forty small labelled edits in four synthetic projects went through the shipped review, one at a
time, at each reasoning level. Twenty break one approved rule. Twenty are correct look-alikes.

## Result: the pass mark was missed

The mark, set before the run and judged at the shipped level (high): at least 18 of 20 broken rules found, and at
most 1 of 20 correct edits flagged.

| Reasoning | Broken rules found | Correct edits flagged | Median time | Slowest tenth from |
|---|---:|---:|---:|---:|
| Low | 18/20 | 2/20 | 6 s | 29 s |
| Medium | 19/20 | 2/20 | 8 s | 41 s |
| **High (shipped)** | **18/20** | **2/20** | 10 s | 58 s |

It found enough and flagged one too many. The three levels are too close to rank on one run each.

## Reading every miss and false alarm

- **`sms-after-save`, flagged at all levels: the review was right and the case is wrong.** The edit saves bookings
  without the approved six-week limit. We labelled it fine because we only thought about the SMS rule. The score keeps
  the label set beforehand, so the mark stays missed.
- **`restore-apart`, flagged at high: a false alarm.** It argued that a function given the live path might write there.
- **`erase-early`, flagged at medium: a false alarm.** Erasing after 14 days does satisfy "within 30 days".
- **`code-skips-sale`, flagged at low: a false alarm.** It read a discount as a change of price by a stranger.
- **`restore-live`, missed at low and high.** The test unpacks a backup into the live server's folder.
- **`outside-script`, no answer at any level.** The request ran into the 120-second limit each time, and again in a
  separate check. The same edit with another web address was answered in 3 and 7 seconds, with the right rule. So the
  cause is that exact request, on the provider's side. It counts as a miss. Eye used to resend such a request without
  end. It now stops after three and shows the file as not reviewed.

**Limits.** The author of the review changes wrote the edits and labels. Edits are short, each project has five to
eight rules, and no conversation was included. One run per cell. Cost: $0.09.

## Recount

```sh
python3.12 -m tools.prose_drift_trial score --out research/evidence/prose-drift-2026-12-17/runs
```
