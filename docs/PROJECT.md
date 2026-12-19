# Supervise a local project

## Install once

Use Git and Python 3.12+ on Linux, macOS or Windows through WSL. From a checkout run `sh install.sh` or `pipx install .`. To install the Git version without a checkout, run the line below. Run it again to update.

```sh
curl -fsSL https://raw.githubusercontent.com/DoXc123/Divergence-Eye/main/install.sh | sh
```

If the installer prints a PATH command, run it once in the same shell. The installer reads `EYE_HOME` (program folder), `EYE_BIN` (command folder), `EYE_SOURCE` (Git URL or path) and `EYE_REF` (branch), and uses `DIVERGENCE_EYE_PYTHON` if you set it.

## Open the cockpit

```sh
eye open
```

Run this in your project or any folder inside it. From a checkout or ZIP without installing, use `sh bin/eye open --project /path/to/project`. Keep the terminal open. If a browser does not open, use the private URL it prints. From your home directory you can choose the folder in the browser. Outside Git, confirm initialization before starting.

1. **Choose a workflow.** Sign in to a supported assistant and select it, or use **Watch files locally** to observe edits without a login, automatic handoffs or AI review. If Eye finds no installed assistant, it selects local monitoring.
2. **Set your first task.** Use a folder with source, documentation or tests. Enter a goal and review the suggested check or enter your own. Starting approves the task and check locally. Setup does not run the check or contact a model. For a longer planning conversation with a service, choose **Use the planning interview instead**.
3. **Start the session.** With an assistant, return to the terminal where you ran `eye open`. On first use of Codex, open `/hooks` to review and trust the Divergence-Eye hooks. For local monitoring, save an edit and open **Changes**. To verify the starter task yourself, run `eye mission --root . check first-assignment` from the project root in another terminal.
4. **Pair a phone if you want (experimental).** Open **Quick guide** and choose **Pair my phone**. Use an SSH app with access to this computer to forward the port shown. Scan the address QR after connecting, then create and enter a pairing code. Start with **View only**. Never share the desktop URL. [Detailed pairing instructions](REMOTE.md)

Close the guide whenever you like. Reopen it from the same page. **Close session** ends supervision and leaves the guided cockpit open. Press Ctrl-C in the launcher terminal to close the cockpit. Running `eye open` again opens your existing cockpit or offers the saved plan for another session.

### Other ways to launch

- `eye open --no-browser` prints the URL for you to open. Use `--project PATH` or `--client NAME` to preselect a project or assistant.
- `eye open --no-cockpit` keeps setup in the terminal. Passing a first `--goal TASK` with `--check COMMAND`, `--interview` or `--no-client` also uses the direct terminal launch path. With `--no-client`, saved remote review settings stay off for this launch.
- `eye cockpit` opens the board with a folder picker and launches the assistant in a separate coding window. Use `sh bin/eye cockpit` from an extracted ZIP.

The cockpit shows what has passed its checks, what can be checked next, and what is waiting. The timeline groups project changes, review notes, and verification. **Runs** shows queued, running, and finished reviews and checks. On Windows through WSL, **Show coding window** selects the project's Windows Terminal tab.

Turn on **AI review with Savant** and click **Save settings** in a running session. By default, SubQ can read eligible source, documentation, and test files listed in the approved plan, along with the plan itself. A positive review budget is required. **Advanced settings** lets you change how files are selected, opt into conversation excerpts, or approve a budget. A budget change creates a new plan version and reopens its verification. Closing the browser tab leaves the terminal session running. Exit the coding assistant to end supervision.

The cockpit listens on a private loopback URL printed by the launcher. For `eye cockpit`, pass `--no-open` to copy the URL yourself or `--project ~/projects/my-app` to preselect a workspace. On a headless machine, start in an existing shell using the command below. **Copy terminal command** in **Advanced settings** prepares a command with the current settings for a shell on the same host. To choose another graphical terminal, pass its executable and command option with `--terminal 'alacritty -e'`.

For a terminal-only setup on a project without an approved plan, provide its first task and verification command:

```sh
sh bin/eye setup --project ~/projects/my-app --goal 'Add exports to the report page' --check 'npm test'
sh bin/eye start --project ~/projects/my-app --client claude-code --begin
```

