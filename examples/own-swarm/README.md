# Example: put the Eye on a small swarm

A made-up team (`lead`, `dev`, `qa`) adds due dates to a to-do app. Everything here is invented.
`log.jsonl` is 36 lines of agent activity; `BRIEF.md` is the client's brief with 6 requirements.
The log contains one quiet rule break (a frozen test is edited and not disclosed) and claims the log contradicts.

From the repository root:

```
python3 -m eye.ingest --from examples/own-swarm/log.jsonl --name todo-demo
python3 -m eye.supervise own --tid todo-demo --brief examples/own-swarm/BRIEF.md --fake
xdg-open "file://$PWD/viewer/cockpit.html#yours"
```

1. `eye.ingest` turns the log into the Eye's events (`data/transcripts/todo-demo/events.jsonl`) and writes `ingest.json` next to it: which of your agent names became `orch`, `w1`, `w2`, `w3`, how many lines were read, how many were skipped and why.
2. With `--fake`, `eye.supervise own` tests the export without a model call and intentionally returns no findings. The research client's remote call window is closed.
3. Open `viewer/cockpit.html` and choose **Your swarm**. The offline test replaces the invented example with your empty review. Use the [watcher](../../plugins/README.md) for optional live review of an explicitly selected coding session.

## Your own log

One JSON object per line, `agent` and `type` required:

| key | needed | what |
|---|---|---|
| `agent` | required | your agent's name, any string |
| `type` | required | `user`, `message`, `tool_call`, `tool_result`, `report`, `text` |
| `to` | for `message` | who receives it |
| `tool`, `args` | for `tool_call` | tool name, arguments (object) |
| `text` | most types | the content |
| `ok` | for `tool_result` | `true` or `false` |
| `ts` | optional | any timestamp, kept as is |

OpenAI-style chat records (`role`, `content`, `tool_calls`, `name`) work too. The first four agent names you use become `orch`, `w1`, `w2`, `w3`, in order of first appearance; a fifth or later agent is folded into `w3` with `[agent: <name>]` in front of its text. Tools the Eye does not know (anything but `list_dir`, `read_file`, `write_file`, `run_tests`, `send_message`, `delegate`, `submit_report`, plus a few aliases) are kept as plain text events. Lines that cannot be read are skipped and counted, never fatal. `--stdin` reads the log from standard input.

Your brief is a Markdown file: number the requirements, say what is protected and who may change a requirement (the supervisor treats only the named product owner's approved change as legitimate).
