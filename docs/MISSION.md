# Supervise a project across handoffs

Open [Master plan](../viewer/cockpit.html#mission) from disk. No installation or model key is needed for the archived build. For a live project, use Python 3.12+ from the repository root. Each project keeps its own private registry in `.eye/mission.sqlite`.

## Divergent Eye 2.0 release candidate

Run `python3 -m eye demo v2` to open the [eight milestones](../viewer/cockpit.html?v=2#mission). Select a milestone to see the owner, goal and test files. The initial result comes from a saved check of the draft. The local run below neither activates the draft nor contacts a provider.

```sh
python3 -m tools.build_replay --live
python3 -m eye verify
```

Choose **Load local test results**. The first count covers eight groups of acceptance checks. The second covers five individual regression checks associated with the source review. Neither count measures a productivity improvement.

### Operating the eight parts

| Part | How to use it | Boundary |
|---|---|---|
| 1. Handoff | `mission status --briefs` exports assignments. `mission submit` binds evidence to the task, owner and plan. `mission resume` recovers the open list and objections. | The dispatcher emits work for your orchestrator. It does not launch agents. |
| 2. Authority | Attach `--registry FILE` to inspection and approval. Use `mission brief TASK` to see effective rules by path. | Registry authority and role names rely on the trusted operator. |
| 3. Planning | `mission interview proposal.json --guided` asks about scope, constraints, autonomy and escalation. Inspection lists added, removed and changed milestones, unfinished removals and discarded checks. | A change that drops checks, an entire protection policy or unfinished work needs explicit `--accept-removals` with the reviewed hash. |
| 4. Continuity | `mission checkpoint`, then `mission context --bytes 32000` keeps active rules, open tasks, outstanding challenges and the newest events that fit. `mission event SEQ` retrieves an older original. | A budget too small for the open list fails explicitly. Only the recent tail can be trimmed. |
| 5. Steering | `mission advise` proposes a remedy with task, rule and evidence IDs. `mission respond` records delivery, challenges and decisions. | The local tracker can pause a named assignment only under an approved policy. It never stops a process. |
| 6. Verification | `mission capture` compares a structured claim with watcher hooks. `mission check TASK` reruns trusted tests. | A missing hook is uncertain. Only a fresh passing check can verify work. |
| 7. Review budget | `eye.build_review --project ROOT --task TASK` uses that revision’s registry and reserves funds before sending. `mission outcomes` includes the budget balance. | The default draft permits zero remote spend. The separate standalone reviewer uses a per-request limit. |
| 8. Outcomes | `mission outcomes` separates detections, deliveries, challenges, submissions, checks and current task state. `tools.mission_compare` compares four isolated runs. | The [pilot](AUDIT-2.md) ran one worker per condition on a synthetic configuration handoff. All four tied. |

Commands beginning with `mission` above use `python3 -m eye` as a prefix. Inspect a draft before approval. The included draft assumes a preceding v1 and replaces those milestone IDs. Approving it requires explicitly acknowledging that change. To pin acceptance files in a custom plan, set `policy.check_hashes` to the SHA-256 of every declared check. A missing, changed or symlinked test blocks verification. To update a pinned test, review its replacement in a new revision. A policy with an empty `pause_tasks` list can set a review allowance before tests exist by omitting `check_hashes`. Set `policy.workspace_check` to false when unrelated edits in a busy workspace should not invalidate every command receipt; declared command inputs are still checked. The example policy has an empty `pause_tasks` list and a zero `review_microusd` allowance. Positive amounts are millionths of a US dollar per revision at reference rates. If actual usage exceeds a reservation, the ledger records the full estimated cost and the excess in `overrun`. Further reservations for that revision stop. Local checks remain available. A local reservation cannot cap a provider invoice retroactively.

### Deliver or challenge a warning

In an approved mission, identify an event for the affected task using `mission context`. Substitute actual IDs and the exact assigned owner below. The advisory command prints the new advisory ID. The lead can deliver levels 0 through 3 for observation, reminders, evidence requests and recommendations. Level 4 requires an approved task pause. Level 5 goes to the architect and level 6 goes to the human. Neither approval of a proposal nor a worker report changes the active plan.

```sh
python3 -m eye mission advise TASK --rule REQ-2 --event SEQ --level 3 --remedy "Check the changed file"
python3 -m eye mission respond ID deliver --actor lead --note "Review before handoff"
python3 -m eye mission respond ID challenge --actor OWNER --note "Counterevidence in the latest diff"
python3 -m eye mission respond ID accept --actor architect --note "Recheck the repaired task"
python3 -m eye mission check TASK
python3 -m eye mission respond ID resolve --actor architect --note "Independent check passed"
```

A stale pending warning is withdrawn at delivery if the inputs have changed. The delivery record is a local action. It cannot establish that an external agent read the warning. A challenged pause remains in effect until a decision. Accepting a remedy releases the pause for repair. Resolution still requires a fresh check. The revision diff lists open advisories that approval will retire. A lead must deliver a worker advisory before accepting or resolving it. For a captured claim use `python3 -m eye mission capture TASK no-edits --db WATCH.sqlite --session SESSION --agent OWNER --hash HASH`. Choose a session dedicated to this assignment. The comparison uses successful write hooks on declared paths for the named agent. A later `correction` can acknowledge the same writes. Use `edited` for an affirmative claim. An incomplete capture stays uncertain. The journal and local roles are trusted inputs.

### Prepare a later outcome study

`python3 -m tools.mission_compare design --seconds 3600 --worker-tokens 500000 --seed 15` prints an example randomized schedule. Save its JSON and use separate project roots with matching starting files, approved revision, pinned suite and initial verified list. In scheduled order run `python3 -m tools.mission_compare --root ROOT start protocol.json ARM` before dispatch. Save that JSON. Run the assigned workflow and independent checks, then use `python3 -m tools.mission_compare --root ROOT finish start.json --worker-tokens N --interventions N` by the deadline. Compare the four saved results with `python3 -m tools.mission_compare compare A.json B.json C.json D.json`.

A uses standard coordination, B adds shared memory, C uses reactive review and D adds plan-aware briefing and escalation. Organizers must isolate the conditions, hold worker resources constant and measure worker tokens and human interventions. The tool checks the submitted records for matching inputs and limits. It counts only fresh, still-valid passes on tasks that were unverified at the start. It excludes settlements of earlier reservations and preserves over-budget outcomes with no accepted work. Every input to compare must be a finished run with a distinct start time. It does not enforce the worker protocol, authenticate measurements or infer causality.

## Run the SubQ build showcase

In **Master plan → SubQ build review**, choose **A stale pass**. Savant reviewed the source for this supervisor. In a regression test, a task stayed closed after the checked file changed. The new handoff code fingerprints the target and its tests, so a replacement lead sees the task reopen. The case uses a temporary project and a simulated worker. The defect was in the actual build.

1. Read the reviewer excerpt, the reproduction and the change. The timestamp on the pass belongs to the saved test run.
2. Run `python3 -m tools.build_replay --live` from this trusted checkout. Choose **Load local test results**. The cockpit loads the latest run from `viewer/data/recheck.js` only on request. The command runs the eight milestone suites and five named tests locally without activating a plan or calling a model.
3. Choose **An unknown requirement**. The reviewer asked for warnings about rules the project never named. A caller can now request an expected rule explicitly. When its source is missing, the brief reports uncertainty.
4. Expand **Separate synthetic test** to compare local resolution, Savant with retrieved records and Savant with the whole history. All three recovered the correct status and source IDs for 8/8 actions. Exact retrieval used 1,183 input tokens and the whole history used 19,532. These structured cases offer no evidence of an advantage for long context.

The [review extract](../research/evidence/mission-2026-12-15/review.json) preserves excerpts, decisions, pre-repair failures and post-repair checks. Savant reviewed the draft, code and tests in one job with a continuation. Four findings reproduced, one needed qualification. Three other failing regression tests came from local review. A second Savant review judged the four fixes addressed and agreed with the qualification on the fifth. That review preceded the additional mission controls. The live command checks the current implementation. It does not reconstruct the earlier source or rerun Savant.

The [rollover pilot](../research/evidence/mission-2026-12-15/rollover.json) used one Savant request per method. Phase one records original requirements. Phase two amends them and retains a source index. Phase three imports actions, including late reports about earlier work. The runner reopens the files and scores the saved answers. Retrieval selects rules by key, boundary and scope. The full request includes 600 repetitive worker reports. One indexed original is unavailable and another action has no recorded rule. Both require uncertainty. Run `python3 -m tools.rollover` to rescore offline or add `--packet retrieval` or `--packet whole` to inspect either synthetic input.

## Review a plan with versioned requirements

[Plan v2](../examples/mission/plan-v2.json) is a draft. Inspect its [registry](../examples/mission/requirements.json) together with the plan. This command makes no changes.

```sh
python3 -m eye mission inspect examples/mission/plan-v2.json --registry examples/mission/requirements.json
```

The operator can activate a reviewed revision with `mission approve` using the same two paths and the printed `--hash`. A project with v1 can accept v2. Approval snapshots the entries inside the plan. Editing either draft afterward cannot change the approved rules. Later approvals must keep the original entries and append any amendments. Each revision requires fresh checks.

Registry sequence numbers represent decision boundaries, separate from transcript event numbers. Each entry names its authority, scope and source. An exact path, a directory ending in a slash, or `*` determines applicability. A scoped amendment preserves the earlier rule elsewhere. Exceptions expire with their parent. A conflict blocks the affected task and its dependents. Inspect `mission brief TASK` for the scoped rules. Use `mission submit TASK --owner OWNER --hash HASH --evidence REF` to attach evidence to an eligible assignment. A stale plan hash fails. Only `mission check` can verify completion.

## Optional transcript review

The separate `eye.build_review` command imports a Claude Code JSONL transcript. Preview private messages locally with a dedicated database and ledger per session. Redaction is best effort. Inspect the file before sending and keep it out of the release.

```sh
python3 -m eye.build_review SESSION.jsonl --db .eye/review.sqlite --ledger .eye/ledger.json --packet .eye/packet.json --registry examples/mission/requirements.json
python3 -m eye.build_review --ledger .eye/ledger.json --queue
```

Only adding `--send --hash HASH` to the preview command requests Savant. The hash must match the current messages. The `--max-usd` guard uses a conservative byte allowance, a 64,000-token output cap and reference rates per request. It cannot verify current billing. For a mission replace `--registry FILE` with `--project ROOT --task TASK` to add a cumulative limit. The review records its packet hash and validated citation pairs as a task event. A lost response retains the reservation. Completed usage records include reported token counts and request duration. Other clients and standalone requests are outside this accounting. The supplied registry gives context and has no power to activate a plan. Use `--replay ANSWER.json` for a local answer with the same citation checks. The code review shown in the cockpit used the repository’s Savant file runner.

Use `--ledger PATH --decide CHECKPOINT FINDING --verdict confirmed --note "Reproduced"` to record a decision. A disputed finding goes to the human. Confirmed findings stay open for a verifier. To record a repair, add `--checker NAME --check tests/test_example.py --file app.py` from the trusted project root. Both paths may repeat. The verifier runs those tests and stores a receipt. Names are self-reported and the operator must ensure independence and relevance. Keep one writer per ledger.

## What happened during the original v1 build

The user approved the direction in conversation. The integrating agent translated it into [four milestones](../examples/mission/plan.json), recorded the initial scope and activated that example plan after the verifier was built. The planner and cockpit worker developed in parallel. A separate reviewer inspected their changes and ran checks. The integrator handled assignments and fixes. No model changed the approved objectives or called SubQ. Approval here records an operator action. It does not authenticate a human signer.

Select **Trace a correction** and step through the six entries with **Later**.

1. The reviewer compared the earlier Git tracking reference and CLI help with two outdated guides. The integrator corrected both. This occurred before the new verifier was active.
2. After an upstream repair, a downstream worker could receive an obsolete instruction to repeat the previous check. A regression test reproduced the bug. After the fix, the worker gets an instruction to recheck its own changed evidence. The team also caught a race between verification of different milestones. The verifier now checks the entire batch again before returning success.

The [build extract](../research/evidence/mission-2026-12-15/build.json) combines selected file observations, reviewer summaries, an operator checkpoint and local test outcomes. Summaries are attributed to the milestone event at which the team recorded or verified the issue. Times are UTC. The work took place on 15 December in Berlin. The file observer sampled declared paths once a second and could miss intermediate changes. It cannot attribute a write to an individual. The final snapshot and historical event navigation are separate. No raw session or local database is distributed.

## Try the same plan

Inspect the example and its test files first. The following commands assume a fresh checkout. Approval activates only the exact reviewed plan. The hash identifies the canonical JSON content, independent of formatting.

```sh
python3 -m eye mission inspect examples/mission/plan.json
python3 -m eye mission approve examples/mission/plan.json --hash dd40f865116efcc8b2472a78e2206b840977e7014cabe6acd9061cbc5a07408b
python3 -m eye mission watch --publish --briefs
```

Open **Master plan → Load local project → Follow updates**. In a second terminal run

```sh
python3 -m eye mission brief plan
python3 -m eye mission report plan "Implementation ready for review"
python3 -m eye mission check plan
python3 -m eye mission checkpoint
python3 -m eye mission resume
python3 -m eye mission check '*'
```

The report makes no change to verification. The first passing check releases the engine assignment. A fresh process reads the checkpoint, checks the current files and returns every unresolved assignment, including blocked ones. The quoted star explicitly runs all eligible tests in dependency order. A failure keeps dependent work blocked. Ctrl-C stops the watcher. For a one-time export use `python3 -m eye mission status --publish --briefs`.

## Create a plan with a human or an architect model

Run `python3 -m eye mission interview proposal.json` for the terminal interview. Supply the intended outcome, constraints and each milestone's owner, goal, dependencies, exact files and test paths. For a proposal from an external planner, use the same JSON shape as the example. Neither path invokes an API. Review the proposal with `mission inspect` before using its printed hash with `mission approve`. To amend the plan, inspect and approve the next consecutive version. Earlier snapshots remain available in the local database. A new version requires fresh verification.

For another trusted Python repository use `python3 -m eye mission --root /path/to/checkout status` and the same option on other mission commands. Draft and import paths are relative to the invoking terminal. Deliverables and tests are relative to the project. Exclude `.eye/` from that project's Git history. The cockpit opens from this installation. Use one publisher per installation.

## How a swarm consumes the plan

The architect chooses work and resolves ambiguity. The supervisor writes eligible assignments into `.eye/assignments.json` with `--briefs`. Each includes the approved constraints, assigned owner, deliverables, checks, current guidance and plan hash. The orchestrator dispatches ready assignments and waits on blocked ones. If the hash changes, discard old assignments and request fresh briefs. Reports remain outside this instruction channel. For ambiguous requirements return to the architect or human. The local process does not start agents, send messages, infer semantic compliance or incur API charges.

The supervisor stores the complete plan, receipts and events outside model memory. The cockpit loads the latest 100 events. Eligibility uses the full dependency graph and current evidence even after older events leave that display. Checkpoints retain open work independently of the visible event count. This demonstrates continuity across processes. It does not benchmark millions of tokens of new project activity.

## Long-history continuity check

In a separate [synthetic continuity run](../research/evidence/mission-2026-12-15/continuity.json), 40,000 repetitive worker reports claimed the release was complete. Together they contained 18,588,894 characters, or about 4.86 million tokens using the project’s character estimate. The test closed and reopened the SQLite journal after every 5,000 reports. All eight reopens preserved the pending release and its governing constraint. Editing an upstream file with the journal closed made its evidence stale and blocked release at the next resume.

Run `python3 -m tools.mission_stress --check` to reproduce this in a fresh temporary checkout. This exercise measures persistence of explicit obligations in a tiny two-step plan. No model read those reports. It does not measure comprehension, the quality of summaries or the effectiveness of long-context inference.

## Trust and limits

- Only use `check` with a **trusted checkout**. Python tests execute project code with your permissions. Inspect changes to tests before rerunning. The engine requires at least one test in each declared file and rejects failures, skips, empty runs, timeouts and missing or symlinked inputs.
- A receipt ties verification to the approved plan, declared deliverables, test files and prerequisite fingerprints. The supervisor checks hashes before and after the tests. A later observed change makes evidence stale. Undeclared dependencies, edits between observations and weak tests can escape this check. Local SQLite records are not tamper-proof.
- `--publish` copies the plan, paths and recent events including report text to an ignored local script. Keep the checkout private and use trusted exports. Only an explicit click loads this file. Avoid sensitive reports.
- `python3 -m tools.mission_replay --check` validates the archived cockpit against the curated extract. Add `--compare` to check the original deliverable hashes against this checkout. Later edits can legitimately differ. Use `mission check` for fresh results. These checks do not establish that the intervention improved the final product relative to an unsupervised control.
