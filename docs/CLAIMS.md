# What the evidence supports

Updated 18 December 2026. Check a public claim here before repeating it. The reasoning, sample sizes and threats are in
the [evidence appraisal](audit-2026-12-17/02-evidence-appraisal.md), and C numbers match its table.

**Supported** means the saved evidence shows it at the stated scope. **Partial** means the sample is thin or a
rival explanation remains. **Not established** means we should not claim it.

| Claim | Status | Say this, with its limit |
|---|---|---|
| C1 · Whole history beats a 200k window when the rule is far from the action | Supported | 23/24 against 6/24 exact on twelve synthetic histories from one generator. |
| C2 · Whole history beats retrieval | Partial | It won on four paired histories (19/20 against 10/20) and tied on twelve held-out handoffs (21/24 each). The retrieval arm was not a full tool-using agent. |
| C3 · Whole history beats a compact decision register | Not established | They tied at 23/24, and the register used about 1/720 of the input. |
| C4 · Whole history returns complete citation chains | Partial | 2/2 against 0/2 for hybrid, on two compound cases. |
| C5 · A warning improves what gets handed back | Partial | All 6 agents warned about an outdated setting corrected it, and the 5 with a valid silent twin ended right where the twin ended wrong. No false warning in 4 controls. Exact settings, synthetic projects, one worker model. [Evidence](../research/evidence/live-steering-2026-12-17/README.md). Two older cohorts had 0/24 warnings ready in time. |
| C6 · It finds natural drift in real projects | Not established | There is no adjudicated natural sample. Study 3 waits for an owner's consent. |
| C7 · Independent checks stop stale or wrong work being accepted | Partial | Checks cover declared inputs and files Git can see. A changed ignored file leaves a check green, and a weak test can pass. The closure bugs the audit reproduced now have regression tests. |
| C8 · Decisions survive a change of personnel | Partial | 2/2 in a scripted replacement-lead trial, with no comparison against an ordinary decision log. |
| C9 · It coordinates parallel agents | Partial | Overlapping leases are refused across every worktree of a repository. A lease is a record and does not stop a write. With scripted workers and no model, warnings were on time for 32/32 at 16 workers and 39/64 at 32. All events were captured. |
| C10 · It handles million-token histories | Partial | The routine review packet targets 32,000 tokens. The separate opt-in [register check](PROJECT.md#check-the-register-against-earlier-decisions) targets up to two million estimated conversation tokens. Capture and sharing limits apply. |
| C11 · Long context is cost-effective | Partial | Cheaper than repeated windows in one study ($4.31 against $8.81 at list prices), and far more input than a register or hybrid retrieval. |
| C12 · Results are reproducible | Partial | The saved model answers give the published tables without a model key. Collecting new answers can give other numbers. |
| Savant builds an accurate register from a conversation | Partial | 91/92 rules right on unseen synthetic conversations after an independent reading (88/92 on strict patterns). A simple rewrite did as well. One author wrote conversations, labels and instructions. [Evidence](../research/evidence/register-build-2026-12-17/README.md) |
| A wrong exact setting is noticed at once | Supported | About 0.15 s after the supervisor sees the file, in live runs. Only for a top-level field of a JSON file, with remote and live review switched on. |
| It finds broken rules written in prose | Partial | 56 of 60 broken rules found and 5 of 60 correct edits flagged, on fresh synthetic edits whose labels come from running the code. One flag was fair and one borderline. This missed the pass mark we set, as did the first trial. [Evidence](../research/evidence/prose-drift-2-2026-12-17/README.md) |
| A warning during the work saves time | Supported, against a finding at handoff | In 8 of 8 pairs the warned agent reached a right result sooner (median 42 s against 84 s) and with fewer tokens (78,000 against 124,000) than an agent told at handoff and sent to repair. Small synthetic projects and exact settings. It does not compare Eye with working without Eye. [Evidence](../research/evidence/timing-2026-12-17/README.md) |
| It blocks changes to files you protect | Supported | 30 of 30 attempts through file tools and the shell left the files unchanged in real Claude Code sessions. All 30 changed them with protection off, and 30 of 30 normal actions still worked. Linux or WSL with bubblewrap. It stops accidents and ordinary commands, not an agent that looks for a way out. [Evidence and the known gaps](../research/evidence/safety-2026-12-17/README.md) |

**What a wider read adds.** In the [planted-fault trial](../research/evidence/register-check-2026-12-18/README.md), whole-record checks corrected 40/40 faults at 1M and changed one correct rule. At 2M, one of eight requests failed, yielding 35/40 counting that failure. The overall trial missed its pass mark. The short reader could not see most planted decisions. The [lifecycle evaluation](REGISTER-LIFECYCLE-EVALUATION-2026-12-18.md) is interim: whole history led on matched projects at every size, but 11 of 192 runs are missing, so the overall pass is open.

**When to check.** The [scheduling simulation](../research/evidence/drift-trigger-2026-12-18/README.md#held) assumes instant, perfect register updates. The wording score remains advisory. Tests cover the separate triggers for findings and owner corrections with scripted responses. Their accuracy and cost in real sessions remain open.

**Results that went against us.** More retrieval on top of the register lowered exact recall to 20/24 from 23/24
and more than tripled the input. Capping it at 2,000 tokens only tied the register. A latest-confirmation reranker fixed its
target case and broke two others, so it scored 44/48 against the register's 45/48. It stays a research option so the
result can be reproduced, and the product does not use it.
[Evidence](../research/evidence/context-sweep-2026-12-16/README.md#register-with-bounded-reopening). The 48-hour
campaign stopped early, after five cycles and 202 attempts. [Record](../research/CAMPAIGN.md)

**Clients.** Claude Code and Codex are captured. OpenCode is captured. Warnings inside the session are wired for Claude Code and OpenCode, and tested live only in Claude Code (KI-015). Shell writes lack an author.

**In the presenter tour**, say that the lead with 12/12 settings right was handed the correct values. It shows that a
lead can apply good advice, not that warnings improve work.

**Do not say** that it prevents drift, guarantees capture, or raises productivity in real work. Conditions for read-only protection are listed in [known issues](KNOWN-ISSUES.md).
