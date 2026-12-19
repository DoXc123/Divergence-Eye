# The register now remembers dropped rules, but cheap checks from it were unreliable

**Both marks failed.** [Plan and marks](PLAN.md) · [Harness](../../../tools/cold_review_ended.py) · 19 December 2026

The [first test](../cold-review-2026-12-19/README.md) found that a new register left out rules the owner had set and later withdrawn. `eye import` now asks for them. This repeats the test on eight new synthetic projects of about 1.05M measured tokens, with 20 changes each.

| | From the register | Whole conversation again |
|---|---:|---:|
| Judgments right | **85 of 160** | **160 of 160** |
| False alarms | 0 | 0 |
| Input tokens for the check, all eight projects | 8,255 | 8,386,315 |
| Cost of the check, all eight projects | $0.009 | $0.85 |

1. **The register is right: failed.** It stated 73 of 80 rules correctly (mark: 76).
2. **Cheap checks lose nothing: failed.** They got 75 fewer right, and the mark allowed 4.

## What went wrong

| Project | Rules right in the register | Judgments right | What happened |
|---|---:|---:|---|
| `library`, `clinic`, `shop` | 10, 10, 10 | 20, 20, 20 | Nothing |
| `payroll` | 10 | 19 | One answer had no change ID |
| `rides`, `tickets` | 9, 10 | 0, 0 | All 20 answers had no change ID, so none could be matched |
| `meters` | 9 | 0 | It answered 1 of the 20 changes |
| `backups` | 5 | 6 | The first read ran out of output at 128,000 tokens. The second attempt listed only 4 rules |

- **The fix did its job.** Seven of the eight registers recorded both withdrawn rules. In the first test, two of eight did.
- **The short check was not reliable.** Three of eight came back unusable. The harness does not ask again after a malformed answer, and the plan counts such answers as wrong.
- **A long read can return part of a register.** An empty answer is asked for again, but a short list is not noticed.

**A look after the fact.** If answers without an ID are matched by their order, the register side gets 124 of 160. This was not planned, so it does not replace the result. It suggests that most of the loss is in the format of the answers and not in the judgments.

```sh
python3 -m tools.cold_review_ended score
```

Eight projects from one generator, one model and one run each.
