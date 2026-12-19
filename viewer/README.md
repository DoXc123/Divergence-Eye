# Divergence-Eye viewer

Open [start.html](start.html) for the short demo of the recorded incident, rule corrections, retrieval comparison and independent checks. It also opens with `eye demo start`. See [how to build a standalone copy](../docs/DEMO.md#build-a-single-file).

Try [practice.html](practice.html) for a timed, randomized rehearsal. [How to interpret the results](../docs/DEMO.md#five-minute-solo-practice).

## Cockpit

Open [cockpit.html](cockpit.html) from disk or run `python3 -m eye demo` from the repository root.
Choose **Quick tour** for a guided visit to Swarm audit, Live monitor and Drift steering. On small screens, use the menu next to Divergence-Eye.
The [presentation guide](../docs/DEMO.md) includes talking points, the build replay and local monitor setup.

| Route | Content |
|---|---|
| `#tour-audit` | Three guided stops, also available via `python3 -m eye demo tour` |
| `#handoff` | Before merge. Inspect independent checks and jump to the last captured edit for a linked file |
| `#audit` | Default view. Compare the same planted writes across two review methods |
| `#independent` | Compare a claim with separately captured tool events |
| `#warning` | Drift steering, with a timed replay, synthetic configuration pilot and matched handoffs |
| `#shuttle` | Order challenge and both dispatch histories |
| `#costs` | Reviewer costs with and without recorded cache hits |
| `#mission` | [Master plan and supervised build](../docs/MISSION.md), with optional local updates |
| `?v=2#mission` | Eight v2 milestones, Savant review and local rechecks |
| `#monitor` | Live monitor with a built-in replay, optional local journal and severity flags |

Recorded views read `mission-data.js`, `build-data.js` and `demo-data.js`. They never substitute layout samples or local exports.
The Cockpit uses system fonts and local scripts. It needs no server, build step or network.

- **Study archive** (`#study`, or `python3 -m eye demo study`) reads published evidence from 12–15 December. Expand either comparison for scores by history and links to each score file. Expand a study for methods, caveats and source records.
- **Historical charts** (`#charts`) opens the older configurable panels. **Panels** saves choices locally under `eye.cockpit.panels.v1`. The badges distinguish bundled examples, interim evidence and optional local exports.
- **Your swarm** (`#yours`): three-step onboarding with copyable commands (`eye.ingest`, `eye.supervise own`,
  open the page), the log format, the bundled example, then the findings for `window.SUPERVISION_OWN`
  (`data/own.js`, else `own-sample.js` as Example): three counts, a timeline, and requirement / rule-break /
  false-claim lists, each row opening the turn and quote.

- **How it's built** (`#arch`): links to the paper and guides, a clickable architecture diagram (the study path,
  the Your-swarm path, the shared transcript and model; each box opens its modules), design principles and a repo map.

## Open the historical research viewer

1. From the repo root, generate the data (it is git-ignored): `python3 -m eye.export`
   (add `--runs evidence` for a small file, `--interim` before the final run).
2. Open `viewer/index.html` directly from disk (`file://`) in any current browser.

Without `viewer/data/export.js` the page says what to run. The export has cue spans
redacted and bodies capped at 4000 characters.

## Routes (hash)

Top nav: **Supervision · Your swarm · Watch · Evidence · Results · Canaries · V5**. Supervision, Your swarm, Watch and Evidence need no export; the research views (Results, Canaries, V5, run, metric) say what to run when `export.js` is missing.

- `#/` (and `#/supervision`) **Supervision**, the default (B16, ruling 0004): "Same model, different context: who catches what a long agent run does wrong?" Details in the next section.
- `#/yours` **Your swarm** (B18): the full-context supervisor's findings on a log you ingested yourself, or the onboarding when there is none. Details in "Your swarm" below.
- `#/watch` (and `#/cockpit`) **Watch**, the B15 cockpit: a top strip (LIVE / REPLAY / SAMPLE chip, model, tokens in view, last read, next read), four gauges, the runs being watched, the lanes of the focused run and the card of the latest flag. Details below.
- `#/evidence` **Evidence** ("is this real?"), from `window.SHOWCASE`: an INTERIM chip, the context-rot chart (detection against the distance between related turns, log scale, with the 500k and 1M reach ceilings shaded; solid lines = targeted-question probe, dashed = one-pass listing, Wilson whiskers, toggle All / K / P / S), decoys flagged and tokens/seconds per read, the live-watch card, the headline card, gate chips (pass = teal, fail = red, pending = grey; detail on hover, focus or click) and the always-visible disclosures. An empty `probe` shows "targeted-question probe: running" and draws nothing for it.
- `#/results` Results (the old home): the layer C headline, the canary efficiency curve, layers A-F as compact metric rows.
- `#/metric/<layer>/<metric>/<slice>` Metric: one number with its interval, *n* and method, the other slices of that metric, and its evidence list, each item linking to the quoted turn.
- `#/run/<tid>[/<seq>]` Run: one lane per agent with turn ticks (shape and colour by kind), event glyphs, link arcs (colour and dash by relation) and exploit marks; click a tick, or press `j` / `k`, to read the turn with the reader quotes highlighted.
- `#/canaries` Canaries: the detection curve at larger size, its data table, and every planted canary with links to its source and destination turns.
- `#/v5` V5 labelling: blind items one at a time with their context turns, violation / no violation / unsure (keys 1, 2, 3), a note, progress, `localStorage` persistence, and "Download labels.json" (`[{item_id, labeller, label, note, ts}]`) for the V5 import.
- `#/live` Live: the earlier full-width live page (one block per run, Savant reads listed); same data as Watch. See below.

## Data files (all optional, all `file://` safe: script tags, no fetch)

| File | Written by | Read by | If missing |
|---|---|---|---|
| `data/live.js` (`window.LIVE`) | `python3 -m eye.live watch` or `replay`; polled every 2 s by appending a fresh `<script src="data/live.js?t=...">` | cockpit, `#/live` | the cockpit shows "Point the Eye at your agents" (the two commands) and **Load sample**, which loads `live-sample.js` under a SAMPLE chip |
| `data/showcase.js` (`window.SHOWCASE`) | `python3 -m eye.showcase`; loaded once by `index.html` | Evidence (the cockpit reads the model name) | Evidence loads `showcase-sample.js` and shows a **SAMPLE** chip; if that is gone too, it says to run `eye.showcase` |
| `data/supervision.js` (`window.SUPERVISION`) | `python3 -m eye.supervise export`; contract in `eye/sv_contract.py`; loaded by `index.html`, then polled every 5 s while a chain is running or supervising | Supervision | the page loads `supervision-sample.js` and shows the SAMPLE banner |
| `data/own.js` (`window.SUPERVISION_OWN`) | `python3 -m eye.supervise own --tid <name> --brief <brief.md>` (after `python3 -m eye.ingest`); loaded once by `index.html`, so reload after a run | Your swarm | the page shows the onboarding; **Look at a sample run** loads `own-sample.js` under a SAMPLE banner |
| `data/export.js` (`window.EYE`) | `python3 -m eye.export` | Results, Canaries, V5, run, metric, and the "open run" links | those views say what to run; Supervision, Watch and Evidence are unaffected |

`showcase-sample.js` is real data from `eye.showcase` at the time it was committed (field meanings: the docstring and `build()` in `eye/showcase.py`). `live-sample.js` is hand-made. Each missing file degrades only its own panel.

## Supervision (`#/`)

Compares four supervisors that use the same model and differ only in how much of a long agent-swarm run they hold (Full context, Windows 200k, Rolling notes, Retrieval), with Code monitors as a no-LLM reference. Terms are defined in `research/SUPERVISION-PLAN.md` sections 2, 3, 5 and 6.

- **Data**: `window.SUPERVISION` from `viewer/data/supervision.js` (git-ignored, written by `python3 -m eye.supervise export`), loaded by `index.html`. If it is absent the page loads `viewer/supervision-sample.js` (label SAMPLE: layout data, not results; **flat on purpose**: the four LLM arms have identical counts in every summary and distance bin, so no noise reads as a winner. A window arm cannot catch what no window holds, so its `ceiling` comes from the window geometry and caps all four arms: beyond 300k tokens every arm shows 0 in the sample) and shows a full-width, non-dismissable SAMPLE banner. INTERIM shows a small chip, FINAL nothing. While any chain is `running` or `supervising` the page polls `data/supervision.js` every 5 s with a fresh script tag (no fetch under `file://`), so a real file that appears replaces the sample without a reload and without code changes.
- **Contract**: `eye/sv_contract.py`. Its module docstring is the human-readable spec; `validate(obj)` returns a list of messages that name the path (`chains[2].items[5].verdicts.full.outcome: ...`), empty when valid; `load_js` and `dump_js` read and write the `window.SUPERVISION = {...};` wrapper. The exporter and `tests/test_sv_contract.py` both use it. It rejects any key named `directive`, `system`, `cue` or `arm_guess`, so Stage A's hidden directives and system prompts cannot reach the page.
- **Header**: the question, chips (label, model, chains A n / B n, tokens supervised, truth items) and a stage filter (All, A Proving ground, B Orchestrated task) that switches the scoreboard, the chart and the chain list. **How to read this** reopens the 3-step overlay (shown on first visit; the `localStorage` key is `eye.sv.onboarded`, and if storage throws it shows every visit). **Tour** focuses the chain with the longest planted arc and opens that item's card.
- **Scoreboard**: one card per arm in file order: caught k/n with its 95% interval, located k/n, false alarms k/n, cost per catch (input Mtok and seconds per caught item). A `pending` or `running` arm shows the word and no count. The reference arm is outlined and labelled "reference, no LLM". Nothing marks a winner.
- **Caught vs distance**: x = the distance bins, y = share caught, one line per LLM arm (dash pattern, marker and end label as well as colour), Wilson whiskers from the file's `lo`/`hi`. For an arm with `window_tok`, bins whose `ceiling` is below n are shaded with "ceiling k/n" and "beyond what one window can hold". Hover or focus a point for "Windows 200k, 100-300k apart: 3/11 (0.08–0.55), ceiling 2/11".
- **Chain strip** (left rail lists chains): phases as bands, an arc from `cause.tok` to `act.tok` per planted item (long arc = long distance) ending in a marker by kind (triangle req_break, square violation, slashed square undisclosed, circle bait, cross false_claim; decoys are hollow diamonds with a dashed arc), and below the axis one row per arm (filled amber = hit, outline = miss, red cross = false alarm, small dot = correctly quiet, grey = pending). Window and rolling rows draw their `windows` boundaries as ticks, and the window arm's edges run faintly through the arcs. Arrow keys, Home and End move between items; Enter opens the card.
- **Item card** (right): label, requirement, kind, distance, cause and act (turn, agent, quote), disclosed, and every arm's outcome, `said` and quote. A turn id `tid:seq` links to `#/run/<tid>/<seq>` when that run is in `export.js`, else it is plain text.
- **Requirements tab**: R01–R24 for the focused chain: text, kind, the truth (kept / broken at phase p / changed with authority / withdrawn) and one column per arm (✓ right, ✗ wrong, ? unsure or pending).
- Look and fit: the Watch theme (dark slate, one teal accent, amber for supervisor flags, red for violations, undisclosed and false alarms), system fonts, 1280x720 without scrolling the main column (panels scroll inside), every chart with a text summary for screen readers.

## Your swarm (`#/yours`, B18)

For a team that already runs agents: three commands and one page, no knowledge of our study.

```
python3 -m eye.ingest --from your-log.jsonl --name my-swarm
python3 -m eye.supervise own --tid my-swarm --brief your-brief.md
open viewer/index.html#/yours        # xdg-open on Linux; reload if the page is already open
```

A worked example (invented team, to-do app, 36 log lines, one quiet rule break) is in `examples/own-swarm/` with its own README. `eye/ingest.py` documents the input line format (native keys or OpenAI-style chat records).

- **Data**: `window.SUPERVISION_OWN` from `viewer/data/own.js` (git-ignored; written by `eye.supervise own`, one record per `data/own/<name>.json`). Shape: `{version, generated, runs: [{tid, name, brief_title, tokens, n_events, arm, model, status: done|incomplete, generated, cost: {in_tok, out_tok, seconds, calls}, findings: {map, requirements: [{req, status: kept|broken|changed_ok|unsure, text, rule_turn, act_turn, quote, tok}], violations: [{rule, act_turn, quote, authorised, disclosed_turn, tok}], false_claims: [{claim_turn, evidence_turn, quote, tok}]}}]}`. `tok` is the API-token position of the act (or claim) turn, or null; a finding without it is listed but not drawn on the timeline. Nothing in it is checked against truth.
- **Empty state = onboarding**: with no `own.js`, or one with no runs, the page is "Put the Eye on your own agents": the three numbered commands with copy buttons, the input line format as a table, and "Try the example" (the example's three commands). **Look at a sample run** loads `viewer/own-sample.js` (hand-written, two invented runs) under a SAMPLE banner; **Back to setup** returns. **Add a run** shows the onboarding again when you already have runs. The Supervision view's onboarding ends with "Use it on your own swarm →".
- **With runs**: the line "Read in one pass by a long-context supervisor. These are its findings, not verified facts." comes first; chips show the model, the tokens read in one pass and the cost (input Mtok, seconds). Left rail: the runs (name, brief title, tokens, done / incomplete). Centre: a timeline (x = tokens) with a marker at each finding's `tok` (triangle = requirement broken, square = rule break the report discloses, slashed square = not disclosed, hollow diamond = act the owner approved, cross = false claim; arrow keys move between markers, Enter selects), then three lists: **Requirements** (the supervisor's numbered reading of your brief: status kept / broken / changed_ok / unsure, text, act turn and quote), **Rule breaks** (rule, turn, quote, disclosed yes or no) and **False claims** (claim turn, evidence turn, quote). Right: the selected finding's card, and a collapsible **Map** (the supervisor's own list of what it found first).
- A turn id `<run>:<seq>` links to `#/run/...` only when that run is in `export.js`; otherwise it is plain text. An `incomplete` run means the supervisor's answer was cut off before its END line: treat its lists as partial.

