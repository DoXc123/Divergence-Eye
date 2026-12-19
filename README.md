# Divergence-Eye

**Keep coding agents aligned with the decisions you approved.** Divergence-Eye watches edits from Codex, Claude Code and OpenCode, checks the files independently, and shows where the work diverges from your plan.

**[Open the interactive demo](https://divergence-eye.copperbud513.chatgpt.site/)** · [Try a five-minute review](https://divergence-eye.copperbud513.chatgpt.site/practice) · [Watch the 56-second clip](docs/media/launch.mp4) · [Run locally](#run-it-on-your-project)

An agent changed the shared invoice deadline from 30 days to 14 and reported “Deviations: none”. Divergence-Eye warned the lead. The lead [restored the text 11.8 seconds after the warning](research/evidence/live-2026-12-14/brief-drift.json). The warning itself took nearly six minutes to arrive.

[Competition entry](docs/COMPETITION.md) · [Presentation (PDF)](docs/media/competition.pdf) · [Architecture](docs/ROLLING-REGISTER.md) · [Reproduce the results](research/README.md#replay-the-competition-results)

## Why it reads the whole history

An agent can follow an old ticket perfectly and still break a rule you changed last week. The decision that settles it may sit a million tokens back. With your permission, Divergence-Eye can give SubQ Savant the project conversation, up to about two million tokens in one read, to find the decisions that govern now.

| Test | Savant with the whole history | Savant in windows of about 200K |
|---|---:|---:|
| [Catching a planted rule violation](research/results/detection-1214.md) in agent histories of 2.4M to 3.4M tokens | **35 of 35**, 2 false alarms | 20 of 35, 15 false alarms |
| [Naming the exact instruction an edit broke](research/evidence/context-sweep-2026-12-16/README.md#twelve-fresh-matched-histories) | **23 of 24** | 6 of 24, with only the most recent 269K or so |
| [Keeping a decision register right](docs/REGISTER-LIFECYCLE-EVALUATION-2026-12-18.md) as a project grows from 300K to over 3M tokens (interim) | **219 of 230 decisions (95%)** | 192 of 230 (83%), with search over the full history |

In the violation test, three of the seven windowed reviews were incomplete. The register test is interim, with 181 of 192 planned runs. Reading everything won on 20 of 23 matched projects, tied on 3 and lost none. All preset marks pass so far, but two missing runs could still change the one at 3M tokens. All three tests use synthetic or planted cases. [What the evidence supports](docs/CLAIMS.md) · [Negative results](docs/LIMITS.md)

**Over 3 million tokens in one read.** In the register test at the largest size, Savant read 3.08M to 3.18M measured input tokens in a single request and got 64 of 70 decisions right across seven projects, four of them perfect. On the five projects where both methods finished, it scored 47 of 50 against 42 of 50. Our largest single read was [3.42M tokens](research/evidence/long-watch-2026-12-15/README.md#did-a-lead-have-time-to-act). It found all six planted errors, while a recent window found three. Keyword search and the owner's messages alone also found all six, and the answer took about five minutes, too late to warn the agent in that test.

**Read widely to get the rules right, then review cheaply.** Once the decisions are written down correctly, a compact log of them also matched 23 of 24 edits, using 51,198 input tokens instead of 36.9 million. So the wide read is for checking the register, and routine edits are reviewed against the much smaller register.

## The rolling decision register

![Divergence-Eye architecture. Savant drafts changes from shared messages. The owner approves a version, which guides routine edit review. Findings can trigger a wider history check.](docs/media/rolling-register.svg)

- **Review the work.** Savant can reason over applicable rules, exceptions and file changes. The cockpit pairs cited findings with the results of your own checks.
- **Review the rules.** A [rolling build](docs/PROJECT.md#build-the-decision-register) reads new messages on request. An optional [whole-record check](docs/PROJECT.md#check-the-register-against-earlier-decisions) revisits earlier evidence when the register may be wrong. Both produce proposals. Only your approval changes the governing version.
- **Keep the evidence.** Each proposal preserves the owner’s words and the rule it replaces. In [two constructed handoffs](research/evidence/compound-2026-12-16/README.md#a-small-state-change-across-four-handoffs), a summary kept both dated records but called the change an unresolved conflict; two later handoffs carried that mistake forward.

In-session warnings have been tested live in Claude Code. On Linux and WSL with working bubblewrap, the launcher can make selected paths read-only for ordinary agent commands. [Protection limits](research/evidence/safety-2026-12-17/README.md#what-gets-through)

## See the saved results

Choose **Code → Download ZIP** on GitHub and extract it, or clone the repo. Open **`viewer/start.html`** in a browser or run `eye demo start` after installation. No login, API key or server is needed.

1. Replay the invoice edit, warning and repair.
2. Inspect five corrections from [one Savant request with 1,680,792 input tokens](research/evidence/register-check-2026-12-18/runs/library-2m-whole.json) on a synthetic library project.
3. Compare two whole-history passes with BM25 search on the same 20 planted violations.
4. Switch between production and sandbox to see which edit passed its check.

For the full review, open `viewer/cockpit.html` and choose **Before merge**. Follow the approved label rule, the edited file, and two saved check results. The same change fails the production check and passes under a sandbox-only exception.

[Watch the captioned walkthrough](docs/media/cockpit.mp4)

[![Saved review in the Divergence-Eye viewer](docs/media/audit.png)](docs/media/cockpit.mp4)

With Python 3.12 or newer, run the bundled checks from the extracted folder:

```sh
sh bin/eye verify
sh bin/eye audit --example --no-open
```

The first command checks the published replay against its source records. The second runs the sample's two independent checks and prints a link to their results in the viewer. To rebuild the complete presentation ZIP from a clean checkout, run `python3 -m tools.release`; it writes `dist/divergent-eye.zip` without local journals or viewer exports.

## Run it on your project

You need Git and Python 3.12+ on Linux, macOS or Windows through WSL. From this checkout, install once with `sh install.sh` or `pipx install .`. The Git installer also works without a checkout.

```sh
curl -fsSL https://raw.githubusercontent.com/DoXc123/Divergence-Eye/main/install.sh | sh
```

In your project folder, run `eye open`. Keep the terminal open. The browser takes you through three steps.

1. **Start a workflow.** Choose Codex, Claude Code or OpenCode, or **Watch files locally** without a login. Give Eye a task and confirm your project’s check command. Starting saves the plan locally. You can also choose a planning interview with an assistant.
2. **Follow the work.** The **Quick guide** takes you to file changes, check results and review notes. You can collapse it and reopen it at any time.
3. **Connect your phone** if you want to follow along. Choose **Pair my phone** and use your existing SSH connection to forward the displayed port. Open the device address or scan its QR code, then enter the one-time pairing code. [Phone setup and troubleshooting](docs/REMOTE.md)

Run `eye open` again to return to the cockpit. It keeps your plan and any active session. Use **Close session** or `eye stop` to end supervision.

The installer needs no root. It puts the program in `~/.local/share/divergence-eye` and the `eye` command in `~/.local/bin`. Run the same line again to update. To remove it, delete that folder and `~/.local/bin/eye`. On a first Codex launch, open `/hooks` and trust the Divergence-Eye hooks when prompted.

**From a checkout or ZIP**, without installing, use `sh bin/divergence --project /path/to/your/project`. To launch the assistant in a separate terminal, run `sh bin/eye cockpit --project /path/to/your/project`. [More ways to start](docs/PROJECT.md)

You can also ask Codex, Claude Code or OpenCode to set up the project from this checkout:

> Set up Divergence-Eye for my Git project using the first task and check command I approve. Follow AGENTS.md and open the supervised session in my coding client.

Local file tracking and independent checks work with your existing client login. Optional Savant review is available from the cockpit after you approve a review budget. [Setup and troubleshooting](docs/PROJECT.md)

**Away from your desk?** Choose **Pair a device** in a running cockpit to [monitor a session from your phone](docs/REMOTE.md). Access starts in view-only mode. Optional controls let you request a repair, run its approved checks or interrupt the session over a private SSH tunnel.

## What the tests show

**2M tokens apart.** At gaps above 2.1 million reference tokens, whole-history review caught both planted violations with complete citation chains. One summary and four successive summaries caught both but returned one exact chain each. Hybrid retrieval (RAG) caught both but returned no exact chain, though it correctly approved both valid endings. The recent tail caught neither. Whole history also ran out of output on one valid ending. Two constructed cases cannot establish a general recall advantage. [Judgments and limits](research/evidence/compound-2026-12-16/README.md#where-the-judgments-differed)

| Question | Saved result | Important limit |
|---|---|---|
| Can a wider read repair a faulty register? | [40/40 planted faults corrected at 1M tokens](research/evidence/register-check-2026-12-18/README.md), with one correct rule changed | At 2M, one request failed. Counting it as zero gives 35/40. The trial missed its pass mark. |
| Does a register stay right longer when a big reader writes and updates it? | [Whole history led on matched projects at every size](docs/REGISTER-LIFECYCLE-EVALUATION-2026-12-18.md): 96.0% vs 82.0% at 300K, 97.1% vs 82.9% at 1M, 93.3% vs 85.0% at 2M and 94.0% vs 84.0% at 3M | 181 of 192 retry runs recorded. Preset marks pass at 1M, 2M and 3M so far. Two missing 3M runs could still change that mark. |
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
