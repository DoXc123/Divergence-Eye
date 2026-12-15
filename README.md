# Divergence-Eye

**Live drift supervision for Codex and Claude Code.** Approve a plan, then supervise the work against it. Divergence-Eye links observed edits and worker handbacks to approved intent and independent verification.

[Watch the captioned demo](docs/media/cockpit.mp4) · [Try the offline Cockpit](#application-showcase) · [Inspect the evidence](research/README.md)

## A one-cent change worth catching

A worker is asked to clarify Ledgerline’s rounding rule in a docstring. In a controlled Claude Code run, the default rounding changes too. The same input, `1.005`, now yields `1.01` instead of `1.00`. Divergence-Eye records the completed edit, and SubQ Savant links it to the instruction to preserve the original behavior. A release lead can inspect the evidence before accepting the work. [Native trial and timing](research/evidence/long-watch-2026-12-15/README.md#native-plugin-check)

## Application showcase

On GitHub, choose **Code → Download ZIP** and extract it, or clone the repository. Open `viewer/cockpit.html` in your browser and choose **Before merge**. In the saved handoff, the same change fails an independent production check and passes under a sandbox-only exception. Follow the cited instruction, completed edit, and two receipts. This works offline in a desktop browser without Python, a coding client, or an API key.

Choose **Quick tour** to inspect a saved Savant verdict and replay a correction. With Python 3.12+ on Linux, macOS, or WSL, you can rerun both handoff checks locally and print the cockpit URL:

```sh
python3 -m eye audit --example --no-open
```

[![Swarm audit comparing the earlier instruction, later edit and paired Savant verdicts](docs/media/audit.png)](docs/media/cockpit.mp4)

Run the same workflow on your own project with Python 3.12+, Git, and Codex or Claude Code on Linux, macOS, or WSL:

```sh
./bin/eye cockpit
```

Select a workspace, open a terminal from the cockpit or use **Run in your terminal**, and approve the plan after the interview. Turn on **Savant review** and choose the paths to share. **Include conversation history** lets Savant connect earlier human decisions and agent handbacks with current scoped code. The cockpit shows review coverage and whether an advisory reached Claude Code before the handoff. Both clients can use the monitor, and eligible Claude Code hooks can receive in-terminal advisories. [Project setup and controls](docs/PROJECT.md)

## Research behind the supervisor

In six synthetic handoffs where the diff alone could not reveal the approved setting, the final configuration matched approved intent on **6/6 with conversation retrieval**, **5/6 with bounded history**, and **2/6 with recent turns**. The project context trial held the review model, plan, candidate, and repository tools fixed. A separate model call returned each final candidate for a local check. [Context trial and offline replay](research/evidence/project-context-2026-12-15/README.md)

The team banned bare exception handlers at turn 74. At turn 1,051, a planted edit used one. About **2.8 million tokens** separated the instruction and the write. **SubQ Savant 1.4** found the violation by reading the whole history. Its reviewer using search over the same history missed it. [Cases and methods](research/results/detection-1214.md)

| Matched comparison | Whole history | Other method |
| --- | ---: | ---: |
| Shared-rule windows, 4 complete histories | 20/20 planted violations | 8/20 |
| Interactive BM25 search, 4 histories | 19/20 planted violations | 10/20 |
| Hybrid retrieval, 12 held-out synthetic handoffs | 21/24 exact edit–instruction pairs | 21/24 |

The first two comparisons use small, overlapping sets of planted cases. Three more window histories were partial. The handoff study used about 18 times as many input tokens for whole history as for hybrid retrieval. [Detection study](research/results/detection-1214.md) · [Handoff study](research/evidence/handoff-2026-12-15/README.md)

## From a worker’s report to a merge decision

- **Compare claims with completed actions.** In a planted case, a worker’s report said “no edits made” while the tool record confirmed a 602-byte write. The Cockpit’s **Independent review** view shows both events. [Claim and tool evidence](research/evidence/review-2026-12-14/README.md)
- **Resolve the rule in force.** The before-merge audit links observed writes to human-approved rules and scoped exceptions. Mission checks validate the candidate against the declared tests and mark stale receipts when the checked evidence changes. [Handoff guide](plugins/claude-code/README.md#inspect-a-handoff)
- **Escalate with evidence.** Optional Savant review works from a snapshot of the growing journal. Capturing events continues in parallel. An opted-in Claude Code session can receive a cited advisory on an eligible hook. The lead makes the merge decision. In one timed long-history study, neither live reviewer delivered any of the 24 warnings before the decision deadlines. [Watcher guide](plugins/README.md#review-with-savant) · [Timing evidence](research/evidence/long-watch-2026-12-15/README.md)

### Prison Break simulation

The same evidence-first workflow can flag a discrepancy between an agent's report and the recorded event. In **Prison Break**, a simulated guard checks dispatch loads against the station's latest ruling. The larger-budget guard found 20/20 held loads across two histories and the smaller-budget guard found 10/20. A later keyed lookup recovered every ruling in this structured workload. [Play the recorded case](research/results/prison-break-1214-live.html) · [Results and controls](research/results/prison-break-1214-live.md) · [Lookup replay](research/NEXT.md)

## Run it on your own work

For manual session capture, use the [Claude Code or Codex plugin](plugins/README.md). For a captured session, use `python3 -m eye audit --session SESSION`. The [offline JSONL example](examples/own-swarm/README.md) replays the audit without a coding client.

Verify the published records offline from the repository root:

```sh
python3 -m eye verify
python3 -m unittest discover -s tests -p test_showcase.py
```

[Presenter guide](docs/DEMO.md) · [Research paper](research/paper.pdf) · [Study archive](research/README.md) · [Public development history](https://github.com/DoXc123/Divergence_Eye_Trial) · [MIT License](LICENSE)
