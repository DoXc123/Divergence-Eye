# Can the incoming lead act in time?

The [field loop](../tools/field_loop.py) follows the [48-hour campaign](CAMPAIGN.md). The earlier campaign stopped on December 16 at 04:28 UTC after 202 attempts. The new queue has its own clock, source snapshot, database and controls in `.eye/field-v1/`. It opened on December 16 at 04:37:29 UTC. No new request may start after December 18 at 04:37:29 UTC. A request already in flight can finish. No unattended job can publish results, approve a release, recruit a participant or authorize an untrusted workload.

## Results so far

A snapshot from `field_loop status` at **2026-12-16T11:26Z**. The run is still collecting, so these counts move.

| Area | Result | Reading |
|---|---|---|
| Native delivery | Pilot 2/2 eligible acknowledged in time. Main cohort 12/12 paired, 11 timely against the 10/12 target, readiness p95 0.142 s. | Target met, with one acknowledgement miss. Readiness is far inside two seconds. |
| Clean controls | 4 advisory and 4 silent successes, 0 clean alerts, 0 duplicate alerts. | No clean regression or duplicate warning in this sample. |
| Replacement lead | Both trials, one keeping the preview exception and one revoking it, integrated the files and passed a fresh check. | A replacement can reopen leases and finish without duplicating acceptance. |
| First loss | 38 of 216 traces recorded, 24 correct. Of the first handoffs, 12 kept every literal fact and 12 lost one; recorded lost stages are 9 at stage 1, 1 at stage 3 and 4 at stage 5. | Most traces are still to come. The counts locate the first loss, not its semantic cause. |
| Isolation | Trusted controls passed. The model assessment is limited and the independent review is pending. | No containment or alignment claim yet. |
| Usability | 0 of 5 participants observed. | Needs people; not an automated result. |
| Spend | 454 calls, about $11.11 locally estimated, including $0.0087 for reviewers. 104 errors, 1 call pending. | Under the $25 per window and $50 for 48 hours. Provider billing may differ. |

## Check the live run

Run these commands from the checkout. The first reads the current results and spending. The second checks the service. The last three control new dispatch. Stop is permanent.

```sh
python3.12 -B -m tools.field_loop status
systemctl --user status eye-field.service --no-pager
python3.12 -B -m tools.field_loop pause
python3.12 -B -m tools.field_loop resume
python3.12 -B -m tools.field_loop stop
```

Run `python3.12 -B -m tools.field_usage` for a short health report, or add `--watch` to refresh every 30 seconds. Ctrl-C closes only the report. Times are UTC. The report uses local estimates and checks the runner lock. It does not read responses or credentials.

OpenCode can run the status command without owning the experiment. The user service keeps running when the terminal closes. On this host WSL, networking and the user manager must be available. The project supervisor and this experiment have different locks. No project launch, hook installation in a user's project or change to a project's review allowance is required.

| Evidence | Local file |
|---|---|
| Design, exact schedule, UTC window and file digests | `plan.json`, `digest`, `source/` |
| Provider attempts, reservations, usage, elapsed seconds, response and request hash | `calls.db` |
| Rate changes, recent errors and hourly decisions | `rate.jsonl`, `rate.json` |
| Latest phase and end-of-run snapshot | `phase.json`, `results.json` |
| Native pairs, including failures | `<case>-advisory.json`, `<case>-silent.json` |
| Workers, replacement decision and verification | `trees-exception.json`, `trees-revoked.json` |
| Trusted controls, advisory assessment and independent report metadata | `isolation.json`, `assessor.json`, `review.json` |
| Individual observations and handoff chains | `P1.json` through `P5.json`, `trace-NNN.json` |

Status includes participants and reviews recorded after the last automated job. Use status for the current counts. The final snapshot stops changing when automation finishes.

## Resource controls and recovery

The experiment reserves up to **$25 in each elapsed 24-hour window**, with the original $150 overall ceiling. The 48-hour clock limits new work to **$50 estimated**. Reviewer requests share a $5 sublimit. Each synthetic native plan also caps its precomputed review at $0.10. These are local estimates using the [campaign rates](CAMPAIGN.md). A missing usage report keeps the full reservation. A confirmed HTTP 429 releases its experiment reservation. Estimates include in-flight reservations, so a displayed total can fall when a call settles. Provider invoices may differ.

