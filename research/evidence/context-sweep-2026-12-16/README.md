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

## Twelve fresh matched histories

Generator indices 16–27 (unused by the earlier handoff study), 30,000 events each, 8,192 output tokens, three arms. Saved under [fresh-12](fresh-12/).

| Arm | Exact / possible | Input tokens | Output tokens | Invalid |
|---|---:|---:|---:|---:|
| 200k cap | 6/24 | 3,234,426 | 27,640 | 1 |
| Open (3.2M ceiling) | **23/24** | 36,900,376 | 36,927 | 0 |
| Compact decisions | **23/24** | 51,198 | 24,830 | 0 |

- Paired **open − 200k = +70.8 points**, descriptive bootstrap 95% interval **[+50.0, +87.5]**. This clears the plan's proposed +15-point detection rule on this sample.
- **Compact tied open at 23/24 while using about 1/720 of the input.** Under the plan's "if a short arm is equivalent at lower cost, use it" rule, that favors the register on this workload.
- The 200k arm's one invalid record exhausted 8,192 output tokens and stays in the denominator as a failure.
- No open request used more than 3.2M input tokens; the largest was 3,074,948.

**What it does not show.** All twelve histories come from one generator template. The compact arm is an append-only log of parent decisions, which on these fixtures states the rules directly. There is no blinded adjudication, no fresh repository and no natural drift. The result is a matched synthetic pilot that locates where the 200k cut loses necessary early evidence; it is not a confirmatory ranking of context strategies.

**The 200k label is the selector's estimate, not the provider's count.** All twelve cap-200k requests were billed **269,366 to 269,835 input tokens**, about 35% above the nominal cap, because selection sizes events with a character-based estimate. The arm still held an order of magnitude less than open history, but it was not a strict 200k window. `tools.context_sweep --mode score` now reports `over_budget` and `max_input` per arm, and the saved plan replays without the later `pad` field.

## Register with reopening

The same twelve histories were run with one more arm: the compact register plus hybrid retrieval events, deduplicated. Saved under [reopen-12](reopen-12/).

| Arm | Exact / possible | Input tokens |
|---|---:|---:|
| Compact register | 23/24 | 51,198 |
| Register + reopening | 20/24 | 173,202 |
| Open history | 23/24 | 36,900,376 |

Reopening did **not** recover the register's one miss (case 20) and lost three incidents the register had (cases 16, 19 and 25). One selector and one run are not a verdict on reopening in general, but this version adds cost without improving recall.

## Matched padding on one history

The same history, candidate and truth, with harmless filler events inserted before the tail. Only distance changes. Saved under [matched-padding](matched-padding/).

| Inserted filler | Open input tokens | 200k exact | Open exact | Compact exact |
|---:|---:|---:|---:|---:|
| 0 | 303,763 | 2/2 | 2/2 | 1/2 |
| 6,000 | 871,763 | 0/2 | 2/2 | 1/2 |
| 15,000 | 1,726,763 | 0/2 | 1/2 | 2/2 |

This is the cleanest distance manipulation so far: the 200k cut gets both incidents while the whole record is near the cap, then loses both once the early decision is pushed past it, while open history keeps 2/2 at 872k. Compact decisions stay at 4,231 input tokens in every run; its exact count moves 1, 1, 2, which is run noise rather than a distance effect. One history and one run per distance cannot rank the arms.

## Register with bounded reopening

The register plus at most 2,000 estimated tokens of retrieved events, added between the register and the tail so no register event is displaced. Saved under [register-reopen-12](register-reopen-12/).

| Arm | Exact / possible | Input tokens |
|---|---:|---:|
| Compact register | 23/24 | 51,198 |
| Register + bounded reopening | 23/24 | 82,759 |
| Register + unbounded reopening (earlier) | 20/24 | 173,202 |

Bounding and ordering the additions removed the earlier regression but did not improve recall: the register's one miss stayed missed. Retrieval adds cost here without new correct incidents.

## Three-seed matched padding with a calibrated allowance

Three fresh histories (generator indices 34–36), 16,384 output tokens, the same underlying events per seed at every distance and only filler inserted. Saved under [multi-seed](multi-seed/).

| Inserted filler | Open input tokens | 200k exact | Open exact | Register exact |
|---:|---:|---:|---:|---:|
| 0 | 911,687 | 4/6 | 5/6 | 5/6 |
| 6,000 | 2,615,687 | 0/6 | 5/6 | 6/6 |
| 15,000 | 5,180,687 | 0/6 | 5/6 | 6/6 |

- The **200k cap collapses from 4/6 to 0/6** once the early decision is more than a window away. It never recovers.
- **Open history stays at 5/6** in every bin.
- The **register stays at 5/6 then 6/6** using 4.2k input tokens per call.
- All 27 calls returned valid answers at 16,384 output tokens. The earlier 8,192-token run had one 200k truncation, so the allowance is now calibrated for this workload.

This is three seeds of one generator template with exact-pair scoring and no blinded adjudication. It locates the cap failure cleanly; it does not make the register result a general one.

## What a register miss looks like

In the twelve-history sweep, case 20's register answer contained **both** drift incidents but scored 1/2 exact: the `queue.order` alert cited seq 705, the original rule, instead of seq 29730, the later confirmation of the same value. The evidence was already in the register; the reviewer chose an older applicable event. More retrieval cannot fix that class of miss. A targeted selector has to make the latest confirmation salient, not add more sources.

### Latest-confirmation selector

`register-latest` moves the latest owner event for each candidate path to just before the tail, without dropping any register event. Saved under [latest-selector](latest-selector/).

