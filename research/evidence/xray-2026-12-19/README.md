# One read of a repository found 33 of 33 planted problems

**All three marks passed.** [Plan and marks](PLAN.md) · [Harness](../../../tools/xray_trial.py) · 19 December 2026

`eye xray` ran as shipped on three synthetic repositories, each with 284 files and about 350,000 tokens. Savant was the reader in both rows.

| Reader | Broken rules | Contradictions between files | Findings we had not planted | Lookalikes blamed | Cost |
|---|---:|---:|---:|---:|---:|
| Whole repository in one read | 18 of 18 | 15 of 15 | 0 | 0 of 24 | $0.15 |
| Six windows of up to 64,000 tokens | 18 of 18 | 0 of 15 | 3 | 0 of 24 | $0.14 |

Cost is the estimated list price for all three repositories. Every run finished, and the second look withdrew nothing.

**What this does not show.**

- The two files of every contradiction were in different windows, so the windowed reader could not find them. The plan says so. A search tool could bring both files together, and we did not test one.
- Short windows found every broken rule too. One rule and one file fit in a short read.
- The windowed reader's three extra findings look fair to us. They say that `web/client.js` sends a web request without a timeout, where a rule sets a limit of 10 seconds. We had not noticed that when we wrote the repositories. The whole read did not report it in any of the three, so it can miss a real problem.
- The planted problems are short and clear, and the other modules are generated. Real repositories are harder. One attempt each.

```sh
python3 -m tools.xray_trial score
```
