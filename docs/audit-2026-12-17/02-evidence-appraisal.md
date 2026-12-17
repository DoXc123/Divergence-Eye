# 02 · Evidence appraisal

**Question:** does the existing experimental evidence genuinely support the product's claims?
**Sources:** `research/` (paper, preregistrations, results, evidence archives), `docs/ROADMAP.md`,
`docs/SCORECARD.md`, `docs/AUDIT-2.md`, `docs/PROJECT-AUDIT-2026-12-15.md`, and the saved score files. No new
model calls were made; saved outputs were re-scored offline where a replay tool exists.

## Verdict in one paragraph

The evidence **supports** a narrow, real claim: when a governing fact is far away (hundreds of thousands to
millions of tokens) or never restated, a reviewer with the whole eligible history finds planted violations and
recovers exact evidence chains that a 200k window, a trailing window or a fixed BM25 search often misses. The
evidence **does not support** three broader claims: that whole history beats a strong compact decision register,
that long-context review is the right default product strategy, or that warnings improve final outcomes. Those
three are exactly the claims a competition judge is most likely to test. The project's own documents mostly say
this; the risk is that headline framing outruns them.

## Claim-by-claim appraisal

Legend: **Supported** = the saved evidence directly establishes it on its stated scope · **Partial** = direction
supported but with a material rival explanation or thin sample · **Not established** = the evidence is absent or
points the other way.

