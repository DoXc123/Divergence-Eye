# Divergence-Eye

**Keep coding agents aligned with the decisions you approved, even the ones made a million tokens ago.**

Your project's real rules are buried in a conversation nobody will reread. SubQ Savant can: our largest single read was 3.42 million tokens. Divergence-Eye has it turn that history into a short list of decisions you approve. With AI review on, it then checks your agents' edits against the list. **Long reads find and update the rules. Short reads apply them. One model does both.**

**[Open the interactive demo](https://divergence-eye.copperbud513.chatgpt.site/)**. It runs in your browser with nothing to install and no login.

[Five-minute path and glossary](docs/START-HERE.md) · [Competition entry](docs/COMPETITION.md) ([PDF](docs/media/competition.pdf)) · [56-second clip](docs/media/launch.mp4) · [Run it on your project](#run-it-on-your-project)

## Claim sheet

We tested this hard. Ten of our saved request logs alone hold 2,962 model requests and 392 million input tokens. We publish the results that went against us too. Results come from synthetic or planted cases unless a row says otherwise. [What each status means](docs/CLAIMS.md)

| Claim | Status | Limit | Evidence |
|---|---|---|---|
| **The whole history names the exact broken rule far more often than recent history alone: 23 of 24 against 6 of 24** | Supported | The recent-only reader, 269K tokens, never saw most of the rules. A correct short list also got 23 of 24 with about 1/720 of the input, which is why we build one | [Context sweep](research/evidence/context-sweep-2026-12-16/README.md#twelve-fresh-matched-histories) |
| **When nobody has listed the rules, reading everything finds more broken ones than keyword search: 19 of 20 against 10 of 20** | Partial | Four histories. On twelve shorter handoffs it only tied a hybrid search | [Detection](research/results/detection-1214.md#corrected-retrieval-comparison) |
| **A whole-history update keeps more decisions right than a 200K window with search: 295 of 310 against 260** | Partial | Most of the gap is one kind of request, “go back to the original”. It cost four times as much, and we chose this comparison after seeing the results | [Lifecycle trial](docs/REGISTER-LIFECYCLE-EVALUATION-2026-12-18.md#when-only-the-update-differs) |
| **One read of a whole repo finds files that contradict each other: 15 of 15, against 0 of 15 in 64K windows** | Partial | Three synthetic repos. We put each pair in different windows on purpose, and search was not tested. Both readers found all 18 broken rules | [Repo x-ray](research/evidence/xray-2026-12-19/README.md) |
| A warning during the work gets to a right result sooner than a finding at handoff | Supported | Small projects and exact settings. Reviewers reading long histories missed every deadline, so short reads do this job | [Timing](research/evidence/timing-2026-12-17/README.md) · [Long watch](research/evidence/long-watch-2026-12-15/README.md) |
| It blocks agents' ordinary changes to files you protect | Supported | Linux or WSL with bubblewrap. It does not stop an agent that looks for a way out | [Safety](research/evidence/safety-2026-12-17/README.md) |
| One command turns old sessions into a draft rule list | Partial | Every rule was right on three synthetic projects. In a later test one draft in eight was badly incomplete | [Import](research/evidence/import-2026-12-19/README.md) · [Later test](research/evidence/cold-review-ended-2026-12-19/README.md) |
| Savant also reasons well over short inputs | Partial | Strong in four tests below. In the newest one only about half the short checks were right, mostly because answers came back unusable | [Details](#savant-is-more-than-a-long-context) |
| It finds natural drift in real projects | Not established | Our study on one real project is paused and has no result | [Study plan](research/evidence/natural-history-2026-12-18/PLAN.md) |

[All numbers with sample sizes](#results-in-detail) · [Everything that went against us](docs/LIMITS.md)

## ContextMaxxing: five jobs where the long read pays off

| Job | What Savant did with the whole history | The catch |
|---|---|---|
| **Join a project that is months old** (`eye import`) | Drafted [30 of 30 rules](research/evidence/import-2026-12-19/README.md) from three projects of about 1M tokens, in two to four minutes and for about $0.10 each | In a later test, one draft in eight held only 4 of 10 rules. Read it before you approve |
| **Find errors across a whole repo** (`eye xray`) | Found [33 of 33 planted problems](research/evidence/xray-2026-12-19/README.md) in three repos of 350K tokens and blamed none of 24 correct lookalikes. 64K windows missed all 15 contradictions between distant files. On our own repo it found [a real mistake in our docs](research/evidence/xray-2026-12-19/README.md#a-real-repository-this-one) | In two of the three repos it missed a real slip that we had not planted and the windows reported |
| **Catch a broken rule nobody wrote down** | With rule and edit over 200K tokens apart, caught [12 of 13](research/results/detection-1214.md#corrected-retrieval-comparison). Keyword search caught 5. Against [190K windows](research/results/detection-1214.md) it was 35 of 35 to 20 | Three of seven windowed reviews were incomplete |
| **Keep the list right as decisions change** | Left 15 of 310 decisions wrong. A 200K window with search left 50. [Why that matters](#a-wrong-list-misleads-every-later-check) | Most of the gap is “go back to the original” requests, and the long read cost four times as much |
| **Repair a list that has gone wrong** | Fixed [40 of 40 planted faults](research/evidence/register-check-2026-12-18/README.md) at 1M tokens | 35 of 40 at 2M, where one request failed. That missed our pass mark |

### A wrong list misleads every later check

Every edit is judged against the list, so a bad update does lasting damage. We had Savant update registers twice: once with the whole history, and once through a 200K window with search. The shorter view [went wrong far more often](docs/REGISTER-LIFECYCLE-EVALUATION-2026-12-18.md#when-only-the-update-differs):

| After the update | Whole history | 200K window with search |
|---|---:|---:|
| **Wrong decisions**, starting from the same list | **15 of 310** | 50 of 310 |
| “Go back to the original” restored correctly, same start | **31 of 31** | 5 of 31 |
| **[Registers holding entries nobody decided](docs/REGISTER-LIFECYCLE-EVALUATION-2026-12-18.md#entries-nobody-decided)** | **1 of 89**, inherited | 12 of 87 |
| Of those, a real rule replaced by a placeholder such as “unclear” | **0** | 10 |

In one project the owner asked, “Please add logging around the flat list so we can debug it.” The shorter view turned that one-off task into a standing rule. By the end, that register held 32 such rules, and an agent would have been checked against all of them. The whole-history reader never created one.

**The limits.** All the one-off tasks that became rules came from that one project, so this shows it can happen, not how often. Shown each rule's past values, the shorter view got [5 of the 6](research/evidence/second-schema-2026-12-19/README.md) “go back” runs that finished. Divergence-Eye now refuses placeholders. Both sides are Savant, so this is about how much it could see, not about other models.

### When it reads the whole history

**Not for every edit.** Once the list is right, a short check did as well as rereading everything. So Divergence-Eye spends a long read when the list is missing, out of date or in doubt: at import, when you ask, and, once you turn it on, after eight handoffs, 30 of your messages or three separate findings. A product read covers up to about 2M tokens. Past that it keeps all your messages and the newest agent messages.

### Savant is more than a long context

A supervisor also has to think clearly about one small edit. The same model does that work here:

| Short job | Result | The catch |
|---|---|---|
| **Work as a coding agent** | Savant drove the real Claude Code client on [eight small projects](research/evidence/timing-2026-12-17/README.md). All 16 runs ended with the setting, the runbook and the test right | Half of them needed a warning and half a repair session, as the test intended |
| **Judge code against rules in prose** | Found [56 of 60](research/evidence/prose-drift-2-2026-12-17/README.md) broken rules, at a median of 15 seconds per review | Flagged 5 of 60 correct edits. Our limit was 3 |
| **Name the exact rule an edit broke** | [23 of 24](research/evidence/context-sweep-2026-12-16/README.md#twelve-fresh-matched-histories) from a list of about 4,300 tokens | The list was supplied, not built by Savant |
| **Apply rules still in force** | [126 of 128](research/evidence/cold-review-2026-12-19/README.md) right, for under a cent in total | 8 of 32 on withdrawn rules. The [next test](research/evidence/cold-review-ended-2026-12-19/README.md) got 85 of 160, with three of eight answers unusable |

So one model can read the archive, maintain the list, review the edits and do the work. We ran no other model on these jobs, so nothing here ranks Savant against one.

## Originality: a decision register that rolls forward

Long context or compact memory? **We use one to maintain the other.**

![Divergence-Eye architecture. Savant drafts changes from shared messages. The owner approves a version, which guides routine edit review. Findings can trigger a wider history check.](docs/media/rolling-register.svg)

- **It remembers how a rule changed.** Entries are never overwritten. A later decision replaces an earlier one by name, and an exception covers only the files you said.
- **You stay in charge.** Savant proposes, and each rule must quote your own words. Local code rejects a number nobody wrote. Nothing governs until you approve that exact version.
- **It knows when to doubt itself.** Repeated findings or a cited correction can send Savant back to the full history.
- **It refuses to guess.** Local code turns down placeholders such as “unclear” and asks you instead.

We also tested guards in [Prison Break](research/results/prison-break-1214-live.html), a simulated station where a hold at event 21 is broken at event 45,680. The larger-window guard caught 20 of 20 unauthorized loads and the smaller one 10. Both teams still escaped, because the guards could only watch, and a [simple lookup](research/NEXT.md) later solved the same task.

## Usability: one command in the project you already have

Run `eye open` in your project. Choose Codex, Claude Code or OpenCode, or watch files with no login at all. The cockpit answers three questions:

[![Before merge, with three callouts. 1, the rules that govern. 2, the edit to production.txt. 3, the failed check.](docs/media/cockpit-annotated.png)](docs/START-HERE.md#the-cockpit-in-one-picture)

1. **What rule governs.** Your own words, with later changes and exceptions.
2. **What changed.** The agent's edit, linked to the rule that applies to that file.
3. **What the check established.** The same change fails in production and passes under an exception for the sandbox. This example is synthetic and its finding is scripted.

### Add it to a repo you already have: an x-ray in two reads

Months of rules may exist only in old chats, and the code may have drifted from them. Before your first supervised session, run these in the repo:

1. **Look first.** `eye import --dry-run` finds your saved Claude Code, Codex and OpenCode sessions for the folder and shows the size and estimated cost. It sends nothing.
2. **Recover the decisions.** `eye import` asks for your consent, then Savant reads up to about 2M tokens in one request. It drafts the rules in force, each with your own words and what it replaced. Look for missing rules, then approve the draft.
3. **Spot the errors.** `eye xray` gives Savant those rules and the repo's current text files in one read. It lists files that break a rule and distant files that contradict each other, such as a guide that says 14 days and code that says 21.

In a [live test](research/evidence/xray-2026-12-19/README.md) on three synthetic repos of about 350,000 tokens, one whole read found **all 33 planted problems**: 18 broken rules and 15 contradictions. It blamed none of 24 correct lookalikes, at about $0.05 a repo. Windows of 64,000 tokens found the 18 broken rules but none of the 15 contradictions, because the two files were never in the same window.

**Then we ran it on this repository.** It read 442 files in about five minutes and reported one problem, which was [a real mistake in our own docs](research/evidence/xray-2026-12-19/README.md#a-real-repository-this-one). We have fixed it.

[![Findings from eye xray. Left, three files that break an approved rule. Right, three pairs of files that contradict each other, with both lines quoted.](docs/media/xray.png)](research/evidence/xray-2026-12-19/README.md)

Only your own messages can become rules. Code and documents are checked against them and never create one. `eye xray` doesn't read past commits, and its findings are advice that changes nothing. Without old sessions, `eye open` still works in any Git project and starts from the task you give it. [How import works](docs/PROJECT.md#start-from-earlier-sessions) · [How the x-ray works](docs/PROJECT.md#x-ray-the-whole-repository)

### Supervise a swarm (experimental)

Run several agents on one project and Eye watches them together. Each event keeps the agent and session it came from, and reviewed edits are judged by the same rules. Agents claim files before they work, and an overlapping claim is refused, even from another Git worktree.

With scripted agents and no model, every event was captured. Warnings were on time for all 32 planted faults at 16 agents and for 39 of 64 at 32, so plan for about 16. We have not yet supervised a large swarm of real agents. A claim is a record and does not stop a write, and Eye doesn't start or schedule the agents. [Measurements](docs/audit-2026-12-17/validation.md)

### Follow it and stay in control

Protect files from agents, and have warnings reach Claude Code while it works. File tracking and your own checks run locally. Savant reads nothing until you allow it and set a budget. Our five-person usability exercise has [not been run yet](docs/USER-EXERCISE.md).

### How far each feature has been tested

| Feature | Tested with | Status |
|---|---|---|
| File tracking, approved checks, plan and receipts | Real Claude Code, Codex and OpenCode sessions, plus browser checks | Working |
| Protected files | 30 of 30 attempts stopped in real Claude Code sessions, on Linux or WSL | Working |
| Savant review of edits | Synthetic projects. In the last prose test it flagged 5 of 60 correct edits | Working, can be wrong |
| Warnings during work | Real Claude Code sessions on small projects. OpenCode only with a scripted model. Codex gets none | Claude Code only |
| `eye import` | Live trials on saved Claude Code sessions. Codex and OpenCode have automated tests and a count of real sessions, not a live trial | New |
| `eye xray` | Live on three synthetic repositories and on this one | New |
| Swarms | Scripted agents, no model | Experimental |
| Phone view | Two browser windows on one computer. Not yet a physical phone | Experimental |

## Technicality: built to be checked

- **Tested as software.** 1,593 automated tests, with browser checks, on Python 3.12 and 3.14. The program uses only Python's standard library.
- **Tested as research.** In our main trials we set the pass marks before the runs. The [lifecycle trial](docs/REGISTER-LIFECYCLE-EVALUATION-2026-12-18.md) attempted all 192 planned runs and counts its 16 failures as zero.
- **Scored twice.** Claude Sonnet 5.5 and GPT-6.2 Sol, not told which reader made a register, agreed with our scoring on [540 and 539 of 540 decisions](research/evidence/mixed-review-2026-12-19/README.md).
- **Fast where it matters.** A wrong exact setting is caught about 0.15 seconds after the supervisor sees the file, with no model call.
- **Reproducible.** [Recompute the results](research/README.md#replay-the-competition-results) from the saved answers without a model key.

## See the saved results

The [interactive demo](https://divergence-eye.copperbud513.chatgpt.site/) has four short chapters: an edit and its repair, the rule corrections from one long read, whole history against search, and a merge check.

**Offline**, choose **Code → Download ZIP** on GitHub, extract it and open **`viewer/start.html`**. It is the same demo. It needs no install, server, login or API key.

For the full cockpit, open `viewer/cockpit.html` from the same folder. **Swarm audit** shows a rule and the edit that broke it millions of tokens later. **Before merge** shows the [everyday check](#usability-one-command-in-the-project-you-already-have).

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

1. **Start a workflow.** Choose Codex, Claude Code or OpenCode, or **Watch files locally** without a login. Give Eye the first task and confirm the command that tests your project. Starting saves the plan locally. You can also choose a planning interview with an assistant.
2. **Follow the work.** The **Quick guide** takes you to file changes, check results and review notes. You can collapse it and reopen it at any time.
3. **Connect your phone (experimental)** if you already use SSH on it. Choose **Pair my phone** and forward the displayed port. Open the device address or scan its QR code, then enter the one-time pairing code. [Phone setup and troubleshooting](docs/REMOTE.md)

Run `eye open` again to return to the cockpit. It keeps your plan and any active session. Use **Close session** or `eye stop` to end supervision.

**Already months into the project?** Run `eye import` first. It finds your saved Claude Code, Codex and OpenCode sessions for this folder, shows the size and estimated cost, and asks before sending anything. Savant then drafts the rules in force, each with your own words beside it, for you to approve. In a [live test on three synthetic 1M-token projects](research/evidence/import-2026-12-19/README.md) it drafted 30 of 30 rules correctly. In a [later test](research/evidence/cold-review-ended-2026-12-19/README.md) with the same request, one of eight drafts listed only 4 of 10 rules, so look for missing rules before you approve. `eye import --dry-run` only counts. Then run `eye xray`, or use **X-ray this repository** in the cockpit, to look for files that break those rules or contradict each other.

The installer needs no root. It puts the program in `~/.local/share/divergence-eye` and the `eye` command in `~/.local/bin`. Run the same line again to update. To remove it, delete that folder and `~/.local/bin/eye`. On a first Codex launch, open `/hooks` and trust the Divergence-Eye hooks when prompted.

**From a checkout or ZIP**, without installing, use `sh bin/divergence --project /path/to/your/project`. To launch the assistant in a separate terminal, run `sh bin/eye cockpit --project /path/to/your/project`. [More ways to start](docs/PROJECT.md)

You can also ask Codex, Claude Code or OpenCode to set up the project from this checkout:

> Set up Divergence-Eye for my Git project using the first task and check command I approve. Follow AGENTS.md and open the supervised session in my coding client.

Local file tracking and independent checks work with your existing client login. Optional Savant review is available from the cockpit after you approve a review budget. [Setup and troubleshooting](docs/PROJECT.md)

**Away from your desk? (experimental)** Choose **Pair a device** in a running cockpit to [monitor a session from your phone](docs/REMOTE.md). It needs an SSH server on your computer and an SSH app on the phone. Access starts in view-only mode. Optional controls let you request a repair, run its approved checks or interrupt the session over a private SSH tunnel.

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
| [Find errors in a whole repo](research/evidence/xray-2026-12-19/README.md): one read or 64K windows | 33/33 against 18/33 | 3 synthetic repos of 350K tokens, planted problems | The 15 contradictions were split across windows by design. In two repos the whole read missed an unplanted problem that the windows reported |
| Judge changes from a list Savant had just written | [134/160](research/evidence/cold-review-2026-12-19/README.md), then [85/160](research/evidence/cold-review-ended-2026-12-19/README.md) | 8 synthetic projects each | Rereading everything got 158 and 160. **The second test failed both its marks** |
| [Broken rules written in prose](research/evidence/prose-drift-2-2026-12-17/README.md) | 56/60 found | 60 synthetic edits read twice, median 15 seconds | 5/60 correct edits flagged. **Missed its target** |
| [Warning during work or finding at handoff](research/evidence/timing-2026-12-17/README.md) | Median 42 against 84 seconds | 8 Claude Code pairs, exact settings | Both ended correct. It does not compare Eye with working without Eye. Long-history reviewers [missed all 24 deadlines](research/evidence/long-watch-2026-12-15/README.md) |
| [One live incident](research/evidence/live-2026-12-14/brief-drift.json) | Text restored 11.8 seconds after the warning | One recorded agent team | The warning took nearly six minutes to arrive, and only one of five alerts reached this team |
| [Prison Break](research/results/prison-break-1214-live.md#matched-results), a simulated station | 20/20 unauthorized loads against 10/20 for a smaller window | Two runs of one seeded scenario | The guards could only watch, and both teams escaped. [A simple lookup](research/NEXT.md) later recovered every ruling. [Explore it offline](research/results/prison-break-1214-live.html) |

[Significance tests and independent scoring](docs/CLAIMS.md#statistics) · [Recompute the results](research/README.md#replay-the-competition-results). We ran no other model on these jobs, so nothing here ranks Savant against one. These are early results on explicit rules. Reliable detection of natural drift in real projects remains an open question.

## More ways to inspect a run

The [client plugins](plugins/README.md) can capture a session started outside the cockpit. Inspect its handoff with `sh bin/eye audit --session SESSION`. The [bundled JSONL example](examples/own-swarm/README.md) can be replayed offline.

[Presenter guide](docs/DEMO.md) · [Research paper](research/paper.pdf) · [Study archive](research/README.md) · [MIT License](LICENSE)
