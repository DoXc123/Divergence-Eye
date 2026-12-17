# What the evidence supports

17 December 2026. Check a public claim here before repeating it. The reasoning, sample sizes and threats are in
the [evidence appraisal](audit-2026-12-17/02-evidence-appraisal.md), and C numbers match its table.

**Supported** means the saved evidence shows it at the stated scope. **Partial** means the sample is thin or a
rival explanation remains. **Not established** means we should not claim it.

| Claim | Status | Say this, with its limit |
|---|---|---|
| C1 · Whole history beats a 200k window when the rule is far from the action | Supported | 23/24 against 6/24 exact on twelve synthetic histories from one generator. |
| C2 · Whole history beats retrieval | Partial | It won on four paired histories (19/20 against 10/20) and tied on twelve held-out handoffs (21/24 each). The retrieval arm was not a full tool-using agent. |
| C3 · Whole history beats a compact decision register | Not established | They tied at 23/24, and the register used about 1/720 of the input. |
| C4 · Whole history returns complete citation chains | Partial | 2/2 against 0/2 for hybrid, on two compound cases. |
| C5 · A warning improves what gets handed back | Not established | Ready-in-time counts were 0/24 in both the long watch and the native cohorts. The scripted field loop reached 11/12 timely model acknowledgements. The [live trial](LIVE-TRIAL.md) is built to test this and has no complete result yet. |
| C6 · It finds natural drift in real projects | Not established | There is no adjudicated natural sample. Study 3 waits for an owner's consent. |
| C7 · Independent checks stop stale or wrong work being accepted | Partial | Checks cover declared inputs only, and a weak test can pass. The closure bugs the audit reproduced now have regression tests. |
| C8 · Decisions survive a change of personnel | Partial | 2/2 in a scripted replacement-lead trial, with no comparison against an ordinary decision log. |
| C9 · It coordinates parallel agents | Partial | Tested with leases and two worktrees. Capture was timely up to 16 synchronized workers and 39/64 at 32. |
| C10 · It handles million-token histories | Partial | Shown in the research harness. The product's routine review packet is capped at 32,000 tokens. |
| C11 · Long context is cost-effective | Partial | Cheaper than repeated windows in one study, and far more input than a register or hybrid retrieval. |
| C12 · Results are reproducible | Partial | Most replays match. The project-context and fresh-12 sweep commands fail at `4f476d1` on changed request hashes. |

**Clients.** All three clients can be captured. Warnings inside the session work in Claude Code only. Codex shell
writes may lack an author.

**Do not say** that it prevents drift, guarantees capture, or raises productivity.
