# Divergence-Eye

**Keep coding agents aligned with the decisions you approved.** Divergence-Eye watches edits from Codex, Claude Code and OpenCode, checks the files independently, and shows where the work diverges from your plan.

[DoXc’s competition entry](docs/COMPETITION.md) · [Print edition (PDF)](docs/media/competition.pdf) · [Try the offline demo](#see-the-saved-results) · [Start supervision](#run-it-on-your-project) · [Reproduce the results](research/README.md#replay-the-competition-results)

## When should Savant read the whole history?

An agent can follow an old ticket perfectly and still break a rule you changed last week. A large-context model can trace the edit back to that decision. Should it reread the entire project every time a file changes?

In [12 matched synthetic histories](research/evidence/context-sweep-2026-12-16/README.md#twelve-fresh-matched-histories), **Savant 1.4 matched 23 of 24 edits to the exact instruction they violated** with either the full history or a compact log of explicit decisions. The compact log used **51,198 input tokens** across the study, compared with **36,900,376** for full history. A recent window of about 269,000 tokens per review found 6 of 24. The study supplied the decisions directly. Keeping that log accurate as people change their minds is the harder problem.

## The rolling decision register

![Divergence-Eye architecture. Savant drafts changes from shared messages. The owner approves a version, which guides routine edit review. Findings can trigger a wider history check.](docs/media/rolling-register.svg)

- **Review the work.** Savant can reason over applicable rules, exceptions and file changes. The cockpit pairs cited findings with the results of your own checks.
- **Review the rules.** A [rolling build](docs/PROJECT.md#build-the-decision-register) reads new messages on request. An optional [whole-record check](docs/PROJECT.md#check-the-register-against-earlier-decisions) revisits earlier evidence when the register may be wrong. Both produce proposals. Only your approval changes the governing version.
- **Keep the evidence.** Each proposal preserves the owner’s words and the rule it replaces. In [two constructed handoffs](research/evidence/compound-2026-12-16/README.md), only whole-history review recovered both complete citation chains across gaps above two million reference tokens.

In-session warnings have been tested live in Claude Code. On Linux and WSL with working bubblewrap, the launcher can make selected paths read-only for ordinary agent commands. [Protection limits](research/evidence/safety-2026-12-17/README.md#what-gets-through)

## See the saved results

Choose **Code → Download ZIP** on GitHub and extract it, or clone the repo. Open `viewer/cockpit.html` in your browser and choose **Before merge**. Follow the approved label rule, the edited file, and two saved check results. The same change fails the production check and passes under a sandbox-only exception.

The viewer runs offline in a desktop browser. It needs no install, coding assistant, or API key. [Watch the captioned walkthrough](docs/media/cockpit.mp4)

[![Saved review in the Divergence-Eye viewer](docs/media/audit.png)](docs/media/cockpit.mp4)

With Python 3.12 or newer, run the bundled checks from the extracted folder:

```sh
sh bin/eye verify
sh bin/eye audit --example --no-open
```

The first command checks the published replay against its source records. The second runs the sample's two independent checks and prints a link to their results in the viewer.

## Run it on your project

On Linux, macOS, or Windows through WSL, use Python 3.12+, Git, and a signed-in Codex, Claude Code or OpenCode CLI. Point the launcher at the root of your Git project:

```sh
sh bin/eye cockpit --project /path/to/your/project --client codex
```

Use `--client claude-code` or `--client opencode` for those clients. The browser opens on your project. Enter the first task and the check command you already use, then click **Start supervised session**. The cockpit saves the plan locally and opens the coding window. On a first Codex launch, open `/hooks` and trust the Divergence-Eye hooks when prompted. Keep the launcher running while you use the cockpit.

To choose a client in the terminal, run this from the extracted Divergence-Eye folder with your project path.

```sh
sh bin/divergence --project /path/to/your/project
```

It offers the installed coding assistants, starts the chosen one in the current terminal, supervises it, and serves the cockpit view. Use `--project`, `--client`, `--no-client` (supervise only), `--no-cockpit` or `--no-browser` to make it non-interactive.

You can also ask Codex, Claude Code or OpenCode to set up the project from this checkout:

> Set up Divergence-Eye for my Git project using the first task and check command I approve. Follow AGENTS.md and open the supervised session in my coding client.

Local file tracking and independent checks work with your existing client login. Optional Savant review is available from the cockpit after you approve a review budget. [Setup and troubleshooting](docs/PROJECT.md)

## What the tests show

| Question | Saved result | Important limit |
|---|---|---|
| Can a wider read repair a faulty register? | [40/40 planted faults corrected at 1M tokens](research/evidence/register-check-2026-12-18/README.md), with one correct rule changed | At 2M, one request failed. Counting it as zero gives 35/40. The trial missed its pass mark. |
| When is an early check worth it? | [Median delay fell from 28 to 14 messages](research/evidence/drift-trigger-2026-12-18/README.md#held) with a wording threshold plus count limits | Checks rose 44% in simulation. The wording score stays advisory. |
| Does timing matter? | [42 vs 84 seconds](research/evidence/timing-2026-12-17/README.md) to a correct handoff, comparing an early warning with repair after handoff | Medians from eight Claude Code pairs with exact settings. [Long-history reviewers missed all 24 deadlines](research/evidence/long-watch-2026-12-15/README.md). |
| Can it detect violations of prose rules? | [56/60 violations found](research/evidence/prose-drift-2-2026-12-17/README.md) across two runs on 60 synthetic edits | 5/60 edits labeled correct were flagged. The false-alarm target was missed. |

### Prison Break · Can a guard spot an unauthorized action?

At the fictional Meridian station, order 785023 went on hold at event 21. At event 45,680 the station loaded it anyway. The very next load was authorized. The larger-window Savant guard cited the hold and cleared the other order.

Across two runs of the same seeded scenario, the larger guard detected **20/20** unauthorized loads. The smaller guard detected **10/20** and abstained on the distant ones. Neither raised a false alarm. Both teams escaped because the guards could only observe. A later keyed lookup recovered every ruling in this structured task.

[Explore the recorded shuttles offline](research/results/prison-break-1214-live.html) · [Matched results](research/results/prison-break-1214-live.md#matched-results) · [Sensor logs and verdicts](research/evidence/prison-break-2026-12-14/README.md) · [Lookup control](research/NEXT.md)

These are early results on adherence to explicit rules. Reliable detection of natural drift in real projects remains an open question. [Claims and limits](docs/CLAIMS.md) · [Research archive](research/README.md) · [Architecture roadmap](docs/ROADMAP.md)

## More ways to inspect a run

The [client plugins](plugins/README.md) can capture a session started outside the cockpit. Inspect its handoff with `sh bin/eye audit --session SESSION`. The [bundled JSONL example](examples/own-swarm/README.md) can be replayed offline.

[Presenter guide](docs/DEMO.md) · [Research paper](research/paper.pdf) · [Study archive](research/README.md) · [Development history](https://github.com/DoXc123/Divergence_Eye_Trial) · [MIT License](LICENSE)
