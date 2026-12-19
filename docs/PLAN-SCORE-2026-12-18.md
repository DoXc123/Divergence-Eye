# Score plan · Divergence-Eye → 10 / 10 / 10

> **Dated record or plan, not the current status.** [Which page is current](START-HERE.md#which-page-is-current)

**Date:** 2026-12-18 · **Source:** external ranking of 47 `BuiltWithSavant` repos (same rubric as the competition)
**Current:** Usability 8 · ContextMaxxing 9.5 · Originality 9 · Technicality 9 → 35.5/40 *(re-audited 18 Dec: six Wave 1 items closed or verified; ContextMaxxing moved after the lifecycle comparison)*
**Target:** Usability 10 · ContextMaxxing 10 · Technicality 10 (Originality is not the bottleneck)

Scores are re-derived, not self-assigned: each item below names the evidence that would move the number.

## Rubric (what the numbers mean)

| Axis | 10 means |
|---|---|
| Usability | A stranger on a fresh machine completes the main job unaided in minutes: no manual hook trust, a live client verified, the repo's own five-user bar passed, no known broken path. |
| ContextMaxxing | A pre-registered, blinded, natural-history comparison across distance, position and dependency count, with published negatives, cost per correct decision, and a stated answer to "is a bigger window actually better?" (either answer is acceptable). |
| Technicality | CI fully green from a fresh clone in every supported environment, no owed human passes, independent isolation review done, artifacts and evidence links current, real-client integration covered. |

## Baseline already in place (don't rebuild)

- `sh bin/eye verify` passes offline; `sh bin/eye audit --example --no-open` works.
- `python3 -m unittest discover -s tests`: 1364 tests, 4 errors, 1 skipped in a plain checkout (all 4 in `tests/test_cc_swarm.py`, environment-dependent: CLI/sandbox).
- `.github/workflows/evidence.yml` already runs fixture checks, `eye verify`, project-context and native-project trials, mission stress, `node --check`, a Playwright cockpit check and the full suite with `EYE_SANDBOX=none`.
- Matched context evidence exists: 200K 6/24 vs open 23/24 vs register 23/24 (~51K input); padding sweep 4/6→0/6→0/6 at 0.9M/2.6M/5.2M (on one history, 2/2→0/2→1/2 at 0.3M/0.9M/1.7M); bounded reopening 23/24, unbounded 20/24.

---

## Usability 8 → 10

| ID | Item | Acceptance | Evidence to commit | Depends on |
|---|---|---|---|---|
| U1 | Real-client supervised session | One end-to-end session on Codex, Claude Code and OpenCode, each with a saved receipt and cockpit capture | `research/evidence/native-client-<date>/` per client | nothing |
| U2 | Five-user exercise | 4 of 5 explain the rule, edit and check status unaided in 5 minutes (the repo's own bar) | Script, raw notes, pass/fail table | U3 |
| U3 | Remove manual hook trust | A fresh user reaches the first supervised session without editing settings or opening `/hooks` | Before/after transcript on a clean machine | nothing |
| U4 | Fresh-machine quickstart | Documented one-command path verified on a clean WSL/Ubuntu box and one macOS box | Command log + screenshot | U3 |
| U5 | Missing artifact | `benchmarks/responses/baseline_fr20.jsonl` present, or the README marks `twenty-question-benchmark` incomplete | Committed file or corrected claim | nothing |
| U6 | my-app supervisor | 12/12 milestones verified; `remote` and `share` scopes enabled | Updated roadmap/state entry | owner scopes |
| U7 | Cockpit A3 detail | Blocked milestones, changed checks and budget detail visible beyond the summary line | Screenshot + test | nothing |
| U8 | Native delivery rerun | 10/12 timely acknowledgements on the approved budget | Trial receipt | owner budget |
| U9 | Limitations page | Every published negative result linked from one page (timing miss, unbounded reopening, reranking, campaign stop) | `docs/LIMITS.md` | nothing |

## ContextMaxxing 9 → 10

| ID | Item | Acceptance | Evidence to commit | Depends on |
|---|---|---|---|---|
| C1 | Bound reopening | A stated bound with a test; reopening beyond it is refused or summarized | Policy doc + regression test | nothing |
| C2 | Reranking regression | Latest-confirmation reranking either beats the register (≥45/48) or is removed | `research/evidence/.../README.md` | nothing |
| C3 | Natural histories | Study 3 runs register / 200K / open on consented real history (my-app share scopes or an owner-supplied history) | Evidence dir with hashes | U6 |
| C4 | Blinded adjudication | Pre-registered labels, two independent graders, a recorded resolution rule | Protocol + adjudication file | C3 |
| C5 | Study 1 confirmatory | 4 evidence families, distance bins ≤16k / 80–150k / 400–800k / 1.5–2.5M, position and dependency count as factors, ~120 matched histories, paired 95% intervals clustered by history, +15 pt detection rule and +5 false-alert margin | Frozen manifest + report | owner budget (~532M input tokens) |
| C6 | Study 2 · bounded memory | Pre-registered register-vs-open test on the same task; report cost per correct decision, not just accuracy | Report | C3 |
| C7 | Study 4 · live intervention | Native client, harder cases where the silent arm can fail, independently scored final candidate | Report | owner budget + native client |
| C8 | Field-loop close-out | At 2026-12-18T04:37Z: freeze evidence, score by family, preserve negatives, rescore the repo | Frozen snapshot + family scores | field loop |
| C9 | Effective-capacity report | Exact-source recall by cap and distance, plus verified timely handoffs against latency and cost | `research/evidence/.../capacity.md` | C3/C5 |

**Pre-registration rule:** every C-item that spends money is frozen before it runs (manifest, prompts, scorer, decision rule). A null or register-wins result is a success if it was pre-registered and reported.

## Technicality 9 → 10

| ID | Item | Acceptance | Evidence | Depends on |
|---|---|---|---|---|
| T1 | Herd the 4 env-dependent errors | `test_cc_swarm` skips with a stated reason when CLI/sandbox is absent; a plain checkout is green | CI run on a clean runner | nothing |
| T2 | Independent isolation review | External review of the field loop's isolation, signed off | Review note in `research/` | reviewer |
| T3 | Lint/type/coverage gates | `ruff` + `mypy` (or equivalent) in CI with a coverage floor; `pyproject.toml` gains the tool config | Workflow change | nothing |
| T4 | Artifact audit | Every README claim links to an existing run with hashes; stale links fixed or removed | Audit table | nothing |
| T5 | Real-client integration test | Nightly/opt-in CI job driving one client end to end | Workflow | U1 |
| T6 | my-app milestones | The last of 11/12 verified | State entry | owner |

---

## Sequencing

**Wave 1 · free, no external dependency (do now):** U3, U5, U7, U9, C1, C2, T1, T3, T4.
**Wave 2 · needs owner action (scopes/reviewer/users):** U1, U2, U4, U6, T2, T5, T6.
**Wave 3 · needs budget approval:** U8, C5, C7 (C3/C6 need scopes + modest spend).

## Owner decisions this plan needs

1. Budget for the native delivery rerun (U8).
2. Budget for Study 1 confirmatory (C5) and Study 4 (C7).
3. Enable my-app remote review/share scopes (U6/C3), or supply a consented history.
4. Name the reference client for OpenCode advisory parity.
5. An independent isolation reviewer (T2).

## Out of scope (won't move these scores)

- More arms on a single history; more sweeps on the same generator template.
- New features unrelated to the supervision loop.
- Cosmetic README work without an evidence link.

## How to re-score

Re-run the same four criteria after Wave 1+2. Expected: Usability 10 after U1–U5, ContextMaxxing 9.5 after C1–C4/C6 (10 only after C3–C5 or a pre-registered bounded-memory result), Technicality 10 after T1–T4.

## Re-audit · 18 December 2026

Re-derived from the workspace, not self-assigned. Checks: `sh bin/eye verify` passes, `ruff check .` passes, 67 `test_project_app` tests pass, 147 Markdown files have no broken links or stale anchors, and re-scoring the still-running lifecycle trial kept the same preset marks and matched pairs.

| Wave 1 item | State | Evidence |
|---|---|---|
| U3 Remove manual hook trust | Open | Codex still needs hooks trusted in `/hooks`. A bypass would change client trust state and needs an explicit decision. |
| U5 Missing artifact | Closed | `~/projects/my-app/README.md` marks the twenty-question benchmark incomplete and names the missing baseline file. |
| U7 Cockpit A3 detail | Partial | Acceptance now lists blocked milestones with unmet dependencies, changed protected checks, and lease plus review budget detail. No browser test ran here. |
| U9 Limitations page | Closed | `docs/LIMITS.md`, linked from the README and the research index. |
| C1 Bound reopening | Closed | `tests/test_project_history.py` proves the 120-row / 64KB bound and refusal of an oversized row. |
| C2 Reranking regression | Closed as a guard | The 44/48 selector stays research-only for reproduction; a test fails if the product adopts it. |
| T1 Herd environment errors | Verified | `tests/test_cc_swarm` passes with a minimal PATH; no guard was needed. |
| T3 Lint/type/coverage gates | Partial | CI now runs ruff plus a scoped mypy gate on 14 register and project modules, and the suite runs under coverage with a 68% floor (measured 70%). Full-package mypy is still not clean, so the type gate covers a growing subset, not everything. |
| T4 Artifact audit | Closed for links | 147 Markdown files, 0 broken links, 0 stale anchors. Claim-level hashes still need an owner pass. |

Re-verified on 18 December after the branch fold: `python3 -m unittest discover -s tests` ran 1510 tests, OK with 1 skipped; `ruff check .` passed; the scoped mypy gate passed; coverage was 70%. U5 concerns `my-app`, not this repository: the only `baseline_fr20.jsonl` reference here is a label the natural-context trial expects to be missing.

**Metric.** Usability stays 8: it still needs U1–U4 and U6. Technicality stays 9: it still owes T2, T5, the full T3 gate and the human passes. ContextMaxxing moves from 9 to 9.5. The lifecycle trial is the fair big-vs-small comparison, and its windowed arm already uses a 200k window with search, so the lead is against a strong retrieval baseline rather than a small-context straw man. Whole history led on matched projects at all four sizes: 14.0, 14.3, 8.3 and 10.0 points. Under its preset scoring, 1M and 2M clear the 15-point bar. 3M clears it on the 181 recorded runs, but two missing runs could still change that. It is not 10: the histories are synthetic, one model and one windowed implementation were used, there was no blinded adjudication, and the overall pass is open. Originality stays 9. The sub-item distribution moved; the headline is 35.5/40.
