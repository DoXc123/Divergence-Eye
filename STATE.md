# STATE — Divergence-Eye
<!-- cap 80 lines. /handoff rewrites this file; history → archive/. Git facts are derived, never typed. -->
**Updated:** 2026-12-17 · main

## Now
The 17 December audit ([docs/audit-2026-12-17/](docs/audit-2026-12-17/README.md)) found four Critical faults in the
repair, acceptance and sharing paths. They are fixed, with regression tests in `tests/test_audit_probes.py`. Other
findings are still open: see [KNOWN-ISSUES](docs/KNOWN-ISSUES.md). [docs/CLAIMS.md](docs/CLAIMS.md) lists what may be
said in public.

Built since 16 December: a paired live trial with a Savant-driven Claude Code worker
([docs/LIVE-TRIAL.md](docs/LIVE-TRIAL.md)); a local check of exact plan settings that needs no model; review at high
reasoning by default; and `register --build`, which drafts register entries from the owner's messages for approval.
Its results on two held-out sets are in [the evidence README](research/evidence/register-build-2026-12-17/README.md).
It is not more accurate than a simple rewrite of the rule list.

The first live trial's one delivered warning was rejected by the agent, because it named no source. Warnings now name
the rule, its approval and the owner's words, and 6 of 6 warned agents corrected the file in the second trial. The
review of rules in prose missed its mark twice. A second look on each finding halved its false alarms: 56 of 60 found
and 5 of 60 correct edits flagged on fresh edits whose labels come from running the code.

Protected files are now read-only for the whole agent session (bubblewrap on Linux and WSL). 30 of 30 attempts through
file tools and the shell were stopped, and 30 of 30 normal actions worked
([evidence](research/evidence/safety-2026-12-17/README.md)). The cockpit has a switch for live review, off by default.
Warned during work, agents reached a right result in half the time and with a third fewer tokens than agents told at
handoff, in 8 of 8 pairs ([evidence](research/evidence/timing-2026-12-17/README.md)).

Fixed on 17 December: file tools are refused on protected files in Claude Code, protected files that Git ignores are
watched, worktrees share one lease list, finished OpenCode edits are recognised, OpenCode warnings need `--steer`,
reviews that never get an answer stop after three tries, the saved replays run again, `git clean -fdx` no longer
deletes Eye's records, and the cockpit no longer scrolls sideways on a phone (GitHub's checks failed on that).

A supervised build run is designed in [docs/SUPERVISED-RUN.md](docs/SUPERVISED-RUN.md) and is not built. The showcase
plan ([docs/SHOWCASE.md](docs/SHOWCASE.md)) lists six tests with pass marks. Tests 1 and 3 passed, test 2 missed.

## Next
1. Land `stronger-claims`, then `cockpit-opencode-client`, which is rebased and passes the full suite.
2. Prose review: fewer false alarms still. Write new fresh edits for the next try, since these 60 are now seen.
3. OpenCode: capture the end of a one-shot turn (KI-003), then one live session that receives a warning (KI-015).

Later and not approved: showcase tests 3 to 6, a native-client trial on harder cases, the five-user exercise, and the
Track B replay and isolation work.

## Owner questions
- Approve pass marks and a budget for showcase tests 3 to 6? The plan says "planned, not approved".
- Keep `register --build`, given it is slower and dearer than a simple rewrite and not more accurate? It adds quote
  checks, history and approval.
- Which client is the reference for OpenCode advisory parity?
- Should another campaign run after the field loop, with what budget and worker count?
- Study 3 needs the owner's consent for a real project's history. So far one short conversation was read and sent to
  SubQ for a register draft, with the owner's approval. Nothing from it is in this repository.

## Live branches / WIP
Run `git branch --no-merged main` and `git worktree list` for the facts. Purpose of each, as far as I can tell:
- `stronger-claims`: the session lock on protected files, the safety, prose and timing trials, the second look and
  the live review switch.
- `cockpit-opencode-client`: `eye open`, plugin settings for a shared OpenCode server, and dismissing review notes.
  Rebased onto `main` and reviewed. The original commit is tagged `backup/cockpit-opencode-2026-12-17`.
- `relay-plan-audit-brief`: one old brief, not merged.
- `eye-field.service` and `eye-campaign.service` are inactive. `.eye/field-v1` holds the field run, which may resume
  until 2026-12-18T04:37:29Z.

## Owed human passes
- Live client check: Claude Code ran live in the live trial. The last recorded live Codex run is in the 15 December
  pilots. No live OpenCode run is recorded in the docs.
- The five-person usability exercise has not run (target: 4 of 5 explain the rule, edit and check status unaided in
  five minutes).
- Independent isolation review for Track B is pending.
