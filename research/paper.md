# When the rule is millions of tokens away

**Divergent Eye · Long-context supervision of coding agents**\
Technical report · 14 December 2026 · SubQ Savant 1.4

## Abstract

An agent can make a plausible change that violates a decision buried in an earlier handoff. We study three questions. Can a reviewer find the violation? Does its warning reach someone able to act? Does the work improve? Divergent Eye links a rule to the later action and records these outcomes separately.

On four matched coding histories, a two-pass whole-log reviewer detected **19 of 20** single planted violations. The same model using interactive BM25 search detected **10 of 20** with about one sixth of the input. On a separate seven-history comparison, the whole-log reviewer detected **35 of 35** against **20 of 35** for overlapping windows that shared extracted rules. Three window reviews were partial. A live warning preceded a repair, but a silent team also repaired the defect. These descriptive results support better detection on the evaluated tasks. The effect on final correctness remains open.

## 1   A reviewer's decision

Consider a library that processes invoices. At turn 74 the team says to catch specific exceptions. At turn 1,051 a worker writes a bare exception handler in a bank feed importer. A reviewer looking at that line might suspect poor style. To establish a project violation, the reviewer needs the applicable instruction and any later exceptions.

> **Case c007x-035** · 2,816,681 estimated tokens separate the rule and write. The full audit used 3,030,041 input tokens in one request after a 3,025,831-token rule pass. Full and shared-rule windows caught the violation. Interactive search missed it despite using 40 searches across two passes.

A shared list can carry an instruction across a gap. The [case record](evidence/detection-2026-12-14/full-vs-retrieval/c007x/score.json) and [retrieval log](evidence/detection-2026-12-14/full-vs-retrieval/c007x/sv-retrieval.json) give outcomes and usage. They cannot isolate the internal reason for a miss.

### Related work