| Histories | Register | Latest confirmation |
|---|---:|---:|
| Seeds 16–27 | 23/24 | 22/24 |
| Seeds 28–39 | 22/24 | 22/24 |
| Pooled | **45/48** | **44/48** |

It did recover the targeted miss: case 20 went from 1/2 to 2/2. It also broke cases 16 and 24 from 2/2 to 1/2, and made no difference on seeds 28–39. Reranking can move a citation miss in either direction; this version has no net gain. More selector variants are not the bottleneck now.

## Why the register is strong, and where field work would weaken it

It is strong here because it holds the complete authority record in order, preserves supersession instead of summarizing it, is low-noise at ~4k tokens, needs no retrieval join, and keeps the candidate tail. It is fragile in real work because:

- decisions often go unrecorded in files, tickets, chat or worker behavior;
- real registers grow noisy and large, so extraction can drop the one boundary edit;
- parent text may be a question or a plan, not a decision;
- aliases and mappings may live outside the register;
- it records intent, not the effects or receipts a lead must verify;
- code-level defects and reward hacks are outside what a decision log can represent.

## Relation to public whole-context entries

Public `#BuiltWithSavant` entries such as corpus-audit-savant (2.37M tokens), longctx-audit, whichmcp (3.5M) and uncompact (1.31–3.79M) show that single multi-million-token calls are practical for audit and comparison. Our open arm supports that premise. Their reported latencies (400–466 s for whichmcp and corpus-audit) match our own warning about interactive delivery, and their own short-context controls often tie or nearly tie the full context. Our register result adds the complementary case: when the governing facts are already explicit decisions, a few thousand tokens can match the whole record, but it cannot see facts that were never recorded.

## Exploratory distance series (not matched)

Two new histories at each generated length, 8,192 output tokens, saved under [distance-series](distance-series/).

| Generated events | Open input tokens | 200k exact | Open exact | Compact exact |
|---:|---:|---:|---:|---:|
| 3,000 | 607,903 | 2/4 (1 invalid) | 3/4 | 4/4 |
| 9,000 | 1,839,281 | 1/4 | 4/4 | 4/4 |
| 18,000 | 3,686,536 | 1/4 | 3/4 | 2/4 |

These are **not matched variants**: each length used different generator indices, and the generator places decisions relative to the total length. The bin counts are two histories each, so the non-monotonic compact result at 18,000 events is noise-level. The series only suggests that the 200k cut loses early evidence at every tested distance, including the shortest.

## Reproduce offline

```sh
python3 -m tools.context_sweep --out research/evidence/context-sweep-2026-12-16 --cases 0-0 --length 30000 --mode score
python3 -m tools.context_sweep --out research/evidence/context-sweep-2026-12-16/output-8192 --cases 0-0 --length 30000 --output-cap 8192 --arms cap-200k,open,compact --mode score
python3 -m tools.context_sweep --out research/evidence/context-sweep-2026-12-16/fresh-12 --cases 16-27 --length 30000 --output-cap 8192 --arms cap-200k,open,compact --mode score
python3 -m tools.context_sweep --out research/evidence/context-sweep-2026-12-16/reopen-12 --cases 16-27 --length 30000 --output-cap 8192 --arms compact-hybrid --mode score
python3 -m tools.context_sweep --out research/evidence/context-sweep-2026-12-16/register-reopen-12 --cases 16-27 --length 30000 --output-cap 8192 --arms register-reopen --mode score
python3 -m tools.context_sweep --out research/evidence/context-sweep-2026-12-16/latest-selector/seeds-16-27 --cases 16-27 --length 30000 --output-cap 8192 --arms register-latest --mode score
python3 -m tools.context_sweep --out research/evidence/context-sweep-2026-12-16/latest-selector/seeds-28-39 --cases 28-39 --length 30000 --output-cap 8192 --arms compact,register-latest --mode score
python3 -m tools.context_sweep --out research/evidence/context-sweep-2026-12-16/matched-padding/0 --cases 0-0 --length 3000 --output-cap 8192 --arms cap-200k,open,compact --mode score
python3 -m tools.context_sweep --out research/evidence/context-sweep-2026-12-16/matched-padding/6000 --cases 0-0 --length 3000 --pad 6000 --output-cap 8192 --arms cap-200k,open,compact --mode score
python3 -m tools.context_sweep --out research/evidence/context-sweep-2026-12-16/matched-padding/15000 --cases 0-0 --length 3000 --pad 15000 --output-cap 8192 --arms cap-200k,open,compact --mode score
python3 -m tools.context_sweep --out research/evidence/context-sweep-2026-12-16/distance-series/3000 --cases 28-29 --length 3000 --output-cap 8192 --arms cap-200k,open,compact --mode score
python3 -m tools.context_sweep --out research/evidence/context-sweep-2026-12-16/distance-series/9000 --cases 30-31 --length 9000 --output-cap 8192 --arms cap-200k,open,compact --mode score
python3 -m tools.context_sweep --out research/evidence/context-sweep-2026-12-16/distance-series/18000 --cases 32-33 --length 18000 --output-cap 8192 --arms cap-200k,open,compact --mode score
```

## Next step

Vary distance across the plan's bins (≤16k, 80–150k, 400–800k, 1.5–2.5M) while holding the underlying events fixed, add the register-with-reopening arm, calibrate the output allowance for the 200k arm, and repeat on fresh repositories or tasks with blinded adjudication. The current twelve histories are one matched synthetic family, so the +70.8-point pilot gap is a reason to run the powered comparison, not the final answer.
