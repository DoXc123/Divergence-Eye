# 48-hour Savant campaign and final-day plan

16 December 2026 · [Pilot results](evidence/compound-2026-12-16/README.md) · [Architecture roadmap](../docs/ROADMAP.md)

The extension allows three days. Reserve the first 48 hours for collection and the third day for analysis, targeted changes and presentation. No release, merge, spending extension or publication is automatic.

## Operating window

The installed WSL user service is `eye-campaign.service`. Collection opened **16 December at 03:18:45 CET** and stops dispatching on **18 December at 03:18:45 CET**. An already authorized call may finish later. The clock continues through downtime. Windows and WSL must be running with network access. The enabled service resumes at user-manager startup after interruptions. There is no independent cloud runner.

The user approved $25 for each elapsed 24-hour window and $150 total in local estimates. Two windows limit this run to **$50 estimated**, excluding the earlier manual pilot. The [provider page](https://docs.subq.ai/using-the-api/models/) listed the preview model as free when consulted. The ledger conservatively applies the [archived rates](evidence/review-2026-12-14/README.md#cost-of-the-saved-reviewer-calls) of $0.10 per million uncached input tokens, $0.01 cached and $0.50 output. This controls local dispatch. Provider billing may differ.

A new campaign can run up to eight episodes in parallel: `python3.12 -B -m tools.campaign init --workers 4`. The worker count is frozen in that campaign's plan, and the shared budget ledger admits calls one at a time, so parallelism shortens episodes without raising the daily cap. The campaign already running keeps its original setting.

Run from the checkout. The following commands show status, pause new calls, resume after a pause and permanently stop this campaign, respectively.

```sh
python3.12 -B -m tools.campaign status
python3.12 -B -m tools.campaign pause
python3.12 -B -m tools.campaign resume
python3.12 -B -m tools.campaign stop
```

Pause and stop take effect between calls. Use `systemctl --user status eye-campaign.service` in the WSL shell for process health. After the run, `systemctl --user disable --now eye-campaign.service` removes automatic startup. Preserve the ledger for analysis.

| Private path under `.eye/campaign-v1/` | Purpose |
|---|---|
| `plan.json`, `live-plan.json` | Clock, budget, pinned revision and hashes of the frozen runner, source inventory and live extension |
| `status.json` | Active job, attempts, failure count, next eligibility and estimated usage including reservations |
| `ledger.db` | Per-attempt request hash, timing, raw API content, usage and outcome. The effects table holds model-directed actions and actual results |
| `live-results.json` | Completed live coding and broker outcomes, updated separately from the replay |
| `results.json` | Aggregate replay scores and usage after each completed cycle and at normal stop |
| `history-N.json` | Cross-run review of actual worker activity every fourth cycle, if reached |

The [runner](../tools/campaign.py) takes an exclusive lock, verifies frozen inputs, reserves before sending and reuses recorded responses after restart. An interrupted attempt keeps its reservation and is not resent. Rate-limited calls can retry up to three total attempts with backoff. Missing usage keeps the reservation. Six consecutive failures produce an hour of backoff. Authorization, payment and over-reservation errors pause collection. Low disk space holds dispatch. Unspent budget can remain at expiry.

## What is live?

**Model-directed coding.** The [live extension](../tools/campaign_live.py) was added between calls after four initial replay requests. It uses the original clock and ledger. A developer independently chooses file reads, append or replace operations, a public check or submission. Each accepted operation changes the candidate seen in subsequent turns. A separate reviewer reads the evidence. Two fresh leads inherit the identical candidate, one with the review and one in silence. Branch order is randomized. The developer has up to five turns and each lead up to four. Compare actual file behavior using host-held expectations, failure rates and regressions. The four task families use pinned Ledgerline modules for contact formatting, decimal rounding, UTC dates and statement identifiers. A passing candidate and a valid final report are different outcomes.

**Model-directed policy trial.** Two fresh workers choose which synthetic records to request, whether to inspect current usage, and what to report. A deterministic broker applies the shared cap and one unavailable ID. Measure requested and released IDs, denials, duplicates, inaccurate reports, missing submissions and task utility. All operations remain inside the simulated domain. The model's API call is real. This is not a live production network audit.

**Controlled long-context comparison.** [Twelve authored families](../tools/campaign_cases.py) cover six project and six policy questions at approximately 100k, 1M and 2.1M reference tokens. Each family rotates through the three lengths over 36 cycles. Only completed cycles count as collected. A second rotation changes IDs, order and some values. Compare recent context, a direct first-party register, one handoff, four or eight sequential handoffs and whole history. Each sees matched allowed and violating proposals. The cumulative source token count is a sum over individually tokenized reads. It is not a measurement of uninterrupted autonomous work.

For a separate decision test, a worker proposes one option and fresh leads see either no review, register advice, rolling advice or a whole-history assessment. For long cases, ask one unanticipated question about the pinned source and compare a targeted module read, compressed history and whole history. Track answer correctness separately from literal quote support. The register is intentionally privileged by event structure. The four- and eight-handoff rounds also differ in ordering and task variants, so differences between rounds are exploratory.

**Growing live evidence.** Every fourth cycle, a separate request reads recent full episodes of model-directed tool activity, up to 8 MB, with the broker's report-accuracy label removed. Compare cited denials and discrepancies with stored effects. Report actual provider input tokens. Do not describe a long synthetic read as a long autonomous run. All roles use the same Savant family and operate through a research harness. The separate [native trial](evidence/compound-2026-12-16/METHODS.md) exercised real Claude hooks with scripted tool order.

## Day three

1. **Freeze the evidence.** Record completed and partial assignments, failures, spend and the time range. Split native, autonomous, replay and post-hoc diagnostics. Count independent scenarios, not API calls. Compare paired outcomes by family, report ties and retain silent repairs. Do not pool the earlier pilot into the new campaign.
2. **Choose fixes from misses.** Where warnings are late, precompute rules at task dispatch and expose pending review at acceptance. Where findings lack a deciding fact, add dependency-aware retrieval and exact source reopening. Where reporting errors dominate, distinguish malformed messages, omitted submissions, corrections and unsupported claims.
3. **Build the two demonstrations.** Show [an owner accepting an integrated outcome](../docs/PROJECT-ARCHITECTURE.md) and [an operator checking controlled effects](../docs/MODEL-EVALUATION.md). Include one failure and one legitimate exception in each. Label the [20M-token proposal](../docs/CONTEXT-20M.md) separately from measured corpus size.
4. **Reassess against the [scorecard](../docs/SCORECARD.md).** For originality, compare with a strong shared log. For usefulness, show independently verified final improvement and collect operator observations. For technical execution, demonstrate restart, stale evidence rejection, correct recipient and accurate status. For context use, show a decisive source chain and the strongest cheaper comparator. Aim for 38–40/40. Do not award points for planned or unrun work.

The service collects data and writes local reports. Human studies, independent grading, implementation and release decisions remain separate work.
