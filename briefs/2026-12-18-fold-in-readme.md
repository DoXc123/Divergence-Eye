# Fold in: README lead, lifecycle rescore and the Jingle Jangle demo

Written 18 December 2026, 19:50 Berlin, by a Claude session working from `Tensoric-Compression`.
**Folded in on 18 December, branch `readme-and-install`.** The README now leads with the detection result, and points 1 and 3
below are settled. Point 2 is open: `docs/COMPETITION.md` and its PDF are still uncommitted and wait for the owner.
The text below describes the state before that.
The contest closes 19 December, 08:59 Berlin. Intended category: Best Agent Workflow.

## What I changed
| File | Change |
|---|---|
| `README.md` | New opening "Why it reads the whole history" in place of "When should Savant read the whole history?". The lifecycle row in "What the tests show" has the new 3M numbers |
| `docs/REGISTER-LIFECYCLE-EVALUATION-2026-12-18.md` | Rescored with 181 of 192 runs (was 168). Added an "All sizes" row, measured token sizes and what the missing runs could change |
| `docs/LIMITS.md` | Lifecycle line: 181 of 192, and what is still open |
| `docs/EVIDENCE-SHORTLIST.md` | Run count, and the largest single read corrected from "~3.6M" to 3,424,954 measured tokens |
| `research/evidence/register-lifecycle-2026-12-18/README.md` | Status is now "incomplete, not running now". 181 runs, $35.09 |

I did not touch code, tests, `STATE.md`, `docs/CLAIMS.md`, `docs/COMPETITION.md` or the PDF. Every other uncommitted
file was already there.

## The numbers and where they come from
- **Lifecycle, matched projects:** 219/230 against 192/230 over 23 projects. Whole history won 20, tied 3, lost none.
  At 3M: 47/50 against 42/50 on 5 projects.
- **Preset marks:** all pass on the recorded runs, so the scorer prints `passed: true`. **Do not call the trial passed.**
  Eleven runs are missing: seven at 300K, four at 3M. If the missing whole-history run at 3M (`clinic`) scored zero and
  the missing windowed one (`meters`) scored ten, the 3M lead would fall to 5 points, below the 15-point mark.
  1M and 2M have no missing runs.
- **Sizes:** the "3M grown by 20%" updates measured 3.08M to 3.18M input tokens at the API. The 3.42M read is project 4 of
  the long-watch study. Keyword search and owner messages alone also found its six errors, and it finished too late to warn.
- **To reproduce:** copy `~/eye-live/lifecycle2` to a scratch folder, then
  `python3.12 -B -m tools.register_lifecycle_trial score --out COPY`.

Checked afterwards: `tests.test_release` and `tests.test_project_app` (70 tests), `sh bin/eye verify`, and the links in
the five files. The full suite was not run.

## Decide before committing
1. **The README and the shortlist disagree.** `docs/EVIDENCE-SHORTLIST.md` lists the lifecycle trial under "Mention, do not
   lead with". The README now leads with it, marked incomplete. Either finish the 11 runs (live, needs the owner's go), move
   the detection row (35/35 against 20/35) to the top, or change the shortlist.
2. **The signed entry is behind.** `docs/COMPETITION.md` still says 90.0% vs 80.0% at 3M and "Preset scoring clears 1M and
   2M, not 3M". The owner signed it, so I left it. After an edit, rebuild the PDF with `node tools/render_entry.cjs`.
   It also still opens with the question the README dropped.
3. `docs/PLAN-SCORE-2026-12-18.md` (re-audit section) also says 3M has not cleared its mark.

## The Jingle Jangle demo
`~/projects/jingle-jangle`, branch `thin-pipeline`, also uncommitted there: `supervision/`, and edits to `README.md`,
`STATE.md` and `.gitignore`.

- `supervision/register.json` proposes eight rules: four from the owner's messages, four from the project's own rules.
  `supervision/plan.json` has two milestones and pins both test files by hash.
- `python3 supervision/rehearse.py` works on throwaway copies. Three **planted** mistakes were caught and the unchanged copy
  was accepted. No model was involved. It shows that the checks work, not how often agents make such mistakes.
- The owner had not approved the plan when this was written (no `.eye` in that project). To approve it and start:

```sh
cd ~/projects/Divergence-Eye
P=~/projects/jingle-jangle
sh bin/eye mission --root $P approve $P/supervision/plan.json --registry $P/supervision/register.json --hash 65fb937e5b1bcc4086579a58bb5af4e1b796c3aa941ec9974022618bbfabc356
sh bin/divergence --project $P --client claude-code
```

The approval was tested on a copy. The last command was not tested. Editing the plan, the register or a pinned test needs a
new hash from `mission inspect`.

**Still to do:** this README does not mention Jingle Jangle. Add a short section with a link once that repo is public, and
say that the mistakes were planted.

## Running now, leave alone
- `tools.register_audit_trial` (process 1307980, `~/eye-live/audit25`) is live on the shared Savant key. It is slow, not
  stuck: 100 calls by 19:50, no finished run saved yet. An earlier process ended before 19:26 and this narrower run
  (`--family library --arm combined`) was started at 19:17 by another session.
- An old `my-app` cockpit page (process 189941) is still open. Its session is stale and it does not hold the supervisor lock.
- The Tensoric seed campaign is paused by `runs/thin-slice/night/STOP` in that repo. Do not remove the file.

## Suggested order
1. Decide the three points above.
2. Make a short branch (never commit to `main`). Commit the five files here separately from the older edits. The last four
   depend on files that are themselves untracked or already edited, so review each diff whole.
3. Run the full suite, then `/ship`.
