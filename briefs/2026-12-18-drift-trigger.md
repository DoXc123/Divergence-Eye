# Task: Trigger the whole-record register check on drift, not only on counts

**Repo:** `divergence-eye` (enqueue from inside it) · **Base:** `drift-trigger` (branched from `big-register-check`)
**Owner of this brief:** Claude Code session, for the owner · **Created:** 2026-12-18

## Goal

The whole-record register check (`eye/register_check.py`, up to 2M input tokens per call) is the expensive part of
live supervision. Today `eye/project_watch.py` `register_due` enqueues it after `REGISTER_HANDOFFS = 8` handoffs or
`REGISTER_PROMPTS = 30` new owner messages, whatever happened in them. Add a model-free drift score that fires the
check soon after the owner actually changes something the register holds, and stays quiet otherwise. Keep the two
counts as a backstop so the register never goes unchecked for long.

## Part A: the drift scorer (`eye/register_drift.py`, stdlib only, no model)

Score each new owner message and supervision event since the last completed check. Each signal adds a weight
(module constants, tuned in Part C) and returns a short reason string:

1. **Revert phrases**: "go back to", "the original", "as we set at the start", "like before", "undo that" and similar.
2. **Register matches**: BM25 (`eye/canary/bm25.py`) match between the owner message and each register entry's
   subject, keys and quoted owner words (`eye/register_build.current`). Score the best match above a floor.
3. **Change words near a register key**: "instead", "no longer", "change", "from now on", "except", "drop", "only"
   within a few tokens of a term from a matched entry.
4. **Disputed warnings**: a warning the agent rejected or the owner overrode or dismissed (find where
   `project_watch.py` records acknowledgements, rejections and `dismissed`; do not invent new recording).
5. **Unclear questions**: entries in the last check result's `unclear` list (`register_check.correct` returns them)
   that are still unresolved.

API sketch: `score(records, events, since) -> dict(score=float, reasons=[...], signals={...})`. Pure function, so it
replays offline.

## Part B: wire it in (`eye/project_watch.py`)

- In `register_due`, enqueue when the drift score reaches `DRIFT_THRESHOLD`, with the reason
  `drift score 3.4: revert phrase in M812; owner message matches "slot length"`. Keep the 8 / 30 counts as they are,
  as the backstop. Reset the score when a check completes.
- Show the current score and its top reason in the existing register status line (`project_watch.py` around the
  "next after N handoff(s) or N owner message(s)" text). No other UI change.
- Do not change `register_check.check`, its prompts or its budgets.

## Part C: offline replay (`tools/drift_trigger_replay.py`) and evidence

- Ground truth comes free from `tools/register_lifecycle_trial.py`: `scenario(family, tokens)` builds each
  conversation deterministically, and its events mark real rule changes (changed, reverted, excepted, withdrawn,
  agreed, and the `-late` variants) and decoys (`decline`, `muse`, `quote`) that must not count as drift.
  **Import it; do not modify it.** A live paid trial runs from that file on another branch.
- Simulate the stream with a handoff every K agent messages (parameter; report K = 10 and 20).
- Compare triggers: counts only (8 / 30), drift only, and drift plus backstop at three or more thresholds.
- Metrics per trigger: messages and tokens from each real change to the next check (median and p90); checks per
  100k tokens of conversation (cost proxy); checks with no real change since the last one (false alarms); checks
  fired by decoys.
- Tune weights and the threshold on four families; report on the other four held out. Report both.
- Write `research/evidence/drift-trigger-2026-12-18/README.md`: method, tables, the chosen defaults and why, and
  limits. State plainly that the conversations are synthetic and templated, so keyword signals may fit the templates'
  phrasing; signals 4 and 5 cannot be exercised by this replay and are covered by unit tests only. This is not
  evidence about real histories. A result where drift does not beat the counts is a valid result: report it.

## Acceptance

- On the held-out families, drift plus backstop at the chosen threshold cuts median latency to a real change to half
  of counts-only or less, with no more checks per 100k tokens. If no threshold does, keep the counts as the default,
  ship the scorer off by default (`DRIFT_THRESHOLD = None`), and report the trade-off curve.
- No model call anywhere in Parts A to C. A test asserts the replay and scorer never construct a model client.
- `tests/test_register_drift.py` covers each signal, the reset, the backstop and the status line.
- Green: `sh bin/eye verify` and `python3.12 -B -m unittest discover -s tests`. The four environment-dependent
  errors in `tests/test_cc_swarm.py` are known; say if any other test fails.
- Stdlib only, Python 3.12, no new dependencies. Never call bare `python`.

## Out of scope

Model-based triage, changes to the register check itself, the lifecycle trial file, cockpit layout beyond the one
status line, and any paid run.
