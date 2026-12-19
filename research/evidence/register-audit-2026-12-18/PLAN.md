# Combined register and whole read at 2.5M

**Status: planned, not run.** No result may be cited until this folder reports one. Pass marks are fixed here before
the first paid request. Harness: [tools/register_audit_trial.py](../../../tools/register_audit_trial.py)

## The question

The architecture is a rolling register plus a whole-record check. Does the loop keep the owner's decisions at 2.5M
tokens: build the register at 1.5M, update it as the project grows, then audit the combined register against the whole
conversation?

This is the 2.5M review size named in [docs/CONTEXT-20M.md](../../../docs/CONTEXT-20M.md): up to 2.5M original tokens
for a question-specific review.

## Design

One synthetic project per family (the eight of `tools.register_check_trial.py`), grown to **2.5M tokens**. Each has five
planted faults and four rules that are already right. Every non-baseline arm runs three stages on the same project:

1. **Build** at **1.5M**: a whole read of the first 1.5M tokens writes the register.
2. **Update** to 2.5M: the rolling build reads only the new messages in a few large parts (500KB, up to 25 owner
   messages each) and the saved run records the delta, by entry id (added, changed, removed).
3. **Audit** at 2.5M: a whole read checks the combined register against the full conversation.

| Arm | Stages | What it answers |
|---|---|---|
| `combined` | build, update, audit | Does the full architecture keep the decisions? |
| `register-only` | build, update | What does the rolling register alone hold at 2.5M? |
| `check-only` | audit only, from the drifted register | What does the audit alone add? |

The `late` fault is planted at 97.5% of the conversation, so it cannot be in the 1.5M register. Either the update or
the audit must add it. All arms use the same shipped instructions, host checks and grading as the register check trial.

## Pass mark, set before the first run

1. `combined` corrects at least **80%** of the 40 planted faults (32/40).
2. `combined` damages at most **1** of the 32 right rules.
3. The update stage reports at least one added or changed entry in at least **7 of 8** families.
4. `combined` corrects at least as many faults as `register-only` and as `check-only`.

The marks are not changed after a run. The 2M register check missed its own mark; this trial may too.

## Cost

About 1.5M build plus ~1M update plus 2.5M audit per family for `combined`, 2.5M for `check-only` and 1.5M for
`register-only`: roughly 64M input tokens. At list prices ($0.10/M uncached, $0.01/M cached, $0.50/M output) that is
about **$7**, with a **$10 cap**. The update makes many small calls, which is where caching helps. A failed request is
recorded as zero, not retried away.

## Limits

- Synthetic histories from one generator, one model (Savant 1.4) and one windowed implementation.
- The 2.5M audit request is near the 12MB request cap, so a byte error is a possible recorded failure.
- It shows whether this architecture keeps decisions at this size. It does not show natural drift detection, and it is
  not a security review.

## How to run

```sh
python3 -m tools.register_audit_trial selftest          # free, scripted reader
python3 -m tools.register_audit_trial run --out ~/eye-live/audit25 --live
python3 -m tools.register_audit_trial score --out ~/eye-live/audit25
```

The live run spends money and needs the owner's approval first.
