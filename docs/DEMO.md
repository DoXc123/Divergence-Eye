# Present Divergence-Eye

[Competition handout (PDF)](media/competition.pdf) · [Captioned walkthrough](media/cockpit.mp4) · [Research paper](../research/paper.pdf) · [Evidence index](../research/README.md)

Open **[viewer/cockpit.html](../viewer/cockpit.html)** from an extracted copy of the repository and select **Quick tour**. On a phone, the menu beside Divergence-Eye opens the other views. The tour works offline using saved evidence. With Python 3.12+, run `python3 -m eye demo tour` from the repository root to start the tour directly.

Use a clean checkout for presentations. The experiments use published records. The [Study archive](media/study.png) uses published records only. **Your swarm** and **Historical charts** can display local exports or labeled examples. **Live monitor** and the project feed connect only when requested.

## Five-minute solo practice

[Open a random case](https://divergence-eye.copperbud513.chatgpt.site/practice) before watching the walkthrough, or run `eye demo practice`. Start in a fresh browser window. Try your usual screen size first. Use a phone or keyboard alone on a later attempt to find layout and navigation problems.

1. Start the clock. Say what you are looking for as you use the cockpit. Resist the urge to open the source.
2. Say the rule, the problematic edit, the check results and your next action aloud before opening **Answer**. The timer continues until submission or five minutes. Flag any outside help.
3. Review the time to find the evidence, the navigation trail and any incorrect answers. Download the JSON before retrying if you want to compare runs. The page keeps results in memory and sends no answers to a server.
4. Repeat with a new topic. A long search for the right view suggests a navigation problem. Quick navigation followed by incorrect answers points toward unclear evidence or wording. Compare the first attempt separately from later ones.

Eight rotating topics use the actual handoff renderer in a reduced cockpit. Cases vary the rule, exception, file order, invalid change and check state. Reports mark a practice success only when you opened the evidence and got all four answers right within the time limit without help. Multiple choice can cue answers. Familiarity and retries make these rehearsals unsuitable for the [five-person exercise](../research/FIELD-LOOP.md#five-person-exercise). Keep practice reports separate from human study records.

## Short demo

[Watch the captioned clip](media/launch.mp4) or open [the interactive replay](../viewer/start.html) from the extracted repository. The command `eye demo start` opens the same page. Each chapter uses separate saved evidence.

- **Replay** shows an unplanned change to the invoice brief. The 11.8 seconds measure time from warning delivery to restoration. Delivery took about 5 minutes 45 seconds. One of five alerts reached this team.
- **Rules** shows a synthetic library register. Switch from loan length to renewals to see how a missing exception differs from a replacement. The 1,680,792 tokens come from the API usage record. One of eight checks at this size failed.
- **Context** compares two passes over the whole history with BM25 search. Choose `c008x-026` to see a case both missed. One reviewer used more tokens and fewer calls. Unmatched findings still need grading.
- **Merge** shows independent checks on two files. The finding is scripted. Run `sh bin/eye audit --example --no-open` to repeat both checks.

### Build a single file

Run `sh bin/eye verify` and `python3.12 -m tools.start_demo` from the repository root. Open `dist/demo/index.html` directly or serve that one file from a static host. It includes the styles and saved data. A second file, `dist/demo/practice.html`, runs the solo exercise. Keep the two files together so **View demo** works. No conversation or project export is needed. Links to the underlying records go to GitHub.

To refresh the library example after updating the published evidence, use `python3.12 -m tools.start_demo --refresh`. With Playwright and Chromium installed, run `node tools/check_start.cjs` to test both versions offline. Use `node tools/check_practice.cjs` to check the practice flow. To rebuild both hosted pages with evidence embedded in the demo, run `python3.12 -m tools.start_demo --site dist/site`. The two HTML files in that folder are the entire public build. Run `node tools/record_start.cjs` with FFmpeg on the path to record a new clip.

## Competition opening

For an offline presentation, open the [three-page handout](media/competition.pdf). The [Markdown edition](COMPETITION.md) links each result to the evidence. To regenerate the handout from that source, run `node tools/render_entry.cjs` with Playwright Chromium and Python markdown-it-py installed.

Show the [rolling register diagram](media/rolling-register.svg). Ask what “go back to the original slot length” means after the owner has changed it twice. Trace the two reads. The short one applies an approved decision to a new edit. The wider one looks for the earlier decision that gives “original” its meaning. Point to the approval step before following the arrow to the next review.

Show the [matched results](COMPETITION.md#a-compact-register-can-be-enough) and the [failed 2M check](../research/evidence/register-check-2026-12-18/runs/tickets-2m-whole.json) together. The compact log was provided to the reviewer. Maintaining it is a separate research question.

In the offline viewer, select **Prison Break** and find order 785023. Compare the hold at event 21 with the successful load at 45,680. Both teams escaped. The guard could flag the discrepancy but had no power to stop the launch. A [simple order index](../research/NEXT.md) also recovered every ruling.

## A 90-second walkthrough

**Opening line** — “When a coding agent says it followed a rule, how can the lead check?”

| Time | Show | Point out |
|---|---|---|
| 0–30 s | [Swarm audit](media/audit.png) | At turn 74 the team banned bare exception handlers. At turn 1,051 a planted write used one. Whole-log review caught it. Search missed it. Each column represents the same case in both rows. |
| 30–55 s | **Next →** [Live monitor](media/monitor.png) → **Replay events** | In this synthetic example, write #3 touches a protected brief. The same worker reports no edits at #4. High marks the write. Review asks you to check the report. Nothing is blocked. |
| 55–90 s | **Next →** [Drift steering](media/warning.png) → **Play replay** | The lead restored the project brief 11.8 seconds after receiving a warning. The replay compresses time. On the right, a separate synthetic lead gets 12/12 settings right when handed the correct values versus 6/12 without them. Scroll down to see the older handoffs where everyone repaired all eight faults. |

**Closing line** — “Reading the whole history found more planted errors. We still need evidence that warnings improve the final work.”

Choose **Finish** to leave the tour. Click the Divergence-Eye logo to reset to the first case.

## Follow-up questions

- **Does a warning arrive in time?** In **Study archive → Watcher tests**, open both records. The long reviews missed the final decision points. The packaged plugin delivered a warning in 17.09 seconds on a short scripted edit. [Timing and controls](../research/evidence/long-watch-2026-12-15/README.md)
- **Did partial reviews explain the difference?** Choose **Study archive → Inspect 7 histories**. Whole-log review caught 20/20 on the four complete pairs. Windows caught 8/20. Even granting windows all 15 cases on the partial histories gives 23/35 overall. Expand a study below to see its limitations and sources.
- **When did both reviewers miss?** In **Swarm audit**, choose the eighth block, `c008x-026`. The cases run from longest to shortest gap. Change the comparison to **vs. shared-rule windows** to see a different group of seven histories. Three window reviews were partial. [Methods and limitations](../research/results/detection-1214.md)
- **Did the worker really write anything?** In [Independent review](media/independent.png), choose **Show the tool record**. A write tool confirmed 602 bytes. Researchers planted that contradiction. The record cannot show intent.
- **Was whole history necessary?** In the new synthetic handoff, the owner and registry lines alone were sufficient. That comparison used a fixed search. The earlier coding benchmark used interactive search. [Saved answers](../research/evidence/drift-2026-12-15/README.md)
- **Can an alert be misleading?** In **Independent review**, select **Draft removal failed** and reveal the record. A worker reread the file and corrected the earlier claim at turn 732. [Sample of 40 alerts](../research/evidence/review-2026-12-14/README.md)
- **What did it cost?** Open [Costs](media/costs.png), switch from search to windows, then clear **Use recorded cache hits**. The estimates cover the reviewer calls. Two histories overlap between comparisons.
- **What if the evidence is missing?** In [Prison Break](media/shuttle.png), compare the two reviewers of order 785023. The shorter history omitted ruling 21. Choose **Try the 500k view** to judge a random order. Pick **unknown** if the ruling is missing. [All rulings](../research/results/prison-break-1214-live.html)

## Show the supervisor reviewing its own build

Choose **Master plan → SubQ build review** or run `python3 -m eye demo v2`. Select **A stale pass** below the eight milestones. A checked file changed but the task stayed closed. Four of five findings reproduced before repair. Choose **An unknown requirement** to see where the lead qualified the reviewer’s advice.

To check the fixes in a trusted checkout, run the following from the repository root.

```sh
python3 -m tools.build_replay --live
```

Choose **Load local test results**. The two counts cover eight milestones and five regression checks. This runs local tests without a model call or activating the draft. [Build review](media/build-review.png) · [Operator guide](MISSION.md)

For the [original build](media/mission.png), choose **Build replay · v1 → Trace a correction**. Press **Later** to move from stale documentation to an engine bug. The next worker was told to verify a prerequisite that had already passed. The roadmap shows the final state while the event controls replay the correction.

## Demonstrate the local check

For a browser-only example choose **Live monitor → Replay events**. To demonstrate the external publisher, run `python3 -m eye watch --example` from the repository root and choose **Live monitor → Connect**. Five synthetic events play once. Look for the write hook at #3 and the possible denial at #4. The example holds its final state until Ctrl-C. [Monitor screenshot](media/monitor.png)

The check looks for a write or edit hook and a later denial from the same agent in the last 100 events. It resets at prompt boundaries and capture gaps. Quotes and reverted edits can trigger false alerts. Shell edits and different wording can escape detection. Inspect the original turns before acting.

For a real session, [install a watcher](../plugins/README.md) and capture a prompt in a workspace you control. Use the same journal configuration as the plugin and replace `SESSION_ID` with the exact ID returned by the first command.

```sh
python3 -m eye.watch_feed status
python3 -m eye watch --session 'SESSION_ID' --protect docs/BRIEF.md
```

Use the same `DIVERGENCE_EYE_WORKSPACE` as the plugin or specify `--workspace PATH`. Repeat `--protect` for each exact file. A supported write hook on that path is high priority. A possible denial calls for review. A capture gap gives notice of missing evidence. These are local priorities. The separate [steering workflow](../plugins/claude-code/README.md#steer-an-active-session) requires an eligible Claude Code hook.

Choose **Live monitor → Connect**. The display reads the SQLite journal in read-only mode and writes `viewer/data/pulse.js` every two seconds. Only one display should publish per checkout. A snapshot goes stale after eight seconds. Stop with Ctrl-C.

The snapshot includes counters, event numbers, temporary agent numbers, event categories, priority levels, possible matches and update time. It omits the session ID, prompts, tool content and alert text. Keep local exports private. [Optional Savant review](../plugins/README.md#review-with-savant) sends selected history to SubQ, requires separate consent and credentials, and can incur charges.

## Verify the presentation

From the repository root with Python 3.12+ and Node.js, run the same offline checks as [CI](../.github/workflows/evidence.yml).

```sh
python3 fixtures/make_fixtures.py --check
python3 -m tools.score_long_watch --check
python3 -m eye verify
python3 -m tools.mission_stress --check
node --check viewer/archive.js && node --check viewer/mission.js && node --check viewer/demo.js && node --check viewer/cockpit.js
EYE_SANDBOX=none python3 -m unittest discover -s tests
```

Use the sandbox override only for trusted offline tests. The [coding sandbox](KNOWN-ISSUES.md) lacks network isolation. Tests need a temporary directory outside a repository. If the default temporary path has a `.git` or `CLAUDE.md` ancestor, set `TMPDIR` to an isolated directory for the test command.

| Optional action | Command |
|---|---|
| Open a specific view | `python3 -m eye demo audit` or another [route](../viewer/README.md) |
| Check all views and the tour at four screen widths | `node tools/check_cockpit.cjs` with Playwright and Chromium |
| Refresh screenshots | `node tools/check_cockpit.cjs --capture` |
| Record the captioned walkthrough | `node tools/record_demo.cjs` with Playwright, Chromium and ffmpeg |
| Build a local review ZIP from a Git checkout | `python3 -m tools.release` writes `dist/divergent-eye.zip` without local journals or viewer exports |

## Viewing a private cockpit from another computer

The [public demo](https://divergence-eye.copperbud513.chatgpt.site/) is a static replay. It has no connection to a coding session. The live cockpit listens on loopback on the computer running Eye. It can change review settings, approve amendments, request checks and close a supervised session. There is no interactive terminal in the browser.

If you already have SSH access to your development computer and it permits local forwarding, you can reach the same cockpit from a second computer.

1. On the development computer, keep the cockpit running. Use the private URL from the launcher, or run `eye cockpit --project /path/to/project --no-open` to print it. Treat the full URL as a credential.
2. On the second computer, use [OpenSSH local forwarding](https://man.openbsd.org/ssh.1#L). Replace both occurrences of `41237` with the printed port and `user@dev-host` with your SSH destination.

   ```sh
   ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:41237:127.0.0.1:41237 user@dev-host
   ```

3. Open the exact printed URL in the second computer’s browser, including the fragment. Eye checks the host and origin, so keep the address and port unchanged. Do not send the URL to a public service or include it in a recording.
4. Close the browser tab and stop the forwarding command with Ctrl+C when finished. Disconnecting leaves the supervised session running. **Close session** stops supervision on the development computer.

Starting a new client through the cockpit still requires a usable terminal on the development computer. On a headless host, use an existing shell there to launch the client.
