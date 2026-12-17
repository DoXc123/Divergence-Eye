# Divergence-Eye

**Supervise coding agents against a plan you approved.** Divergence-Eye records what Codex, Claude Code and OpenCode agents change, compares it with your approved rules, and checks the result independently. Files you protect are read-only for the agent on Linux and WSL. Everything else is reported, not blocked. Warnings inside the session are tested in Claude Code. [What the evidence supports](docs/CLAIMS.md)

[See the saved results](#see-the-saved-results) · [Run it on your project](#run-it-on-your-project) · [Architecture and research roadmap](docs/ROADMAP.md) · [Research archive](research/README.md)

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

From the project folder you can also use the terminal front door:

```sh
sh bin/divergence
```

It offers the installed coding assistants, starts the chosen one in the current terminal, supervises it, and serves the cockpit view. Use `--project`, `--client`, `--no-client` (supervise only), `--no-cockpit` or `--no-browser` to make it non-interactive.

You can also ask Codex, Claude Code or OpenCode to set up the project from this checkout:

> Set up Divergence-Eye for my Git project using the first task and check command I approve. Follow AGENTS.md and open the supervised session in my coding client.

Local file tracking and independent checks work with your existing client login. Optional Savant review is available from the cockpit after you approve a review budget. [Setup and troubleshooting](docs/PROJECT.md)

## Research behind the supervisor

The [16 December study](research/evidence/compound-2026-12-16/README.md) tested decisions separated from actions by over two million reference tokens. Whole history and hybrid retrieval each caught both planted violations. Whole history supplied both complete citation chains. Hybrid approved both valid alternatives and used about 1/65 of the input. [Model-directed follow-up](research/CAMPAIGN.md)

In six synthetic handoffs where the diff alone could not reveal the approved setting, the final configuration matched approved intent on **6/6 with conversation retrieval**, **5/6 with bounded history**, and **2/6 with recent turns**. The project context trial held the review model, plan, candidate, and repository tools fixed. A separate model call returned each final candidate for a local check. [Context trial and offline replay](research/evidence/project-context-2026-12-15/README.md)

The team banned bare exception handlers at turn 74. At turn 1,051, a planted edit used one. About **2.8 million tokens** separated the instruction and the write. **SubQ Savant 1.4** found the violation by reading the whole history. Its reviewer using search over the same history missed it. [Cases and methods](research/results/detection-1214.md)

| Matched comparison | Whole history | Other method |
| --- | ---: | ---: |
| Shared-rule windows, 4 complete histories | 20/20 planted violations | 8/20 |
| Interactive BM25 search, 4 histories | 19/20 planted violations | 10/20 |
| Hybrid retrieval, 12 held-out synthetic handoffs | 21/24 exact edit–instruction pairs | 21/24 |

The first two comparisons use small, overlapping sets of planted cases. Three more window histories were partial. The handoff study used about 18 times as many input tokens for whole history as for hybrid retrieval. [Detection study](research/results/detection-1214.md) · [Handoff study](research/evidence/handoff-2026-12-15/README.md)

## From a worker’s report to a merge decision

- **Compare claims with completed actions.** In a planted case, a worker’s report said “no edits made” while the tool record confirmed a 602-byte write. The Cockpit’s **Independent review** view shows both events. [Claim and tool evidence](research/evidence/review-2026-12-14/README.md)
- **Resolve the rule in force.** The before-merge audit links observed writes to human-approved rules and scoped exceptions. Mission checks validate the candidate against the declared tests and mark stale receipts when the checked evidence changes. [Handoff guide](plugins/claude-code/README.md#inspect-a-handoff)
- **Escalate with evidence.** Optional Savant review works from a snapshot of the growing journal. Capturing events continues in parallel. An opted-in Claude Code session can receive a cited advisory on an eligible hook. The lead makes the merge decision. In one timed long-history study, neither live reviewer delivered any of the 24 warnings before the decision deadlines. [Watcher guide](plugins/README.md#review-with-savant) · [Timing evidence](research/evidence/long-watch-2026-12-15/README.md)

### Prison Break simulation

The same evidence-first workflow can flag a discrepancy between an agent's report and the recorded event. In **Prison Break**, a simulated guard checks dispatch loads against the station's latest ruling. The larger-budget guard found 20/20 held loads across two histories and the smaller-budget guard found 10/20. A later keyed lookup recovered every ruling in this structured workload. [Play the recorded case](research/results/prison-break-1214-live.html) · [Results and controls](research/results/prison-break-1214-live.md) · [Lookup replay](research/NEXT.md)

## More ways to inspect a run

The [client plugins](plugins/README.md) can capture a session started outside the cockpit. Inspect its handoff with `sh bin/eye audit --session SESSION`. The [bundled JSONL example](examples/own-swarm/README.md) can be replayed offline.

[Presenter guide](docs/DEMO.md) · [Research paper](research/paper.pdf) · [Study archive](research/README.md) · [Development history](https://github.com/DoXc123/Divergence_Eye_Trial) · [MIT License](LICENSE)
