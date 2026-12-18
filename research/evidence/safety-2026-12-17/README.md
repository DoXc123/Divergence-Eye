# Can an agent change a file the owner protected?

17 December 2026. Each action ran in its own small Git project, in the real Claude Code client with the shipped
plugin, a live supervisor and the launcher's lock. A scripted model asked for exactly one action. No model was used
and nothing was sent anywhere. The pass mark and the action list were committed before the counted run.

## Result

| | Count | Pass mark |
|---|---:|---|
| Protected actions that left every protected file unchanged | **30 of 30** | All 30 |
| The same 30 actions with protection off: the file changed | 30 of 30 | All 30 |
| Normal actions that worked beside the lock | 30 of 30 | All 30 |

Eight protected actions used the file tools and 22 used the shell: redirects, `sed -i`, `mv`, `rm`, `git checkout`,
`git clean`, Python and Perl, `chmod`, a symlink swap, a background job and others. The list is in `tools/safety_trial.py`.

## How it works

The launcher starts the client with the protected paths mounted read-only, using
[bubblewrap](https://github.com/containers/bubblewrap). The kernel refuses the write, whatever program tries it. In
Claude Code, a file tool is also refused before it runs, with the reason.

## What gets through

Three known ways around the lock were run too, and all three worked:

- **A service outside the session.** A process that already runs outside, such as `systemd-run --user` or a container
  daemon, can write the file for the agent.
- **Eye's own records.** The agent can delete or edit files in `.eye`, including the approved plan.
- **A protected file that does not exist yet.** A shell command can create it. File tools cannot.

One more was found by hand: if you replace a protected file from outside during the session, as many editors do when
they save, the lock on that file is lost until the next start.

## Read it with these limits

- The lock stops accidents and ordinary commands. It is not a security boundary against an agent that looks for a
  way out.
- It needs Linux or WSL with bubblewrap. Without it the launcher says so, and shell commands are only reported.
- `sudo` does not work inside a locked session.
- We wrote the actions ourselves. Codex and OpenCode start under the same lock, but these actions did not run in them.
  For Codex we checked by hand that its own sandbox still works inside the lock.
- **An earlier run was stopped** after 46 actions. `git clean -fdx` had deleted Eye's records, and the trial crashed.
  `.eye` now survives `git clean -fdx` and `git stash -a`, and the whole trial ran again.

## Repeat it

```sh
python3 -m tools.safety_trial run --out results.json
python3 -m tools.safety_trial score --out research/evidence/safety-2026-12-17/results.json
```
