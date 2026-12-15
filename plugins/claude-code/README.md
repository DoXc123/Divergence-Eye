# Divergent Eye for Claude Code

From the workspace you want to observe, run the following with the path to your checkout. The plugin works with Claude Code 2.1.346 in a local session.

```sh
export DIVERGENCE_EYE_REPO=/path/to/divergent-eye
export DIVERGENCE_EYE_WORKSPACE="$PWD"
claude --plugin-dir "$DIVERGENCE_EYE_REPO/plugins/claude-code"
```

Send a short prompt to check capture, then follow the [journal and Savant setup](../README.md). Claude Code's `/hooks` lists the registered hooks. Start a new Claude Code session without `--plugin-dir` to remove this session-local plugin.

The feed includes user prompts, tool calls and outcomes, worker starts and closing messages, main replies, compaction boundaries, and session starts and ends. Worker handback through `Agent` or `SubagentHandback` appears in the corresponding tool events. Coverage follows the native hooks. Earlier turns from before the plugin was loaded and assistant text between hook checkpoints require transcript backfill.

## Inspect a handoff

In the watcher terminal, set `DIVERGENCE_EYE_WORKSPACE` to the same absolute checkout directory as the plugin. Run the commands from the Divergent Eye repository. Choose a session using `python3 -m eye.watch_feed status`.

```sh
python3 -m eye audit --session SESSION --registry /path/to/approved.json
```

Omit `--registry` to inspect unregistered prompts and writes. The command opens a read-only HTML snapshot beside the private SQLite journal. The file contains captured text and code. Keep it private and delete it when finished. Use `--no-open` to print its file URL or `--json` for standard output without a snapshot. The public Cockpit and monitor never load these snapshots.

Add `--task TASK` to explicitly link matching journal references into the active mission in that workspace. The agent ID must match the task owner. Only event IDs, hashes, states and declared paths enter the task history. The mission compares its own file and check fingerprints. A stale pass stays open across lead replacement. Run `python3 -m eye mission --root "$DIVERGENCE_EYE_WORKSPACE" check TASK` in a trusted project to reverify it. Importing evidence never runs project tests.

## Steer an active session

Set `DIVERGENCE_EYE_STEER=1` in the terminal launching Claude Code. In the watcher terminal, opt the selected session in to Savant review and steering.

```sh
python3 -m eye.watch_feed watch --savant --steer --session SESSION --registry /path/to/approved.json --deadline 90
```

Use a registry you reviewed and approved outside the worker’s control. For this integration the project is the exact session ID. Each entry must map one human decision to an original parent prompt, in order. Copy the full single-line prompt into `text`. The registry sequence and journal number are independent. For example, the following file maps revision 10 to journal event 2.

```json
{
  "project": "SESSION",
  "entries": [
    {
      "id": "REQ-1", "seq": 10, "rule": "label", "kind": "requirement",
      "text": "Use orange", "authority": "human", "source": "event:2",
      "scope": ["keep.txt"], "supersedes": []
    }
  ]
}
```

Append an amendment with a larger sequence and the prior ID in `supersedes`. Give an exception the same rule, kind `exception`, its narrower scope and an empty supersession list. The [synthetic control](../../research/evidence/handoff-2026-12-15/controls/exception.json) includes a complete registry and journal. Unmapped prompts, uncertain ordering, scoped exceptions, conflicts, failed or incomplete writes, changed files and changed approvals cannot authorize steering. The local checks establish citation eligibility. The lead still needs to judge whether the text implies a violation. Only supported Write and Edit hooks and their file-tool aliases are covered. Shell changes and missing hooks can escape capture.

The optional deadline counts seconds from capture. The watcher starts a new review on a worker handback when it is available. An in-flight request can delay it. Check `checkpoint.status` for pending, incomplete capture, provider failure, oversized input, stale candidate, expired or late completion. A completed review can become stale. Older historical alerts remain in `status`.

After receiving a hook, record the lead’s acknowledgement explicitly. Record the merge decision separately, even if review is still pending. Replace 12 with the checkpoint’s `through_seq`.

```sh
python3 -m eye.watch_feed mark ack --session SESSION --through 12
python3 -m eye.watch_feed mark decision --session SESSION --through 12
python3 -m tools.review_timing --session SESSION
```

Once a review finishes, the next parent tool result can carry its cited finding back to Claude. A finding delivered at the stop hook gives Claude a chance to verify and correct it before finishing. A newer user prompt supersedes findings about earlier acts. The session keeps its existing tool permissions.

Run `python3 -m eye.watch_feed status` to see the delivery count. The count records feedback handed to the client. Check the subsequent tool activity and final workspace state to see whether it resolved the issue.

[Claude Code hooks reference](https://code.claude.com/docs/en/hooks)
