# Cheap checks from a new register missed rules the owner had dropped

**Mark 1 passed, mark 2 failed, mark 3 was not tested.** [Plan and marks](PLAN.md) · [Harness](../../../tools/cold_review.py) · 19 December 2026

Savant created a register from one read of about 1.05M measured tokens, for eight synthetic projects. It then judged 20 changes per project, once from that register alone and once by reading the whole conversation again.

| | From the register | Whole conversation again |
|---|---:|---:|
| Judgments right | **134 of 160** | **158 of 160** |
| About rules still in force | 126 of 128 | 126 of 128 |
| About rules the owner had withdrawn | 8 of 32 | 32 of 32 |
| False alarms | 0 | 0 |
| Input tokens for the check, all eight projects | 8,145 | 8,390,306 |
| Cost of the check, all eight projects | $0.008 | $0.85 |

1. **The register is right: passed.** It stated all 80 rules correctly (mark: 76).
2. **Cheap checks lose nothing: failed.** They got 24 fewer right, and the mark allowed 4.
3. **Against shorter readers: not tested.** We stopped `windows`, `search` and `recent` after about 85 minutes. Their requests were competing with other tests, and one `windows` project had failed after an hour. No comparison with a shorter reader may be drawn from this folder.

**Why it failed.** In six projects the register said nothing about the two rules the owner had set and later withdrawn. The check then answered "unknown" on all 24 changes about them. In the two projects where the register did record the ending, all 8 were right. `eye import` now asks for ended rules too. [The test of that fix](../cold-review-ended-2026-12-19/PLAN.md) uses new projects. There the registers did record the dropped rules, but the checks got only 85 of 160 right, mostly because of malformed answers.

```sh
python3 -m tools.cold_review score
```
