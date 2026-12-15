# Supervise a local project

Use Python 3.12+, Git, and Claude Code or Codex on Linux, macOS, or Windows through WSL. From the checkout or extracted ZIP, open the process board. Use `sh bin/eye cockpit` if your ZIP extractor dropped the executable bit.

```sh
./bin/eye cockpit
```

Enter an existing Git workspace or an empty folder to initialize. Select your coding client and planning provider. The board defaults to Codex for planning when it finds Codex and no Savant key. Click **Open terminal**, complete the interview and plan approval, then use Codex or Claude Code there as usual. On Codex, review the Divergence-Eye hooks in `/hooks` before starting work. The cockpit shows the active plan, hook activity, changes, findings, review coverage, and verification jobs.

Use **Apply live settings** to change measurements, protected paths, automatic verification, and Savant review scope. Review starts after you opt in, set the scope, and approve a positive allowance in USD. The first approval happens in the terminal for a new plan. For an existing plan, **Approve** beside the allowance activates a new revision with that amount. This reopens verification under the new revision. A cockpit can queue the allowance for the next launch while an older supervisor is running. Closing the browser tab leaves your terminal session running. Exit the coding client to end supervision.

The cockpit listens on a private loopback URL printed by the launcher. Pass `--no-open` to copy the URL yourself or `--project ~/projects/my-app` to preselect a workspace. On a headless machine, start in an existing shell using the command below. With a browser open, **Run in your terminal** prepares a command with the current settings for a shell on the same host. To choose another graphical terminal, pass its executable and command option with `--terminal 'alacritty -e'`. The cockpit reports launch failures and the terminal keeps startup errors visible.

For a terminal-only launch, run:

```sh
./bin/eye start --project ~/projects/my-app --client claude-code
```

Use the root of an existing Git working tree or a new, empty folder, which the launcher initializes. One launcher can supervise one local workspace at a time. Add the checkout's `bin` directory to your PATH to run `eye` from other directories.

First launch offers an interview. It asks follow-up questions, then an architect drafts the milestone plan and an independent reviewer critiques it in a fresh conversation. From the CLI, planning defaults to Subquadratic Savant, using `SUBQ_API_KEY` or `~/.config/subq/key`. Use `--planning-client codex` to plan with your existing Codex login. `--model` chooses the model for the planning workflow. `--planner-model` overrides drafting and revisions, and `--critic-model` overrides the independent review.

```sh
./bin/eye start --project ~/projects/my-app --client codex --measure \
  --planning-client codex --model gpt-6.2-sol
```

After you opt in, your interview answers are sent to the selected planning service. Saved answers and completed planning stages carry over when you resume. Type `/quit` to continue the interview later or `/draft` to draft from the answers so far.

Planning requests retry once if Savant times out or the stream ends early. If Savant reaches its output limit, the retry uses a larger allowance. Rerun the same `eye start` command after a failed retry to continue from your saved answers and planning progress.

