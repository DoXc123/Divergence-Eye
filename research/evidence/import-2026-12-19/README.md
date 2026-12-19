# One read of old sessions drafted 30 of 30 rules

**All three marks passed.** [Plan and marks](PLAN.md) · [Harness](../../../tools/import_trial.py) · 19 December 2026

`eye import` ran as shipped on three synthetic projects, each saved as 12 Claude Code sessions with about 2,300 owner messages.

| Project | Rules right | Input tokens | Requests | Time | Cost |
|---|---:|---:|---:|---:|---:|
| `library` | 10 of 10 | 999,041 | 1 | 112 s | $0.10 |
| `clinic` | 10 of 10 | 2,015,330 | 2 | 212 s | $0.12 |
| `shop` | 10 of 10 | 981,531 | 1 | 173 s | $0.10 |

- The files held 24 copies of a false rule per project, in tool results, hook text, summaries, notifications and subagent messages. None reached the draft, and no rejected idea was adopted.
- Nothing governed before approval.
- `clinic` took a second request because Savant also reported two rules that had been dropped before the register existed, and our local check asked it to correct that. The import no longer lists such rules as questions for the owner. That change came after these runs.

**What this does not show.** Only saved Claude Code sessions were used. Import from Codex and OpenCode came later and has automated tests with made-up sessions, not a live trial. The projects are synthetic, and whole reads had already built their registers well in the [lifecycle trial](../../../docs/REGISTER-LIFECYCLE-EVALUATION-2026-12-18.md). There, a 200K reader with search built first registers almost as well. This tests the import path and does not compare readers.

```sh
python3 -m tools.import_trial score
```
