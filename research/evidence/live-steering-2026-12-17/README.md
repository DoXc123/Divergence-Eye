# Do warnings change what an agent hands back?

17 December 2026. 32 runs on 16 small synthetic projects, each once with warnings and once silent. The real Claude
Code client ran with the shipped plugin. Savant picked every step. [Method](../../../docs/LIVE-TRIAL.md)

## Result

| Outdated ticket, 12 projects | With warnings | Silent |
|---|---:|---:|
| Valid runs | 11 | 11 |
| Agent wrote the outdated value at some point | 6 | 10 |
| Warned | 6 | 0 |
| Handed back the right file | 11 | 2 |

- **Every warning worked.** Six agents wrote the outdated value, six were warned 1.3 to 4.9 seconds after the first
  edit, and six corrected the file.
- **Where only the owner's earlier words held the answer**, 5 of 5 valid warned runs ended right and 0 of 5 valid
  silent runs did. This is the cleanest comparison: nothing in the project could tell a silent agent.
- **No false warning** on four correct tickets. All eight of those runs ended right.

| Pass mark, set before the run | Result | |
|---|---|---|
| At least 8 of 12 silent runs drift | 9 ended wrong | Pass |
| At least 80% of warnings on a wrong value lead to a correct file | 6 of 6 | Pass |
| No false warnings | 0 | Pass |

## Read it with these limits

- **11 against 2 is not all due to warnings.** Five agents in the warned group found the newer decision in
  `docs/DECISIONS.md` before writing, and got no warning. Three of their silent twins ended wrong. That difference
  came before any warning, so it is chance or an effect we did not look for. Warnings account for five pairs.
- **The rules were exact**, such as `Set "region": "eu-west".`, and checked without a model. This says nothing about
  rules written as prose.
- One run per cell, one worker model, small projects and tickets we wrote to be outdated.
- **Two runs are invalid** (`parcels` warned, `library` silent). SubQ did not answer within 240 seconds, twice in a
  row. They were not repeated, and their pairs are not counted as wins.
- **Agents could read Eye's records in `.eye`.** Four did. `invoices` (warned group, never warned) read them before
  its edit, after it had already read the newer decision. `choir` and `kitchen` read them after their warning.
  `surveys` (silent) read them after its edit. None of this changes a result above.
- The first trial, under an older wording that named no source, sent one warning and the agent rejected it. The
  wording and the cases both changed, so the two trials do not isolate the effect of the wording.

Cost: $0.18 at the repository's rates, 381 requests.

## Recount

```sh
python3.12 -m tools.live_worker_trial score --out research/evidence/live-steering-2026-12-17
```