Review the plan and its listed verification commands before approving it. You can also use `--plan /path/to/proposal.json` to import a [Mission plan](MISSION.md). For a scripted start pass its exact hash with `--approve HASH`. The same launch command resumes the approved plan on subsequent visits. Use [Mission inspection and approval](MISSION.md#review-a-plan-with-versioned-requirements) for revisions.

## Work with the coding client

Claude Code starts with the local plugin. With `--client codex`, the launcher installs the local Codex plugin if needed. Open `/hooks` in Codex and review and trust its hooks before starting an assignment. The launcher prints the first action to send to the client. On an already configured client, `--begin` sends it for you.

Open the printed `file:` URL for the private monitor. It shows the current revision, milestone state, recent file changes, and cited findings. Use `eye status --project ~/projects/my-app --follow` for JSON updates. `--monitor-only` leaves client launch to you and prints the same monitor. For manual hook setup, use the environment shown in the [plugin guide](../plugins/README.md), setting `DIVERGENCE_EYE_STATE` to your project's `.eye/watch.sqlite`.

The supervisor observes the Git index and working-tree files, including untracked files that Git does not ignore. Use `--protect path/to/file` or `--protect dir/` for immediate local notices. Hook references show observed client activity on a changed path. Edits made in a separate terminal still appear in the monitor. A snapshot with no recent heartbeat shows `Stale`. The status command also checks whether the launcher still holds the supervisor lock.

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

The check runs in the project folder. List code, tests, and configuration that affect its result. The monitor shows the last receipt's declared inputs and prerequisite milestones. For milestones with explicit commands, changes anywhere in the Git-visible work tree or index also make the receipt stale. Declare ignored configuration files individually when they affect verification. External services and the process environment remain outside the fingerprint.

Run `eye mission --root ~/projects/my-app check MILESTONE` when you want independent verification. Add `--auto-check` to run eligible approved checks after a captured handoff with observed changes. The supervisor saves each handoff job before starting it. A check already running can finish after the client exits. `eye status` can read that result, and the next launch imports it into the monitor. Relaunch with `--auto-check` to resume pending or interrupted jobs for the approved revision. Check output goes to `.eye/checks.log`. Use auto-check on projects whose commands and source you trust to execute locally.

## Review with Savant

Add a review allowance before approving a new plan with `--review-budget-usd 1`. Existing projects can approve a revised plan with a positive `policy.review_microusd`. Review funding can be approved before acceptance tests exist. Plans that already pin acceptance tests preserve those pins when you change the allowance. To enable review for a run:

```sh
./bin/eye start --project ~/projects/my-app --client claude-code \
  --remote-review --share src/ --share test/
```

This authorizes sending the approved plan and scoped repository evidence to SubQ. Repeat `--share` for each exact file or directory prefix. A quoted `--share '*'` covers the project. Known sensitive paths and symlinks are excluded, and text redaction is best effort. Use a scope you are comfortable sharing. Reviews reserve estimated spend against the approved allowance and settle against reported usage. The monitor reports pending, unavailable, and stale reviews.

The reviewer starts with changed paths and can search and read related files in scope. Coverage records whether each path supplied a content excerpt, supplied change metadata alone, was skipped, or is pending. Excerpts are bounded. Changes observed during local monitoring or outside the current share scope stay available for a later scoped review. Run `eye review --project ~/projects/my-app` for a deeper review or to revisit paths that previously supplied metadata only.

Enable **Include conversation history** in the cockpit or pass `--review-history` with `--remote-review` to add conversation evidence. Savant receives excerpts of human prompts and agent handbacks from captured sessions linked to the files in the review batch. Automatic reviews retrieve relevant earlier turns and their neighbors alongside the latest turns. **Request review** uses broader chronological context and can revisit recently reviewed paths. Conversation evidence is capped at 120 excerpts and 64 KB per review. Review file paths govern file sharing, and the conversation switch grants separate permission to share those excerpts. The approved plan governs what counts as drift. Findings can cite exact conversation excerpts alongside the code, and the review job records the journal watermark and candidate fingerprint.

Findings cite the approved obligation and an observed excerpt. A changed plan or changed evidence makes the finding stale. The supervisor saves review jobs at captured handoffs and can retry interrupted work when relaunched with remote review enabled. A request without reported usage keeps its full reservation. Run `eye mission --root ~/projects/my-app review-reservations` to inspect those charges. When provider billing confirms the charge, record it with `eye mission --root ~/projects/my-app reconcile-review NUMBER --microusd AMOUNT --note REFERENCE`.

With `--steer`, an eligible Claude Code parent tool hook can receive a same-turn advisory linked to a completed edit. A ready advisory can also interrupt the first stop to give Claude one correction turn before the handoff. The handoff records the later stop. The private monitor provides findings for both clients and for edits without a matching hook.

Add `--live-review` to a launch with `--remote-review --review-history --share PATH` to try the two-stage review. This also shares a redacted chronological window of the project's captured prompts and handbacks with Savant before an edit is available. Savant precomputes rules with citations. A completed edit triggers a local check for explicit JSON rules or a small Snap request with the relevant rules, recent instructions, and candidate excerpts. Results that miss the two-second window stay out of live delivery. The deeper review still covers unresolved edits and shell writes.

With `--steer`, Claude receives the expected behavior, observed excerpt, and cited source IDs in the hook response. The monitor records live review status at handoff, and `eye mission check` reports the latest status of checked inputs alongside the independent check result. A correction changes the candidate and requires fresh verification. [Live review architecture and evaluation](../research/LIVE-DELIVERY-ARCHITECTURE.md)

In **Handoffs**, look for the plan revision, review and check states, and any advisory delivered before the recorded handoff. A queued review with Savant disabled is waiting for activation. A completed review can arrive after the handoff. [Context comparison pilot](../research/evidence/project-context-2026-12-15/README.md)

## Collect measurements

Measurement starts off. Enable it at launch with `--measure` or toggle it while a session is running:

```sh
eye measure on --project ~/projects/my-app
eye measure status --project ~/projects/my-app
eye measure off --project ~/projects/my-app
```

Each line in `.eye/measurements.jsonl` is a timestamped JSON record. Records cover interview and planning counts, observed changes, hook coverage and gaps, review latency and outcomes, token usage, estimated cost, handoffs, and automatic verification. The toggle persists per project and takes effect on the next record. Existing measurements stay available after turning it off. `eye status` exposes recent handoffs with their approved revision, path coverage at handoff, check and review job IDs, and recorded warnings delivered before the handoff. The launcher adds `.eye/` to Git's local exclude list because the directory also holds private plans, interview answers, hook journals, and review evidence. [Native pilot reports](PROJECT-PILOTS-2026-12-15.md)
