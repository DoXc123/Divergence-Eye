# Divergence-Eye · independent engineering and competition readiness audit

**Date:** 17 December 2026 · **Scope:** the checkout at `4f476d1` (`session-stop`, working tree clean)
**Mode:** offline, read-only review plus local test execution. No paid calls, no remote reviews, no live campaign.

This directory holds **two complementary audits produced the same day**:

- the **breadth and evidence audit** (numbered documents below), covering architecture, research validity,
  competition readiness and a phased plan;
- the **probe audit** (`issues.md`, `validation.md`, `probes.py`, `observations.json`, `capacity.jsonl`,
  `recount.py`), which drove executable probes against the implementation and reproduced concrete failures.

The probe observations were independently rerun from `probes.py` during this audit and matched
`observations.json` exactly. Where the two audits disagree on severity, the probe evidence is authoritative:
behavior that was reproduced outweighs a reading of the code. The probe audit's original index was not
preserved when the two runs collided in this directory; all of its other files are intact.

## Breadth and evidence audit

| # | Document | What it answers |
|---|---|---|
| 1 | [Engineering audit](01-engineering-audit.md) | Is the architecture and implementation sound? Where does it break? |
| 2 | [Evidence appraisal](02-evidence-appraisal.md) | Do the experiments genuinely support the product's claims? |
| 3 | [Issue register](03-issue-register.md) | Prioritized defects, gaps and risks, reconciled with the probe register |
| 4 | [Workflow validation matrix](04-workflow-validation-matrix.md) | Which user workflows are validated, partial or unvalidated |
| 5 | [Baseline evaluation plan](05-baseline-evaluation-plan.md) | A reproducible baseline plus the authorized study that would settle the open questions |
| 6 | [Competition readiness](06-competition-readiness.md) | How competitive is this entry, and where is it exposed? |
| 7 | [Improvement roadmap](07-improvement-roadmap.md) | Phased engineering plan with exit criteria |
| 8 | [Demonstration scenario](08-demonstration-scenario.md) | A concrete, honest 8-minute demo built from real product paths |

## Probe audit (companion)

| File | Content |
|---|---|
| [issues.md](issues.md) | 23 prioritized issues: 4 Critical, 14 High, 5 Medium, each with a release test |
| [validation.md](validation.md) | Workflow matrix, run record, browser results and burst capacity table |
| [probes.py](probes.py) | Offline probes using disposable Git projects and fake replies |
| [observations.json](observations.json) | Recorded probe output (independently rerun and matched) |
| [capacity.jsonl](capacity.jsonl) | Burst results at 1/2/4/8/16/32 synchronized workers |
| [recount.py](recount.py) · [recount.json](recount.json) | Read-only recount of the saved context evidence |

Two links inside the probe audit (`competition.md` from `issues.md`, `baseline.md` from `validation.md`) point to
files that are not present. The corresponding material in this collection is
[06-competition-readiness.md](06-competition-readiness.md) and
[05-baseline-evaluation-plan.md](05-baseline-evaluation-plan.md); the probe audit's own text was left unchanged.

## Executive verdict

Divergence-Eye is a **serious, well-engineered research product with an unusually honest evidence record**. Its
real contribution is not "long context" by itself. It is an **authority-aware evidence pipeline**: an approved
decision is versioned, resolved at the moment of an action, bound to a candidate, verified by a separate check,
and kept addressable after personnel change. Most agent-supervision tools stop at logs or guardrails; this one
can answer "which rule governed this write, under which exception, and what did the independent check establish?"

The engineering base is strong: 1,364 tests pass on Python 3.12 and 3.14 (with an isolated `TMPDIR`), the replay
tools exercised here reproduce their saved tables, no build artifacts are tracked, and the cockpit uses loopback
binding, a bearer token, Origin and Host checks and a restrictive CSP. Two documented reproduction commands do
fail at HEAD (the project-context trial and the fresh-12 context sweep, on manifest/request-hash checks) and must
be fixed with versioned adapters rather than by refreshing historical hashes.

But the audit found **four reproduced Critical defects** in the trust path, and they matter more than any
missing feature:

1. **Repair authority:** a finding's entry ID is resolved as if it were a rule name. A missing obligation counts
   as "gone", so a repair can resolve with an active guard and zero checks.
2. **Stale repair:** a check that passed before the file changed can still resolve a repair; the immediate
   recheck then fails.
3. **Acceptance:** an acceptance can report `current` while a changed file has no review coverage, because it
   trusts a supervisor snapshot that lags the change.
4. **Scoped sharing:** reopening a record admits the whole payload when any referenced path is in scope, so
   out-of-scope content can reach a review client; the natural-context file list also includes unrelated paths.

These are localized and testable, but until they are fixed the repair, acceptance and remote-sharing paths
should not be described as safe or independent.

The central product claim is also **not yet established**:

- **The shipped supervisor is bounded far below the evidence.** Routine review is capped at 32k tokens/192 KB,
  conversation history at 64 KB, an audit at 48 KB, and live precompute at 3 MB. The multi-million-token wins
  came from the research harness.
- **A good compact register matches whole history** on the most controlled matched sweep (23/24 vs 23/24 at
  about 1/720 of the input) and on matched padding (5–6/6 vs 5/6). What is demonstrated is that whole history
  beats a **200k window** (6/24), not that it beats strong compact memory.
- **Timely delivery and improved outcomes are the weakest links.** The long-watch pilot delivered 0/24 warnings
  before the decision deadlines (ready in 35–310 s against 22–32 s deadlines). Native cohorts delivered 0/24
  before handoff. The field loop reports 11/12 timely acknowledgements at p95 0.142 s, but in a scripted,
  headless harness with a precomputed rule and a model echo, not a human acting on a warning.

## What to do first

1. **Fix the four Critical probe findings** and turn each probe into a regression test. Nothing else should be
   described as trusted until this is done.
2. **Bound the supervisor state.** `supervision.json` and `status.json` grow without limit, and native advisory
   silently stops above 16 MB.
3. **Close the evidence-to-product gap:** make the review policy an explicit, measured choice (register first,
   escalate when needed) and record which arm produced each finding.
4. **Reconcile client parity:** Codex write attribution, OpenCode advisory reachability, cross-session handoff.
5. **Only then** fund the powered context comparison, native delivery trial and five-user usability exercise.

All existing research evidence was preserved. Nothing in `research/` was modified.
