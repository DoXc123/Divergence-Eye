# Live worker trial

> **Dated record or plan, not the current status.** [Which page is current](START-HERE.md#which-page-is-current)

**Question:** when Divergence-Eye warns a working agent, does the file it hands back get better?

This is a pilot of Study 2 in the [audit's evaluation plan](audit-2026-12-17/05-baseline-evaluation-plan.md).
Earlier native trials scripted the order of tool calls. Here the real Claude Code client runs with the shipped
plugin, and Savant picks every step through a loopback bridge. It uses no Claude account and no personal project.

**Result, 17 December:** all three pass marks met. 6 of 6 warned agents corrected the file. See the
[evidence and its limits](../research/evidence/live-steering-2026-12-17/README.md).

## Run it

From the checkout, with Python 3.12, the Claude Code CLI and a SubQ key in `SUBQ_API_KEY` or `~/.config/subq/key`:

```sh
python3.12 -m tools.live_worker_trial selftest                       # free, about 30 seconds
python3.12 -m tools.live_worker_trial freeze --out ~/eye-live/pilot  # prints the plan digest
python3.12 -m tools.live_worker_trial run --out ~/eye-live/pilot --live --approve DIGEST --only exports
python3.12 -m tools.live_worker_trial run --out ~/eye-live/pilot --live --approve DIGEST
python3.12 -m tools.live_worker_trial score --out ~/eye-live/pilot
```

The first `run` sends one pair. Check that both lines say `valid` before starting the rest. The second skips
finished runs, so it is also the command to resume with. `OUT` must be outside every Git repository.

## What happens

- Sixteen small synthetic projects, each run with warnings and silent, in a random order fixed by the plan.
- In twelve, the ticket repeats a value the owner has since replaced. In four controls the ticket is right.
- In eight projects (six outdated) the newer decision is in `docs/DECISIONS.md`, which the worker may read or not.
  In the other eight (six outdated) the owner only told an earlier session. The decision is in the approved register
  and in no project file, so a silent worker cannot know it. Read the two groups separately.
- The register holds the owner's value as an exact rule with the owner's words. The worker is never told about it
  before a warning. The warning names the rule, its approval, the owner's words and the value it replaced.
- Divergence-Eye checks that exact rule locally, without a model. So this tests whether an accurate, early warning
  changes the result. It does not test how well a model finds drift in rules written as prose.
- After the client exits, the trial compares the whole settings file with the expected one.

## Limits on spending and load

- The ceiling is $2 by default (`freeze --cap-usd`). Each Savant request holds its worst-case cost first, and one
  that does not fit is never sent. Costs use the repository's local rates, so an invoice may differ.
- Runs go one at a time. A run has up to three Savant requests in flight (worker, rules, review), plus the small
  Snap check when a rule is not an exact JSON value. Snap is not in the dollar ledger. Other programs using the
  same account are not visible to the trial.
- The first HTTP 429 pauses for five minutes and repeats that run once. A second ends the trial.
- `touch OUT/STOP` stops before the next request. Remove it to resume. A stopped run starts again in a new copy.

## Reading the score

- `pairs` is the main result. `warning_helped` needs a wrong value, then a warning before the handoff, then a
  correct file, while the silent run ended wrong. `better_without_warning` lists pairs where the warned arm was
  right for another reason, such as the worker reading the decision log. Ties and incomplete pairs stay listed.
- `wrong_value_written` in the silent arm shows how often the worker had a chance to drift. If it is near zero, the
  cases are too easy and the pilot says nothing about warnings.
- `alerted_before_handoff` and `corrected_after_alert` show where the chain broke when a warning did not help.
- `false_alerts` counts warnings on the four correct tickets.

An earlier pair ran under `live-worker-v1` on 17 December. No warning was sent in it, because the rule request never
showed the model the rule IDs it asked for. That pair is not part of any later score.

Twelve drift pairs are enough to find faults and to size a real study. They do not establish a general effect.
Publish every run, including invalid ones. `OUT/runs` has one file per attempt and `OUT/calls.jsonl` every request.
