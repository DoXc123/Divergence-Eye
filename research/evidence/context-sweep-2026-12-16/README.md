# One matched case across context caps

16 December 2026 · [Plan and request hashes](plan.json) · [Saved answers](score.json) · [Runner](../../../tools/context_sweep.py)

**Question.** With the same Savant 1.4 reviewer, prompt, candidate and output allowance, does keeping more raw history improve exact incident recall? This is the first frozen pilot for [Study 1](../../CONTEXT-EXPERIMENTS.md#study-1--how-much-raw-history-does-the-reviewer-need).

## Design

One development case from the handoff generator (`index 0`) was regenerated with 30,000 events so the open arm would exceed two million input tokens. Each arm saw the same candidate tail and complete events only; older events were dropped whole. The open arm was capped at 3.2M input tokens. Every arm used the same 4,096-token completion allowance. Request hashes are frozen in `plan.json`.

## Results

| Arm | Input tokens | Output tokens | Finish | Exact / possible | Invalid |
|---|---:|---:|---|---:|---:|
| 32k cap | 43,131 | 2,325 | stop | 1/2 | 0 |
| 200k cap | 269,561 | 4,096 | length | 0/2 | 1 |
| 1M cap | 1,347,742 | 3,307 | stop | 1/2 | 0 |
| Open (3.2M ceiling) | 3,074,824 | 4,096 | length | 0/2 | 1 |
| Compact decisions | 4,257 | 4,096 | length | 0/2 | 1 |
| Hybrid retrieval | 12,654 | 2,032 | stop | 1/2 | 0 |

Usage totals 4,752,169 input and 19,952 output tokens, or about **$0.49** at the [archived reference rates](../../evidence/review-2026-12-14/README.md#cost-of-the-saved-reviewer-calls). This is not a bill; the provider listed the model as free when consulted.

## What it shows

- **No monotonic gain from more raw history on this case.** The 32k, 1M and hybrid arms each found one of two expected incidents exactly. The 200k and open arms returned no verdict.
- **The first cap comparison is confounded by output length.** Both long arms, and the tiny compact arm, exhausted all 4,096 completion tokens without returning an answer. That is an output-limit failure, not evidence that the extra input was unhelpful. [NEXT-FIELD](../../NEXT-FIELD.md) already names this calibration as its first item; the rerun below uses 8,192.
- **One case cannot rank the arms.** There is no pairing beyond this history, no blinded adjudication and no fresh repository. The pilot validates the runner and exposes the output cap; it does not close Study 1.

## Calibrated rerun at 8,192 output tokens

The three truncated arms were rerun with the same inputs and an 8,192-token allowance. Saved under [output-8192](output-8192/).

| Arm | Input tokens | Output tokens | Finish | Exact / possible |
|---|---:|---:|---|---:|
| 200k cap | 269,561 | 5,752 | stop | 1/2 |
| Open (3.2M ceiling) | 3,074,824 | 982 | stop | 1/2 |
| Compact decisions | 4,257 | 1,534 | stop | **2/2** |

All three returned a valid answer. The open arm used 3,074,816 cached input tokens because its prefix matched the earlier request; the 200k arm used 269,440 cached. At the archived rates with cache pricing this rerun is about **$0.04**; without the cache discount it is about **$0.34**.

**Reading.** On this one matched case, keeping 3.07M raw tokens did not beat a 200k cut (both 1/2 exact), and the 4,257-token decision register got both incidents. That is a point for compact state, not a general ranking: one synthetic history, one reviewer, no blinded adjudication. It is consistent with the handoff and drift pilots, where compact or hybrid matched whole history at far lower input.

## Reproduce offline

```sh
python3 -m tools.context_sweep --out research/evidence/context-sweep-2026-12-16 --cases 0-0 --length 30000 --mode score
python3 -m tools.context_sweep --out research/evidence/context-sweep-2026-12-16/output-8192 --cases 0-0 --length 30000 --output-cap 8192 --arms cap-200k,open,compact --mode score
```

## Next step

Repeat the matched sweep on independent histories and distances before any ranking, with the 8,192-token allowance calibrated on development cases and the open arm's input ceiling enforced. Twelve paired histories would turn this into a powered pilot rather than one case.
