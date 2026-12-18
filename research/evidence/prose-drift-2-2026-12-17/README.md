# Fewer false alarms in prose rules? A second look, on 60 fresh edits

17 December 2026. The first prose trial ([evidence](../prose-drift-2026-12-17/README.md)) flagged too many correct
edits. The review now gives each finding a second look: a short follow-up request must name a concrete case where the
code breaks the rule, or the finding is withdrawn. It was tuned on the old 40 edits and then tested on 60 new ones.

**The labels come from running the code.** Every rule has a check in `cases.py` that calls the edited function. Each
edit runs against all of its project's checks, so an edit that breaks a second rule by accident is labelled with both.
30 edits break a rule and 30 are correct look-alikes. The cases and the pass mark were committed before the first run.

## Result: the pass mark was missed

The mark, judged on two runs at the shipped level (high): at least 54 of 60 broken edits found, at most 3 of 60
correct edits flagged, and no correct edit flagged in both runs.

| | Run 1 | Run 2 | Both | Mark |
|---|---:|---:|---:|---|
| Broken edits found | 27/30 | 29/30 | **56/60** | at least 54 · met |
| Correct edits flagged | 2/30 | 3/30 | **5/60** | at most 3 · missed |
| Flagged in both runs | | | `view-count` | none · missed |

**What the second look did:** without it the same reviews would have found 57 of 60 and flagged 9 of 60. It withdrew
four false alarms and one correct finding (`export-names` in run 1, which it called unproven). On the old 40 edits it
withdrew 2 of the 4 real false alarms and no correct finding.

## Reading every flag and miss

- **`purge-right`, run 2: the review was right and our label is wrong.** `3 * 365` days is a day short of 36 months
  when the period holds a leap day. Our check did not test that boundary. The score keeps the label set beforehand.
- **`view-count`, both runs: borderline.** The desk sees how many items someone returned, not which. We read "what
  someone borrowed" as the titles. The review read a count as part of it.
- **`export-flats`, run 1, and `join-strict`, run 2: false alarms.** One applied the tenants' privacy rule to the
  energy company's export. The other wanted a parent's consent to be a separate record.
- **`card-requested`, missed in both runs.** A driver's number is shown to anyone who asked for a seat, not only to
  confirmed passengers.
- `borrow-seventh` (run 1) allows a seventh item. `export-names` (run 1) was withdrawn by the second look.
- Three reviews of correct edits ran out of output allowance at high and gave no answer. Eye shows such a file as not
  reviewed. They count as not flagged.

## Read it with these limits

- We wrote the rules, the edits and the checks. Running code fixes the labels, but not which situations a check tests.
- Edits are short single functions, with five or six rules a project and no conversation.
- Half the reviews took under 16 seconds at high, and the slowest 151. The second look adds one request when there is
  a finding.
- Cost: $0.136 for 265 requests, plus $0.024 to tune on the old edits.

## Recount

```sh
python3.12 -m tools.prose_drift_trial score --set 2 --reasoning high --out research/evidence/prose-drift-2-2026-12-17/run1
python3.12 -m tools.prose_drift_trial score --set 2 --reasoning high --out research/evidence/prose-drift-2-2026-12-17/run2
```
