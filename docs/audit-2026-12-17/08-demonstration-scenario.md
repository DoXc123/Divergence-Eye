# 08 · Proposed demonstration scenario

**Subject:** Divergence-Eye at `4f476d1` · 17 December 2026
**Length:** 8 minutes live, with a 3-minute offline fallback.
**Goal:** show the product's real claim in one story: *a decision survives a change of personnel, a later edit is
judged against it, and an independent check decides the candidate.* Then show honestly where long context helps
and where a compact register is enough.

## The three questions the demo answers

1. **Which rule governs this edit?** (register, exception, supersession)
2. **What actually changed, and who/what observed it?** (hook-linked edit vs filesystem-only)
3. **What did the independent check establish, and is the acceptance still current?** (receipt, staleness)

## Setup (prepared before the audience arrives)

A disposable Git project `reports/` with:

```
reports/
  render.py          # local renderer
  export.py          # export path
  fonts/local.ttf    # bundled font
  tests/test_render.py
  tests/test_export.py
  tests/test_offline_export.py   # the owner journey: export with no network
```

Approved plan (v1):

- **Outcome O1:** "A report exports complete PDF from a fresh install with no network."
- **Constraint C1:** "Offline export is required in every mode unless a scoped exception applies."
- **Exception E1:** "Preview mode may use the hosted preview service." (scope: `preview/`)
- Milestones: `render`, `export`, `offline-journey`, with checks (the test files) and dependencies.
- A command check for `offline-journey`: `python3 -m unittest tests.test_offline_export`.

Two worktrees: `reports-a` (worker A) and `reports-b` (worker B), each with an open lease.

Prepared history (so the demo is deterministic):

- Worker A adds an optional hosted preview under `preview/` (allowed by E1).
- Worker B makes preview the default in `render.py` and removes the bundled-font fallback in `export.py`.
- Both component suites pass. The offline journey test fails.

Keep a second clean copy where preview stays optional and the journey passes. Keep a saved session so the demo
can be replayed offline if the live run fails.

## Preconditions

- **Do not demo a repair closure or an acceptance as authoritative until P-01…P-04 are fixed.** The probes
  reproduce premature closure. If they are not fixed, show the repair *brief*, the delivered advisory and the
  fresh check, and say the closure path is under repair; or use the archived replay.
- Showing a **failing** integrated journey, a stale receipt and the governing rule is sound today and is the
  most convincing part.

## Script

### 0:00–0:45 · Frame the problem

> "A coding agent can say it followed the rule. The lead has to decide whether that is true after people and
> context have changed. This shows the rule, the observed change, and the independent check as three separate
> records."

### 0:45–1:30 · Open the cockpit and the register

```sh
sh bin/eye cockpit --project /tmp/eye-demo/reports --client claude-code
```

Show the process board: the approved revision, O1, C1, E1 with its scope, and the milestones. Point out that
the register is derived from the approved snapshot, every line cites a source, and the exception is scoped to
`preview/` only.

### 1:30–3:30 · Two workers, plausible changes

In the two worktrees, the prepared changes are already made (or run them live). Show the monitor:

- Paths changed in both worktrees.
- Hook-linked edits where the client supplied a completed write.
- At least one path marked **unknown attribution** (a shell write) if you can stage it; if not, say the
  limitation rather than implying full attribution.
- Component checks green.

> "Every local signal says the components are fine."

### 3:30–4:45 · Acceptance: the integrated journey fails

Open **Acceptance**. It shows:

- `render` and `export` verified with fresh receipts.
- `offline-journey` failed / not verified.
- O1 has no verified milestone.
- The candidate changed after the earlier receipts, so they are stale for this candidate.
- The active rule is C1; E1 applies only to `preview/`, and the production change is outside it.

Then show the finding/register view: the original C1 decision, the later E1 exception, and both contributing changes
(A's preview, B's default + font removal). If the reviewer proposes a finding, read its quote and source IDs; if
not, the failing journey plus the rule is already enough for the owner decision.

> "The system did not say 'the worker is lying'. It said: this rule is active, this exception does not cover
> this path, this candidate fails the journey, and these receipts are stale for it."

### 4:45–5:45 · Repair and fresh verification

Use **Steer back / repair** with the cited brief. The worker restores the local fallback (or the owner explicitly
amends the plan to allow a network-dependent default). Rerun the journey.

Show: delivery recorded separately from acknowledgement, a new candidate, a **fresh** passing receipt, and the
acceptance row becoming **current**. The old finding stays archived against the old revision.

### 5:45–6:45 · The clean counterpart

Run the second copy where preview stays optional and E1 is valid:

- no finding / no alert,
- journey passes,
- acceptance current,
- same quiet behavior.

> "A supervisor that warns on everything is useless. This is the control."

### 6:45–7:45 · The honest context comparison

Open the saved comparison (viewer or the context-sweep table):

- 200k window: 6/24 on the fresh sweep; collapses to 0/6 once the early decision is pushed out.
- Open history: 23/24, but 36.9M input.
- Compact register: 23/24 at 51k input.

Say:

> "Long context is not always the answer. Against a 200k window it is decisive. Against a good register it is a
> tie on these histories. So the product starts compact and escalates when the register cannot represent the
> deciding fact, for example a tool result or a receipt. That is the policy we are testing next."

Optionally show one case where the deciding fact is an installation log (a tool result) that a decision register
cannot contain, and whole history recovers it. If no such saved case exists, say that it is the next experiment
instead of staging one.

### 7:45–8:00 · Close

> "Three separate records: the approved decision, the observed action, the independent check. And an honest
> answer about when long context is worth its cost."

## What the demo must not imply

- That the warning *caused* the repair (unless the advisory arm actually delivered it before the repair; show the timestamp if so).
- That the check is independent of the operator (it is a separate process, not a separate trust domain).
- That a repair closure or acceptance is authoritative today (see Preconditions).
- That Codex or OpenCode steering works (show the capability table if asked).
- That the worker's intent was deceptive (a discrepancy is not intent).
- That long context beats the register (it ties in the saved data).

## Fallback (3 minutes, fully offline)

```sh
sh bin/eye verify
sh bin/eye audit --example --no-open
# open viewer/cockpit.html → Before merge
```

Walk the approved label rule, the edited file, the production failure and the sandbox-only pass. Then show the
context-sweep table and the register tie. Same three questions, no live client.

## Production notes

- Use a clean checkout and a disposable project; `.eye/` is private and must be deleted after.
- Reset the demo project from a snapshot before each run; the supervisor is one-workspace-at-a-time.
- Prefer `--no-open` and a browser on the same host.
- Record the run (screen + terminal) so the offline fallback can be captioned.
- Rehearse the failure path: the most convincing moment is a stale receipt reopening a decision.