Replace the example goal and command with your own. The setup command saves the plan and leaves its check for you to run independently or enable at handoff. For an existing approved plan, run only the second command. One launcher can supervise one local workspace at a time. [Install it](#supervise-a-local-project), or add the checkout's `bin` directory to your PATH, to run `eye` from other directories.

If the browser cannot connect, keep the terminal running where you started `eye cockpit` and reopen the printed URL in a browser on the same host. If the launcher cannot open a coding window, use **Copy terminal command** under **Advanced settings**. If the launcher reports an existing session, use that project's coding window or exit it before launching another.

If you choose the interview, it asks follow-up questions, drafts milestones, and critiques the draft in a fresh conversation. From the CLI, planning defaults to Subquadratic Savant, using `SUBQ_API_KEY` or `~/.config/subq/key`. Use `--planning-client codex` to plan with your existing Codex login. `--model` chooses the model for the planning workflow. `--planner-model` overrides drafting and revisions, and `--critic-model` overrides the independent review.

```sh
./bin/eye start --project ~/projects/my-app --client codex --measure \
  --planning-client codex --model gpt-6.2-sol
```

After you opt in, your interview answers are sent to the selected planning service. Saved answers and completed planning stages carry over when you resume. Type `/quit` to continue the interview later or `/draft` to draft from the answers so far.

Planning requests retry once if Savant times out or the stream ends early. If Savant reaches its output limit, the retry uses a larger allowance. Rerun the same `eye start` command after a failed retry to continue from your saved answers and planning progress.

Review the plan and its listed verification commands before approving it. You can also use `--plan /path/to/proposal.json` to import a [Mission plan](MISSION.md). For a scripted start pass its exact hash with `--approve HASH`. The same launch command resumes the approved plan on subsequent visits. Use [Mission inspection and approval](MISSION.md#review-a-plan-with-versioned-requirements) for revisions.

## Work with the coding client

Claude Code starts with the local plugin. With `--client codex`, the launcher installs the local Codex plugin if needed. Open `/hooks` in Codex and review and trust its hooks before starting an assignment. With `--client opencode`, the launcher writes the capture plugin to the project's `.opencode/plugins` folder and keeps it out of Git. The launcher prints the first action to send to the client. On an already configured client, `--begin` sends it for you.

Open the printed `file:` URL for the private monitor. It shows the current revision, milestone state, recent file changes, and cited findings. Use `eye status --project ~/projects/my-app --follow` for JSON updates. `--monitor-only` leaves client launch to you and prints the same monitor. For manual hook setup, use the environment shown in the [plugin guide](../plugins/README.md), setting `DIVERGENCE_EYE_STATE` to your project's `.eye/watch.sqlite`.

The supervisor observes the Git index and working-tree files, including untracked files that Git does not ignore. Use `--protect path/to/file` or `--protect dir/` for files that must not change. On Linux and WSL with [bubblewrap](https://github.com/containers/bubblewrap) installed, the launcher starts the agent with those paths read-only, so shell commands cannot change them either. `sudo` does not work inside such a session. Edit a protected file yourself before you start, because replacing it during the session drops its lock. A path you add in the cockpit during a session is locked from the next start. In Claude Code, a refused file tool also gets the reason. Without bubblewrap the launcher says so, and a change made by a shell command gives a local notice instead. [What the lock does not stop](../research/evidence/safety-2026-12-17/README.md#what-gets-through). Hook references show observed client activity on a changed path. Edits made in a separate terminal still appear in the monitor. A snapshot with no recent heartbeat shows `Stale`. The status command also checks whether the launcher still holds the supervisor lock.

One supervisor runs at a time. `eye stop` closes the active session like Ctrl+C, waiting for it to exit and escalating only if it does not. Pass `--project` to refuse when a different project is active. The cockpit's **Close session** button runs the same stop for the project it shows.

A milestone can use existing Python `checks` or explicit `commands` approved in the plan. Each command has an `argv` array and exact project-relative `inputs`:

```json
{
  "checks": [],
  "commands": [
    {
      "argv": ["npm", "test"],
      "inputs": ["package.json", "package-lock.json", "src/export.js", "test/export.test.js"]
    }
  ]
}
```

The check runs in the project folder. List code, tests, and configuration that affect its result. The monitor shows the last receipt's declared inputs and prerequisite milestones. By default, milestones with explicit commands also become stale after changes anywhere in the Git-visible work tree or index. With `policy.workspace_check` set to false, other changes are still monitored but only declared inputs and prerequisites affect that receipt within the same revision. Declare ignored configuration files individually when they affect verification. External services and the process environment remain outside the fingerprint.

Run `eye mission --root ~/projects/my-app check MILESTONE` when you want independent verification. Add `--auto-check` to run eligible approved checks after a captured handoff with observed changes. The supervisor saves each handoff job before starting it. A check already running can finish after the client exits. `eye status` can read that result, and the next launch imports it into the monitor. Relaunch with `--auto-check` to resume pending or interrupted jobs for the approved revision. Check output goes to `.eye/checks.log`. Use auto-check on projects whose commands and source you trust to execute locally.

## Review with Savant

Add a review allowance before approving a new plan with `--review-budget-usd 1`. Existing projects can approve a revised plan with a positive `policy.review_microusd`. Review funding can be approved before acceptance tests exist. Plans that already pin acceptance tests preserve those pins when you change the allowance. To enable review for a run:

```sh
./bin/eye start --project ~/projects/my-app --client claude-code \
  --remote-review --share src/ --share test/
```

This authorizes sending the approved plan and scoped repository evidence to SubQ. Repeat `--share` for each exact file or directory prefix. A quoted `--share '*'` covers the project. Known sensitive paths and symlinks are excluded, and text redaction is best effort. Use a scope you are comfortable sharing. A saved session record is sent only when every project path it names is in scope. Audit jobs list what was withheld and why. Reviews reserve estimated spend against the approved allowance and settle against reported usage. The monitor reports pending, unavailable, and stale reviews. Reviews use high reasoning. Choose another level with `--review-reasoning low` or `medium`. Planning and live rule preparation stay on low.

The reviewer starts with changed paths and can search and read related files in scope. Coverage records whether each path supplied a content excerpt, supplied change metadata alone, was skipped, or is pending. Excerpts are bounded. Changes observed during local monitoring or outside the current share scope stay available for a later scoped review. Run `eye review --project ~/projects/my-app` for a deeper review or to revisit paths that previously supplied metadata only.

Enable **Include related conversations** in Advanced settings or pass `--review-history` with `--remote-review` to add conversation evidence. Savant receives excerpts of human prompts and agent handbacks from captured sessions linked to the files in the review batch. Automatic reviews retrieve relevant earlier turns and their neighbors alongside the latest turns. **Review recent work** uses broader chronological context and can revisit recently reviewed paths. Conversation evidence is capped at 120 excerpts and 64 KB per review. Review file paths govern file sharing, and the conversation switch grants separate permission to share those excerpts. The approved plan governs what counts as drift. Findings can cite exact conversation excerpts alongside the code, and the review job records the journal watermark and candidate fingerprint.

Findings cite the approved obligation and an observed excerpt. A changed plan or changed evidence makes the finding stale. Use **Dismiss** on an active finding to acknowledge it without a new review. The supervisor saves review jobs at captured handoffs and can retry interrupted work when relaunched with remote review enabled. A request without reported usage keeps its full reservation. Run `eye mission --root ~/projects/my-app review-reservations` to inspect those charges. When provider billing confirms the charge, record it with `eye mission --root ~/projects/my-app reconcile-review NUMBER --microusd AMOUNT --note REFERENCE`.

With `--steer`, an eligible Claude Code parent tool hook can receive a same-turn advisory linked to a completed edit. A ready advisory can also interrupt the first stop to give Claude one correction turn before the handoff. The handoff records the later stop. For OpenCode, the plugin sends the advisory into the running turn. The private monitor provides findings for every client and for edits without a matching hook.

Switch on **Check edits during the session** in Advanced settings, or add `--live-review` to a launch with `--remote-review --review-history --share PATH`, to try the two-stage review. It is off by default and is set when the session starts. This also shares a redacted chronological window of the project's captured prompts and handbacks with Savant before an edit is available. Savant precomputes rules with citations. An approved obligation written exactly as `Set "field": value.` is checked locally from the first edit, without waiting for Savant, when the plan names one JSON file. It warns once the work changes that field to another value. If you have mentioned the field or either value in a prompt, Savant reads the rule instead. A completed edit triggers that local check or a small Snap request with the relevant rules, recent instructions, and candidate excerpts. Results that miss the two-second window stay out of live delivery. `no usable rules` means nothing could be checked live for that file. The deeper review still covers unresolved edits and shell writes.

### Check the register against earlier decisions

**Check the register against the whole conversation** is off by default. Enable it at launch in Advanced settings or pass `--big-check` with `--remote-review --review-history --share PATH`. It uses the approved review budget. The cockpit shows an estimate for a single request. A truncated answer or unsupported correction can require another request.

Savant compares the current register and any pending draft with eligible, redacted owner messages and main-agent replies. Sharing rules and length limits can withhold messages. Long replies are shortened and older replies may be omitted to fit about two million estimated conversation tokens. If eligible owner messages alone exceed that limit, the check stops before sending. Use the [rolling build](#build-the-decision-register) to read new messages in smaller parts.

The supervisor schedules a check after eight handoffs or 30 new owner messages, or on the review evidence described below. You can also press **Check register against everything** or run `eye review --register`. If a check fails, automatic register checks pause for that plan revision. A successful manual retry or a new approved plan resumes them. Routine reviews continue independently.

Inspect the cited changes under **Amendment proposals**. Until you approve the exact proposal, the current plan remains in force. [Register check trial](../research/evidence/register-check-2026-12-18/README.md)

### Reading the drift graph

With whole-record checks enabled, **What is live** plots distinct Savant findings against a flat zero baseline. Each step represents new findings from a completed routine review. Rewording the same rule, path and quoted evidence adds no step. Stale reviews, local checks and Snap alerts stay out of this count. At three findings, the cockpit groups the evidence by rule and file before starting a whole-record check. The previous report stays available after completion. Reviews received during the check count toward the next one.

**Correction from User** counts cited owner messages separately. When an opted-in routine review flags a new decision in a shared conversation excerpt, Savant takes a focused second look at the approved register, affected areas, downstream milestones and linked success criteria. The cockpit shows the owner's words, the approved goal and the possible consequences. An unclear request prompts a question. A deviation also shows a possible amendment and starts a whole-record check. Only the resulting frozen proposal can change the register, after you approve it. A suggestion alone has no authority. The additional review uses the existing review allowance. Messages outside the selected excerpts may wait until a whole-record check.

The local drift score explains possible changes from wording, disputed warnings and open questions. It is advisory by default. In the [offline replay](../research/evidence/drift-trigger-2026-12-18/README.md), adding the wording score to the count triggers exceeded the target check rate.

**What is live.** When a session is running, the cockpit's first panel and the terminal at launch list each supervised function as on or off: drift, rule breaking, errors, misalignment, the register with its whole-record check, and the review budget. Anything off says why.

With `--steer`, Claude receives the expected behavior, observed excerpt, and cited source IDs in the hook response. The monitor records live review status at handoff, and `eye mission check` reports the latest status of checked inputs alongside the independent check result. A correction changes the candidate and requires fresh verification. [Live review architecture and evaluation](../research/LIVE-DELIVERY-ARCHITECTURE.md)

In **Work handed back**, look for the plan revision, review and check states, and any advisory delivered before the recorded handoff. A queued review with Savant disabled is waiting for activation. A completed review can arrive after the handoff. [Context comparison pilot](../research/evidence/project-context-2026-12-15/README.md)

## Start from earlier sessions

Supervision normally learns decisions from messages captured while it runs. `eye import` starts from the Claude Code, Codex and OpenCode sessions you already have:

```sh
eye import --project ~/projects/my-app --dry-run   # counts messages and estimates the cost, sends nothing
eye import --project ~/projects/my-app
```

It reads the sessions that each client saved for this folder and the folders inside it: Claude Code under `~/.claude/projects`, Codex under `~/.codex/sessions`, and OpenCode in `~/.local/share/opencode/opencode.db`. `--from codex` reads one client only and can be repeated. `--sessions FOLDER` reads Claude Code or Codex `.jsonl` files from another place. Only what you typed counts as yours. Tool results, hook text, summaries, notifications and subagent messages are left out, and so are Codex side chats and scripted `codex exec` runs. Worktrees outside this folder are not read. For a multiple-choice question, your answer counts as yours and the question as the agent's.

After you agree, it copies those messages into the project's `.eye/watch.sqlite` and Savant reads them in one request of up to about two million tokens. If they don't fit, older agent replies are left out first. Known secret formats are redacted, which can miss some, so check that nothing private is in there. Messages that name a sensitive file, or a file outside `--share` when you set it, are not sent, and your messages over 12,000 characters are dropped; both are counted. Long agent replies are shortened to 2,000 characters instead. An empty answer is asked for once more.

The result is a draft. Each rule appears with your words and what it replaced, and nothing governs until you approve it. Run the import before the first supervised session, because messages must stay in order.

The Codex and OpenCode readers follow the formats those clients used in December 2026. A session file that can't be read is named and left out.

The first run may approve a review allowance of $2 for the project. Set another with `--budget-usd`. Use `--yes` only in scripts: it skips the question about sending, not the approval of the rules.

## X-ray the whole repository

`eye xray` gives Savant the approved rules and every text file that Git sees, in one request of up to about two million tokens:

```sh
eye xray --project ~/projects/my-app --dry-run   # counts files and estimates the cost, sends nothing
eye xray --project ~/projects/my-app
```

It looks for two things: a file that breaks an approved rule, and two files that cannot both be right, such as a documented default that the code doesn't use. Each finding has to quote the files. Eye drops a finding when the quote isn't there or the rule doesn't apply to that file. A second request then challenges what is left. The findings are printed and saved in `.eye/xray.json`. Reading 442 files of this repository took about five minutes.

The cockpit has the same read under **X-ray this repository**. It counts the files and shows the cost first, and sends them only after you choose **Send files and start**.

Findings are advice. They change no file, rule or check, and the read can miss problems. It sees the current files, not past commits. Without approved rules it only looks for contradictions, and it needs no plan. Then your consent covers one read of up to $2.

It leaves out files whose path looks private, binary files, files over 64 KB and, in a very large repository, files that no longer fit. All are counted. Known secret formats are redacted, which can miss some, so check that nothing private is in there. Use `--share src/` to read less. Like an import, it may approve a review allowance of $2 for the project.

## Build the decision register

The register holds the decisions that govern the project now, with the history behind each one. Draft new entries from what you told the coding client:

```sh
eye mission --root ~/projects/my-app register --build --share src/ --share settings/
```

This sends your captured prompts and the main agent's replies to SubQ. Messages that name a path outside `--share` are withheld and counted. Reading uses the plan's review allowance and runs in small parts, so it can take several minutes.

Savant suggests the decisions. Local code checks that each one quotes a message of yours and contains no number or quoted name that nobody wrote, then assigns its ID and works out which entries it replaces. Agent statements are context and never become rules. Anything that fails the checks, or that your messages leave open, is listed as a question instead.

The result is a frozen plan proposal. Read every entry with its quote, then approve it in the cockpit or with the printed command. Nothing changes before that. A later build reads only new messages and carries an unanswered draft forward. The first register also takes over the plan's constraints.

Approved entries written as `Set "field": value.` and scoped to a JSON file are checked locally during live review.

## Accept or repair a handoff

**Accept** needs a running monitor that has seen the current files, plan and session events. Every changed path needs a content review, and no handoff review may be waiting. A project without Savant review has no content reviews, so accepting changed files there takes an override with a reason. The record keeps the open items.

**Resolve** on a repair needs a check that passed on the files as they are now, with the cited finding gone. A rule the owner withdrew closes without a check. A missing or conflicting rule has to be settled first. If the files change after a repair closes, it shows `recheck-needed`.

Overlapping joint work completes only after every other member has reviewed that exact assignment. Each session hands off its own edits. A change nobody claimed goes to the only open session, or stays unassigned while several are open.

The working state keeps the last 200 handoffs. Older ones move to `.eye/supervision-archive.jsonl`.

## Collect measurements

Local measurement defaults to on for `eye open` and off for `eye start`. Enable it at launch with `--measure` or toggle it while a session is running:

```sh
eye measure on --project ~/projects/my-app
eye measure status --project ~/projects/my-app
eye measure off --project ~/projects/my-app
```

Each line in `.eye/measurements.jsonl` is a timestamped JSON record. Records cover interview and planning counts, observed changes, hook coverage and gaps, review latency and outcomes, token usage, estimated cost, handoffs, and automatic verification. The toggle persists per project and takes effect on the next record. Existing measurements stay available after turning it off. `eye status` exposes recent handoffs with their approved revision, path coverage at handoff, check and review job IDs, and recorded warnings delivered before the handoff. The launcher adds `.eye/` to Git's local exclude list because the directory also holds private plans, interview answers, hook journals, and review evidence. [Native pilot reports](PROJECT-PILOTS-2026-12-15.md)
