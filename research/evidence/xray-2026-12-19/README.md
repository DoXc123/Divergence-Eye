# One read of a repository found 33 of 33 planted problems, and a real one in ours

**All three marks passed, in both runs.** [Plan and marks](PLAN.md) · [Harness](../../../tools/xray_trial.py) · 19 December 2026

## Three synthetic repositories

`eye xray` ran on three synthetic repositories, each with 284 files and about 350,000 tokens. Savant was the reader in every row. `eye xray` ships with low reasoning.

| Reader | Reasoning | Broken rules | Contradictions between files | Findings we had not planted | Lookalikes blamed | Cost |
|---|---|---:|---:|---:|---:|---:|
| **Whole repository in one read** | low, as shipped | 18 of 18 | 15 of 15 | 1 | 0 of 24 | $0.15 |
| Six windows of up to 64,000 tokens | low | 18 of 18 | 0 of 15 | 3 | 0 of 24 | $0.15 |
| Whole repository in one read | medium | 18 of 18 | 15 of 15 | 0 | 0 of 24 | $0.15 |
| Six windows of up to 64,000 tokens | medium | 18 of 18 | 0 of 15 | 3 | 0 of 24 | $0.14 |

Cost is the estimated list price for all three repositories. All 12 runs finished. The second look withdrew nothing, so these runs do not show that it helps. The medium runs came first and are in [`medium/`](medium/). The [plan](PLAN.md#second-run-on-the-setting-that-ships) says why there is a second run.

## A real repository: this one

We then read 442 files of Divergence-Eye at commit `f9e0074`, about 636,000 tokens, without any approved rules. After about five minutes at low reasoning it reported one problem, and the problem was real. Our [plugin table](../../../plugins/README.md#what-each-client-can-do) said OpenCode does not support `--steer`. [The code](../../../eye/project_clients.py), its test and OpenCode's own plugin guide say it does. We checked the code and corrected the table. [Saved finding](own-repository.json)

A second read, of 27 documents only, named the same wrong line. At medium reasoning neither the large read nor the small one answered before we stopped it, at 15 and 8 minutes.

## What this does not show

- The two files of every planted contradiction were in different windows, so the windowed reader could not find them. The plan says so. A search tool could bring both files together, and we did not test one.
- Short windows found every broken rule too. One rule and one file fit in a short read.
- All the findings we had not planted are the same one, and it looks fair to us. `web/client.js` sends a web request without a timeout, where a rule sets a limit of 10 seconds. The windows reported it every time. The shipped whole read reported it in one repository of three, so it can miss a real problem.
- The planted problems are short and clear, and the other modules are generated. One attempt per repository and setting.
- On our own repository we know of one true finding. We do not know what it missed.

```sh
python3 -m tools.xray_trial score
python3 -m tools.xray_trial show
```
