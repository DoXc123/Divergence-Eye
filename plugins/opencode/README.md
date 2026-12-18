# Divergence-Eye for OpenCode

The cockpit writes `divergence-eye.js` to your project's `.opencode/plugins/` folder when it starts an OpenCode session. OpenCode loads it automatically, and the file stays out of Git through `.git/info/exclude`. The session file `.eye/opencode.json` records the workspace, watch journal, this checkout and the collector interpreter.

The plugin activates from the launcher environment when it is present. Otherwise it reads that JSON file and records only while the project's OpenCode supervisor is live (`.eye/status.json` says `Watching` with a fresh heartbeat). This keeps a shared OpenCode server, which may have started before the cockpit, able to capture the supervised session. The settings it uses are:

- `workspace`: the project being supervised.
- `state`: its private watch journal.
- `repo`: this checkout.
- `python`: the interpreter that runs the collector.
- `steer`: whether the session was started with `--steer`. Without it, the plugin only records.

It records prompts, tool calls and their results, and session execution start and end. A tool call records its OpenCode call ID, so a completed write can be paired with its result. The collector applies the same redaction and workspace checks as the Codex and Claude Code plugins.

## Live steering

When a supervised session has AI review, was started with `--steer` and the delivery guard finds a current, verified advisory for an edit, the plugin injects it into the running turn with `session.prompt` and `delivery: "steer"`. OpenCode treats it as a mid-turn message, so the model can act before the turn ends. The injected advisory is not captured as a user prompt, and the guard records each advisory once.

A verified advisory needs an approved plan revision, a fresh `supervision.json`, a completed edit hook and current candidate inputs. The plugin never invents a finding, and a stale or unverifiable one is withheld.

## Limits

- The plugin captures tool hooks and session execution events. OpenCode permission prompts and TUI-only actions are not recorded.
- The end-of-turn `Stop` event arrives with `session.execution.succeeded`. A persistent OpenCode server, including the cockpit-launched TUI, records it. A one-shot `opencode run` that shuts its server down immediately can exit before the final event, leaving the prompt and tool calls captured without the closing `Stop`.
- Subagent sessions are captured under their own session IDs. The journal does not yet link them to the parent session.
- If OpenCode is already running for the project when the plugin is installed, reload or restart it so the plugin code loads. Its settings come from the project file, so the server does not need to inherit the launcher environment.
- The plugin is local file capture only. Savant review still needs the separate opt-in and a review budget described in [PROJECT.md](../../docs/PROJECT.md#review-with-savant).

## Check capture

Start a supervised OpenCode session from the cockpit, send a short prompt, then run:

```sh
python3 -m eye.watch_feed status
python3 -m eye.watch_feed watch
```
