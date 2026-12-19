# Divergent Eye watcher plugins

The plugins record coding sessions in a private local SQLite journal. Use Python 3.12 or newer on the same host as the coding client.

| Client | Setup |
| --- | --- |
| Claude Code | [Load the Claude Code plugin](claude-code/README.md) |
| Codex | [Install and trust the Codex plugin](codex/README.md) |
| OpenCode | [Start it from the cockpit](opencode/README.md) |

The [project launcher](../docs/PROJECT.md) sets up a workspace and its journal. For manual capture, set `DIVERGENCE_EYE_WORKSPACE` to the absolute path of the workspace you want to observe. Codex and OpenCode session IDs use the prefix `codex/` or `opencode/`. Set `DIVERGENCE_EYE_STATE` to an absolute database path to give a workspace its own journal. The default is `$XDG_STATE_HOME/divergence-eye/watch.sqlite`, with `~/.local/state` used when `XDG_STATE_HOME` is unset.

The installed plugins use the identifier `divergence-eye`. Keep that spelling in plugin commands and state paths.

## What each client can do

`eye/project_clients.py` is the single table, and the cockpit reads it. Delivery is not acknowledgement: it means Eye offered a finding on a supported path. No client path reports that a person or agent received it, so acknowledgement is none everywhere.

| Client | Capture | Advisory delivery | Acknowledgement | `--steer` | Automatic first prompt |
| --- | --- | --- | --- | --- | --- |
| Claude Code | hooks to the journal | hook (`additionalContext`) | none | yes | yes |
| Codex | hooks to the journal | none | none | no | yes |
| OpenCode | plugin to the journal | plugin injection | none | yes | no |

## Check capture

Send a short prompt in the watched workspace. In a second terminal, open this checkout and run these commands with the same `DIVERGENCE_EYE_STATE` if you set one.

```sh
python3 -m eye.watch_feed status
python3 -m eye.watch_feed watch
```

`status` shows the client, session ID, captured and reviewed event IDs, and any recorded capture gaps and findings. `watch --session <id>` follows one session. Add `--once` to print the current feed and exit. Ctrl-C stops the display.

## See live priorities

Keep the same workspace and journal environment variables in the monitoring terminal. From Divergent Eye, open the **Live monitor** with `python3 -m eye demo monitor`. Choose **Replay events** to see a synthetic example. For a captured session, use its exact ID and choose **Connect** after starting the publisher.

```sh
python3 -m eye watch --session 'SESSION_ID' --protect docs/BRIEF.md
```

**High** flags a supported write to a file you named. **Review** flags a possible denial after a write. **Notice** marks a capture gap. Repeat `--protect` for each file. Relative paths use `DIVERGENCE_EYE_WORKSPACE` or `--workspace PATH`, falling back to the current directory. The monitor compares literal normalized paths, without following symlinks. Write, Edit, write_file and edit_file hooks with success evidence are eligible. Shell edits, apply_patch and missing hooks can escape detection. Check the original session before acting. These alerts never pause work.

## Review with Savant

The redaction filters cover some common credentials and sensitive file paths. Journals can still contain private code, personal data, and secret formats the filters miss. Inspect the captured session before sharing it with SubQ. For a session you choose to send, set `SUBQ_API_KEY` in the watcher terminal and run:

```sh
python3 -m eye.watch_feed watch --savant --session '<id from status>'
```

### What stays live

1. **Capture continues locally.** Client hooks append to the SQLite journal while the team works. Local priority flags do not wait for Savant.
2. **Savant reviews one snapshot at a time.** Each request sends the full selected session so far with a stable session cache key. Cache reuse depends on the provider. A streamed response cannot incorporate edits made after dispatch.
3. **The watcher catches up.** It checks again about a second after a review returns. A new prompt or handoff can trigger the next review then. Ordinary tool events wait until 30 seconds after the last completed review by default. Change the interval with `--every`. The watcher rejects histories estimated above 3.8 million input tokens.
4. **Delivery needs a hook.** In an opted-in Claude Code session with an [approved registry](claude-code/README.md#steer-an-active-session), steering can offer a finding on a later eligible parent hook in the same turn. The default command above only reports findings.

Run `python3 -m eye.watch_feed status` against the same journal. Compare `captured_through` with `reviewed_through` for the session. These are event IDs shared across sessions, so their difference can overstate the backlog. A missing review ID means no review has completed successfully.

Each finding cites two event IDs and an excerpt from the recorded act or claim. The watcher checks both IDs in one session and matches the excerpt. Edit drift requires a successful supported write and an earlier parent prompt. Reports, tool attempts and failed writes cannot establish completed drift. A model finding remains a proposal until the local steering checks pass. Use `status` to inspect findings. The private journal also appends a `review_log` row for each review attempt, including the checkpoint, timing, available usage, response, validated findings and any error. Keep it out of presentations and shared archives. Completion of a review does not prove that the lead saw a warning.

The [Claude Code test](../research/evidence/long-watch-2026-12-15/README.md#native-plugin-check) walks through an edit, warning and restoration in the packaged plugin. A later hook must run while the lead can still act. For a first check without a model key, follow the local smoke test there.

## Measure review timing offline

From the repository root, use the same journal settings as the watcher.

```sh
python3 -m tools.review_timing --session '<id from status>'
```

This reads one session without changing it or calling a model. Output contains only aggregates. Attempts include failures. The estimate applies the [study rates](../eye/build_review.py) to attempts with recorded usage. Missing usage can hide costs. The journal only covers reviews since logging was introduced.

- **Request duration** measures wall time inside the review attempt, including validation.
- **Act to first finding** starts at capture of the cited event and includes the wait for review. Repeated findings with the same kind and two event IDs count once.
- **Act to hook** covers recorded steering deliveries only. A hook record means the integration selected a warning. Whether someone read it, acted on it or had already repaired the fault needs separate evidence. A monitoring-only session can have findings and zero hook records.

Times use the local clock. Each summary counts only available, nonnegative intervals. Empty samples show `null`.


The watcher records a checkpoint for each requested watermark. The timing report counts elapsed checkpoints, including failed and pending attempts. Its missed count covers checkpoints without a recorded hook before the earliest deadline, next supported write or recorded decision. This includes silent sessions and clean controls, so use the eligibility criteria of your trial when calculating warning rates. Acknowledgement requires a separate lead receipt.
