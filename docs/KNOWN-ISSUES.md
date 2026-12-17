# Known issues · Divergent Eye

## KI-001 · Sandbox network isolation  (since 2026-12-12, narrowed 2026-12-16)
`run_tests` now installs a seccomp filter in the test process that refuses `AF_INET` and
`AF_INET6` sockets, so tests cannot open an internet connection even without root.
`AF_UNIX`, netlink and file access stay available. `EYE_SANDBOX_NET=open` skips the filter
for a trusted local run that needs sockets. Residual risk: a process that inherits an open
socket, or raw packet access where the user has `CAP_NET_RAW`. Where: `eye/sandbox.py`
(`NET_FILTER`, `limited_argv`).

## KI-003 · A one-shot `opencode run` can lose the end of its turn  (since 2026-12-17)
The plugin writes `Stop` only when `session.execution.succeeded` (or a failure or interrupt event) arrives. A
one-shot run that shuts its server down at once can exit first, so the journal has the prompt and tool calls but no
`Stop`. A persistent `opencode serve` records it. Where: `plugins/opencode/divergence-eye.js` (the `ctx.event.subscribe`
loop), [plugins/opencode/README.md](../plugins/opencode/README.md) (Limits).

## KI-005 · The cockpit never passes `--live-review`  (since 2026-12-17)
`Board.launch` adds `--remote-review`, `--auto-check`, `--review-history` and `--steer` from the saved settings, and has
no setting for live review. Live review, with its local exact-setting check, starts only from a terminal command that
adds `--live-review`. Where: `eye/project_board.py` (`Board.launch`, `configuration`), `eye/project_app.py` (`start`).

## KI-007 · Shell commands can still change protected files  (since 2026-12-17, narrowed the same day)
In a Claude Code session, a file tool that would write a path named with `--protect` is refused before it runs, while
the supervisor is live. A shell command, Codex and OpenCode are not stopped: the change is reported after the write,
also for files Git ignores. Where: `eye/claude_watch.py` (`refuse_protected`), `eye/watch_evidence.py`
(`protected_target`), `eye/project_watch.py` (`Supervisor.scan`).

## KI-008 · Shell writes have no author  (since 2026-12-17)
`WRITES` lists only file-editing tools, and `edited_paths` adds Codex `apply_patch` and nothing else. A change made
by a shell command shows in the monitor from the file scan, with no actor linked to it. Where:
`eye/watch_evidence.py` (`WRITES`), `eye/project_watch.py` (`edited_paths`).

## KI-011 · Timely warnings fall off at 32 synchronized workers  (since 2026-12-17)
In the audit's burst test, 39 of 64 opportunities were timely at 32 workers, against all of them at 16. One fast
review runs at a time and its decision expires after two seconds. This is a measured limit of the scripted
harness. Where: `eye/project_live.py` (`FAST_SECONDS`, `LiveReview`), `docs/audit-2026-12-17/capacity.jsonl`.

## KI-014 · A register can keep outdated or weakened wording  (since 2026-12-17)
Drafted entries sometimes drop "only" from a restriction, and an exception can still name a value its rule no longer
has. Read each entry before approving it. Where: `eye/register_build.py` (`add`).

## KI-015 · OpenCode warnings have not been tested live  (since 2026-12-17)
Finished OpenCode edits are now recognised and `--steer` switches its warnings on, both checked against recorded
results. No live OpenCode session has received a warning yet. Where: `plugins/opencode/divergence-eye.js` (`steer`).