| # | Claim (as framed in the repo) | Evidence | Verdict | Confidence / main threat |
|---|---|---|---|---|
| C1 | Whole-history review catches violations a **200k window** misses, especially when the rule is far from the act | Context sweep fresh-12: open 23/24 vs 200k 6/24 (bootstrap +70.8 pts, 95% [+50,+87.5]); matched padding 3 seeds: 200k 4/6→0/6→0/6 across 0.3/0.9/1.7M bins while open stayed 5/6; detection distant singles 24/24 vs 13/24; Prison Break 4M budget 5/5 distant holds vs 500k 0/5 | **Supported** | High on the narrow claim. All from one generator template; exact-pair scoring; no blinded adjudication; 200k arm had one invalid output counted as failure (correct rule, but long arms need calibrated output allowances) |
| C2 | Whole history beats **interactive retrieval** | Detection 4 paired histories: full 19/20 vs retrieval 10/20 single faults, 12/13 vs 5/13 distant; 5.9× input. Handoff 12 histories: 21/24 vs 21/24 exact pairs. Drift pilot: 6/6 vs 6/6 at 568 vs 268,184 input | **Partial** | Retrieval is fixed/interactive BM25 without a full tool-using agent loop; it ties on the held-out handoff set. Not a fair stand-in for "complex agentic workflows" |
| C3 | Whole history beats a **strong compact memory** | Context sweep: register 23/24 vs open 23/24 at 51,198 vs 36.9M input (~1/720). Matched padding: register 5/6→6/6→6/6 vs open 5/6. Project-context: retrieval 6/6, bounded history 5/6, recent 2/6. Rollover: 8/8 all three. Compound post-hoc register control: 7/8 verdicts | **Not established** (it ties or loses) | The register arm benefits from fixtures that state decisions explicitly. But that is also the realistic best case for a well-run decision log, and it is the arm the product actually ships. No evidence yet for the *incremental* value of whole history over it |
| C4 | Whole history returns **complete citation chains** | Compound at 2.1M+: whole 2/2 exact, hybrid 0/2; detection incomplete chains 0/7 (full) vs 3/7 (windows). But whole also failed one valid ending (output cap) and hybrid approved 2/2 valid endings | **Partial** | Two compound families; exact-chain scoring is strict and the right metric; sample too small for a general recall claim |
| C5 | A **timely warning improves the final outcome** | Long-watch: 0/24 timely for whole and compact. Native cohorts: 0/24 before handoff. Compound enriched: 1/2 timely, 1/2 repaired vs 0/2 silent. Invoice pilot: both arms repaired. Field loop: 11/12 timely model acknowledgements (scripted, precomputed rule) | **Not established** | No randomized, independently scored outcome trial. Silent arms frequently repair. The one observed correction is confounded by reused cases and changing readiness |
| C6 | The supervisor finds **natural drift** in real project work | Natural R22 failures 0/5 and disputed; no natural positive sample; native pilots are bundled projects with scripted faults; Study 3 blocked by share settings | **Not established** | The paper says natural detection remains unmeasured. Do not claim it |
| C7 | **Independent verification** prevents accepting stale or wrong work | Recheck trial: naive reuse allowed 4/4 invalid exports; base-only 1/4; base+override 0/4. Regression tests cover stale passes, changed inputs, missing/symlinked tests. **Counterevidence:** probe P-02 reproduces a repair resolving after the file changed (mission stale, immediate check fails); P-03 an acceptance `current` with no coverage for a changed path; P-01 a repair resolving with zero checks. The approved Ledgerline suite also omitted a half-cent tie case and passed while a probe failed | **Partial** | Mechanism is right, enforcement is incomplete. It validates declared inputs only, and the repair/acceptance closures do not yet bind to the current candidate |
| C8 | The decision record survives a **change of personnel** | Mission snapshots, registry boundaries, archived findings, lease reopening, replacement-lead trial 2/2 | **Partial** | Strong mechanism and tests; the 2/2 trial is scripted. No comparison yet against a shared decision log with two replacement leads |
| C9 | **Parallel multi-agent coordination** works | Lease tests, joint review, worktree coordinator, two-worktree field trial, 12/12 paired native cohort | **Partial** | No 4–16 worker stress, no stale-work rate, no owner-minutes data |
| C10 | The system handles **million-token project histories** | Research: 3.07M-token request, 3.2M ceiling, 2M+ compound cases. Product: 32k routine packet, 3MB live precompute, SQLite journal | **Partial** | The capability is proven in the research harness, not the shipped path. State growth and retention are unresolved |
| C11 | Long context is **cost-effective** | Whole history 36.9M input vs register 51k; hybrid 134k vs whole 8.8M on compound; but whole cost 51% less than repeated windows on detection | **Partial / workload-dependent** | Against windows, whole can be cheaper. Against register/hybrid it is 18–720× more input. No cost-per-verified-outcome study |
| C12 | The results are **reproducible** | The replay tools I ran pass (`verify`, `handoff_trial`, `recheck_trial`, `drift_probe`, `rollover`, `score_long_watch --check`, `mission_replay`). **Counterevidence:** the CI project-context commands fail with "Request changed", and the documented fresh-12 sweep fails with "changed study plan" at HEAD. | **Partial** | Saved outputs are re-scorable with the right adapter (the probe audit's recount verifies receipts), but the documented commands do not currently reproduce. Do not refresh historical hashes to make CI pass |

## Methodology assessment

**Strengths**

- **Pre-analysis plans exist** (`PREREG*.md`) and deviations are recorded in `PREREG-ADDENDUM.md` and the paper's
  "Changes to the planned analysis".
- **Hidden labels:** the paper states the scorer's key is never in the prompt; scoring is deterministic and local.
- **Matching:** within a comparison the reviewer model, prompt, candidate and plan are held fixed; context-sweep
  arms differ only in the evidence supplied.
- **Negatives and controls:** valid endings, clean controls, authorized exceptions, failed writes, false-alarm
  denominators.
- **Preserved failures:** partial window outputs, invalid/truncated answers, rate-limited requests and unavailable
  records stay in denominators or are reported.
- **Honest post-hoc labeling:** the latest-confirmation selector, distance series, chronology intervention and
  register-with-reopening are explicitly marked exploratory.
- **Statistics:** the context-sweep bootstrap resamples whole histories (verified in `tools/context_sweep.py`),
  which is the correct clustering unit, and is labeled descriptive.

**Weaknesses and threats to validity**

| Threat | Where | Why it matters |
|---|---|---|
| **Single generator template** | Fresh-12, multi-seed, distance series, matched padding all come from one handoff generator | The register arm sees explicit decisions; the whole arm sees the same template's filler. External validity is unproven |
| **Small independent n** | 2 compound families; 3 distinct matched 2M+ faults in detection; 4–12 histories per sweep; 4 settings in the mission pilot | Intervals are wide; some headline counts are correlated items from one history |
| **Overlapping case sets** | Detection full-vs-search and full-vs-window share histories | The paper explicitly does not pool them; readers may still add them |
| **Unblinded adjudication** | Most exact-pair scoring is automatic (good), but semantic validity of unmatched alerts was rated by one AI reviewer in one sample | Precision in use is uncertain |
| **Output-cap confound** | Initial context sweep: 200k and open arms returned no verdict at 4,096 output tokens; summary arm also exhausted | Early tables are not a clean input comparison; later 8,192/16,384 reruns mitigate it |
| **Compute not equalized** | Detection comparisons vary calls and total input | The comparison is "procedure as used", not "same budget" |
| **Same model family** | Savant 1.4 is the reviewer, the planner and the lead in several trials; the repository was developed with Savant | Self-preference, shared blind spots and possible training contamination are uncontrolled |
| **Scripted agents** | Native and field trials use scripted tool order and model decisions; acknowledgements are model echoes | Cannot infer human or free-agent behavior |
| **No natural positives** | R22 disputed; Study 3 blocked | Real-world incidence and precision are unknown |
| **Cost rates** | Model was listed as free; estimates use archived reference rates | The "cost" is an estimate, not a bill |
| **Green suite, failing behavior** | 1,364 tests pass while probes P-01…P-04 reproduce Critical failures | Coverage is broad but not behavior-complete; a passing suite is not sufficient evidence of correctness |

## Data leakage / contamination review

No evidence was found of the answer key, case labels or expected alerts entering a reviewer prompt. The
following are the residual leakage-like risks, in decreasing importance:

1. **Construct leakage:** the register arm is a log of the same parent decisions the generator used to create
   the case. It is not cheating, but it makes the register unusually well-informed compared with real projects.
2. **Lexical leakage:** in the detection study the planted act and the governing rule often share words, making
   retrieval and matching easier (the paper notes this).
3. **Helper leakage:** the compound helper disclosed a protected path in some items; those are excluded from the
   headline.
4. **Self-review contamination:** a model reviewing code produced by itself or its family may be more favorable
   or more blind. This is not measurable here.
5. **Training contamination:** the public repository and its fixtures may be in the reviewer's training data.
   There is no way to rule this out; the reviewer never receives the key, but familiarity with the fixture
   template could inflate scores. This applies to all public-benchmark work and should be disclosed.
6. **Post-hoc selection:** many exploratory arms were run; the ones reported are labeled, but a reader should
   treat the best-looking as upper bounds until a frozen confirmatory run.

## Does the evidence support the *product's* claims?

| Product-level claim | Supported? | What is missing |
|---|---|---|
| "Live drift supervision for Codex, Claude Code and OpenCode" | **Partial** | Capture exists for all three; in-session advisory only works for Claude Code; OpenCode advisory is unreachable through the launcher; Codex writes are weakly attributed |
| "Links observed edits and worker handbacks to approved intent and independent verification" | **Largely supported** | Mechanism is real and tested; attribution is incomplete for shell/apply_patch and multi-agent writes |
| "Long-context AI supervision demonstrates practical advantages" | **Partial** | Advantage over 200k windows is shown; advantage over compact/agentic alternatives is not; delivery advantage is not |
| "A warning changes what the team ships" | **Not established** | One observed correction; silent repairs; no powered outcome trial |
| "The owner can accept an exact candidate and see why" | **Partial** | Acceptance binds evidence by design and goes stale, but probe P-03 shows it can report `current` with no coverage for a changed path; usability with real owners is unmeasured |

## What would change the verdict

1. A **frozen, powered** matched comparison on fresh repositories with blinded adjudication, comparing open,
   200k, register, register+reopening and hybrid at equal reviewer settings, with clustered intervals and a
   pre-declared +15-point detection rule. This would settle C1 vs C3.
2. A **head-to-head** against a tool-using agentic supervisor on the same cases and deadline. This would settle
   the competition framing.
3. A **randomized native intervention trial** with free-choice workers and independent final scoring. This
   would settle C5.
4. A **natural-drift cohort** with two blinded human adjudicators. This would settle C6.
5. The **five-user exercise** and an **independent isolation review**. These settle usability and containment.
6. **Each probe as a regression test.** A fixed build must pass both the unit suite and the probe set; today the
   suite is green while P-01…P-04 fail.

None of these requires changing the architecture first. The honest position today is: *the evidence establishes
where whole history helps and where it does not; it does not yet establish that the product's default strategy
should be long context, or that supervision improves outcomes.*
