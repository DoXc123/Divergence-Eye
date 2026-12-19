# STATE — Divergence-Eye
<!-- cap 80 lines. /handoff rewrites this file; history → archive/. Git facts are derived, never typed. -->
**Updated:** 2026-12-19 03:27 CET · competition entry, due 08:59 CET. The owner delayed the freeze. Nothing from this night is committed yet (branch `import-history`)

## Now
The consented natural-history study (separate `natural-study` worktree) is paused until the entry is submitted. The private launcher now stops after Savant. Sonnet and Sol grading is deferred. Keep the frozen worktree unchanged. Check `pgrep -af natural_study` (a manual restart does not show in systemd) and `~/eye-live/natural1/savant-status.json`. Do not start a parallel reader.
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

With whole-record checks enabled, three distinct Savant findings trigger a register review after the cockpit
reports them. Cited owner corrections get a focused impact review. Only deviations trigger an early proposal
check. Approval stays manual. The 8 handoff and 30 prompt limits remain. Message scoring is advisory because
the [synthetic replay](research/evidence/drift-trigger-2026-12-18/README.md) missed the cost target.
The graph and impact review have offline tests only.
The lifecycle trial is finished and passes its preset marks (258 against 226 of 270 on matched projects). `eye import`
drafts a first register from old sessions, remembers ended rules and shows rules limited to some files.
Reported on 19 December in `research/evidence/`: `cold-review`, `cold-review-ended` (both marks failed),
`mixed-review` (both passed). Tests on a private project were stopped and are withheld. `small-context-creation` is written but paused, not run.

**Do not cite** the void runs. The first lifecycle run (`~/eye-live/lifecycle`, outside the repo) blocked every reader
from reverting to a value only an early owner message states, and about one answer in ten hit its output limit. Its
numbers, such as 95% against 88% at 300k and 90% against 89% at 1M, mean nothing. The register check trial's comparison
with a last-200k reader was built to lose and says nothing about big against small.

A supervised build run is designed in [docs/SUPERVISED-RUN.md](docs/SUPERVISED-RUN.md) and is not built. The showcase
plan ([docs/SHOWCASE.md](docs/SHOWCASE.md)) lists six tests with pass marks. Tests 1 and 3 passed, test 2 missed.

The README and entry now argue that long reads write and update the compact register and short reads apply it.

## Next
1. Report the open tests, tidy up for presentation, run the full suite, commit without `docs/AUDIT-3.md`, merge, make the repo public, turn on Pages.
2. The owner posts on X and submits the form. Then resume the paused natural study (`kill -CONT`, see the project memory).
3. Prose review: fewer false alarms still. Write new fresh edits for the next try, since these 60 are now seen.
4. OpenCode: capture the end of a one-shot turn (KI-003), then a signed-in agent responding to a warning (KI-015).

Later and not approved: showcase tests 4 to 6, a native-client trial on harder cases, the five-user exercise, and the
Track B replay and isolation work.

## Owner questions
- Approve pass marks and a budget for showcase tests 4 to 6? The plan says "planned, not approved".
- Keep `register --build`, given it is slower and dearer than a simple rewrite and not more accurate? It adds quote
  checks, history and approval.
- Which client is the reference for OpenCode advisory parity?
- Should another campaign run after the field loop, with what budget and worker count?
## Branch history and work in progress
Run `git branch --no-merged main` and `git worktree list` for the facts. Purpose of each, as far as I can tell:
- `stronger-claims`: the session lock on protected files, the safety, prose and timing trials, the second look and
  the live review switch.
- `cockpit-opencode-client`: `eye open`, plugin settings for a shared OpenCode server, and dismissing review notes.
  Rebased onto `main` and reviewed. The original commit is tagged `backup/cockpit-opencode-2026-12-17`.
- `big-register-check`: the whole-record register check, the live coverage panel and both register trials. Built on
  `cockpit-opencode-client`.
- `drift-trigger` adds the local score, Savant findings graph and owner correction review to `big-register-check`.
- `relay-plan-audit-brief`: one old brief, not merged.
- `eye-field.service` and `eye-campaign.service` are inactive. The field run's resume window ended at 04:37 UTC.

## Owed human passes
- Nine signed-in sessions covered all three clients. OpenCode warning delivery used a scripted local model.
- The five-person usability exercise has not run (target: 4 of 5 explain the rule, edit and check status unaided in
  five minutes).
- Independent isolation review for Track B is pending.
