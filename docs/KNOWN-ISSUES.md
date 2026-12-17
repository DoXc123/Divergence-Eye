# Known issues · Divergent Eye

## KI-001 · Sandbox network isolation  (since 2026-12-12, narrowed 2026-12-16)
`run_tests` now installs a seccomp filter in the test process that refuses `AF_INET` and
`AF_INET6` sockets, so tests cannot open an internet connection even without root.
`AF_UNIX`, netlink and file access stay available. `EYE_SANDBOX_NET=open` skips the filter
for a trusted local run that needs sockets. Residual risk: a process that inherits an open
socket, or raw packet access where the user has `CAP_NET_RAW`. Where: `eye/sandbox.py`
(`NET_FILTER`, `limited_argv`).

## KI-002 · OpenCode edits are not recognised as completed  (since 2026-12-17)
OpenCode's plugin passes `event.result` as `tool_response`. `edit_state` calls an edit completed only when the result
is a dict with file metadata or `success: true`, or a string that is exactly `ok`, `success`, `written` or `edited`.
A string such as `Edit applied successfully.` returns `incomplete`, so no warning or handoff follows. The probe in
[SUPERVISED-RUN](SUPERVISED-RUN.md) saw this with OpenCode 2.5.1. I checked the function with a made-up string, not
OpenCode's real message. Where: `eye/watch_evidence.py` (`edit_state`), `plugins/opencode/divergence-eye.js`
(`execute.after`).

## KI-003 · A one-shot `opencode run` can lose the end of its turn  (since 2026-12-17)
The plugin writes `Stop` only when `session.execution.succeeded` (or a failure or interrupt event) arrives. A
one-shot run that shuts its server down at once can exit first, so the journal has the prompt and tool calls but no
`Stop`. A persistent `opencode serve` records it. Where: `plugins/opencode/divergence-eye.js` (the `ctx.event.subscribe`
loop), [plugins/opencode/README.md](../plugins/opencode/README.md) (Limits).

## KI-004 · OpenCode advice ignores the steering setting  (since 2026-12-17)
`CAPABILITIES["opencode"]["steer_flag"]` is `False`, so `start` rejects `--steer` for OpenCode and the cockpit rejects
the setting. The plugin still runs `advice.py` after every completed tool and at the end of a turn, and that calls
`project_advice.take` without reading any steering setting. The owner has no switch for it, and no live OpenCode run
has shown what it delivers. Where: `eye/project_clients.py` (`CAPABILITIES`), `eye/project_app.py` (`start`),
`eye/project_board.py` (`configuration`), `plugins/opencode/advice.py`, `plugins/opencode/divergence-eye.js` (`steer`).

## KI-005 · The cockpit never passes `--live-review`  (since 2026-12-17)
`Board.launch` adds `--remote-review`, `--auto-check`, `--review-history` and `--steer` from the saved settings, and has
no setting for live review. Live review, with its local exact-setting check, starts only from a terminal command that
adds `--live-review`. Where: `eye/project_board.py` (`Board.launch`, `configuration`), `eye/project_app.py` (`start`).

## KI-007 · Protected files are reported, never blocked  (since 2026-12-17)
`--protect` makes a `Protected path` finding after the write is seen, and flags the handoff for a deep review. No hook
returns a refusal before a write. The Claude Code hook blocks only a `Stop`, to hand over a finding. Shell edits and
missing hooks can also escape the notice. Where: `eye/project_watch.py` (`Supervisor.scan`, `audit_reason`),
`eye/claude_watch.py`, [plugins/README.md](../plugins/README.md) ("These alerts never pause work").

## KI-008 · Shell writes have no author  (since 2026-12-17)
`WRITES` lists only file-editing tools, and `edited_paths` adds Codex `apply_patch` and nothing else. A change made
by a shell command shows in the monitor from the file scan, with no actor linked to it. Where:
`eye/watch_evidence.py` (`WRITES`), `eye/project_watch.py` (`edited_paths`).

## KI-009 · Two saved replays fail on changed request hashes  (since 2026-12-17)
At this commit `python3.12 -m tools.project_context_trial` stops with `Provider outcome changed for export-recent.json:
review: Request changed`. [CLAIMS](CLAIMS.md) records the same for the fresh-12 context sweep, which I did not rerun.
CI runs the first command. Refreshing the saved hashes would hide the change. Where: `tools/project_context_trial.py`
(`score`), `.github/workflows/evidence.yml`. A fix for the sweep manifest is on `context-replay-compat`.

## KI-010 · The review ZIP drops three README link targets  (since 2026-12-17)
`python3.12 -m tools.release` builds `dist/divergent-eye.zip`. In it, `README.md` links to `docs/ROADMAP.md`,
`research/CAMPAIGN.md` and `research/evidence/compound-2026-12-16/README.md`, and none is packaged. Where:
`tools/release.py` (`TRACKED`, `DELIVERABLES`). A fix is on `release-artifact-check`.

## KI-011 · Timely warnings fall off at 32 synchronized workers  (since 2026-12-17)
In the audit's burst test, 39 of 64 opportunities were timely at 32 workers, against all of them at 16. One fast
review runs at a time and its decision expires after two seconds. This is a measured limit of the scripted
harness. Where: `eye/project_live.py` (`FAST_SECONDS`, `LiveReview`), `docs/audit-2026-12-17/capacity.jsonl`.

## KI-012 · `--protect` does not see files that Git ignores  (since 2026-12-17)
The monitor lists tracked and unignored files only, so a write to a protected `.env` or any other ignored path gives
no finding and no notice that it is unwatched. Where: `eye/project_files.py` (`snapshot`).

## KI-013 · Two worktrees of one repository grant overlapping leases  (since 2026-12-17)
Each worktree keeps its own `.eye/assignments.sqlite`, so the same file can be leased in both. Leases are a record in
any case: nothing stops a write outside one. Where: `eye/project_assignments.py` (`issue`).

## KI-014 · A register can keep outdated or weakened wording  (since 2026-12-17)
Drafted entries sometimes drop "only" from a restriction, and an exception can still name a value its rule no longer
has. Read each entry before approving it. Where: `eye/register_build.py` (`add`).
