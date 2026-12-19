# 06 · Competition readiness assessment

**Subject:** Divergence-Eye at `4f476d1` · 17 December 2026
**Re-audited:** 18 December 2026 at `409c282` plus uncommitted presentation work. The four Critical probes now have fixes and regression tests, and the lifecycle comparison now favors whole history against a 200k retrieval reader. The headline product claim is still unproven. The 17 December record below is unchanged; the [re-audit](#re-audit--18-december-2026) is at the end.

**Positioning under review:** a standalone entry demonstrating the practical advantages of long-context AI
supervision over complex agentic workflows.

## Overall judgment

**Readiness: competitive as a research/engineering entry; not yet competitive as a proof of the headline
product claim.**

The entry is unusually strong on originality, rigor and reproducibility, and unusually exposed on the one
comparison the framing invites: long-context supervision **versus** a strong agentic or compact alternative.
The best available matched evidence shows long context beating a 200k window and tying a compact register.
A judge who reads the research will notice this. A judge who only watches the demo will not, which is a
presentation risk as much as an evidence risk.

My independent four-category score is **about 25/40**, against the repository's own 30.5/40 at an earlier
commit. The difference is not that the work regressed; it is that I weight the unresolved context and outcome
questions more heavily, and the probe audit reproduced four Critical trust-path defects.

| Category | Mine | Repo's | Why |
|---|---:|---:|---|
| Originality | 8 | 8 | The authority/evidence chain is genuinely distinctive |
| ContextMaxxing | 5.5 | 8 | Register ties whole history; delivery latency unresolved; one generator template |
| Technicality | 6.5 | 7.5 | Strong authority/verification design, but repair/acceptance/sharing have reproduced Critical bugs |
| Usefulness | 5 | 7 | No powered outcome evidence; usability unmeasured; silent arms repair |

These are judgments, not measurements. The repo's scorecard explicitly says the same.

## Dimension-by-dimension

Scale: 1 = absent, 5 = credible prototype, 7 = working with material gaps, 9 = repeatable advantage in realistic
comparisons, 10 = independent replication.

| Dimension | Score | Evidence | Exposure |
|---|---:|---|---|
| Problem significance | 9 | Agent supervision is a real, hard problem; the "decision survives personnel change" framing is sharp | A crowded space; many tools claim supervision |
| Novelty / technical depth | 8 | Append-only registry with supersession, scoped exceptions, boundary resolution; candidate-bound acceptance; staged evidence | Some pieces (checks, logs, hooks) are standard; the integration is the novelty |
| Evidence strength | 5.5 | Real 2–3.2M-token comparisons; matched sweeps; honest negatives | Small n, one template, register tie, no natural positives |
| Reproducibility | 8 | Offline replays mostly pass; CI; frozen hashes; no tracked artifacts | Two documented commands fail at HEAD; live calls, timing and authorship cannot be reproduced |
| Product completeness | 6.5 | Cockpit, three capture plugins, checks, acceptance, repair, archive, leases | Codex/OpenCode steering gaps; one workspace; no package |
| Cross-client integration | 5 | Claude Code full; Codex capture-only; OpenCode advisory unreachable | A judge may ask for a live run in each client |
| Delivery / intervention | 4.5 | Field fast path 11/12 scripted; long-watch 0/24; native cohorts 0/24 | The core "supervision" value is the least demonstrated |
| Scalability | 5.5 | SQLite journal; bounded packets; 3.07M research request | Unbounded JSON state; no retention; 16 MB advisory cutoff |
| UX / demo quality | 7 | Offline viewer, tour, video, screenshots, cockpit | Five-user test not run; cockpit is concept-dense |
| Differentiation vs agentic workflows | 5.5 | Authority + evidence + verification chain | No head-to-head against a tool-using agent |
| Rigor / honesty | 9.5 | Preregistrations, limitations, preserved negatives, disputes documented | Rare and valuable; judges reward it |
| Safety / containment | 5 | Sandbox, redaction, opt-ins, trusted-checkout warning | Scoped-sharing probe sends out-of-scope content; independent isolation review pending; local mutable records |
| Trust-path correctness | 4 | Probes P-01…P-04 | Repair can close with zero checks or after a stale check; acceptance can be current uncovered; scope can leak |

Overall: **in the low-to-mid 6s out of 10** on these indicative dimensions. The spread is the story: high on
rigor and originality, low on trust-path correctness, outcome and delivery evidence.

**Before any authority claim is made in a pitch, the four Critical defects must be fixed.** A judge who probes
repair or acceptance will find them, and a claimed "independent verification" that closes on stale evidence is
worse than no claim.

## What actually differentiates this entry

1. **A decision can outlive the person who made it.** The registry resolves the rule in force at an action, with amendments, scoped exceptions and rescissions, and keeps old snapshots addressable.
2. **Evidence is staged, not blended.** Capture, detection, delivery, acknowledgement, repair and verification have separate records; the product refuses to call delivery "read".
3. **Acceptance is bound to an exact candidate and goes stale.** A changed plan, file, receipt, finding or coverage reopens the decision.
4. **The research is published with its failures.** That is a differentiator in a field where demos usually hide the negative cases.

The long-context angle is the *substrate* for (1)–(3), not the whole product. Leading with it invites the register comparison; leading with the evidence chain is both more defensible and more distinctive.

## Judge questions and honest answers

| Question | Honest answer | Readiness |
|---|---|---|
| "What can your system do that a coding agent with search cannot?" | It binds a later action to the exact approved rule and exception, and to an independent receipt, across personnel changes. On pure recall, a strong register or agentic search can tie it. | Answerable, with nuance |
| "Does long context actually beat a good short method?" | Against a 200k window, yes (23/24 vs 6/24; 4/6 → 0/6 under padding). Against a compact register, not shown (23/24 vs 23/24; 5–6/6 vs 5/6). | **Weak** |
| "Does a warning change what ships?" | Not established. One observed correction; silent arms often repair; no powered outcome trial. | **Weak** |
| "Does it work in Codex and OpenCode?" | Capture yes; steering no for Codex, and unreachable for OpenCode through the launcher. | **Weak** |
| "Can it handle a million-token project?" | The research harness can. The shipped supervisor is bounded and its JSON state grows with activity. | Partial |
| "Is the check independent?" | Separate process and receipt, same operator and mutable local store. Procedurally independent, not a separate trust domain. | Answerable |
| "Can I trust an acceptance or a repair closure?" | Not across a scan lag or a changed file today: probes reproduce premature closure. Fixable and localized. | **Weak until fixed** |
| "Can I reproduce it?" | Offline, yes: `eye verify` plus the replay tools. Live calls, no. | **Strong** |
| "How do you know it is not just the model's own bias?" | You do not; same model family reviews and builds. The repo discloses it. | Partial |
| "What did you learn from the failures?" | Output caps, chronology errors in summaries, register strengths, late delivery, silent repairs. The docs record them. | **Strong** |
| "Why should this win?" | Original evidence model, reproducible record, honest limitations, and a working local product; plus a clear next experiment that could settle the context question. | Answerable |

## Competition risks

| Risk | Likelihood | Mitigation |
|---|---|---|
| Judge sees "long context" and asks for the register comparison | High | Say it first, in the pitch, with the tie and the escalation rationale |
| Judge asks for a live demo in Codex/OpenCode | Medium | Demo Claude Code; show the capability table honestly; have a manual path |
| Demo shows archived data, not the product | Medium | Run the cockpit live on a disposable project (see the demo scenario) |
| Claims read as stronger than the evidence | Medium | Use the exact wording in this audit's evidence appraisal; quote the limitations |
| Delivery latency exposed live | Medium | Show the fast path with precomputation and label it |
| Setup fails on the judge's machine | Low–Medium | Ship a ZIP, a smoke-test script and a `--no-open` path |
| Too many concepts in five minutes | High | One scenario, three questions: what rule, what changed, what did the check establish |

## Minimum viable submission vs stretch

**Minimum viable submission (all offline-capable):**

1. A clean ZIP plus `sh bin/eye verify` and `sh bin/eye audit --example --no-open`.
2. The cockpit opened on a prepared disposable project with a saved session.
3. The 8-minute demo in [08-demonstration-scenario.md](08-demonstration-scenario.md).
4. A one-page claim sheet: each claim, its evidence, its status (supported / partial / not established).
5. The research archive with the honest tables.

**Stretch (needs authorization):**

6. A product-path context comparison (register vs open vs 200k) on the frozen sweep.
7. A native delivery rerun against 10/12.
8. The five-user exercise.
9. An independent isolation review.

## Bottom line

If the competition rewards **originality, rigor and a working artifact**, this entry is strong. If it rewards
**demonstrated superiority over agentic workflows**, the entry needs at least one head-to-head and one
end-to-end outcome result before it can compete on that claim. The fastest way to raise the ceiling is not more
architecture; it is to fix the four reproduced trust-path defects, then close the evidence gaps without
overstating them.

## Re-audit · 18 December 2026

This does not rewrite the 17 December record. It records what moved at `409c282` plus uncommitted work.

| Item | 17 December | 18 December | Evidence |
|---|---|---|---|
| Four Critical trust-path probes (P-01…P-04) | Reproduced | Fixed, with regression tests | `tests/test_audit_probes.py` covers repair authority, stale repair, acceptance coherence and scoped sharing. An independent re-probe is still owed. |
| Long context against a strong short reader | Beat a 200k window; tied a compact register | Whole history led a 200k window **with search** on matched projects at 300K, 1M, 2M and 3M | [Interim lifecycle evaluation](../REGISTER-LIFECYCLE-EVALUATION-2026-12-18.md). 1M and 2M clear the preset bar. 3M clears it on the 181 recorded runs, but two missing runs could still change that, so the overall pass is open. |
| Offline reproduction | Two documented commands failed at HEAD | `eye verify` passes, `ruff check .` passes, 1,505 tests pass, 147 Markdown files have no broken links | Local run, 18 December |
| Negative-result index | Scattered across studies | One page | [Limits and negative results](../LIMITS.md) |
| Delivery | Long-watch 0/24 | Long-watch still 0/24. A separate paired trial found a warning during work reached a correct result in a median 42 s against 84 s for repair at handoff | It does not show a warning improves the final outcome in real work. |
| Client coverage | Codex capture-only; OpenCode advisory unreachable | No new live evidence. OpenCode warnings are still untested live (KI-015) | [Known issues](../KNOWN-ISSUES.md) |

**Revised judgment.** The trust-path exposure that dominated the 17 December assessment is addressed in code and tests, pending independent re-probe. The context comparison is stronger: whole history leads even when the short reader already has a 200k window and retrieval. What has not moved is the headline product claim: there is no powered outcome trial, no blinded natural-history adjudication, and no live run in all three clients. Readiness remains **competitive as a research/engineering entry; not yet competitive as a proof of the headline product claim**.

**Indicative four-category view**, same method and scale as above, still judgments rather than measurements: Originality 8 (unchanged), ContextMaxxing 6.5 (was 5.5), Technicality 7.5 (was 6.5), Usefulness 5.5 (was 5) → **27.5/40**, up from 25. The repository's separate 47-repo rubric now reads 35.5/40 in the score plan (`docs/PLAN-SCORE-2026-12-18.md`), with ContextMaxxing at 9.5. The two numbers use different scales and should not be compared directly.
