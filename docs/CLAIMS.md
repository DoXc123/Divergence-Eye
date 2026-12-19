# What the evidence supports

Updated 19 December 2026. Check a public claim here before repeating it. The reasoning, sample sizes and threats are in
the [evidence appraisal](audit-2026-12-17/02-evidence-appraisal.md), and C numbers match its table.

**Supported** means the saved evidence shows it at the stated scope. **Partial** means the sample is thin or a
rival explanation remains. **Not established** means we should not claim it.

| Claim | Status | Say this, with its limit |
|---|---|---|
| C1 · Whole history beats a 200k window when the rule is far from the action | Supported | 23/24 against 6/24 exact on twelve synthetic histories from one generator. |
| C2 · Whole history beats retrieval | Partial | It won on four paired histories (19/20 against 10/20, and 12/13 against 5/13 with rule and edit over 200K tokens apart) and tied hybrid retrieval on twelve shorter held-out handoffs (21/24 each). The retrieval arm was not a full tool-using agent. |
| C3 · Whole history beats a compact decision register | Not established | They tied at 23/24, and the register used about 1/720 of the input. |
| Updating a compact register with the whole history keeps more decisions right | Partial | From the same starting register, 295/310 against 260/310 for a 200K window with search, ahead in 25 of 31 matched cases and behind in none. Chosen after the results were known. 26 of the 35 extra decisions are late reverts, which a shorter reader mostly recovers when shown past values. The whole-history updates cost about four times as much. [Breakdown](REGISTER-LIFECYCLE-EVALUATION-2026-12-18.md#when-only-the-update-differs) |
| C4 · Whole history returns complete citation chains | Partial | 2/2 against 0/2 for hybrid, on two compound cases. |
| C5 · A warning improves what gets handed back | Partial | All 6 agents warned about an outdated setting corrected it, and the 5 with a valid silent twin ended right where the twin ended wrong. No false warning in 4 controls. Exact settings, synthetic projects, one worker model. [Evidence](../research/evidence/live-steering-2026-12-17/README.md). Two older cohorts had 0/24 warnings ready in time. |
| C6 · It finds natural drift in real projects | Not established | [Study 3](../research/evidence/natural-history-2026-12-18/PLAN.md), on one consented history, is paused and has no result yet. Only two labels are violations. Independent grading is deferred. |
| C7 · Independent checks stop stale or wrong work being accepted | Partial | Checks cover declared inputs and files Git can see. A changed ignored file leaves a check green, and a weak test can pass. The closure bugs the audit reproduced now have regression tests. |
| C8 · Decisions survive a change of personnel | Partial | 2/2 in a scripted replacement-lead trial, with no comparison against an ordinary decision log. |
| C9 · It coordinates parallel agents | Partial | Overlapping leases are refused across every worktree of a repository. A lease is a record and does not stop a write. With scripted workers and no model, warnings were on time for 32/32 at 16 workers and 39/64 at 32. All events were captured. |
| C10 · It handles million-token histories | Partial | The routine review packet targets 32,000 tokens. The separate opt-in [register check](PROJECT.md#check-the-register-against-earlier-decisions) targets up to two million estimated conversation tokens. Capture and sharing limits apply. |
| C11 · Long context is cost-effective | Partial | Cheaper than repeated windows in one study ($4.31 against $8.81 at list prices), and far more input than a register or hybrid retrieval. |
| C12 · Results are reproducible | Partial | The saved model answers give the published tables without a model key. Collecting new answers can give other numbers. |
| Savant builds an accurate register from a conversation | Partial | 91/92 rules right on unseen synthetic conversations after an independent reading (88/92 on strict patterns). A simple rewrite did as well. One author wrote conversations, labels and instructions. [Evidence](../research/evidence/register-build-2026-12-17/README.md) |
| One long read drafts the rules from old sessions | Partial | `eye import` drafted 30 of 30 rules on three synthetic projects of about 1M tokens. With the same request in a [later test](../research/evidence/cold-review-ended-2026-12-19/README.md), one of eight drafts held only 4 of 10 rules. A 200K reader with search built first registers almost as well. [Evidence](../research/evidence/import-2026-12-19/README.md) |
| One read of a repository finds broken rules and contradictions between files | Partial | `eye xray` found 33 of 33 planted problems on three synthetic repositories of about 350,000 tokens and blamed none of 24 lookalikes. 64,000-token windows found 18 of 18 broken rules and 0 of 15 contradictions, which were split across windows by design. In two repositories the whole read missed a fair finding that we had not planted and the windows reported. On this repository it reported one problem, a real mistake in our documentation. [Evidence](../research/evidence/xray-2026-12-19/README.md) |
| A wrong exact setting is noticed at once | Supported | About 0.15 s after the supervisor sees the file, in live runs. Only for a top-level field of a JSON file, with remote and live review switched on. |
| It finds broken rules written in prose | Partial | 56 of 60 broken rules found and 5 of 60 correct edits flagged, on fresh synthetic edits whose labels come from running the code. One flag was fair and one borderline. This missed the pass mark we set, as did the first trial. [Evidence](../research/evidence/prose-drift-2-2026-12-17/README.md) |
| Savant handles the short reads as well as the long ones | Partial | 56/60 broken prose rules found with 5/60 false alarms, at a median of 15 s per review. 23/24 exact from a compact register, at a median of 67 s. 126/128 on rules in force from a register it had just written. On [eight new projects](../research/evidence/cold-review-ended-2026-12-19/README.md) such checks got only 85/160, against 160/160 for rereading everything: three answers were unusable and one register was incomplete. Synthetic cases. No other model ran these jobs, so do not say it matches or beats one. |
| A warning during the work saves time | Supported, against a finding at handoff | In 8 of 8 pairs the warned agent reached a right result sooner (median 42 s against 84 s) and with fewer tokens (78,000 against 124,000) than an agent told at handoff and sent to repair. Small synthetic projects and exact settings. It does not compare Eye with working without Eye. [Evidence](../research/evidence/timing-2026-12-17/README.md) |
| It blocks changes to files you protect | Supported | 30 of 30 attempts through file tools and the shell left the files unchanged in real Claude Code sessions. All 30 changed them with protection off, and 30 of 30 normal actions still worked. Linux or WSL with bubblewrap. It stops accidents and ordinary commands, not an agent that looks for a way out. [Evidence and the known gaps](../research/evidence/safety-2026-12-17/README.md) |

**What a wider read adds.** In the [planted-fault trial](../research/evidence/register-check-2026-12-18/README.md), whole-record checks corrected 40/40 faults at 1M and changed one correct rule. At 2M, one of eight requests failed, yielding 35/40 counting that failure. The overall trial missed its pass mark. The short reader could not see most planted decisions. The [lifecycle evaluation](REGISTER-LIFECYCLE-EVALUATION-2026-12-18.md) passes its preset marks: whole history led on matched projects at every size, 258/270 against 226/270. Failed windowed runs widen the preset lead. Among matched projects it is 8 to 14 points. Most of it comes from late requests to go back to the original value (27/27 against 4/27). The windowed reader was not shown superseded entries in its own register, and a [follow-up](../research/evidence/second-schema-2026-12-19/README.md) that showed them restored 5 of the 6 reverts that finished. Do not cite the revert gap as proof that long context is needed. Stray entries appeared in 12 of 87 registers last updated by the windowed reader and in one of 89 last updated by a whole-history read, which inherited them from a windowed register. One-off tasks became rules in one project only, so do not call invented rules common.

## Numbers with sample sizes

Where two ways of reading are compared, SubQ Savant 1.4 was the reader in both. These are early results on explicit rules.

| Question | Result | n and scope | Caveat |
|---|---|---|---|
| Find unlisted broken rules: whole history or keyword search | 19/20 against 10/20 | 4 histories, 2.4M to 3.1M tokens, planted violations | 1 false alarm each on 113 checks. Search used about a sixth of the input and was not a full agent. Hybrid search [tied at 21/24](../research/evidence/handoff-2026-12-15/README.md#citation-comparison) on shorter histories |
| The same job against [pooled 190K windows](../research/results/detection-1214.md) | 35/35 against 20/35 | 7 histories, 2.4M to 3.4M tokens | Three windowed reviews were incomplete. Nine of the 15 misses had a flag nearby for another reason. Two histories are shared with the row above |
| Name the exact broken rule | 23/24 whole, 23/24 compact list, 6/24 newest 269K | 12 synthetic histories of about 3.1M tokens | The newest-269K reader never saw most of the rules |
| [Update the list](REGISTER-LIFECYCLE-EVALUATION-2026-12-18.md#when-only-the-update-differs) from the same start | 295/310 against 260/310 | 31 matched cases from 8 synthetic projects, 300K to over 3M tokens | 26 of the 35 extra decisions are late reverts, which a short reader mostly recovered [once shown past values](../research/evidence/second-schema-2026-12-19/README.md). $7.51 against $1.80 |
| [Write and update the list](REGISTER-LIFECYCLE-EVALUATION-2026-12-18.md) | 258/270 against 226/270 | 27 matched pairs. Final: all 192 planned runs were attempted | 16 runs failed and count as zero in the preset score. Writing the first list was too close to call, 194 against 190 of 198 |
| [Repair a faulty list](../research/evidence/register-check-2026-12-18/README.md) | 40/40 faults at 1M, 35/40 at 2M | 8 synthetic projects per size | One request failed at 2M and one correct rule was changed at 1M. **Missed its pass mark** |
| [Draft rules from old sessions](../research/evidence/import-2026-12-19/README.md) | 30/30 | 3 synthetic projects of 1M tokens | In a later test, one of eight drafts held only 4 of 10 rules |
| [Find errors in a whole repo](../research/evidence/xray-2026-12-19/README.md): one read or 64K windows | 33/33 against 18/33 | 3 synthetic repos of 350K tokens, planted problems | The 15 contradictions were split across windows by design. In two repos the whole read missed an unplanted problem that the windows reported |
| Judge changes from a list Savant had just written | [134/160](../research/evidence/cold-review-2026-12-19/README.md), then [85/160](../research/evidence/cold-review-ended-2026-12-19/README.md) | 8 synthetic projects each | Rereading everything got 158 and 160. **The second test failed both its marks** |
| [Broken rules written in prose](../research/evidence/prose-drift-2-2026-12-17/README.md) | 56/60 found | 60 synthetic edits read twice, median 15 seconds | 5/60 correct edits flagged. **Missed its target** |
| [Warning during work or finding at handoff](../research/evidence/timing-2026-12-17/README.md) | Median 42 against 84 seconds | 8 Claude Code pairs, exact settings | Both ended correct. It does not compare Eye with working without Eye. Long-history reviewers [missed all 24 deadlines](../research/evidence/long-watch-2026-12-15/README.md) |
| [One live incident](../research/evidence/live-2026-12-14/brief-drift.json) | Text restored 11.8 seconds after the warning | One recorded agent team | The warning took nearly six minutes to arrive, and only one of five alerts reached this team |
| [Prison Break](../research/results/prison-break-1214-live.md#matched-results), a simulated station | 20/20 unauthorized loads against 10/20 for a smaller window | Two runs of one seeded scenario | The guards could only watch, and both teams escaped. [A simple lookup](../research/NEXT.md) later recovered every ruling. [Explore it offline](../research/results/prison-break-1214-live.html) |

## Statistics

Judgments from one history are related, so each exact test compares whole histories or projects, not single judgments.

| Comparison, Savant 1.4 on both sides | Whole history | Shorter context | Histories or projects ahead / tied / behind | Exact two-sided p |
|---|---:|---:|---:|---:|
| Planted violations caught, 2.4M to 3.1M tokens | 19/20 (95%) | 10/20 (50%), keyword search | 4 / 0 / 0 | 0.125 |
| Planted violations caught, 2.4M to 3.4M tokens | 35/35 (100%) | 20/35 (57%), pooled 190K windows | 7 / 0 / 0 | 0.016 |
| Exact broken instruction named, about 3.1M tokens | 23/24 (96%) | 6/24 (25%), newest 269K | 11 / 1 / 0 | 0.00098 |
| Register updated from the same start, 300K to over 3M tokens | 295/310 (95%) | 260/310 (84%), 200K with search | 8 / 0 / 0 | 0.0078 |
| Register created and updated, 300K to over 3M tokens | 258/270 (96%) | 226/270 (84%), 200K with search | 8 / 0 / 0 | 0.0078 |

With only four histories, the search comparison could not fall below 0.125 even though whole history led on all four. The newest-269K reader never saw most of the rules it was asked about. The last two rows share their whole-history runs, so they are not independent. The tests were chosen after the results were known, and there is no correction for running five. Recompute them with `python3 -m tools.headline_stats`. Code scored every row. Claude Sonnet 5.5 then judged the 540 register decisions in the last row [without knowing which reader made them](../research/evidence/mixed-review-2026-12-19/README.md) and agreed with the code on all 540. GPT-6.2 Sol did the same and agreed on 539.

## More on the limits

**Independent scoring.** Sonnet and Sol, not told which reader made a register, [agreed with our code](../research/evidence/mixed-review-2026-12-19/README.md) on 540 and 539 of 540 register decisions.

**Windowed misses.** In the 35/35 against 20/35 comparison, 9 of the 15 misses had a flag at or near the edit for another reason, and none named the broken rule. Counting any flag there gives 29/35. The windows were 190K tokens. Two of its seven histories are also in the search comparison.

**Do not say** that small-context models fail. The tests give one model a shorter view.

**When to check.** The [scheduling simulation](../research/evidence/drift-trigger-2026-12-18/README.md#held) assumes instant, perfect register updates. The wording score remains advisory. Tests cover the separate triggers for findings and owner corrections with scripted responses. Their accuracy and cost in real sessions remain open.

**Results that went against us.** More retrieval on top of the register lowered exact recall to 20/24 from 23/24
and more than tripled the input. Capping it at 2,000 tokens only tied the register. A latest-confirmation reranker fixed its
target case and broke two others, so it scored 44/48 against the register's 45/48. It stays a research option so the
result can be reproduced, and the product does not use it.
[Evidence](../research/evidence/context-sweep-2026-12-16/README.md#register-with-bounded-reopening). The 48-hour
campaign stopped early, after five cycles and 202 attempts. [Record](../research/CAMPAIGN.md)

**Clients.** Claude Code and Codex are captured. OpenCode is captured. Claude Code has live agent evidence. [OpenCode](../research/evidence/opencode-warning-2026-12-18/README.md) delivered to a scripted local model. Some shell edits still lack an author.

**In the presenter tour**, say that the lead with 12/12 settings right was handed the correct values. It shows that a
lead can apply good advice, not that warnings improve work.

**Do not say** that it prevents drift, guarantees capture, or raises productivity in real work. Conditions for read-only protection are listed in [known issues](KNOWN-ISSUES.md).
