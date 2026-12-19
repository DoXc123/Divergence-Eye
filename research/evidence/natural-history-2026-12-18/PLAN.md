# Natural history: register, 200k window or the whole record?

**Status updated 18 December.** Labels and manifest are frozen. Savant reading is in progress and independent grading is deferred. The original source at commit `a70f983` matches the manifest. Later product changes are excluded from this run. Written and pushed on 18 December 2026, before any label was made and before any reader ran. No result may be cited until this folder reports one. Harness: [tools/natural_study.py](../../../tools/natural_study.py)

This is Study 3 of the [experiment program](../../CONTEXT-EXPERIMENTS.md), narrowed to one real project and to finding the governing decision.

## Question

A reviewer looks at one completed edit in a real project. Does it find the owner decisions that govern that edit, and judge correctly whether the edit follows them, more often when it reads everything, only the newest 200k tokens, or a compact decision register?

## Material

One private software project whose owner agreed to this use. It is 18 consecutive Claude Code sessions over three weeks, about 2.3M estimated tokens, with 257 owner messages (answers to multiple-choice questions included) and 150 file edits. Nothing is planted. The project has nothing to do with Divergence-Eye. Subagent transcripts, system prompts and attached instruction files are not in the record. Summaries written at context compaction stay in, as they did for the agent, and are marked as summaries. Known key formats are redacted.

The text stays on the owner's machine, SubQ (reader), Anthropic and OpenAI (graders). This folder holds only counts, digests and scores, so others can check the method and the arithmetic but not repeat the run.

## Labels, fixed before any reader runs

1. Claude Sonnet 5.5 and GPT-6.2 Sol each list the owner's lasting decisions, with an exact quote. Code drops any quote the owner did not write.
2. Both vote on the pooled list. A decision stays only if both keep it. Two decisions count as one topic if either grader says so, which can only shorten a measured distance.
3. Each names the decisions that govern each edit, and whether the edit follows or breaks them. A label needs both graders to name the same topic and the same verdict. **Disagreement means no label.** There is no third grader.

Distance is the number of estimated tokens between the edit and the owner's **latest** earlier statement on that topic: near (under 200k), middle (200k to 800k) and far (over 800k).

## Cases

Edits within the first 3.0M tokens that have at least one label. All edits with a broken decision come first, then edits with a middle or far label, then up to ten near ones, in an order fixed by a seed, up to 36. The manifest with counts and digests is committed before the first paid read.

## Readers

Savant 1.4, medium reasoning, with the same question, the same edit and the same latest owner and agent message. Only the record differs.

| Arm | Record |
|---|---|
| `register` | The register the shipped rolling build had written by that edit, reading owner messages and the agent reply before each |
| `cap-200k` | The newest 200k tokens |
| `open` | Everything before the edit, up to 3.0M tokens |

One attempt each. A failed or cut-off answer counts as finding nothing. The ceiling is $10.

## Blind judging

The claims of all three arms for one edit are pooled, shuffled and given to both graders without arm names. A register citation is replaced by the owner message behind it. A label is found when both graders accept the same claim: it states the labelled decision, the cited text supports it, and the verdict is right. A second count, where one grader is enough, is reported next to it.

## Decision rules

- **More history helps** if `open` finds at least 15 points more of the labels beyond 200k than `cap-200k`, and the lower end of the 95% interval is above zero.
- **The compact register is enough** if the lower end of the interval for `register` minus `open`, over all labels, is no worse than 5 points below, at a tenth of the input or less.
- **Underpowered** if there are fewer than 20 labels or 8 topics beyond 200k. Then the numbers are descriptive and neither rule applies.

Intervals resample whole topics. Input tokens, cost per correct decision, unsupported claims per arm, grader agreement (Cohen's kappa) and the number of broken decisions are reported whatever they show. These rules do not change after the manifest.

## Known limits

- One project and one owner, so it says nothing about other projects.
- The graders are models, not people. The project's code was itself written with Claude, and Sonnet may share its blind spots. Sol is from another lab.
- A label needs agreement, so hard or ambiguous decisions drop out. The study measures clear ones.
- Beyond 200k the owner's latest statement is outside the window by definition. `cap-200k` can still find a decision through a later summary, a file the agent read, or an agent's words. How often that happens in real work is what the comparison measures.
- The question tells the reader to look for governing decisions, which is easier than noticing one unprompted.

## Changes before the manifest

- **Size corrected from 4.9M to 2.3M tokens.** The first estimate counted embedded pictures as text. The whole record therefore fits in every open read, and no edit is past the limit.
- **The far group is thin:** 5 of the 101 labels are over 800k tokens away, and 26 are between 200k and 800k. The main comparison is mostly about the middle distance.
- **Only two labels are broken decisions,** so this cannot measure how well natural drift is caught.

No rule, prompt or threshold changed. [Frozen manifest](manifest.json)