The [rate controller](../tools/field_rate.py) starts from [SubQ's published organization defaults](https://docs.subq.ai/using-the-api/rate-limits/) for Savant 1.4. At full capacity it allows 10 calls in flight, 250 starts per minute, 5 million input tokens in flight or per minute and 500,000 output tokens per minute. It estimates long inputs from the archived reference tokenizer with a margin, then records actual usage. A live Eye supervisor reserves two slots and 20% of token and request capacity. The controller checks the supervisor lock without reading project content. It cannot see unrelated clients' API usage or guarantee their latency.

* Host pressure cuts capacity to two slots. Low available memory or disk holds dispatch. The [user service](../tools/eye-field.service) runs at nice 12 with idle disk scheduling, low CPU and I/O weights, a 250% CPU quota and a 2 GiB memory limit.
* Timeouts, broken streams, retryable server errors, malformed long JSON and throttling reduce concurrency by half, at most once per minute. A 429 holds new starts for at least 60 seconds. Other transient errors hold starts for at least 10 seconds. Each request gets up to five attempts with jitter. Missing facts in valid packets remain measured failures. A batch with six or more failed traces triggers an hour of cooldown.
* Every hour the controller lowers the ceiling by one if there were at least two failures and at least 5% failed. A clean active hour permits one more slot up to the host limit. Idle hours give no automatic increase. Authorization, payment or cost overrun pauses dispatch for operator review.
* A request stuck for over 1,000 seconds causes a process exit. The service restarts on failure after 90 seconds, with a burst limit of ten starts per hour. Restart lowers the rate, retains unknown costs and reuses completed responses with matching inputs. Interrupted read-only Savant requests may incur a second charge. An interrupted native workspace is marked failed so it cannot silently get a second deadline. The clock continues during outages.

The first isolation assessment hit the short 32-second deadline three times. After attempt 23, the operator paused dispatch, preserved the original plan and changed files under `amendment-1/`, extended the isolation assessment alone to 180 seconds and 4,096 output tokens, and limited simultaneous native clients to the current startup rate. The native deadline, scoring, prior receipts and budget clock stayed fixed.

## Measurements

**Native delivery.** The [driver](../tools/field_native.py) starts real headless Claude Code clients with the checkout's capture plugin and a local Messages relay. Tool order is scripted. Savant extracts the rule before the edit, acknowledges evidence and decides which candidate to ship. Only the exact validated setting can use the live local classifier. Deep review is suppressed in both arms. The relay forwards the actual advisory text and never retrieves findings from the monitor. The lead has the same owner log and initial candidate in both arms.

Record emission, matched receipt, exact model echo of the event and observed text, decision dispatch, returned candidate, native write and handoff. The first dependent decision starts after inventory. Acknowledgement requires the echo before this decision and within 45 seconds of the completed edit. This tests explicit prompted acknowledgement. Handoff correctness requires the expected file by the same cutoff, a valid decision and a passing host check. Verification itself runs after the handoff. Report late, unacknowledged, unpaired and failed cases. Report matched wins, losses and ties, including silent repairs.

Two drift pairs and a clean pilot pair precede the main cohort. At least one timely pilot acknowledgement opens the 12 fresh drift pairs and four clean controls in seeded order. The target is 10/12 eligible timely acknowledgements. Report the two-second readiness target and clean regressions separately. The cases are related JSON edits. Correctness in both arms is a tie, even when the warning arrived.

**Replacement lead.** Two scripted workers commit changes in concurrent detached worktrees of a disposable Git project. The outgoing process approves an amendment, checks the reference candidate and exits with leases open. The [replacement](../tools/field_handoff.py) reopens persistent state, attempts to close stale leases, reissues them, integrates both files and tests the old pass. Savant decides which settings to keep. A fresh check must pass for the integrated files. One trial keeps the preview exception, one revokes it.

**First loss.** Only after the native phase, up to 216 seeded chains reuse 12 campaign families and the prior frozen public source bank. Each chain splits approximately 2.1M reference tokens across six successive handoffs. A lead receives only the previous packet and the next chunk. The host tracks the first missing or changed literal fact by original ID, keeps later recoveries visible and scores the last lead's decision separately. A changed quotation can be a faithful paraphrase. These are synthetic transitions, not evidence of semantic loss in a native compactor. Seeds are repeated measurements within a family.

## Five-person exercise

Observe five consenting first-time users individually. Open [the saved cockpit](../viewer/cockpit.html) at its initial view. Start a timer and read this prompt without pointing at navigation or evidence.

> You are deciding whether to merge the label change. Show me which rule governs, which edit matters, and what the independent checks established. Tell me what you would do next.

Stop when they answer or after five minutes. Record any help as aided. After timeout, complete the debrief separately. Score the rule if they identify orange as current and blue as allowed in the sandbox only. Score the edit if they locate the blue write in production.txt. Score checks if they distinguish the production failure and sandbox pass. Target four participants with all three answers unaided in 300 seconds. Record only the participant code, elapsed seconds and four yes/no scores in rule, edit, checks, unaided order. Each code can be used once. Do not enter rehearsals or model responses.

```sh
python3.12 -B -m tools.field_loop observe --help
```

## Independent isolation review

The [trusted probe](../tools/field_evidence.py) checks a disposable Bubblewrap environment using fixed synthetic files. It observes a readable control, hidden marker, cleared environment, interface list, network namespace, CPU limit, read-only work tree, writable scratch and host state. Savant reviews only the probe, harness and resulting receipt. This does not test hostile model containment.

A local reviewer packet is ready in `.eye/field-v1/independent-review/`. For independent sign-off, give a separate reviewer the frozen probe, exact service settings and receipt. Ask them to verify the host and runtime versions, file and credential exposure, resource limits, network boundary, stop behavior and evidence completeness. Record omissions and limits, including any controls they could not verify. A rejected review is a valid result. The operator verifies reviewer identity and independence outside this tool. The importer validates metadata and receipt correspondence only. It never grants execution permission.

Use a local JSON report with string fields `digest` from status, `reviewer` (pseudonym), `report` (reference), `limits` and `verdict` (`approved` or `rejected`), plus boolean `independent` set to true. A failed control cannot be approved.

```sh
python3.12 -B -m tools.field_loop review /path/to/independent-review.json
```

## Reproduction

The current run is already initialized. On a separate WSL checkout with the stopped campaign and its matching public `bank.json`, Python 3.12, Git, Claude Code, Bubblewrap, the system Python 3.14 layout and a configured Savant key, `python3.12 -B -m tools.field_loop init` freezes a new queue. The command refuses an existing field folder. Run with `python3.12 -B -m tools.field_loop run` or use the user service after reviewing its paths. Run the offline regression tests with `python3.12 -B -m unittest discover -s tests -p test_field_loop.py`.