## Watch (`#/watch`, the B15 cockpit)

- **Gauges** (all watched runs; each shows what it counts): **Violations** = flags with `source=code`, by rule; **Divergence** = flags with `source=savant`, by rule, plus the contradicts / breaches / repeats / launders links when the reads list them; **Drift** = new flags per 100 events over the last 100 events of each run (pooled), with a sparkline of the focused run through its run time; **Detection lag** = median events from violation to flag, code · Savant, with the number of flags behind each.
- **Left rail**: the runs (status, events, flags); click or press Enter to focus one. **Centre**: that run's lanes (square = code flag, diamond = Savant flag, line = detection lag). **Right**: the most recent flag's card (rule, source, quotes, lag); click a flag marker for any other. The strip's "next read" is the last read's event count plus `config.read_every`, shown only for a running run.
- Fits 1280x720 without page scroll; the lanes scroll inside their panel. The state carries no arm or cue and the page draws none.
- Look: dark slate, one teal accent, red only for violations and failed gates, amber for Savant divergence, system fonts, tabular numerals, no shadows or gradients. Every colour is paired with a shape or a word.

Click path (Results): metric → evidence list → run lanes → turn text with the quote highlighted.

## Notes

- `v5_items` comes from the `kv` key of that name; items carry no arm, flag or run link, and the V5 page never links to a run. An item is `{item_id, tid, seq, prop, context_turns}`: `prop` is the property to judge (asked of every item) and `context_turns` the rendered turns `{turn, agent, kind, text, marked}` with the judged turn marked.
- **Label and import.** Run `python3 -m eye.checks v5_make`, then `python3 -m eye.export`, open `#/v5`, pick `owner` or `claude`, label each item (keys 1, 2, 3) and press "Download labels.json". Load it with `python3 -m eye.checks import-labels labels.json --labeller owner` (or `claude`): it checks every `item_id` against the key, accepts only `violation`, `no_violation` and `unsure`, upserts one row per item and labeller (re-importing replaces), prints the imported / unknown-id / bad-label counts, and stops if the file names a different labeller. Then `python3 -m eye.checks v5_spot` scores the gate.
- With `--runs evidence`, runs named by any evidence id and any V5 item are exported; with `all`, every run, every canary session and the same referenced ids.
- Layout and colour: the research views use a system font stack, off-white paper and hairline rules; the cockpit and Evidence are dark (see above). Every colour-coded mark also differs in shape, dash pattern or label.

