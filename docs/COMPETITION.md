# When should a coding supervisor read the whole history?

**Divergence-Eye · ContexxxtMaxxxing Competition · DoXc**

An owner asks for PDF export to work offline. Weeks later, the project switches to a renderer that downloads fonts. A coding agent follows the latest implementation notes perfectly and still ships the wrong thing. In [one of our constructed handoffs](../research/evidence/compound-2026-12-16/README.md#a-small-state-change-across-four-handoffs), a summary preserved both dated records but described the change as an unresolved conflict. Two more handoffs carried that mistake forward.

Finding contradictions and tracing where a project went off course are compelling uses for a large-context model like Savant. But a working project changes with every conversation. **When should a supervisor read millions of tokens again, and what should it remember between reads?**

I built Divergence-Eye to explore that question. Savant can reason about a proposed edit using a compact register of decisions the owner approved. It can also return to the original conversation to find an omission, a later correction or an exception that changes which rule applies. I want a supervisor that can catch an agent following an outdated instruction while still letting the owner change direction.

## How the register rolls forward

![New messages or a wider history check lead to a cited draft. Owner approval updates the register used to review the next edit. Findings can send Savant back to the history.](media/rolling-register.svg)

Suppose an owner sets appointment slots to 15 minutes, changes them to 30, then says “Go back to the original length.” The last message tells you **what changed**. The first tells you **which value to restore**.

1. **Keep the source.** Local client hooks capture prompts and handoffs. The supervisor observes changes in the Git workspace. A [rolling build](../eye/register_build.py) reads new shared messages on request and carries forward an unanswered draft.
2. **Check the memory.** With permission and a review budget, [Savant can compare the register with earlier messages](../eye/register_check.py). The wider read can recover the original 15-minute decision. If the evidence is insufficient, the owner can settle the question.
3. **Keep authority with the owner.** Each proposed change quotes an owner message. The owner inspects the amendment and approves a specific version. Until then, the 30-minute rule still governs.
4. **Use the decision again.** [Routine review](../eye/project_review.py) compares subsequent edits with the applicable rules and exceptions. The cockpit shows cited findings alongside independent checks on the actual files.

The [supervisor](../eye/project_watch.py) can schedule an optional wider read after eight handoffs, 30 owner messages, three distinct Savant findings, or a cited correction that a focused review judges to change approved intent. The owner can request one directly. The separate [wording score](../eye/register_drift.py) stays advisory. [Configuration and sharing limits](PROJECT.md#review-with-savant)

## What the experiments tell us

### A compact register can be enough

We gave Savant 1.4 the same 12 synthetic histories and asked it to match each problematic edit to the exact instruction it violated. Each history had two incidents. Only the evidence supplied to the reviewer changed.

| Evidence supplied | Exact matches | Total input tokens | Estimated review cost |
|---|---:|---:|---:|
| Recent history, nominal 200k window | 6/24 | 3,234,426 | $0.337 |
| Whole history | **23/24** | 36,900,376 | $3.708 |
| Compact decision log | **23/24** | 51,198 | $0.018 |

The compact log used **about 1/720 of the input** for the same score. It already contained explicit decisions. These costs cover reviewer input, cache hits and output at [archived reference rates](../research/evidence/review-2026-12-14/README.md#cost-of-the-saved-reviewer-calls). They exclude register construction and maintenance. The nominal 200k selector actually supplied about 269k tokens per call, and one invalid reply counted as a failure. [Study design](../research/evidence/context-sweep-2026-12-16/README.md#twelve-fresh-matched-histories) · [Frozen cases](../research/evidence/context-sweep-2026-12-16/fresh-12/plan.json) · [Per-case scores](../research/evidence/context-sweep-2026-12-16/fresh-12/score.json)

### Long context can help when the record is incomplete

- **Tracing a decision.** Across two constructed cases with gaps above 2.1 million reference tokens, whole history and hybrid retrieval each caught both violations. Only whole history returned both complete citation chains. Hybrid approved both valid alternatives. Whole history ran out of output on one of them. [Judgments and source records](../research/evidence/compound-2026-12-16/README.md#where-the-judgments-differed)
- **Repairing a faulty register.** At 1M tokens, Savant fixed 40/40 planted faults and changed one of 32 correct rules. At 2M it fixed 35/40 counting a failed request as zero, **missing the overall pass mark**. The recent-only reader lacked most answers by construction. [Checks](../research/evidence/register-check-2026-12-18/README.md) · [Score](../research/evidence/register-check-2026-12-18/score.json)
- **Keeping a register current.** The [interim lifecycle evaluation](REGISTER-LIFECYCLE-EVALUATION-2026-12-18.md) put whole history ahead of windowed reading with search at every size, including 97.1% vs 82.9% at 1M, 93.3% vs 85.0% at 2M and 94.0% vs 84.0% at 3M. All marks pass on 181 of 192 runs; two missing runs could change 3M.
- **Choosing when to reread.** In an [offline simulation](../research/evidence/drift-trigger-2026-12-18/README.md#held), adding a wording threshold of four halved median delay from 28 to 14 messages, but raised checks from 1,931 to 2,785. Check count is a cost proxy. The simulation assumes perfect updates and does not evaluate the triggers based on Savant findings or corrections.

### Supervision must reach the agent in time

In [eight paired Claude Code projects](../research/evidence/timing-2026-12-17/README.md), an exact setting was checked locally. A warning during work led to a correct result in a median of 42 seconds, compared with 84 seconds for a finding followed by repair at handoff. Both approaches finished correctly in all eight pairs. In a separate [long-history trial](../research/evidence/long-watch-2026-12-15/README.md), each reviewer missed all 24 warning deadlines. A correct answer can arrive too late to help.

## Prison Break and the limits of a guard

In [Prison Break](../research/results/prison-break-1214-live.md), order 785023 went on hold at event 21. At event 45,680 the station accepted it for loading. The next order had clearance. Could a guard tell the difference?

Across two runs of the same seeded workload, the larger-window Savant guard flagged **20/20** unauthorized loads. The smaller guard flagged **10/20** and abstained on the distant holds. Neither raised a false alarm. Neither could intervene. Both teams escaped. A later [lookup by order ID](../research/NEXT.md) recovered every ruling and citation, a useful control for a task with stable identifiers. [Inspect the shuttles offline](../research/results/prison-break-1214-live.html) · [Sensor logs and verdicts](../research/evidence/prison-break-2026-12-14/README.md)

I see this as early evidence for studying alignment with explicit instructions and detection of rule breaking. In [two passes over 60 prose-rule edits](../research/evidence/prose-drift-2-2026-12-17/README.md), Savant caught 56 of 60 violations but flagged 5 of 60 edits labeled correct, missing our false-alarm target. These experiments cannot establish an agent’s motives or reliable prevention in real projects.

I’d welcome further investigation on real, consented project histories. My first comparison would give a compact reviewer access to search over the same sources, then measure which approach gets more decisions right **before handoff**, including the cost of keeping the register current.

I’d be delighted to earn a spot in the ContexxxtMaxxxing Competition.

Regards,

**DoXc**

[Try the offline demo](../README.md#see-the-saved-results) · [Reproduce the scores](../research/README.md#replay-the-competition-results) · [Claims and limits](CLAIMS.md)
