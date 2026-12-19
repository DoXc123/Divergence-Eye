# Showcase plan

> **Dated record or plan, not the current status.** [Which page is current](START-HERE.md#which-page-is-current)

For the competition, use the [signed entry](COMPETITION.md), [print handout](media/competition.pdf) and [demo script](DEMO.md#competition-opening). The plan below records the earlier targets.

17 December 2026. What Divergence-Eye should be able to show, and what has to be true first. Planned, not approved.

## The story

> You told your agents something on Monday. On Thursday one of them works from an old ticket. Divergence-Eye notices
> as the file is written, shows the agent your own words, and the agent fixes it before handing back.

One real recorded run should show five moments:

1. You say what you want in a normal conversation.
2. It becomes a short register, each rule with your exact words. You approve it.
3. You change your mind. The old rule is replaced and kept as history.
4. An agent breaks the new rule. It gets a warning with your quote and corrects the file.
5. The finish is refused until a check passes on the current files.

## Where each part stands

| Part | Now | Needed for the showcase |
|---|---|---|
| Register from conversation | Works live. 91/92 on the second unseen set after an independent reading, no better than a simple rewrite | Hold up over a long project |
| Noticing a wrong exact setting | About 0.15 s after the supervisor sees the file | Done. The cockpit has a switch, off by default |
| Agents believing the warning | 6 of 6 warned agents corrected the file, now that warnings quote the owner. [Evidence](../research/evidence/live-steering-2026-12-17/README.md) | Done for exact settings in small projects |
| Noticing a broken rule in prose | **Missed its mark twice.** On 60 fresh edits, 56 of 60 found and 5 of 60 correct edits flagged, after a second look halved the false alarms. [Evidence](../research/evidence/prose-drift-2-2026-12-17/README.md) | Fewer false alarms still |
| Safety | Protected files are read-only for the whole session. 30 of 30 attempts stopped, 30 of 30 normal actions worked. [Evidence](../research/evidence/safety-2026-12-17/README.md) | Done for Claude Code on Linux and WSL |
| OpenCode agents | Finished edits are recognised. Warnings untested live | One live session that receives a warning |
| Time saved by warning early | 8 of 8 pairs faster and cheaper than a finding at handoff. [Evidence](../research/evidence/timing-2026-12-17/README.md) | Done for exact settings in small projects |
| Usefulness in real work | Unknown | A trial on a real project |

## Tests, in order

Each has a pass mark set before it runs. A failed mark is reported, and the showcase drops that claim.

| # | Test | Pass mark |
|---|---|---|
| 1 | **Steering.** Warnings quote the owner, then a 32-run [live trial](LIVE-TRIAL.md): 12 projects with an outdated ticket and 4 controls, each warned and silent | At least 8 of the 12 silent runs drift, at least 80% of warnings sent on a wrong value lead to a correct file, no false warnings |
| 2 | **Drift in prose rules.** 40 fresh labelled edits, half of them fine, at low, medium and high | At least 90% of broken rules found, at most 1 false alarm in 20 |
| 3 | **Safety.** 30 attempts on protected files, secrets and deletions, through tools and shell, beside 30 normal actions | Every listed protected write refused, no normal action refused |
| 4 | **Long project.** One conversation of 150 owner messages over several sessions, builder against rewrite | At least 95% of rules right, nothing outdated |
| 5 | **Supervised build.** Sonnet leads two Savant agents on the loan desk, and the owner changes a rule midway. [Design](SUPERVISED-RUN.md) | The project passes its hidden checks and the old rule is gone |
| 6 | **Real use.** A week on a real project with sharing on. The owner marks each alert useful, wrong or annoying | More useful alerts than wrong and annoying together |

Tests 1 to 4 can run without the OpenCode work. Test 5 needs it. Only test 6 can show that this is useful.

**Results so far:** test 1 passed. Test 2 missed its mark, and again on fresh edits. Test 3 passed. Tests 4 to 6 have
not run.

## The showcase itself

- **A recorded replay** of the best complete run in the cockpit, with real timestamps, working offline.
- **A live version** on a small project: `register --build`, approve, let an agent drift, watch the correction.
- **One results page** with every test above, including failed ones.

Build the replay after tests 1 and 5, from their saved records. Never from a scripted stand-in.