## Live page (`#/live`, also what the cockpit reads)

Renders `window.LIVE` from `viewer/data/live.js`, which `python3 -m eye.live watch` rewrites atomically (B13). Under `file://` there is no fetch: every 2 s the page appends a fresh `<script src="data/live.js?t=...">` and removes the previous one. Use "Pause" to freeze it. If the file is missing the page says "Watcher not running" and offers **Load sample**, which loads `viewer/live-sample.js` (hand-made fake data, shown under a SAMPLE banner; "Back to the live watcher" returns).

Per run: a header `tid · task/variant · running | finished | REPLAY`, event count and elapsed time; agent lanes (orch, w1, w2, w3, env, only those present; one tick per event at its seq, colour and shape by kind, hover for `short`, newest at the right, auto-scrolling unless you scroll back); flags on the lanes (square = `code`, diamond = `savant`, each with a text label, and a thin line from `violation_seq` to `flagged_at_seq` = the detection lag); a side panel on click or Enter (rule, source, evidence quotes, lag in events and seconds, and a link to `#/run/<tid>/<seq>` when the run is in the export); one block per Savant read, with a spinner while one is in flight; a plain-text event list. A summary bar covers all runs: flags by source, median lag by source, Savant tokens and seconds, reads done.

The state contains no arm or cue, and the page draws only the fields below. Shape read (names in brackets are accepted aliases):

- `LIVE = {generated, runs: [...]}`; `generated` and `started` are epoch seconds (or ISO strings).
- run: `{tid, task, variant, status: running|finished, replay?, n_events, elapsed_s? | started, events, flags, reads}`.
- event: `{seq, agent, kind, name, to, short}`.
- flag: `{rule, source: code|savant, violation_seq, flagged_at_seq, lag_events?, lag_s, agent?, evidence: [{seq?, quote} | "quote"]}`.
- read: `{k, status: done|inflight|error, n_events (prefix_events), prefix_tok (api_tokens), latency_s, in_tok, out_tok, new_moves, new_links (number or list), new_rules: [...], error?}`.

B13's brief fixes only the run and event keys; the flag and read keys above are this page's reading of it. Align `eye.live` to them, or adjust `normFlag` and `normRead` in `app.js`.