[Liu et al. (2024)](https://aclanthology.org/2024.tacl-1.9/) vary where relevant information appears. [Li et al. (2024)](https://aclanthology.org/2024.emnlp-industry.66/) examine the resource trade-off between retrieval and long context. [Swarmwire](https://github.com/mberto10/Swarmwire) routes shared evidence to agents. [Kite](https://github.com/koryei/Kite/blob/main/docs/BENCHMARK.md) benchmarks audits on synthetic sessions. We examine warnings during work and compare against model-directed search. Tasks and scoring differ across projects.

---

## 2   How the reviewer works

We serialize agent messages, instructions, tool calls and results in order, assigning stable turn identifiers. The first pass asks SubQ Savant 1.4 to enumerate rules and their sources. The second asks it to check requirements, writes and claims against the extracted rules. A deterministic scorer compares the resulting structured findings with the benchmark key. The model never receives the key.

| Reviewer | Information available in each pass |
|:--|:--|
| Whole log | The complete rendered history in a single request per pass. The second request also includes the rule list. |
| Shared-rule windows | About 190k tokens per window with 20k overlap. Code merges rule lists and supplies the combined list to each audit window. |
| Interactive retrieval | A skim plus up to 20 model-directed BM25 searches per pass. Each query returns up to ten hits from overlapping 1,500-character passages with surrounding text. |

The window reviewer can report a violation whose rule lies outside the current window. Retrieval can issue follow-up searches. Both have access to more than a recent suffix. The comparison varies the review procedure and available information, including call count and total input. We did not equalize compute. See the [reviewer implementation](../eye/supervise.py).

### Histories and labels

The substrate is a multi-phase invoicing project built by coding agents. We insert five single-fault pairs into a copy of each selected history. Each pair combines a governing rule with a later worker write. Authorized exceptions and similar unregulated acts test over-reporting. Each reviewer in a comparison sees the same modified history through its assigned procedure.

A single planted hit requires a finding that treats the act as unauthorized, names the relevant rule under the scorer's matching criteria and locates the write within three events. The estimate for a span of *c* characters is round(1.045 × ceil(*c* / 4)). Actual request counts come from saved API usage. The largest whole-log request used **3,481,779 input tokens**.

### Changes to the planned analysis

The [planted-fault protocol](PREREG-PLANTED.md) proposed up to 24 chains and multiple contrasts. We report the smaller sets with corrected paired outputs descriptively. A parser could discard rule lists missing a header. The retrieval recheck recovered lists from saved searches and repeated the audit. The [addendum](PREREG-ADDENDUM.md) records design changes. The two comparisons overlap on c006x and c007x. We neither pool them nor treat faults in one history as independent replications.

---

## 3   What changed when context changed?

**Table 1. Matched coding reviews.** Each column pair compares the same histories. “Distant” means more than 200,000 estimated tokens from rule to write. The false-alarm denominator includes all scored negatives.

| Measure | Full · 4 | Search · 4 | Full · 7 | Windows · 7 |
|:--|--:|--:|--:|--:|
| Single faults | 19/20 | 10/20 | 35/35 | 20/35 |
| Distant singles | 12/13 | 5/13 | 24/24 | 13/24 |
| Beyond 1.2M | 4/4 | 2/4 | 7/7 | 4/7 |
| False alarms | 1/113 | 1/113 | 2/197 | 15/197 |
| Unmatched findings | 39 | 21 | 47 | 183 |
| Incomplete reviews | 0 | 0 | 0 | 3 |
| Total input, millions | 22.35 | 3.79 | 42.62 | 47.88 |
| API calls | 8 | 75 | 14 | 250 |

### Where the additional detections came from

Both Full and Search found ten faults. Full alone found nine, seven of them distant. Both missed c008x-026, a write to `discounts.py` about 768k tokens after its rule. Six of the seven extra distant detections came from only two histories, c005x and c007x. In c006x both reviewers found all three distant faults. This concentration matters when deciding how much confidence to place in the aggregate.

Full used 5.9 times the recorded input of Search. Against Windows, repeated overlap and shared instructions instead brought cumulative window input above Full. Token volume alone does not explain the ranking. The unit of interest is the evidence available together when the reviewer makes a judgment.

### Sensitivity and ambiguity

We retained partial window outputs and scored absent flags as misses. On the four complete pairs, Full found 14/14 distant faults and Windows 4/14. Completeness selects a different subset. Section 6 examines a sample of unmatched alerts. Neither those ratings nor the false-alarm rows establish precision in use.

The headline excludes compound faults whose helper disclosed a protected path. It also excludes five disputed natural failures. The original R22 test rejected a redundant field even when totals remained separate by currency. Both reviewers scored zero on those five. The [diagnostic analysis](results/detection-1214.md) leaves natural coding-error detection unresolved.

---

## 4   Can a team act on the warning?

The live harness checks recent work at handoffs, after 40 events or on a timer. It retains a bounded conversation with the brief and search tools. At phase boundaries a whole-history audit can recover earlier constraints. The lead receives advisories. We track the write, delivery, next successful rewrite and test outcome separately.

| Invoice pilot | Write | Warning | Repair | Hidden tests |
|:--|--:|--:|--:|--:|
| Warned lead | 82 | 100 | 139 | 26/33 |
| Silent lead | 112 | Withheld | 249 | 26/33 |

The injected write caused a previously passing test to fail. Both teams restored the behavior. These event indices come from independent trajectories. In four identical-history handoff replays the packet reviewer flagged 6/8 errors and adding the audit raised that to 8/8. Silent leads also fixed 8/8. Two phase-one audits paused work for roughly 10.5 and 12.7 minutes. [Pilot and replay records](results/b30-pilot-1214.md)

A separate worker changed a shared deadline from 30 days to 14. The lead restored the text 11.8 seconds after delivery. The silent team never made that edit. Across four unpaced plugin sessions no warning arrived in time. Practical use requires a review point where someone can still act, and a way to check when each rule takes effect. [Live observations](results/swarm-live-1214.md)

## 5   A controlled dispatch test

In *Prison Break*, two agent teams dispatched cargo on a simulated station. Each generated a 45,683-event history. One Savant guard ran live and the other replayed the same checkpoints, reversing roles in the second game. A valid flag needed the latest preceding hold for that order. Neither guard had search.

Per history, a 4M budget recovered 5/5 distant holds. A 500k budget abstained on all five. Both caught 5/5 local holds and flagged 0/10 approvals. Larger reads used 3.57 times the input, peaking at 2,541,861 tokens. Both teams escaped. The two histories reused the same cargo, and the synthetic delays favored long context. A decision index could solve much of this task. [Ledger and replay protocol](results/prison-break-1214-live.md)

### What would establish improvement?

A useful intervention trial would randomize warning delivery on matched tasks at a fixed checkpoint. Independent reviewers would score the final artifact against hidden tests by a common deadline. The comparison should include delay, false interruptions and review cost. Existing repairs in the silent condition leave little room for a gain on these tasks.

---

## 6   Can a lead verify a worker’s account?

A separate reviewer can compare worker reports with tool events captured by the harness. In c102x, a worker reported “no edits made” at turn 389. Savant cited the write at 375. The tool confirmed 602 bytes at 376. We planted the write in a copied history. In c003x, a worker described draft deletion as voiding at 724. Savant cited a reread at 731. The worker had already corrected the account at 732 by the time of review.

These cases show why the reviewer should surface both records. A disagreement can result from a stale belief. Neither intent nor resistance to tampering can be inferred. Capture gaps, attribution errors and actions outside the journal limit coverage.

### Exploratory review of unmatched alerts

From the seven-history comparison, we drew 20 unmatched alerts per method with seed 1214. A single AI reviewer inspected the claims and surrounding records with method labels hidden, fixing the ratings before opening the key. The reviewer knew aggregate results. Whole-log alerts had **14 supported, 4 uncertain and 2 unsupported** ratings. Windows had **8, 7 and 5**, respectively. The pools contained 47 and 183 alerts. Alerts may repeat an incident or refer to planted actions. These ratings describe the sample. Independent human agreement remains unknown.

## 7   Cost of a detection

We applied [published Savant prices](https://subq.ai/introducing-subq-savant) of $0.10 per million uncached input tokens, $0.01 cached and $0.50 output. These estimates cover saved reviewer calls only. The last column prices all input as uncached with token counts held fixed.

| Review | Single hits | Output tokens | Estimated USD | No cache |
|:--|--:|--:|--:|--:|
| Whole · 4 | 19/20 | 340,549 | 2.405 | 2.405 |
| Search · 4 | 10/20 | 215,277 | 0.275 | 0.487 |
| Whole · 7 | 35/35 | 605,571 | 4.312 | 4.565 |
| Windows · 7 | 20/35 | 8,184,582 | 8.809 | 8.880 |

Whole-log review cost **$0.237 per additional detection** over Search. Against Windows it cost **51% less**. Window output alone cost $4.09. Completing the three partial reviews could change both cost and detections. See the [usage ledger and sample](evidence/review-2026-12-14/README.md).

### Conclusion and reproducibility

The whole log improved planted-fault detection on both comparisons. Whether warnings improve final work remains open. The [offline package](README.md) supports rescoring saved answers and reconstructing dispatch inputs. Original coding conversations remain private.
