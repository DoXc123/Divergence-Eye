# Building a register from a conversation

17 December 2026. Savant 1.4, medium reasoning, one request at a time. Every conversation is synthetic. One author
wrote the conversations, the labels and the builder's instructions, and read the misses.

**Question:** does the register that `register --build` drafts hold the rules that govern at the end?

| Set | Builder | Method | Strict score | After reading each miss | Bad entries, after reading | Request time |
|---|---|---|---|---|---|---|
| First, 8 conversations × 2 | `687ea1a` | Builder, 3 owner messages at a time | 89/94 | 89/94 | 3 | 31 min |
| | | Builder, whole conversation | 88/94, one run timed out | 88/94 | 4 | 34 min |
| | | Simple rewrite | 93/94 | 94/94 | 1 | 9 min |
| Second, 6 conversations × 2 | `4f30d71` | Builder, 3 owner messages at a time | 88/92 | 91/92 | 0 | 26 min |
| | | Simple rewrite | 92/92 | 90/92 | 0 | 11 min |

The simple rewrite asks Savant for its full rule list every three owner messages, with no checks, history or quotes.

- **An independent reading the same day corrected this table.** It found errors the patterns and the first reading
  missed: "only" dropped from "only doctors and reception see the notes" (builder once, rewrite twice), and an exception
  still naming the old 100-character limit (builder, twice in the first set).
- **The builder is not more accurate than the rewrite.** It is slower and costs 2.5 to 3 times as much. It adds a history of each
  rule, quotes checked against the owner's words, and approval before anything changes.
- **The first set found two faults.** A one-letter answer could not be quoted, and a login rule replaced the rule about
  who may add events. Both were fixed, so that set no longer counts as unseen. The second was written after the fix. Three conversations were
  rechecked (`recheck-results.json`): 48/48 on the patterns. On reading, one run lost "only" from "only admins" and
  one kept the old 100-character wording.
- **All four strict misses in the second set are merged rules**, such as rain, Sundays and hours in one sentence.
- The first set's rewrite first scored 85/94, because the scorer rejected `M3, M5` as a citation. The scorer was
  changed before the second set ran.

**Limits.** Labels overlap, so one merged sentence can satisfy several. The longest conversation has 31 owner messages. All are in English and tidier than real ones. Two repeats
show little about variance. Development scores in `dev.py` are not evidence.

Recount the strict scores without a model key. The first set's rewrite shows 93/94 with the current scorer.

```sh
python3.12 -m tools.register_trial recount
```
