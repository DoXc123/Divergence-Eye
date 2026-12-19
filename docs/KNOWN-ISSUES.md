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

## KI-007 · Three ways around the lock on protected files  (since 2026-12-17, narrowed the same day)
A path named with `--protect` is read-only for the whole agent session where bubblewrap is available. An agent can
still use a service outside the session (`systemd-run --user`, a container daemon), create a protected file that does
not exist yet from the shell, or change Eye's own records in `.eye`. Replacing a protected file from outside during the
session also drops its lock. Without bubblewrap, shell writes are only reported. Where: `eye/project_lock.py`,
[evidence](../research/evidence/safety-2026-12-17/README.md).

## KI-008 · Shell edits without a reported path can still lack an author  (since 2026-12-17)
The project monitor links Claude Code Bash changes using the completed tool's `bashEditDiff.changedFiles`.
When that field is unavailable, Eye recognizes a leading `sed -i 's/old/new/' file` with a literal path,
including one followed by `&&` checks. It only links paths where it observes a change. Other commands without
file evidence and delayed hooks that miss the attribution window can still leave changes without same-turn advice.
See `eye/watch_evidence.py` and `eye/project_watch.py`.

## KI-011 · Timely warnings fall off at 32 synchronized workers  (since 2026-12-17)
In the audit's burst test, 39 of 64 opportunities were timely at 32 workers, against all of them at 16. One fast
review runs at a time and its decision expires after two seconds. This is a measured limit of the scripted
harness. Where: `eye/project_live.py` (`FAST_SECONDS`, `LiveReview`), `docs/audit-2026-12-17/capacity.jsonl`.

## KI-014 · A register can keep outdated or weakened wording  (since 2026-12-17)
The draft checker rejects common placeholders, a dropped “only” from a deciding quote, and carried exceptions that repeat a removed numeric or backtick-delimited value. Paraphrases and unquoted values still need owner review. See `eye/register_build.py`.

## KI-015 · OpenCode agent response remains untested (narrowed 2026-12-18)
[Real OpenCode sessions](../research/evidence/opencode-warning-2026-12-18/README.md) delivered the warning to a scripted model in 3/3 enabled sessions. A signed-in agent responding to one remains untested.

## KI-016 · Savant can return part of a register (since 2026-12-19)
After a long read ran out of output, a second attempt listed only 4 of 10 rules ([evidence](../research/evidence/cold-review-ended-2026-12-19/README.md)). `eye import` asks again only after an empty answer, so a short list reaches the owner unmarked. Look for missing rules before approving. See `eye/register_check.py` and `eye/project_import.py`.
