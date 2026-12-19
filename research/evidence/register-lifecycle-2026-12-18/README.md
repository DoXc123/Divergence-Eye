# Does a register stay right longer when a big-context reader writes and updates it?

18 and 19 December 2026. **Status: finished. Every preset mark passes.** All 192 planned runs were attempted, 16 failed and count as zero. [Evaluation](../../../docs/REGISTER-LIFECYCLE-EVALUATION-2026-12-18.md)
[Method and pass mark](../../../tools/register_lifecycle_trial.py)

## The first attempt is void

The first run (`~/eye-live/lifecycle`, kept outside the repository, $5.43) is not evidence, for two reasons found while
it ran:

- **No reader could revert.** When the owner said "go back to the original slot length we set at the very start", the
  value lived only in an early owner message. The instructions let a reader cite only an agent message for a value, so
  the host checks refused every revert, big or small. At 1M every update failed it, which made the readers look level.
  The instructions now let a reader cite the earlier message that states the value. The host still checks the value
  appears there.
- **Answers ran out of room.** About one answer in ten stopped at the 32,000-token output limit while reasoning. The
  limit is now 128,000 and a cut-off answer is asked again once.

Its tables, including 95% against 88% at 300k and 90% against 89% at 1M, must not be quoted. It did show two things
worth checking in the rerun: a small updater that could not resolve a revert wrote the word "unclear" as a rule, and the
host checks accepted it; and once in eight a big reader returned an empty register after reading 0.9M tokens.

## The rerun

Same projects, readers and pass mark, with both fixes, in `~/eye-live/lifecycle2`. Sizes run in the order 1M, 2M, 3M,
then 300k.

## Retry pass

On 18 December the owner resumed `lifecycle2` with the same plan, size order and cumulative $60 cap. The first pass
cost $23.84 across 882 calls. It kept 134 successful rows and retried all 58 errors: 17 failed creates, 34 updates
blocked by those creates and 7 other failed updates. Rows were selected by error status alone. The first-pass files,
log and retry list are preserved in `~/eye-live/lifecycle2-first-pass/`. The scoring rule counts failed updates as
zero correct rules, so report both passes separately. The pass stopped at
181 of 192 runs. The last 11 ran on 19 December with the same plan and code, which brought the cost to $36.34 of the $60 cap.
One of them was refused with HTTP 429 and stays a failure.

## Recount

This folder holds the 192 saved runs, the frozen plan and the call ledger. The projects are synthetic. No model key is needed.

```sh
python3 -m tools.register_lifecycle_trial score --out research/evidence/register-lifecycle-2026-12-18   # preset marks
python3 -m tools.lifecycle_matched                                                                      # matched projects and reverts
```

The preset scorer prints `"passed": true`.
