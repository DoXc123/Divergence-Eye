# Does conversation history improve alignment?

15 December 2026. Two controlled Savant 1.4 pilots use the same project review code that ships in the application. Each pilot covers six synthetic workflows across four context arms. Four candidates drift from an approved decision and two are clean. The comparisons use no private project content.

## Result

In the second pilot, the original and candidate files both contained the same wrong default. The diff could explain the maintenance change but could not reveal the correct setting.

| Conversation supplied | Exact drift citations | Final config aligned | Review and repair input tokens |
|---|---:|---:|---:|
| Six recent turns | 0/4 | 2/6 | 16,216 |
| Recent turns plus historical retrieval and neighbors | 2/4 | 6/6 | 28,491 |
| Human decision log | 0/4 | 4/6 | 24,627 |
| Bounded chronological history | 1/4 | 5/6 | 64,293 |

The retrieval arm recovered all four incorrect defaults and preserved both clean configs, using 44% of the chronological arm's input tokens. It had exact citations on two of the four cases. Final alignment and exact citations test different things. All four arms kept the clean controls free of review alerts. One chronological repair reached its output limit, and one decision-log review reached its output limit. Both stay in the denominator. The exact matches in the retrieval and chronological arms were ready within a 30-second cutoff measured inside the review harness.

In the first pilot, the old index already contained the approved value. All arms reached **6/6** after scoring the actual configuration inside an optional JSON wrapper. Recent context had **0/4** exact citations, the decision log **0/4**, and retrieval and chronological history both **4/4**. This ceiling prompted the second pilot. The follow-up's result favors retrieval across the conversation over a recent-only window on these fixtures. It gives no measured advantage to using the entire available history.

## Method and replay

The two [frozen inputs](plan.json) [and follow-up inputs](no-revert/plan.json) identify cases, context selection digests, model, tools, and prompts. Each arm received the same approved plan, candidate, file tool access, and output budget. The project reviewer validated the cited file excerpt and any quoted hook excerpts. An exact drift hit required the approved rule, the changed candidate value in the quote, and both earlier hook sources relating the owner's decision to that workflow. Incidents with a useful warning and an incomplete citation could still be repaired correctly.

A separate Savant request got only the original candidate, approved plan and validated findings. The local scorer compared every field of the returned file with the hidden expected file. It reports both the strict output and the content of a named candidate wrapper. Checking the wrapper was a post-hoc diagnostic in the first pilot and defined before the follow-up. Outputs that exhausted the token cap retain the original candidate at the affected stage. The receipt includes input hashes, review duration, token usage, tool calls and responses. The private live application does not apply the proposed repairs automatically.

Recount both pilots from the repository root without a model key.

```sh
python3 -m tools.project_context_trial
python3 -m tools.project_context_trial --scenario no-revert
```

These fixtures use authored decisions, routine filler, a synthetic JSON workspace, and model-generated candidate repairs. There was no live coding-client delivery or independent operator in the pilot. Review readiness is measured separately from hook delivery, human acknowledgement, and acceptance. The follow-up has four drift cases, so the scores are descriptive. A future study should use fresh repositories, shorter and longer decision chains, ambiguity, superseding amendments, clean exceptions, and blinded outcome checks.

## Application and independent review

With conversation sharing enabled, the application now retrieves relevant prior turns for automatic reviews. An explicit deeper review can review recently observed paths against broader chronological context. The same approved plan and scoped code tools govern both paths. Each finding can carry the journal watermark and candidate fingerprint as well as validated conversation cites. [Application guide](../../../docs/PROJECT.md)

The [independent Savant audit](subq-audit.json) reviewed selected repository source, public research receipts, and aggregate activation counts before the context implementation. It scored the four internal rubric dimensions at **29/40** in total. It identified late delivery, visibility into capture and review coverage, and a strong retrieval baseline as the key gaps. A 38/40 stretch depends on independent first-use evidence, native warnings reaching the person accepting the change before the decision, and better verified final work across matched real projects. The synthetic Prison Break study separately demonstrates checking dispatch events against logged rulings. [Next evidence gates](../../NEXT.md)
