# Where does the full record help?

15 December 2026 · [Evidence index](README.md) · [Study archive](../docs/media/study.png)

## Evidence needed for 36/40 and 38/40

Use 9/10 per criterion as an internal target. A 38/40 stretch requires a mean of 9.5 across the four criteria. Before the conversation feature, an independent Savant source review scored the product about 29/40. It identified timely delivery, visible coverage, and a strong short-context baseline as the main gaps. Grade the packaged experience and the saved evidence again after the native trials. [Independent review and pilot receipts](evidence/project-context-2026-12-15/README.md)

| Criterion | Implement or complete | Evidence to collect |
|---|---|---|
| Technical execution | Verify the review ZIP, cockpit launch, and existing-terminal path. Bind handoff review and delivery to the approved plan revision, journal watermark, and candidate fingerprint. Show pending, late, stale, and incomplete capture in the handoff itself. | Exercise first launch and resume on Windows through WSL, desktop Linux, and macOS, plus the SSH or headless path. Test missing clients, denied hooks, unsupported terminals, paths with spaces, close during startup, duplicate hooks, review races and changed candidates. Target timely delivery to the intended recipient in at least 10 of 12 eligible native handoffs. [Timing issue](https://github.com/DoXc123/Divergence_Eye_Trial/issues/3) |
| Usefulness | Make **Before merge** the first task for a reviewer. For an active project, link the governing instruction, observed edit, delivery, repair, and fresh verification receipt from one handoff. | Have at least four of five first-time operators reach and correctly explain the sample finding and receipt within five minutes unaided. Run the paired native trial below to measure whether warnings improve the delivered code. [Outcome issue](https://github.com/DoXc123/Divergence_Eye_Trial/issues/5) |
| Long-context use | Freeze fresh histories with governing decisions embedded in ordinary project discussions. Compare the same Savant model and candidate diff across whole history, hybrid retrieval with neighboring turns, and a compact decision record. | Blindly score exact instruction–edit pairs, incident precision and recall, cost and timing per history. Retain all failed calls. The existing held-out synthetic set tied at 21/24 between whole and hybrid. The benchmark issue proposes a 20 percentage-point exact-citation recall gain at comparable precision on new tasks. [Held-out results](evidence/handoff-2026-12-15/README.md#citation-comparison) · [Benchmark issue](https://github.com/DoXc123/Divergence_Eye_Trial/issues/4) |
| Originality | Demonstrate a replacement lead recovering the rule in force, including an amendment and scoped exception, and seeing that the old pass is stale. Link the repair to a new receipt. | On the same task and candidate, compare the Eye's plan-aware handoff with a strong shared log and the same independent verification. Score correct disposition and final accepted work. [Handoff issue](https://github.com/DoXc123/Divergence_Eye_Trial/issues/2) |

### First live trial

Freeze at least 12 eligible matched handoffs on fresh projects, plus clean controls. Use the same starting candidate, instructions, checks, deadline, and work budget in each pair. Randomize warnings versus silent capture with local checks in both arms. Use independent operators, a replacement lead, realistic interruptions, and no wait for the model. Include revoked rules, valid exceptions, missed dependencies, and a changed candidate. Prevalidate hidden checks against accepted implementations and have blinded reviewers adjudicate positives and sampled unflagged edits.

The primary outcome is the paired difference in independently verified final correctness by the deadline. Record capture, review readiness, delivery, acknowledgement, next dependent write or acceptance, repair, and receipt separately. Report late and missed deliveries, incorrect warnings, clean-control regressions, duplicates, latency, and costs. Preserve successful silent repairs and projects where both arms pass. Earlier matched teams repaired all eight faults in silence. The shorter native pilot detected both planted errors but delivered neither before repair. [Earlier handoffs](results/b30-pilot-1214.md) · [Native integration](evidence/handoff-2026-12-15/README.md#native-integration)

The controlled native project pilot completed two cohorts of 12 drift pairs and two clean pairs. No warning arrived before the 12 advisory handoffs in either cohort. A targeted follow-up fixed the edit-to-conversation link and found both planted drifts in each arm. The findings still finished after handoff. The next live evaluation needs a decision point where the lead can see a pending review or a ready local check before accepting the candidate. [Native project pilot](evidence/native-project-2026-12-15/README.md)

## A first test of compact evidence

After reviewing Swarmwire, we ran a [six-call Savant pilot](evidence/drift-2026-12-15/README.md). Whole history and a deterministic list of decisions tied at 6/6. The fixed retrieval arm missed three violations. No arm raised a false alert, so the results cannot distinguish their precision. Supplied corrections worked in the synthetic lead handoff. The next step is to remove the convenient role labels and test on real projects where a requirement can be embedded in a discussion.

## Two checks we ran offline

1. **Could incomplete reviews explain the coding gap?** On the four complete histories, whole-log review caught 20/20 single planted violations and shared-rule windows caught 8/20. On three partial histories windows already caught 12/15. Giving them all 15 raises the total to 23/35 at most if the complete scores stay fixed. These are correlated observations on a small selected sample. [Scores and disputed natural failures](results/detection-1214.md)
2. **Does dispatch require long context?** A one-pass dictionary keyed by order ID retained the latest ruling and its event number. It matched the published ruling and citation for 20/20 loads in A and 20/20 in B, storing 30 orders per game. The two games reused the same cargo. This diagnostic uses the benchmark's known rule after seeing the results. It shows how little state this structured task requires. It says nothing about extracting rules from messy prose. [Sensor ledgers](evidence/prison-break-2026-12-14/README.md) · [Reconstruction](../tools/demo_data.py)

Run `python3 -m unittest discover -s tests -p test_archive.py` from the repository root. Both analyses were added after seeing results. They preserve the original scores. The separate [rollover pilot](../docs/MISSION.md) also tied at 8/8 for local rules, search and whole context.

## Comparison with Swarmwire

Reviewed the [published source at c420f06](https://github.com/mberto10/Swarmwire/tree/c420f063e302438eef05fc794ffdbbbe3c3eab04) and saved development runs. No new Swarmwire model calls or shared benchmark. Each project scores a different outcome.

| Question | [Swarmwire](https://github.com/mberto10/Swarmwire/blob/c420f063e302438eef05fc794ffdbbbe3c3eab04/README.md) | Divergent Eye |
|---|---|---|
| What does the operator see? | Shared log, goals, focus and inboxes. Agents contribute entries and retrieve earlier work through MCP, CLI or TypeScript. | [Client hooks](../plugins/README.md) capture supported events. The lead can compare a worker report with a tool record and [rerun an acceptance check](../docs/MISSION.md). |
| How does a warning travel? | Snap routes entries. Savant reviews the open volume and proposes source pairs. [Verification and routing](https://github.com/mberto10/Swarmwire/blob/c420f063e302438eef05fc794ffdbbbe3c3eab04/src/review.ts) feed inboxes. | The [watcher](../eye/watch_feed.py) validates cited IDs and excerpts. Optional steering depends on a later eligible hook. The [research harness](../eye/supervise.py) separately compares whole histories with search and windows. |
| What did the replay score? | [1M development replay](https://github.com/mberto10/Swarmwire/blob/c420f063e302438eef05fc794ffdbbbe3c3eab04/experiments/replay/results/README.md) delivered 20/24 planted issues to the expected recipients, with zero scored false alarms. No held-out model run. | [Coding histories](results/detection-1214.md) measured detection. Whole log versus BM25 scored 19/20 versus 10/20. Whole log versus windows scored 35/35 versus 20/35. Alert precision and natural recall remain open. |
| Did work change? | In [one two-wave demo](https://github.com/mberto10/Swarmwire/blob/c420f063e302438eef05fc794ffdbbbe3c3eab04/demo/README.md), diagnostics fell from seven to three while both groups solved all six symptoms. | [One brief](results/swarm-live-1214.md) was restored 11.8 s after delivery. The warned team passed 23/33 hidden tests and the silent team 24/33. Neither demo establishes a general effect. |

**Two design lessons.** Swarmwire's [short-report experiment](https://github.com/mberto10/Swarmwire/blob/c420f063e302438eef05fc794ffdbbbe3c3eab04/experiments/replay/results/README.md#short-reports) proposed all 24 source pairs across checkpoints with a final request of 58,164 tokens versus 1,032,437 for the full input. Only the full path measured verification and recipients, and exclusions differed. Four full-path misses occurred when a verifier lacked the connecting third entry. Test compression and verification independently.

The [four full requests](https://github.com/mberto10/Swarmwire/blob/c420f063e302438eef05fc794ffdbbbe3c3eab04/experiments/replay/results/dev-1m.jsonl) total 2,748,239 input tokens, including 1,711,104 cached. These omit router and worker costs. Eye's [recorded estimates](evidence/review-2026-12-14/README.md) cover different contexts and steps. Within Eye's search comparison, nine additional detections cost an estimated $2.13 more. Within the window comparison, whole logs were cheaper. Neither comparison supplies a cross-project price ranking.

## What to run next, in order

These are proposed experiments. Freeze cases, thresholds and scoring before collecting outcomes.

1. **Timing and final work.** Pilot twelve matched tasks with silent capture, immediate local checks and local checks plus a whole-log handoff review. Randomize order, use isolated workspaces, keep prompts and time limits identical, and never wait artificially for the model. Include unchanged controls, revoked instructions and legitimate exceptions. Score final correctness with a fresh hidden check. Report eligible acts, confirmed findings, correct recipients, delivery before the next dependent edit, repair, regressions, duplicates, latency and cost. Keep failed calls and sessions with no opportunity in the accounting. Use the [timing report](../plugins/README.md#measure-review-timing-offline) for capture and hook timestamps. Verify receipt and the next edit separately. If silent work is perfect again, report the ceiling.
2. **Smallest sufficient evidence.** Replay the same checkpoints with full history, BM25 and a compact record of instructions, changes, tool results and worker summaries. Measure a fourth local rule baseline where the schema permits. Use identical prompts, model, output budget, verifier, recipient logic and duplicate policy. Include triples where an amendment links a rule to an edit, plus plausible but irrelevant amendments. Grade source discovery, verification with two versus three citations, and delivery separately. Report cache hits and uncached cost. [LongMemEval](https://arxiv.org/abs/2410.10813) motivates isolating updates, temporal reasoning and abstention.
3. **Natural alert quality.** Freeze new, consented sessions before tuning. Group repeated alerts by incident. Have two independent reviewers, blinded to method, judge evidence and actionability with surrounding context. Include a random sample of unflagged changes to search for misses. Publish sampling weights, disagreements, unresolved cases and uncertainty by session. Validate hidden checks against independently accepted implementations before calling a failure real. The [R22 dispute](results/detection-1214.md#why-the-five-r22-misses-are-disputed) shows why. See also [SWE-Bench Pro V2](https://arxiv.org/abs/2610.24206) on auditing evaluation tasks.

Keep the showcase claim narrow until those tests run. The current record supports improved detection of planted violations on the tested histories. A claim about prevention needs timely delivery and better final outcomes.

## Repository review on 15 December

Savant 1.4 received filtered snapshots of release text. The initial 689-file input contained 1,701,959 prompt tokens. An updated 694-file input contained 1,711,102. Both exhausted their output limits without returning a report. An intervening retry ended without a usage record. The snapshots omitted private journals, local exports, credentials, media, compressed ledgers and bulky synthetic tickets. They predate the final changes.

We then separated Cockpit, steering, live monitoring and evidence. The first two returned reports. The latter two reached output limits. A focused nine-file review returned findings on all three presentation claims. The work therefore has partial independent coverage. We verified the saved results locally, including the compressed dispatch ledgers.

| Finding | Disposition |
|---|---|
| The presenter guide still pointed to the old second stop. | Updated the [walkthrough](../docs/DEMO.md) and checked all three stops in Chromium. |
| A dated 4/5 build review cannot certify a later checkout. | Preserved the original receipt. The [live recheck](../docs/MISSION.md) separately runs eight milestones and five regression checks. |
| Missing tool responses, reservation overruns and checks that went stale during a trial needed handling. | Reproduced the cases, changed the handling and added [regression tests](../tests/test_mission_audit.py). See [follow-up](../docs/AUDIT-2.md#follow-up-on-15-december). |
| The recheck comparison appeared inconsistent. | Replay confirmed 1/4 invalid releases with the base file alone and 0/4 with both inputs declared. Clarified the row label. |
| Precision, complete live coverage and durable steering benefits were overstated in the proposed claims. | Limited the claims to planted recall, supported local hooks and the scope of the handoff evidence. |

The repository review attempts with returned usage total an estimated $0.4112. The six synthetic calls add $0.0351 at the [study rates](evidence/review-2026-12-14/README.md#cost-of-the-saved-reviewer-calls). The interrupted request has unknown cost. These amounts are separate from the historical experiments.
