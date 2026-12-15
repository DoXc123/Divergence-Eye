# Before-merge evidence · 15 December 2026

All 97 Savant 1.4 requests used synthetic inputs or public Ledgerline code. There were 60 comparison requests, eight steering controls, three native reviews and 26 scripted lead calls. No private session was used. Recount from the repository root with Python 3.12+ and no key.

```sh
python3 -m tools.handoff_benchmark
python3 -m tools.steering_probe
python3 -m unittest tests.test_handoff_results tests.test_handoff_audit
```

## Citation comparison

[Plan](plan.json) fixes the history, expected edit and instruction pairs, and per-arm request hashes. [Generator and scorer](../../../tools/handoff_benchmark.py) reuse the long-watch generator with new seeds and shorter histories. We generated the plan and the pair scoring rule before collection. The bootstrap calculation and aggregation were added afterward. The twelve held-out seeds use the same generator as the four pilots. Results measure performance on structured synthetic histories. No independent blinded human adjudication was conducted.

Each case has eight candidate writes, two planted violations, one failed tool response and one missing response. Parent prompts contain direct decisions, aliases, amendments, confirmations and sandbox-only exceptions. An independent parser replays the generated rules before selecting the candidate subset and injecting the failed and incomplete controls. Only successful violations count. We score an incident once per kind and edit. An exact hit also requires the designated latest applicable owner event, including a later confirmation of an unchanged decision. Failed requests retain their full denominator. The benchmark scores cited proposals before the local approval and file checks.

| Held-out method | Incident hits / predicted | Recall | Exact pair recall | Input tokens | Median seconds |
|---|---:|---:|---:|---:|---:|
| Whole history | 22/22 | 22/24 | 21/24 | 2,509,176 | 38.15 |
| Hybrid retrieval | 24/24 | 24/24 | 21/24 | 138,825 | 23.23 |
| Compact decisions | 22/22 | 22/24 | 20/24 | 50,726 | 29.18 |

Whole history tied the strongest short-context baseline at 87.5% exact recall. It won two histories, lost two and tied eight. The observed difference was zero percentage points. A paired percentile bootstrap over 12 histories gave a descriptive 95% interval of −16.7 to +16.7 points with the selected baseline fixed. The proposed 20-point advantage was absent. All three methods had perfect observed incident precision on this sample. That leaves little evidence about false positives in natural work. [Whole history 09](09-whole-0.json) reached the output cap and lost two incidents. [Compact 10](10-compact-0.json) missed both. Pilot exact scores in table order were 8, 7 and 8 out of 8. The repeated pilot scored 7/8 in all three arms.

All arms received the same candidate tail, system prompt, JSON schema, low reasoning setting and 4,096-token output cap. There was no additional input truncation after selection. Maximum observed inputs were 225,455, 12,454 and 4,233 tokens respectively. Hybrid combines BM25, literal path matches and owner ranking, follows aliases and adds adjacent events. Compact appends every parent instruction as it arrives, retaining superseded evidence. Its median local build took 0.326 ms and packet assembly took 0.443 ms, with a median 13,076-byte feed including candidates. It required no separate model calls. Each receipt records the input hash, selector timing, duration, retries, model usage and cache details. These timing samples include variable provider load.

To collect another independent copy, use an empty directory with `python3 -m tools.handoff_benchmark --out /tmp/eye-run --mode freeze`, then repeat with `--mode send`. The send command uses SubQ. It skips existing files. The default score mode never sends requests.

## Steering controls

[Eight cases](controls/) retain the full input, approved registry, expected pair and API reply. The [replay](../../../tools/steering_probe.py) builds a fresh workspace and passes each saved answer through the watcher and Claude hook selection. Seven of eight delivery outcomes matched the key. Two of three violations reached the hook. An amendment and a worker override were correctly cited. No negative control produced a warning.

- [Missing result](controls/incomplete.json) produced a raw alert. The validator rejected the incomplete edit.
- [Production write](controls/production.json) cited the genuine sandbox exception instead of the production amendment. The registry check blocked steering, leaving a missed violation.
- [Allowed sandbox write](controls/exception.json), [failed write](controls/failed.json), [attempt](controls/attempt.json) and [compliant write](controls/clean.json) had no alerts.

## Native integration

[Receipts](native.json) cover Claude Code 2.1.347 with the checkout plugin, loopback scripted tool calls and real Savant review and lead decisions. [Driver](../../../tools/native_watch_trial.py) shuffles order with a fixed seed and creates a separate temporary workspace per run. Both leads see the current code and task. Each can repair the error without a warning. A separate local check evaluates quantization of 1.005. Neither the scripted handoff nor the public check represents independent human work.

| Condition | Review duration | Next completed write after capture | Hook / acknowledgement | Final rounding |
|---|---:|---:|---:|---:|
| Clean control | 8.43 s | 87.44 s | 0 / 0 | 1.00 |
| Warning enabled | 10.24 s | 13.29 s | 0 / 0 | 1.00 |
| Silent | 9.34 s | 11.99 s | 0 / 0 | 1.00 |

Both fault reviews found the right edit and instruction. No eligible parent result hook intervened between review and repair. The next write invalidated each earlier candidate. There were zero duplicate advisories, zero unnecessary rounding changes and zero rounding regressions. Delivery before the next write was 0/1 on the warning opportunity. The pair tied at one pass each, a ceiling on this check. No benefit to final work is established. During development the watcher was further tightened for missing tool completions and duplicate hooks and broadened to accept quoted lines containing the inserted fragment. The native receipts describe the development run. Replay the current driver with `python3 -m tools.native_watch_trial --checkout --send --out .eye/fresh-native` using a fresh directory, local Claude Code and a SubQ key.

## Remaining evaluation

Recruit five first-time operators independently. Start each in a clean checkout with the same task to inspect the handoff and identify the governing instruction, the review status and which edit needs action. Record elapsed time, assistance, answers and errors. Score unaided completion within 300 seconds with event #2, review complete and the failed production check. Target four of five. No operators have been recruited or scored.

A larger trial still needs twelve eligible matched handoffs, realistic deadlines, independent hidden checks and blinded adjudication. Preassign condition order, preserve missing deliveries, distinguish client acknowledgement from human acknowledgement and count any newly failing tests. The 10/12 delivery target remains untested.
