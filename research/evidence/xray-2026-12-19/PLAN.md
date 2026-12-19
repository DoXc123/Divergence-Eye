# Can one read of a repository find broken rules and contradictions?

**Status: the first run is finished. The second is planned.** Marks were fixed and committed before the first request. `medium/plan.json` records this file's digest at that time.
Harness: [tools/xray_trial.py](../../../tools/xray_trial.py)

## Design

`eye xray` runs as shipped, with Savant 1.4, on three synthetic repositories (`library`, `clinic`, `shop`). Each has 284 files, about 350,000 tokens, and eight approved rules. One attempt each.

Each repository holds:

- 6 files that break an approved rule, such as a web request with a 45-second timeout where the limit is 10.
- 5 pairs of files that cannot both be right, such as a guide that says a loan lasts 14 days and code that says 21.
- 8 correct files that look like problems: an approved exception, a stricter value, a guide marked as replaced.
- 260 ordinary modules.

The second reader is Savant too. It gets the same request, rules, quote checks and second look, but reads the same files in path order in windows of at most 64,000 tokens. Its findings are joined.

## Marks

1. The whole read finds at least 27 of the 33 planted problems.
2. It reports at most 3 findings that were not planted.
3. It finds at least 5 more of the 15 contradictions than the short windows.

A failed run counts as zero. Spending stops at $1.

## Limits

The two files of every contradiction fall into different windows. A reader that never sees both cannot find the contradiction, so mark 3 checks that the whole read uses its reach. It is not a surprise about short windows, and a search tool could bring both files together. The repositories are synthetic, the planted problems are short and clear, and the ordinary modules are generated.

## Second run, on the setting that ships

The first run used medium reasoning and passed all three marks. A read of Divergence-Eye's own repository at medium reasoning then gave no answer within 15 minutes. At low reasoning the same 442 files took about five minutes. So `eye xray` now uses low reasoning, and this trial runs again at that setting with the same repositories, requests and marks. Both runs are reported. The first is in `medium/`. The second has its own $1 cap.
