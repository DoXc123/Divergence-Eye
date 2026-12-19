# Divergence-Eye

**Keep coding agents aligned with the decisions you approved.** Divergence-Eye watches edits from Codex, Claude Code and OpenCode, checks the files independently, and shows where the work diverges from your plan.

**[Open the interactive demo](https://divergence-eye.copperbud513.chatgpt.site/)** · [Try a five-minute review](https://divergence-eye.copperbud513.chatgpt.site/practice) · [Watch the 56-second clip](docs/media/launch.mp4) · [Run locally](#run-it-on-your-project)

An agent changed the shared invoice deadline from 30 days to 14 and reported “Deviations: none”. Divergence-Eye warned the lead. The lead [restored the text 11.8 seconds after the warning](research/evidence/live-2026-12-14/brief-drift.json). The warning itself took nearly six minutes to arrive.

[Competition entry](docs/COMPETITION.md) · [Presentation (PDF)](docs/media/competition.pdf) · [Architecture](docs/ROLLING-REGISTER.md) · [Reproduce the results](research/README.md#replay-the-competition-results)

## In one minute

**The problem.** An agent can follow an old ticket perfectly and still break a rule you changed last week. The decision that settles it may sit a million tokens back, and a summary or a search can miss it.

**What it does.** With your permission, Divergence-Eye gives SubQ Savant the project conversation, up to about two million tokens in one request, to find the decisions that govern now. You approve them. From then on it checks each edit from Claude Code, Codex or OpenCode against the approved rules, runs your own checks on the files, and can warn Claude Code while it works.

**The result.** The same model did every job below. The difference is how much history it read at once.

| Job | Whole history | Shorter context |
|---|---:|---:|
| [Find edits that break a rule](research/results/detection-1214.md#corrected-retrieval-comparison) when nobody has listed the rules | **19 of 20** | 10 of 20, with up to 20 keyword searches per pass |
| [The same job](research/results/detection-1214.md), against pooled windows | **35 of 35** | 20 of 35, in windows of about 190K |
| [Update the list of decisions](docs/REGISTER-LIFECYCLE-EVALUATION-2026-12-18.md#when-only-the-update-differs) as the project grows, from the same starting list | **295 of 310** | 260 of 310, with a 200K window and search |
| [Check an edit](research/evidence/context-sweep-2026-12-16/README.md#twelve-fresh-matched-histories) once the decisions are written down correctly | 23 of 24 | **23 of 24**, from the compact list alone |

**Long reads keep the list right. Short reads use it.** Most projects only have the conversation, so a long read finds the rules. When decisions change, a long read updates the compact list. Savant also does the short job: each edit is checked against that list, which took 51,198 input tokens in the last test instead of 36.9 million.

**Limits.** These are synthetic or planted cases. The first two rows share two histories. In a separate test on shorter histories, whole history tied a hybrid search at [21 of 24](research/evidence/handoff-2026-12-15/README.md#citation-comparison). Most of the update gap comes from one kind of request, “go back to the original”. In our [newest test](research/evidence/cold-review-ended-2026-12-19/README.md), short checks were less reliable than in the table: 85 of 160 right, against 160 of 160 for reading everything again, mostly because answers came back malformed. [More on each row](#why-it-reads-the-whole-history)

[See a saved review](#see-the-saved-results) · [Run it on your project](#run-it-on-your-project) · [What the evidence supports](docs/CLAIMS.md) · [Negative results](docs/LIMITS.md)

## How Savant is used

| Step | What Savant reads | Why |
|---|---|---|
| **Draft the rules** from past work: `eye import` | Up to about 2M tokens of earlier Claude Code sessions, in one request | Find the decisions still in force, including ones changed or dropped long ago |
| **Update the rules**: the optional whole-record check | The current register and the whole shared conversation, up to about 2M tokens | Bring the compact register up to date. In our test this kept more decisions right than updating from a shorter view |
| **Draft between long reads**: the rolling build | New messages and the current register | A cheap draft until the next long read |
| **Review an edit** | The changed files and the rules that apply | Routine checks don't need the long read |

Once you turn whole-record checks on, one runs after eight handoffs, 30 of your messages or three separate findings, or when you ask. Past about 2M tokens it keeps all your messages and the newest agent messages.

Savant proposes. Local code checks that each rule quotes your own words and contains no number nobody wrote. You approve the exact version. [Setup and limits](docs/PROJECT.md#start-from-earlier-sessions)

## Why it reads the whole history

**Finding rules nobody listed.** In the first two rows of the table, no reader was given the rules. Each had to find them and then check the work. When the rule and the edit were over 200K tokens apart, the whole read caught 12 of 13 and search caught 5 of 13. The search reader used about a sixth of the input tokens and was not a full tool-using agent. The windows pooled their rules into one shared list and still missed 15 of 35. In 9 of those 15 they flagged something at or near the edit for another reason, such as work outside the task, without naming the broken rule. Counting those as catches gives 29 of 35.

**Reading everything again.** In two tests with eight synthetic projects each, Savant judged 20 changes per project from the whole conversation, about 1.05M tokens. It got [158 of 160](research/evidence/cold-review-2026-12-19/README.md) and [160 of 160](research/evidence/cold-review-ended-2026-12-19/README.md) right with no false alarm, at about $0.11 a project. Checks from a list it had just written got 134 and 85.

**Updating the compact register.** This is the cleanest comparison of the two ways to update. Both readers started from the same register, which one whole read had written, and the project then grew by 20%. Across 31 matched cases (eight projects at up to four sizes), the whole-history update was ahead in 25, tied in 6 and never behind. Late requests to go back to an original value account for 26 of the 35 extra decisions. On the rest it was 264 of 279 against 255. The whole-history updates cost more: $7.51 against $1.80 in total, with a median of 25 minutes against 6. We chose this comparison after seeing the results. [Breakdown](docs/REGISTER-LIFECYCLE-EVALUATION-2026-12-18.md#when-only-the-update-differs)

**Writing the first list: equal accuracy, one request.** Starting from nothing at 1M to 3M tokens, the whole read got 194 of 198 decisions right and the 200K reader with search got 190, which is too close to call. At 300K one whole read returned a single rule, and the windowed reader led 63 of 63 to 55. At 3M the whole read took about one request per project, 15 minutes and $0.27. The windowed reader took 53 requests, 58 minutes and $0.55. Times depend on the service's load. [Runs](research/evidence/register-lifecycle-2026-12-18/README.md)

**Nothing made up.** As a project grows, a register can pick up rules nobody set. In the register test, 12 of 87 registers last updated by the 200K reader had stray entries. In one project it turned one-off tasks into standing rules, 32 of them by the end, and in ten registers it replaced a real rule with a placeholder such as “unclear”. Whole-history reads added none in 89 registers. One of them did keep three strays it was handed in a register the 200K reader had written. [Every entry](docs/REGISTER-LIFECYCLE-EVALUATION-2026-12-18.md#entries-nobody-decided)

**Where a shorter read can catch up.** The next figures compare whole history at both steps with the 200K reader at both steps: 258 of 270 decisions right against 226. Most of that gap also comes from “go back to the original”. Whole history restored the right value in 27 of 27 matched projects, and the 200K reader with search in 4. When we then showed the short reader each rule's past values, it got 5 of the 6 follow-up runs that finished. So that gap is mostly about what the reader is shown, not about length. On the other nine kinds of decision the two were close, 231 of 243 against 222. [Breakdown](docs/REGISTER-LIFECYCLE-EVALUATION-2026-12-18.md#where-the-lead-comes-from) · [Follow-up](research/evidence/second-schema-2026-12-19/README.md)

**Over 3 million tokens in one read.** In the register test at the largest size, Savant read 3.08M to 3.18M measured input tokens in a single request and got 74 of 80 decisions right across eight projects, five of them perfect. On the seven projects where both methods finished, it scored 67 of 70 against 58 of 70. Our largest single read was [3.42M tokens](research/evidence/long-watch-2026-12-15/README.md#did-a-lead-have-time-to-act). It found all six planted errors, while a recent window found three. Keyword search and the owner's messages alone also found all six, and the answer took about five minutes, too late to warn the agent in that test.

**False alarms and unfinished runs.** Against search, each side raised 1 false alarm on 113 checks. Against windows, whole history raised 2 on 197 and the windows raised 15. Three of the seven windowed reviews were incomplete. Without those three, the score is 20 of 20 against 8 of 20. The preset register comparison, 258 against 226, counts the 27 cases where both methods finished. Whole history won 23, tied 4 and lost none, and all its preset marks pass. [Recount it](research/evidence/register-lifecycle-2026-12-18/README.md#recount)

## One model for long and short reads

A long context helps only if the model also reasons well over what it reads. Savant does both jobs here, so the everyday checks don't need a second model.

| Short read by Savant | Result | Time and cost |
|---|---|---|
| [Judge an edit against rules written in prose](research/evidence/prose-drift-2-2026-12-17/README.md), about 1,500 tokens a request | Found 56 of 60 broken rules and flagged 5 of 60 correct edits. Our limit was 3 | Median 15 seconds per review. $0.14 for all 120 |
| [Name the exact instruction an edit broke](research/evidence/context-sweep-2026-12-16/README.md#twelve-fresh-matched-histories) from a compact list, about 4,300 tokens | 23 of 24, the same as with whole history | Median 67 seconds, against 163 for whole history |
| [Judge 20 changes](research/evidence/cold-review-2026-12-19/README.md) from a list it had just written, about 1,000 tokens | 126 of 128 right on rules in force. Only 8 of 32 on withdrawn rules, which the list mostly left out | $0.008 for all 160 judgments |
| [The same on eight new projects](research/evidence/cold-review-ended-2026-12-19/README.md), after a fix for withdrawn rules | 85 of 160 right. Three of the eight answers were unusable, and one list held only 4 rules | $0.009 for all 160 judgments |

Short reads are quick enough to review edits in the background while an agent works, but not yet reliable enough to trust alone. An unusable answer has to be noticed and asked for again. Exact settings are checked by local code in under a second. We did not run other models on these jobs, so this does not rank Savant against them.

## The rolling decision register

![Divergence-Eye architecture. Savant drafts changes from shared messages. The owner approves a version, which guides routine edit review. Findings can trigger a wider history check.](docs/media/rolling-register.svg)

- **Review the work.** Savant can reason over applicable rules, exceptions and file changes. The cockpit pairs cited findings with the results of your own checks.
- **Review the rules.** A [rolling build](docs/PROJECT.md#build-the-decision-register) reads new messages on request. An optional [whole-record check](docs/PROJECT.md#check-the-register-against-earlier-decisions) revisits earlier evidence when the register may be wrong. Both produce proposals. Only your approval changes the governing version.
- **Keep the evidence.** Each proposal preserves the owner’s words and the rule it replaces. In [two constructed handoffs](research/evidence/compound-2026-12-16/README.md#a-small-state-change-across-four-handoffs), a summary kept both dated records but called the change an unresolved conflict; two later handoffs carried that mistake forward.

Claude Code agents received live warnings. In [three paired OpenCode runs](research/evidence/opencode-warning-2026-12-18/README.md), a scripted local model received warnings in 3/3 sessions with steering on and 0/3 with it off. [Nine signed-in sessions](research/evidence/native-client-2026-12-18/README.md) separately tested capture and verification. On Linux and WSL with working bubblewrap, the launcher can make selected paths read-only for ordinary agent commands. [Protection limits](research/evidence/safety-2026-12-17/README.md#what-gets-through)

## See the saved results

Choose **Code → Download ZIP** on GitHub and extract it, or clone the repo. Open **`viewer/start.html`** in a browser or run `eye demo start` after installation. No login, API key or server is needed.

1. Replay the invoice edit, warning and repair.
2. Inspect five corrections from [one Savant request with 1,680,792 input tokens](research/evidence/register-check-2026-12-18/runs/library-2m-whole.json) on a synthetic library project.
3. Compare two whole-history passes with BM25 search on the same 20 planted violations.
4. Switch between production and sandbox to see which edit passed its check.

To inspect the long read, open `viewer/cockpit.html`. It opens on **Swarm audit**: a rule given at turn 74, and an edit that breaks it 2.8 million tokens later. The whole read caught it and search missed it. Select any block to inspect another case.

Then choose **Before merge** for the everyday check, which needs no long read. Follow the approved label rule, the edited file, and two saved check results. The same change fails the production check and passes under a sandbox-only exception.

[Watch the captioned walkthrough](docs/media/cockpit.mp4)

[![Saved review in the Divergence-Eye viewer](docs/media/audit.png)](docs/media/cockpit.mp4)

With Python 3.12 or newer, run the bundled checks from the extracted folder:

```sh
sh bin/eye verify
sh bin/eye audit --example --no-open
```

The first command checks the published replay against its source records. The second runs the sample's two independent checks and prints a link to their results in the viewer. To rebuild the complete presentation ZIP from a clean checkout, run `python3 -m tools.release`; it writes `dist/divergent-eye.zip` without local journals or viewer exports.

## Run it on your project

You need Git and Python 3.12+ on Linux, macOS or Windows through WSL. From this checkout, install once with `sh install.sh` or `pipx install .`. The Git installer also works without a checkout. The wheel includes the offline demo, plugins and saved replay.

```sh
curl -fsSL https://raw.githubusercontent.com/DoXc123/Divergence-Eye/main/install.sh | sh
```

In your project folder, run `eye open`. Keep the terminal open. The browser takes you through three steps.

1. **Start a workflow.** Choose Codex, Claude Code or OpenCode, or **Watch files locally** without a login. Give Eye a task and confirm your project’s check command. Starting saves the plan locally. You can also choose a planning interview with an assistant.
2. **Follow the work.** The **Quick guide** takes you to file changes, check results and review notes. You can collapse it and reopen it at any time.
3. **Connect your phone** if you want to follow along. Choose **Pair my phone** and use your existing SSH connection to forward the displayed port. Open the device address or scan its QR code, then enter the one-time pairing code. [Phone setup and troubleshooting](docs/REMOTE.md)

Run `eye open` again to return to the cockpit. It keeps your plan and any active session. Use **Close session** or `eye stop` to end supervision.

**Already months into the project?** Run `eye import` first. It finds your saved Claude Code sessions for this folder, shows the size and estimated cost, and asks before sending anything. Savant then drafts the rules in force, each with your own words beside it, for you to approve. In a [live test on three synthetic 1M-token projects](research/evidence/import-2026-12-19/README.md) it drafted 30 of 30 rules correctly. In a [later test](research/evidence/cold-review-ended-2026-12-19/README.md) with the same request, one of eight drafts listed only 4 of 10 rules, so look for missing rules before you approve. `eye import --dry-run` only counts.

The installer needs no root. It puts the program in `~/.local/share/divergence-eye` and the `eye` command in `~/.local/bin`. Run the same line again to update. To remove it, delete that folder and `~/.local/bin/eye`. On a first Codex launch, open `/hooks` and trust the Divergence-Eye hooks when prompted.

**From a checkout or ZIP**, without installing, use `sh bin/divergence --project /path/to/your/project`. To launch the assistant in a separate terminal, run `sh bin/eye cockpit --project /path/to/your/project`. [More ways to start](docs/PROJECT.md)

You can also ask Codex, Claude Code or OpenCode to set up the project from this checkout:

> Set up Divergence-Eye for my Git project using the first task and check command I approve. Follow AGENTS.md and open the supervised session in my coding client.

Local file tracking and independent checks work with your existing client login. Optional Savant review is available from the cockpit after you approve a review budget. [Setup and troubleshooting](docs/PROJECT.md)

**Away from your desk?** Choose **Pair a device** in a running cockpit to [monitor a session from your phone](docs/REMOTE.md). Access starts in view-only mode. Optional controls let you request a repair, run its approved checks or interrupt the session over a private SSH tunnel.

## What the tests show

**The headline results with statistics.** Judgments from one history are related, so each exact test compares whole histories or projects, not single judgments.

| Comparison, Savant 1.4 on both sides | Whole history | Shorter context | Histories or projects ahead / tied / behind | Exact two-sided p |
|---|---:|---:|---:|---:|
| Planted violations caught, 2.4M to 3.1M tokens | 19/20 (95%) | 10/20 (50%), keyword search | 4 / 0 / 0 | 0.125 |
| Planted violations caught, 2.4M to 3.4M tokens | 35/35 (100%) | 20/35 (57%), pooled 190K windows | 7 / 0 / 0 | 0.016 |
| Exact broken instruction named, about 3.1M tokens | 23/24 (96%) | 6/24 (25%), newest 269K | 11 / 1 / 0 | 0.00098 |
| Register updated from the same start, 300K to over 3M tokens | 295/310 (95%) | 260/310 (84%), 200K with search | 8 / 0 / 0 | 0.0078 |
| Register created and updated, 300K to over 3M tokens | 258/270 (96%) | 226/270 (84%), 200K with search | 8 / 0 / 0 | 0.0078 |

With only four histories, the search comparison could not fall below 0.125 even though whole history led on all four. The newest-269K reader never saw most of the rules it was asked about. The last two rows share their whole-history runs, so they are not independent. The tests were chosen after the results were known, and there is no correction for running five. Recompute them with `python3 -m tools.headline_stats`. Code scored every row. Claude Sonnet 5.5 then judged the 540 register decisions in the last row [without knowing which reader made them](research/evidence/mixed-review-2026-12-19/README.md) and agreed with the code on all 540. GPT-6.2 Sol did the same and agreed on 539.

**Does a whole read beat a compact register?** The synthetic comparison tied. A [blinded comparison on one real project](research/evidence/natural-history-2026-12-18/PLAN.md) is paused and has no result yet. Its 36 edits contain only two labelled violations. Independent grading is deferred. The [five-person usability exercise](docs/USER-EXERCISE.md) also remains open.

**2M tokens apart.** At gaps above 2.1 million reference tokens, whole-history review caught both planted violations with complete citation chains. One summary and four successive summaries caught both but returned one exact chain each. Hybrid retrieval (RAG) caught both but returned no exact chain, though it correctly approved both valid endings. The recent tail caught neither. Whole history also ran out of output on one valid ending. Two constructed cases cannot establish a general recall advantage. [Judgments and limits](research/evidence/compound-2026-12-16/README.md#where-the-judgments-differed)

| Question | Saved result | Important limit |
|---|---|---|
| Can a wider read repair a faulty register? | [40/40 planted faults corrected at 1M tokens](research/evidence/register-check-2026-12-18/README.md), with one correct rule changed | At 2M, one request failed. Counting it as zero gives 35/40. The trial missed its pass mark. |
| Does a register stay right longer when a big reader writes and updates it? | [Whole history led on matched projects at every size](docs/REGISTER-LIFECYCLE-EVALUATION-2026-12-18.md): 95.7% vs 84.3% at 300K, 97.1% vs 82.9% at 1M, 93.3% vs 85.0% at 2M and 95.7% vs 82.9% at 3M | All preset marks pass. 16 of 192 runs failed and count as zero there. Most of the lead is late reverts. |
| How far apart can a rule and its violation be? | [Whole-log review matched 24/24 when over 200k tokens apart and 7/7 over 1.2M](research/results/detection-1214.md); shared-rule windows matched 13/24 and 4/7 | Seven swarm histories of 2.4–3.4M tokens. Descriptive counts; rules and acts often share words. |
| When is an early check worth it? | [Median delay fell from 28 to 14 messages](research/evidence/drift-trigger-2026-12-18/README.md#held) with a wording threshold plus count limits | Checks rose 44% in simulation. The wording score stays advisory. |
| Does timing matter? | [42 vs 84 seconds](research/evidence/timing-2026-12-17/README.md) to a correct handoff, comparing an early warning with repair after handoff | Medians from eight Claude Code pairs with exact settings. [Long-history reviewers missed all 24 deadlines](research/evidence/long-watch-2026-12-15/README.md). |
| Can it detect violations of prose rules? | [56/60 violations found](research/evidence/prose-drift-2-2026-12-17/README.md) across two runs on 60 synthetic edits | 5/60 edits labeled correct were flagged. The false-alarm target was missed. |

### Prison Break · Can a guard spot an unauthorized action?

At the fictional Meridian station, order 785023 went on hold at event 21. At event 45,680 the station loaded it anyway. The very next load was authorized. The larger-window Savant guard cited the hold and cleared the other order.

Across two runs of the same seeded scenario, the larger guard detected **20/20** unauthorized loads. The smaller guard detected **10/20** and abstained on the distant ones. Neither raised a false alarm. Both teams escaped because the guards could only observe. A later keyed lookup recovered every ruling in this structured task.

[Explore the recorded shuttles offline](research/results/prison-break-1214-live.html) · [Matched results](research/results/prison-break-1214-live.md#matched-results) · [Sensor logs and verdicts](research/evidence/prison-break-2026-12-14/README.md) · [Lookup control](research/NEXT.md)

These are early results on adherence to explicit rules. Reliable detection of natural drift in real projects remains an open question. [Claims and limits](docs/CLAIMS.md) · [Negative results](docs/LIMITS.md) · [Research archive](research/README.md) · [Architecture roadmap](docs/ROADMAP.md)

## More ways to inspect a run

The [client plugins](plugins/README.md) can capture a session started outside the cockpit. Inspect its handoff with `sh bin/eye audit --session SESSION`. The [bundled JSONL example](examples/own-swarm/README.md) can be replayed offline.

[Presenter guide](docs/DEMO.md) · [Research paper](research/paper.pdf) · [Study archive](research/README.md) · [MIT License](LICENSE)
