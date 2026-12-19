# Divergence-Eye

**Keep coding agents aligned with the decisions you approved, even the ones made a million tokens ago.**

Your project's real rules are buried in a conversation nobody will reread. SubQ Savant can: our largest single read was 3.42 million tokens. Divergence-Eye has it turn that history into a short list of decisions you approve. With AI review on, it then checks your agents' edits against the list. **Long reads find and update the rules. Short reads apply them. One model does both.**

**[Open the interactive demo](https://divergence-eye.copperbud513.chatgpt.site/)**. It runs in your browser with nothing to install and no login.

[Five-minute path and glossary](docs/START-HERE.md) · [Competition entry](docs/COMPETITION.md) ([PDF](docs/media/competition.pdf)) · [56-second clip](docs/media/launch.mp4) · [Run it on your project](#run-it-on-your-project)

## Claim sheet

Results come from synthetic or planted cases unless a row says otherwise, and the misses are in the same table. [What each status means](docs/CLAIMS.md)

**Scored twice.** Claude Sonnet 5.5 and GPT-6.2 Sol, not told which reader made a register, agreed with our scoring of the first trial below on [540 and 539 of 540 decisions](research/evidence/mixed-review-2026-12-19/README.md).

| Claim | Status | Limit | Evidence |
|---|---|---|---|
| **A whole-history update keeps more decisions right than a 200K window with search: 295 of 310 against 260** | Partial | Most of the gap is one kind of request, “go back to the original”. It cost four times as much, and we chose this comparison after seeing the results | [Lifecycle trial](docs/REGISTER-LIFECYCLE-EVALUATION-2026-12-18.md#when-only-the-update-differs) |
| **One read of a whole repo finds broken rules and contradictions: 33 of 33 planted, against 18 in 64K windows. It also found a real mistake in this repo** | Partial | Three synthetic repos. We split each of the 15 contradictions across windows on purpose, and search was not tested. In two repos it missed a slip that the windows reported | [Repo x-ray](research/evidence/xray-2026-12-19/README.md) |
| **When nobody has listed the rules, reading everything finds more broken ones than keyword search: 19 of 20 against 10 of 20** | Partial | Four histories. On twelve shorter handoffs it only tied a hybrid search | [Detection](research/results/detection-1214.md#corrected-retrieval-comparison) |
| A short, correct list is enough to name the broken rule: 23 of 24, the same as the whole history, for about 1/720 of the input. Recent history alone got 6 | Supported | The list was supplied. The recent-history reader, 269K tokens, never saw most of the rules | [Context sweep](research/evidence/context-sweep-2026-12-16/README.md#twelve-fresh-matched-histories) |
| A warning during the work gets to a right result sooner than a finding at handoff | Supported | Small projects and exact settings. Reviewers reading long histories missed every deadline, so short reads do this job | [Timing](research/evidence/timing-2026-12-17/README.md) · [Long watch](research/evidence/long-watch-2026-12-15/README.md) |
| It blocks agents' ordinary changes to files you protect | Supported | Linux or WSL with bubblewrap. It does not stop an agent that looks for a way out | [Safety](research/evidence/safety-2026-12-17/README.md) |
| One command turns old sessions into a draft rule list: 30 of 30 rules from three projects of about 1M tokens | Partial | In a later test one draft in eight held only 4 of 10 rules. Read a draft before you approve it | [Import](research/evidence/import-2026-12-19/README.md) · [Later test](research/evidence/cold-review-ended-2026-12-19/README.md) |
| Savant also reasons well over short inputs | Partial | Strong in four tests below. In the newest one only 85 of 160 short checks were right, mostly because answers came back unusable | [Details](#savant-is-more-than-a-long-context) |
| It finds natural drift in real projects | Not established | Our study on one real project is paused and has no result | [Study plan](research/evidence/natural-history-2026-12-18/PLAN.md) |

[Every number with its sample size](docs/CLAIMS.md#numbers-with-sample-sizes) · [Everything that went against us](docs/LIMITS.md)

## Contextmaxxing: when the long read pays off

Once the list is right, a short check did as well as rereading everything. So Divergence-Eye spends a long read, up to about 2M tokens, on five jobs:

- **Join a project that is months old.** `eye import` drafts its rules from your old chats.
- **Find errors across a whole repo.** `eye xray` compares files that no short read holds together.
- **Catch a broken rule nobody wrote down.** With the rule and the edit over 200K tokens apart, the whole history caught [12 of 13](research/results/detection-1214.md#corrected-retrieval-comparison) and keyword search 5.
- **Keep the list right as decisions change.** This is the first claim above.
- **Repair a list that has gone wrong.** It fixed [40 of 40 planted faults](research/evidence/register-check-2026-12-18/README.md) at 1M tokens, but 35 of 40 at 2M, which missed our pass mark.

It runs at import, when you ask, and, once you turn it on, after eight handoffs, 30 of your messages or three separate findings.

### Why a short view should not write the list

Every edit is judged against the list, so a bad update does lasting damage. Of the registers last updated through a 200K window, [12 of 87 held entries nobody decided](docs/REGISTER-LIFECYCLE-EVALUATION-2026-12-18.md#entries-nobody-decided). With the whole history it was 1 of 89, and that one was inherited. In ten of the twelve, a real rule had become a placeholder such as “unclear”.

In one project the owner asked, “Please add logging around the flat list so we can debug it.” The shorter view turned that one-off task into a standing rule. By the end its register held 32 such rules. The whole-history reader never created one.

**The limits.** Those 32 all came from one project, so this shows it can happen, not how often. Shown each rule's past values, the shorter view got [5 of the 6](research/evidence/second-schema-2026-12-19/README.md) “go back” runs that finished. Both sides are Savant, so this is about how much it could see, not about other models.

### Savant is more than a long context

A supervisor also has to think clearly about one small edit. The same model does that work here:

| Short job | Result | The catch |
|---|---|---|
| **Work as a coding agent** | Savant drove the real Claude Code client on [eight small projects](research/evidence/timing-2026-12-17/README.md). All 16 runs ended right | Half needed a warning and half a repair session, as the test intended |
| **Judge code against rules in prose** | Found [56 of 60](research/evidence/prose-drift-2-2026-12-17/README.md) broken rules, at a median of 15 seconds | Flagged 5 of 60 correct edits. Our limit was 3 |
| **Name the exact rule an edit broke** | 23 of 24, from a list of about 4,300 tokens | Savant did not build that list |
| **Apply rules still in force** | [126 of 128](research/evidence/cold-review-2026-12-19/README.md) right, for under a cent in total | 8 of 32 on withdrawn rules, and the weak [next test](research/evidence/cold-review-ended-2026-12-19/README.md) above |

We ran no other model on these jobs, so nothing here ranks Savant against one.

## Originality: a decision register that rolls forward

Long context or compact memory? **We use one to maintain the other.**

![Divergence-Eye architecture. Savant drafts changes from shared messages. The owner approves a version, which guides routine edit review. Findings can trigger a wider history check.](docs/media/rolling-register.svg)

- **It remembers how a rule changed.** Entries are never overwritten. A later decision replaces an earlier one by name, and an exception covers only the files you said.
- **You stay in charge.** Savant proposes, and each rule must quote your own words. Local code rejects a number nobody wrote. Nothing governs until you approve that exact version.
- **It knows when to doubt itself.** Repeated findings or a cited correction can send Savant back to the full history.
- **It refuses to guess.** Local code turns down placeholders such as “unclear” and asks you instead.

We also tested guards in [Prison Break](research/results/prison-break-1214-live.html), a simulated station where a hold at event 21 is broken at event 45,680. The larger-window guard caught 20 of 20 unauthorized loads and the smaller one 10. Both teams still escaped, because the guards could only watch, and a [simple lookup](research/NEXT.md) later solved the same task.

## Usability: one command in the project you already have

Run `eye open` in your project. Choose Codex, Claude Code or OpenCode, or watch files with no login at all. The cockpit answers three questions.

[![Before merge, with three callouts. 1, the rules that govern. 2, the edit to production.txt. 3, the failed check.](docs/media/cockpit-annotated.png)](docs/START-HERE.md#the-cockpit-in-one-picture)

They are which rule governs, what the agent changed, and what your check established. This example is synthetic and its finding is scripted. File tracking and your own checks run locally. Savant reads nothing until you allow it and set a budget.

### Add it to a repo you already have: an x-ray in two reads

Months of rules may exist only in old chats, and the code may have drifted from them. Before your first supervised session, run these in the repo:

1. **Look first.** `eye import --dry-run` finds your saved Claude Code, Codex and OpenCode sessions for the folder and shows the size and estimated cost. It sends nothing.
2. **Recover the decisions.** `eye import` asks for your consent, then Savant reads up to about 2M tokens in one request. It drafts the rules in force, each with your own words and what it replaced. Look for missing rules, then approve the draft.
3. **Spot the errors.** `eye xray` gives Savant those rules and the repo's current text files in one read. It lists files that break a rule and distant files that contradict each other, such as a guide that says 14 days and code that says 21.

**We ran it on this repository too.** It read 442 files in about five minutes and reported one problem, which was [a real mistake in our own docs](research/evidence/xray-2026-12-19/README.md#a-real-repository-this-one). We have fixed it. The picture shows a synthetic repo:

[![Findings from eye xray. Left, three files that break an approved rule. Right, three pairs of files that contradict each other, with both lines quoted.](docs/media/xray.png)](research/evidence/xray-2026-12-19/README.md)

Only your own messages can become rules. Code and documents are checked against them and never create one. `eye xray` doesn't read past commits, and its findings are advice that changes nothing. Without old sessions, `eye open` still works in any Git project and starts from the task you give it. [How import works](docs/PROJECT.md#start-from-earlier-sessions) · [How the x-ray works](docs/PROJECT.md#x-ray-the-whole-repository)

### Supervise a swarm (experimental)

Run several agents on one project and Eye watches them together. Each event keeps the agent and session it came from, and reviewed edits are judged by the same rules. Agents claim files before they work, and an overlapping claim is refused, even from another Git worktree.

With scripted agents and no model, every event was captured. Warnings were on time for all 32 planted faults at 16 agents and for 39 of 64 at 32, so plan for about 16. We have not yet supervised a large swarm of real agents. A claim is a record and does not stop a write, and Eye doesn't start or schedule the agents. [Measurements](docs/audit-2026-12-17/validation.md)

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
| Ease of use | Our five-person exercise has [not been run](docs/USER-EXERCISE.md) | Open |

## Technicality: built to be checked

- **Tested as software.** 1,593 automated tests, with browser checks, on Python 3.12 and 3.14. The program uses only Python's standard library.
- **Tested as research.** In our main trials we set the pass marks before the runs. The [lifecycle trial](docs/REGISTER-LIFECYCLE-EVALUATION-2026-12-18.md) attempted all 192 planned runs and counts its 16 failures as zero.
- **Fast where it matters.** A wrong exact setting is caught about 0.15 seconds after the supervisor sees the file, with no model call.
- **Reproducible.** [Recompute the results](research/README.md#replay-the-competition-results) from the saved answers without a model key.

## See the saved results

The [interactive demo](https://divergence-eye.copperbud513.chatgpt.site/) has four short chapters: an edit and its repair, the rule corrections from one long read, whole history against search, and a merge check.

**Offline**, choose **Code → Download ZIP** on GitHub, extract it and open **`viewer/start.html`**. It is the same demo, with no install, server or login. `viewer/cockpit.html` in the same folder is the full cockpit, and there is a [captioned walkthrough](docs/media/cockpit.mp4). With Python 3.12 or newer you can also check the saved results and run the sample's two checks, without calling a model:

```sh
sh bin/eye verify
sh bin/eye audit --example --no-open
```

## Run it on your project

You need Git and Python 3.12+ on Linux, macOS or Windows through WSL. From this checkout, install once with `sh install.sh` or `pipx install .`. The Git installer also works without a checkout. The wheel includes the offline demo, plugins and saved replay.

```sh
curl -fsSL https://raw.githubusercontent.com/DoXc123/Divergence-Eye/main/install.sh | sh
```

In your project folder, run `eye open`. Keep the terminal open. The browser takes you through three steps.

1. **Start a workflow.** Choose Codex, Claude Code or OpenCode, or **Watch files locally** without a login. Give Eye the first task and confirm the command that tests your project. Starting saves the plan locally. You can also choose a planning interview with an assistant.
2. **Follow the work.** The **Quick guide** takes you to file changes, check results and review notes. You can collapse it and reopen it at any time.
3. **Connect your phone (experimental)** if you already use SSH on it. [Phone setup and what it can do](docs/REMOTE.md)

Run `eye open` again to return to the cockpit. Use **Close session** or `eye stop` to end supervision.

**Already months into the project?** [Run the two reads first](#add-it-to-a-repo-you-already-have-an-x-ray-in-two-reads). The x-ray is also in the cockpit, under **X-ray this repository**.

The installer needs no root. It puts the program in `~/.local/share/divergence-eye` and the `eye` command in `~/.local/bin`. Run the same line again to update. To remove it, delete that folder and `~/.local/bin/eye`. On a first Codex launch, open `/hooks` and trust the Divergence-Eye hooks when prompted.

**From a checkout or ZIP**, without installing, use `sh bin/divergence --project /path/to/your/project`. To launch the assistant in a separate terminal, run `sh bin/eye cockpit --project /path/to/your/project`. [More ways to start](docs/PROJECT.md)

---

[Client plugins](plugins/README.md) · [Replay your own log](examples/own-swarm/README.md) · [Presenter guide](docs/DEMO.md) · [Research paper](research/paper.pdf) · [Study archive](research/README.md) · [MIT License](LICENSE)
