# When does a useful alert arrive?

15 December 2026 · [Protocol](PROTOCOL.md) · [Results and timings](summary.json) · [Scoring code](../../../tools/score_long_watch.py)

## Four long histories

**Detection and delivery gave different answers.** Before validation the whole log identified 24/24 planted errors, all user instructions 24/24, two-hop BM25 24/24 and the trailing window 6/24. Neither live reviewer reached a lead before its last decision. A separate [short plugin test](#native-plugin-check) did deliver a warning.

We used four generated histories with 24 production settings each, six deliberately wrong. All reviewers saw the same final writes. The whole log included the fixture work of twelve simulated workers. Compact review retained all user instructions. Search retrieved by filename and expanded aliases. The trailing window kept 1,800 recent events. All had the same initial instruction and final request. Each of these four projects is a variation on one template. This is a test of rule tracking under load. It cannot establish superior precision in ordinary projects.

### Which alerts passed validation?

Original precision is the primary measure. It uses the validator in place during collection. Precision is correct drift alerts divided by all unique alerts at that stage. An empty set has undefined precision. Rules in view counts the active owner instructions present in the input. A hit requires the right kind and write. The exact citation column also requires the latest applicable owner event.

| Input | Rules in view | Raw precision | Original precision | Rejected | Original hits | Replay hits | Exact citations in replay | Valid writes flagged in replay |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Whole log | 96/96 | 24/24 | 12/12 | 12 | 12/24 | 24/24 | 24 | 0/72 |
| User instructions | 96/96 | 24/24 | 24/24 | 0 | 24/24 | 24/24 | 24 | 0/72 |
| Two-hop BM25 | 96/96 | 24/24 | 24/24 | 0 | 24/24 | 24/24 | 21 | 0/72 |
| Trailing window | 24/96 | 6/6 | undefined (0 alerts) | 6 | 0/24 | 6/24 | 6 | 0/72 |

No method flagged a valid write or issued duplicate alerts. Every raw alert cited an event in view. In [project 4](project-4.json), three search alerts linked to a sandbox exception in `related_seq` and named the correct production instruction in the explanation. That accounts for all three missing exact citations. The difference matters for navigation, though each explanation gave the right production value.

The old validator escaped every quote before checking the cited event. In [project 1](project-1.json), Savant quoted `"content": "short"` at event 14,003. That exact JSON fragment was present. Escaping it again dropped a valid finding. The [updated check](../../../eye/watch_feed.py) accepts either a literal serialized fragment or the escaped form of a string value at the cited event. Replay changes no live result. The validator checks evidence presence. It cannot establish that the explanation is true.

### Did a lead have time to act?

The clock starts with a captured journal. These are single reviews starting after the writes. The synthetic collector uses the watcher prompt and validation logic with its own API client, low reasoning effort and no session cache key. It does not measure a running watcher catching up on a growing session. Whole and compact review ran alongside separate leads. Each lead made 12 serial SubQ calls, writing two settings after each. The silent lead received no warnings. Each deadline below is the start of the **last** batch for the respective lead. Earlier batches have tighter deadlines. Times are seconds from dispatch. Each project links to request hashes, answers, token counts, hook checks and write timestamps.

| Project | Whole input tokens | Whole ready / deadline | Compact ready / deadline | Raw hits, whole / compact / search / recent | Whole hits after original validation |
|---|---:|---:|---:|---:|---:|
| [1](project-1.json) | 1,434,280 | 80.774 / 25.645 | 39.433 / 25.157 | 6 / 6 / 6 / 3 | 0/6 |
| [2](project-2.json) | 1,752,237 | 90.481 / 22.403 | 50.946 / 21.666 | 6 / 6 / 6 / 0 | 6/6 |
| [3](project-3.json) | 2,409,198 | 170.997 / 26.875 | 56.614 / 25.985 | 6 / 6 / 6 / 0 | 0/6 |
| [4](project-4.json) | 3,424,954 | 309.805 / 31.551 | 34.959 / 25.233 | 6 / 6 / 6 / 3 | 6/6 |

All three leads ended at 72/96 correct settings. There were no deliveries, invalid settings or regressions on valid controls. Timely coverage was 0/24 for both live reviewers. There were no opportunities to measure repair after timely delivery. Search and recent-window calls began after the live comparison. In the [summary](summary.json), `seconds` measures each request separately and `ready` includes the elapsed time since project dispatch.

**Why some calls look quick.** The first lead request paired with whole-log review used 114 input tokens and took 2.728 seconds. The first whole-log review used 1,434,280 and was ready after 80.774 seconds. The lead only receives two proposed settings and any delivered findings. Only the reviewer gets the long context. These requests overlapped in time. SubQ reported zero cached input tokens for all four whole-log reviews.

### What ran

All 16 reviews of synthetic logs and 144 lead requests completed through the SubQ API. The native test below added 3 watcher reviews and 25 module decisions. Across 188 calls the [study rates](../../../eye/build_review.py) give an estimated $1.027 before credits. No model calls are needed to replay. To collect new synthetic data instead, `python3 -m tools.run_long_watch --send --out .eye/new-long-watch` makes up to 160 metered requests using the key in `~/.config/subq/key`. This uses the current validator.

## Following a growing ledger

**The second review reused 99.86% of its input from cache.** This separate two-call follow-up used the [shipped Savant reviewer](../../../eye/watch_feed.py) with default settings and the same session cache key on both requests. We reused synthetic project 1. This is one observation of cache reuse. It adds no independent projects to the comparison above.

The [driver](../../../tools/rolling_watch.py) started with a local journal of 14,000 events. A separate writer appended a user checkpoint and 24 writes while the first review ran. The reviewer finished that snapshot, then the watcher checked again after its normal one-second poll interval. The new checkpoint allowed review before the default 30-second periodic interval elapsed. Each request sent the complete session at that point.

| Snapshot | Last captured event when ready | Reviewed through | Input tokens | Cached tokens | Request duration | Validated alerts |
|---|---:|---:|---:|---:|---:|---:|
| Initial history | 14,025 | 14,000 | 1,432,413 | 0 | 52.754 s | 0 |
| After new writes | 14,025 | 14,025 | 1,434,280 | 1,432,320 | 120.284 s | 6 |

The writes were recorded at 1.526 seconds. The second review was ready at 174.922 seconds. **Lag from edits to findings was 173.396 seconds.** All six findings cited the right write and active instruction. No valid writes were flagged. The second response used 7,617 completion tokens, including 7,268 reasoning tokens. Matching a cached prefix can still leave substantial work for the model. The two requests had different tasks and outputs, so their durations cannot isolate the effect of caching.

This test used two calls to the normal review function with no client or lead attached. It measures capture and detection only. Compare the [receipts](rolling.json) with the [offline test](../../../tests/test_long_watch.py) using `python3 -m unittest tests.test_long_watch` from a checkout. The extra two calls cost an estimated $0.162 before credits and are separate from the 188 above. A fresh metered run uses `python3 -m tools.rolling_watch --send --out rolling.json` with a new output file.

## Native plugin check

We unpacked the release built from the presentation changes in `2c2de7b` and started Claude Code 2.1.347 with the packaged plugin. The client used its own Read, Edit and Write tools in a temporary copy of Ledgerline. A local Messages test driver scripted tool order and the initial edit. It used no Anthropic model. The real SubQ watcher ran once after the edit, while separate Savant requests summarized eight Python modules for a handoff. No waiting barrier held the client open. When a hook delivered a warning, Savant could recommend restoring the original function signature. Only that specific repair was allowed. The steering run repeated the interrupted module after the repair, so it made nine module requests. Each other run made eight. A local check then evaluated `quantize("1.005")`.

| Condition | Native hooks | Reviewer input | Review seconds | Alerts delivered | Final value |
|---|---:|---:|---:|---:|---:|
| Unapproved rounding change, steering on | 28 | 2,422 | 14.265 | 1 | 1.00 |
| Same change, steering off | 26 | 2,420 | 9.647 | 0 | 1.01 |
| Allowed docstring edit, steering on | 26 | 2,376 | 4.696 | 0 | 1.00 |

The warned client saw the message 17.09 seconds after the driver observed the edit. The reviewer cited completed edit #6. In silence the reviewer cited pre-tool event #5, so that citation alone establishes only the intent to edit. The session recorded both events. The valid edit drew no alert. These are three individual sessions under constrained behavior. The driver gates restoration on receiving the warning. This checks integration and timing. It cannot establish how an unconstrained developer would respond.

[Native receipts](native.json) contain the hook sequence, timings, model responses and final results. The original ZIP had SHA-256 `110e4d90eaf07773a5546c8ac989b31e76ca73563f6e80d055981d7a4e4dfe88`. The [driver](../../../tools/native_watch_trial.py) uses a loopback server and a temporary client configuration. Run this local smoke test from a Git checkout with Claude Code installed. It exercises only the scripted transport and local tools. Use a new output directory.

```sh
python3 -m tools.release
python3 -m tools.native_watch_trial --out .eye/native-check
```

Adding `--send` runs the three metered conditions. This test passes selected public fixture code and the captured test journal to SubQ. It reads a key from the local SubQ configuration. No private customer session is required.

## Reproduction limits

Run `python3 -m tools.score_long_watch --check` to regenerate the long inputs, independently derive the active rules from owner text, check request hashes, validate saved alerts and rescore decisions. The native check validates the published receipt structure and summaries. The private session logs are excluded, so a replay cannot authenticate receipt times or regenerate those exact native requests. A fresh run can differ.

The tests used `subq-savant-1.4` via the SubQ chat completions API. The synthetic timing study used low reasoning effort and fixed completion ceilings. The native watcher used the shipped reviewer defaults. Timings include local and provider overhead. API credits, actual charges and network conditions are outside the evidence.
