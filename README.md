# Divergence-Eye

**Keep coding agents aligned with the decisions you approved.** Divergence-Eye watches edits from Codex, Claude Code and OpenCode, checks the files independently, and shows where the work diverges from your plan.

**[Open the interactive demo](https://divergence-eye.copperbud513.chatgpt.site/)**. It runs in your browser with nothing to install and no login.

[Five-minute path and glossary](docs/START-HERE.md) · [Competition entry](docs/COMPETITION.md) ([PDF](docs/media/competition.pdf)) · [56-second clip](docs/media/launch.mp4) · [Run it on your project](#run-it-on-your-project)

An agent can follow an old ticket perfectly and still break a rule you changed last week. The decision that settles it may sit a million tokens back. With your permission, SubQ Savant reads the project conversation, up to about two million tokens in one request, and drafts the decisions that govern now. You approve them. Each later edit is checked against that short list, and your own checks run on the files.

## Claim sheet

Every result comes from synthetic or planted cases unless the row says otherwise. **Supported**, **Partial** and **Not established** mean what they mean in the [full claim sheet](docs/CLAIMS.md).

| Claim | Status | Limit | Evidence |
|---|---|---|---|
| When nobody has listed the rules, reading the whole history finds more broken ones than keyword search: **19 of 20 against 10 of 20** | Partial | Four histories. On twelve shorter handoffs it only tied a hybrid search | [Detection](research/results/detection-1214.md#corrected-retrieval-comparison) |
| Updating the list from the whole history keeps more decisions right than a 200K window with search: **295 of 310 against 260** | Partial | Most of the gap is one kind of request, “go back to the original”. It cost four times as much, and we chose this comparison after seeing the results | [Lifecycle trial](docs/REGISTER-LIFECYCLE-EVALUATION-2026-12-18.md#when-only-the-update-differs) |
| Once the list is right, rereading everything beats it | Not established | They tied at **23 of 24**, and the list used about 1/720 of the input. The list was supplied, not built by Savant | [Context sweep](research/evidence/context-sweep-2026-12-16/README.md#twelve-fresh-matched-histories) |
| Savant also handles the short checks | Partial | In our newest test only about half were right, mostly because answers came back unusable. A full reread got them all | [Second test](research/evidence/cold-review-ended-2026-12-19/README.md) |
| A warning during the work gets to a right result sooner than a finding at handoff | Supported | Small projects and exact settings. Reviewers reading long histories missed every deadline | [Timing](research/evidence/timing-2026-12-17/README.md) · [Long watch](research/evidence/long-watch-2026-12-15/README.md) |
| It finds broken rules written in prose | Partial | It also flagged correct edits often enough to miss our target, twice | [Prose rules](research/evidence/prose-drift-2-2026-12-17/README.md) |
| It blocks agents' ordinary changes to files you protect | Supported | Linux or WSL with bubblewrap. It does not stop an agent that looks for a way out | [Safety](research/evidence/safety-2026-12-17/README.md) |
| It finds natural drift in real projects | Not established | Our study on one real project is paused and has no result | [Study plan](research/evidence/natural-history-2026-12-18/PLAN.md) |

[All numbers with sample sizes](#results-in-detail) · [Everything that went against us](docs/LIMITS.md)

## When it reads the whole history

**Not for every edit.** With a correct list of decisions, a short check did as well as rereading everything, at a tiny fraction of the input. So the long read is kept for the times when the list is missing, out of date or in doubt.

| When | What Savant reads | What you get, and the catch |
|---|---|---|
| **You have no list yet**: `eye import` | Up to about 2M tokens of earlier Claude Code sessions, in one request | A draft of the rules in force, with your own words beside each one. One draft in eight was badly incomplete in a later test, so look for missing rules |
| **Decisions have changed**: the optional whole-record check | The list and the whole shared conversation | Proposed corrections. It takes longer and costs more than a windowed update. At 2M tokens one of eight requests failed |
| **Between long reads**: the rolling build | New messages and the list | A cheap draft until the next long read |
| **An agent edits a file** | The changed files and the rules that apply | A quick check that needs no long read. An unusable answer has to be asked for again |

Once you turn whole-record checks on, one runs after eight handoffs, 30 of your messages or three separate findings, or when you ask. Past about 2M tokens it keeps all your messages and the newest agent messages.

Savant proposes. Local code checks that each rule quotes your own words and contains no number nobody wrote. You approve the exact version. [Setup and limits](docs/PROJECT.md#start-from-earlier-sessions)

![Divergence-Eye architecture. Savant drafts changes from shared messages. The owner approves a version, which guides routine edit review. Findings can trigger a wider history check.](docs/media/rolling-register.svg)

## See the saved results

The [interactive demo](https://divergence-eye.copperbud513.chatgpt.site/) has four short chapters: an edit and its repair, the rule corrections from one long read, whole history against search, and a merge check.

**Offline**, choose **Code → Download ZIP** on GitHub, extract it and open **`viewer/start.html`**. It is the same demo. It needs no install, server, login or API key.

For the full cockpit, open `viewer/cockpit.html` from the same folder. **Swarm audit** shows a rule and the edit that broke it millions of tokens later. **Before merge** shows the everyday check:

[![Before merge, with three callouts. 1, the rules that govern. 2, the edit to production.txt. 3, the failed check.](docs/media/cockpit-annotated.png)](docs/START-HERE.md#the-cockpit-in-one-picture)

1. **What rule governs.** Your own words, with later changes and exceptions.
2. **What changed.** The agent's edit, linked to the rule that applies to that file.
3. **What the check established.** The same change fails in production and passes under an exception for the sandbox. This example is synthetic and its finding is scripted.

[Watch the captioned walkthrough](docs/media/cockpit.mp4). With Python 3.12 or newer, you can also run the bundled checks from the extracted folder:

```sh
sh bin/eye verify
sh bin/eye audit --example --no-open
```

The first checks the published replay against its source records. The second runs the sample's two checks and prints a link to the results. Neither calls a model.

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

## Results in detail

Where two ways of reading are compared, SubQ Savant 1.4 was the reader in both.

| Question | Result | n and scope | Caveat |
|---|---|---|---|
| Find unlisted broken rules: whole history or keyword search | 19/20 against 10/20 | 4 histories, 2.4M to 3.1M tokens, planted violations | 1 false alarm each on 113 checks. Search used about a sixth of the input and was not a full agent. Hybrid search [tied at 21/24](research/evidence/handoff-2026-12-15/README.md#citation-comparison) on shorter histories |
| The same job against [pooled 190K windows](research/results/detection-1214.md) | 35/35 against 20/35 | 7 histories, 2.4M to 3.4M tokens | Three windowed reviews were incomplete. Nine of the 15 misses had a flag nearby for another reason. Two histories are shared with the row above |
| Name the exact broken rule | 23/24 whole, 23/24 compact list, 6/24 newest 269K | 12 synthetic histories of about 3.1M tokens | The newest-269K reader never saw most of the rules |
| [Update the list](docs/REGISTER-LIFECYCLE-EVALUATION-2026-12-18.md#when-only-the-update-differs) from the same start | 295/310 against 260/310 | 31 matched cases from 8 synthetic projects, 300K to over 3M tokens | 26 of the 35 extra decisions are late reverts, which a short reader mostly recovered [once shown past values](research/evidence/second-schema-2026-12-19/README.md). $7.51 against $1.80 |
| [Write and update the list](docs/REGISTER-LIFECYCLE-EVALUATION-2026-12-18.md) | 258/270 against 226/270 | 27 matched pairs. Final: all 192 planned runs were attempted | 16 runs failed and count as zero in the preset score. Writing the first list was too close to call, 194 against 190 of 198 |
| [Repair a faulty list](research/evidence/register-check-2026-12-18/README.md) | 40/40 faults at 1M, 35/40 at 2M | 8 synthetic projects per size | One request failed at 2M and one correct rule was changed at 1M. **Missed its pass mark** |
| [Draft rules from old sessions](research/evidence/import-2026-12-19/README.md) | 30/30 | 3 synthetic projects of 1M tokens | In a later test, one of eight drafts held only 4 of 10 rules |
| Judge changes from a list Savant had just written | [134/160](research/evidence/cold-review-2026-12-19/README.md), then [85/160](research/evidence/cold-review-ended-2026-12-19/README.md) | 8 synthetic projects each | Rereading everything got 158 and 160. **The second test failed both its marks** |
| [Broken rules written in prose](research/evidence/prose-drift-2-2026-12-17/README.md) | 56/60 found | 60 synthetic edits read twice, median 15 seconds | 5/60 correct edits flagged. **Missed its target** |
| [Warning during work or finding at handoff](research/evidence/timing-2026-12-17/README.md) | Median 42 against 84 seconds | 8 Claude Code pairs, exact settings | Both ended correct. It does not compare Eye with working without Eye. Long-history reviewers [missed all 24 deadlines](research/evidence/long-watch-2026-12-15/README.md) |
| [One live incident](research/evidence/live-2026-12-14/brief-drift.json) | Text restored 11.8 seconds after the warning | One recorded agent team | The warning took nearly six minutes to arrive, and only one of five alerts reached this team |
| [Prison Break](research/results/prison-break-1214-live.md#matched-results), a simulated station | 20/20 unauthorized loads against 10/20 for a smaller window | Two runs of one seeded scenario | The guards could only watch, and both teams escaped. [A simple lookup](research/NEXT.md) later recovered every ruling. [Explore it offline](research/results/prison-break-1214-live.html) |

[Significance tests and independent scoring](docs/CLAIMS.md#statistics) · [Recompute the results](research/README.md#replay-the-competition-results). We ran no other model on these jobs, so nothing here ranks Savant against one. These are early results on explicit rules. Reliable detection of natural drift in real projects remains an open question.

## More ways to inspect a run

The [client plugins](plugins/README.md) can capture a session started outside the cockpit. Inspect its handoff with `sh bin/eye audit --session SESSION`. The [bundled JSONL example](examples/own-swarm/README.md) can be replayed offline.

[Presenter guide](docs/DEMO.md) · [Research paper](research/paper.pdf) · [Study archive](research/README.md) · [MIT License](LICENSE)
