# Research and evidence

[Read the paper](paper.md) · [PDF](paper.pdf) · [Present the cockpit](../docs/DEMO.md)

## Replay the competition results

[Competition entry](../docs/COMPETITION.md) · [Claims and limits](../docs/CLAIMS.md) · [Negative results](../docs/LIMITS.md) · [Presenter guide](../docs/DEMO.md)

Run these commands from the repository root with Python 3.12 or newer. They score saved answers or simulate scheduling locally. No model key is needed. The context sweep reconstructs the original requests and checks them against the frozen manifest. The Prison Break command regenerates its local `evidence.json` from the saved logs.

```sh
python3 -m tools.context_sweep --mode score --cases 16-27 --length 30000 --output-cap 8192 --arms cap-200k,open,compact --out research/evidence/context-sweep-2026-12-16/fresh-12
python3 -m tools.register_check_trial score --out research/evidence/register-check-2026-12-18
python3 -m tools.drift_trigger_replay --handoffs 10 20
python3 -m tools.timing_trial score --out research/evidence/timing-2026-12-17
python3 -m eye.tasks.t6_prison_break.evidence research/evidence/prison-break-2026-12-14
```

| What to inspect | How to interpret the result |
|---|---|
| [Context sweep](evidence/context-sweep-2026-12-16/README.md#twelve-fresh-matched-histories) | Compare exact matches and total input. To estimate review USD, multiply uncached input by $0.10, cached input by $0.01 and output by $0.50, then divide the sum by one million. [Archived rates](evidence/review-2026-12-14/README.md#cost-of-the-saved-reviewer-calls) |
| [Register construction](evidence/register-build-2026-12-17/README.md) and [fault repair](evidence/register-check-2026-12-18/README.md) | The builder did about as well as a simple rewrite. The repair scorer excludes failed calls from its per-rule counts and fails the overall trial if a whole-record check is missing. The first [lifecycle run](evidence/register-lifecycle-2026-12-18/README.md) is void; its [interim evaluation](../docs/REGISTER-LIFECYCLE-EVALUATION-2026-12-18.md) has an open overall pass. |
| [Scheduling replay](evidence/drift-trigger-2026-12-18/README.md#held) | Compare counts with both triggers at threshold four on the held-out families. A check can fire sooner and still exceed the allowed rate. |
| [Timing](evidence/timing-2026-12-17/README.md) and [prose rules](evidence/prose-drift-2-2026-12-17/README.md#recount) | Timing uses exact settings. The prose study has separate scoring commands for its two runs and reports its false alarms. |
| [Prison Break](results/prison-break-1214-live.md#matched-results) | Count local and distant holds separately. Check abstentions alongside false alarms. |

## Earlier studies

The [same-model context study plan](CONTEXT-EXPERIMENTS.md) proposes matched Savant replays, live drift detection during real coding work and a randomized native handoff trial.

The [field loop](FIELD-LOOP.md) follows the stopped campaign with native decision pairs, replacement leads in real worktrees, isolation controls and a five-person observation protocol. It traces the first missing fact in sequential handoffs.

The [16 December Savant study](evidence/compound-2026-12-16/README.md) compares repeated compaction, retrieval and whole-history review over gaps above two million reference tokens. It includes a real release question and separate native hook trials. The [48-hour campaign](CAMPAIGN.md) adds model-directed coding and policy tasks. See the [original experiment brief](SAVANT-SPRINT.md) and [pre-study scorecard](../docs/SCORECARD.md).

Open **Study archive** with `python3 -m eye demo study` to trace results to individual score files. See the [15 December review, Swarmwire comparison and next experiments](NEXT.md) for what the evidence leaves open.

The [application context trial](evidence/project-context-2026-12-15/README.md) uses the shipped project reviewer to compare recent turns, retrieval, a human decision log, and bounded conversation history. It measures exact citations and independently scores the next model's returned candidate.

The [native project handoff pilot](evidence/native-project-2026-12-15/README.md) measures hook capture, delivery timing, and verified final configurations in paired Claude Code sessions with Savant. It includes a follow-up that traces late findings to completed-edit capture and model response time.

The [15 December watcher trials](evidence/long-watch-2026-12-15/README.md) measure false alarms, rejected quotes and delivery deadlines on four synthetic histories. A separate scripted Claude Code check exercises the packaged plugin. Run `python3 -m tools.score_long_watch --check` to verify the saved results offline.

The [15 December Savant configuration pilot](evidence/drift-2026-12-15/README.md) compares whole history, a compact decision record, fixed retrieval and a recent window. It also checks a lead’s response to supplied corrections. Run `python3 -m tools.drift_probe` to rescore all six calls.

The [eight-part architecture plan](../examples/mission/ARCHITECTURE.md) separates working features from proposed experiments and defines acceptance tests for each.

The [supervised build](../docs/MISSION.md) on 15 December is a separate engineering demonstration. Its [event extract](evidence/mission-2026-12-15/build.json) records offline checks and reviewer interventions.

The [13 December context pilot](evidence/context-pilot-2026-12-13/results.json) still has three pending conditions. The [12 December observation report](observation-history.md) is interim.

The paper uses the 14 December 2026 records below. The benchmark and the external coding-client watcher have separate review paths. The benchmark scores apply to the research harness.

| Question | Report | Inspect the evidence |
|---|---|---|
| What could a supervisor verify and at what cost? | [Contradictions, sampled alerts and estimated costs](evidence/review-2026-12-14/README.md) | [Excerpts](evidence/review-2026-12-14/excerpts.json) · [Ratings](evidence/review-2026-12-14/judgments.tsv) · [Usage](evidence/review-2026-12-14/usage.csv) |
| Which planted writes did each reviewer find? | [Corrected coding comparison](results/detection-1214.md) | [Seven window pairs and four retrieval pairs](evidence/detection-2026-12-14/README.md) |
| Could a warning reach the lead before repair? | [Invoice pilot and handoffs](results/b30-pilot-1214.md) | [Pilot](evidence/live-2026-12-14/invoice-pilot.json) · [Handoffs](evidence/live-2026-12-14/handoffs.json) |
| Did the reviewer notice unplanned drift? | [Swarm and plugin timing](results/swarm-live-1214.md) | [Edit, warning and restoration](evidence/live-2026-12-14/brief-drift.json) |
| Which orders were still under hold? | [Prison Break trial](results/prison-break-1214-live.md) | [Guard inputs, sensor logs and usage](evidence/prison-break-2026-12-14/README.md) |

## What can be reproduced

From the repository root, use Python 3.12 or newer.

```sh
python3 -m tools.demo_data --check
python3 -m unittest discover -s tests -p 'test_review_evidence.py'
python3 -m unittest discover -s tests -p 'test_showcase.py'
python3 -m unittest discover -s tests -p 'test_cockpit.py'
```

The first command matches coding truth items and rescores saved answers with the original verdict function. It also checks the generated browser data. Tests recount matched outcomes, reconcile warning times and reconstruct both guard budgets from the compressed ledger. The public records omit private player messages, raw coding transcripts, working directories and the watcher journal. They support offline verification of saved decisions. Running new model experiments requires separate data, infrastructure and credentials.

The [original board](results/prison-break-1214.md) and [approval swap](results/prison-break-1214-interactive.md) are scripted diagnostics. Only the live trial measured Savant on dispatch orders. The [supervision plan](PREREG-SUPERVISION.md), [planted-fault protocol](PREREG-PLANTED.md) and [dated changes](PREREG-ADDENDUM.md) document how the analysis evolved. The earlier [observation study](PREREG.md) tested a different question.
