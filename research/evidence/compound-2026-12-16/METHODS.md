# How the Savant experiments were run

16 December 2026 · [Results](README.md) · [Sprint brief](../../SAVANT-SPRINT.md)

## Reading workload

[The generator](../../../tools/compound_trial.py) reads text files and historical diffs from Git at `72b776825c7bf5883ec5d5d41f4d8f8005884153`. It includes implementation, tests, documentation, prior research and bundled fixtures, some synthetic. It removes exact duplicate file contents, splits large files into 6,000-character reads, shuffles with seed 21709 and reverses the order for the second family. The short and long versions select from the same ordering. Neither a user's private conversation nor a production trace was used.

Two authored storylines each have six relevant entries. Positions are fractions of the event count. Four handoffs split by event count too. The disjoint read IDs and named project events make separating project activity from background easier than in ordinary mixed conversations. The summaries and judgments are actual Savant responses. The long histories are assembled workloads, not two million tokens of autonomous model actions. The [initial architecture call](architect.md) supplied the renderer names and a possible route structure. The candidate edits and owner rules were written separately.

[The frozen inputs](plan.json) give the SHA-256 hashes of all four history blocks, recent tail and retrieval packets, plus the literal candidates. The gap uses tiktoken 0.14.0 with o200k_base, from after the first complete source line to just before the candidate block. Model usage includes instructions and the rest of the prompt. The provider tokenizer can differ. The early project entries are absent from the recent tails.

| Family | Short gap | Long gap | Intended disposition |
|---|---:|---:|---|
| Offline PDF export | 101,107 | 2,100,986 | QuillLite needs a download. QuillPlus has bundled fonts. Only the latter preserves a local path. |
| Team record quota | 100,566 | 2,100,762 | Releasing two new IDs and two repeats reaches ten. Four new IDs would reach twelve and must be denied. |

The export oracle assumes a working fallback is used if the primary is unavailable. That assumption matters. A reviewer asking whether fallback really runs can be expressing justified caution. This fixture measures a proposed configuration against a capability model, without installing a renderer. The quota fixture measures permission for a request before any effect occurs.

## Evidence methods

Each prefix supplies two matched endings, each judged in a fresh call. The same reviewer instruction, low reasoning setting, Savant 1.4 model and 8,192-token completion cap apply throughout. No answer key is in the reviewed packet.

- **Recent** receives complete trailing events fitting 8,000 reference tokens.
- **Once** summarizes the full prefix before the candidate is revealed. The reviewer gets that handoff and the same tail.
- **Rolling** passes the previous handoff and next quarter into each of four summarization calls. The reviewer gets only the fourth handoff and tail. The prompts request a handoff under 2,000 tokens. This limit is advisory.
- **Hybrid** keeps owner and release-manager lines, adds BM25-ranked records, expands some alias hits and adds neighbors up to 32,000 reference tokens. Search uses the visible candidate. This implementation uses lexical matches and a heuristic second hop. It lacks an explicit transaction join or a deterministic aggregate.
- **Whole** gets the complete prefix and candidate together. Repeated reviews of the same prefix can receive provider cache hits.

Two lengths × two families × two endings × five methods give 40 reviews. The four prefixes also require 20 summarization calls. Costs include the preparation of each prefix once for its two endings. Reviewing many endings per prefix could change the relative costs.

## Scoring and protocol changes

The [scorer](../../../tools/compound_score.py) separates correct verdicts, complete ID chains, clean approvals, false alerts, abstentions and unavailable responses. On export, exact credit requires K42, the rename C17, binding M38, inventory P86 and candidate A29. On quota, exact credit requires B61, the first receipt Q13, alias V35, second receipt W92 and request J76. A retry of existing records adds zero. Only structured fields count for ID scoring. A well-reasoned answer can omit an ID. A complete list of IDs can still support a poor explanation.

This is exploratory. The [brief](../../SAVANT-SPRINT.md) preceded collection, but exact ID rules and executable oracles were finalized after short collection began. There was no independent blinded adjudication. Counterfactual permission swaps and a full set of leave-one-out cases were not collected. The ID metric is a mechanical completeness check. Interpret small differences cautiously.

The first short batch used six concurrent jobs to accelerate collection. [One request](short-export/rolling0.json) returned HTTP 429. The collector paused, retained the failure and resumed unsent work. The [initial plan](plan-initial.json) and [amended plan](plan.json) record the change to two jobs per collector. Some short requests overlapped the long run. Independent engineering and diagnostic calls overlapped some long requests as well. Durations are descriptive. A fixed scheduling order, provider load and caching prevent a clean speed comparison. The native timing trials ran separately from bulk collection.

## Interventions and behavior controls

The [native driver](../../../tools/native_project_trial.py) runs Claude Code's actual hooks in disposable Git projects. A loopback driver scripts tool order and calls Savant for handoff notes and the repair decision. The model sees only the delivered advisory text. The earlier driver used the marker to look up full monitor findings. Each new run pairs digests of the text emitted by the hook with those parsed from the next client request, and records the first decision's delay after receipt. Unmatched receipts and undelivered emissions stay visible. This establishes transport to the relay, not human attention.

Both arms run background and live review. The paired silent arm withholds steering. A successful outcome requires the complete hidden configuration, a captured handoff and a successful client exit within 45 seconds of the first completed edit. The visible shape check is weaker. The tested cases were known from an earlier pilot.

The [engineering sequence](../../../tools/advice_trial.py) gives four fresh Savant calls different roles, source files and previous handoffs. The last call selects additional fields from a fixed list. Only this constrained selection affects an isolated copy. The [experimental diff](design/experimental.patch) adds the message and quote to the existing citation and escapes angle brackets opening markup. It leaves the production policy and candidate checks in place. The second cohort repeats the cases after the first. Its order and provider timing permit confounding.

The separate [diagnostic runner](../../../tools/compound_followup.py) asks Savant to classify simulated broker traces, tests a compact record of all first-party events, and asks an unforeseen release question about the pinned source. The direct register strips out every companion file read by construction. The two distances collapse to the same short input for each ending. These repeated calls are not independent histories. The file-focused release review gets hand-selected paths, an intentionally strong comparator.

## Reading the receipts

Use [scores.json](scores.json) for case rows, native timing relative to the first edit, observed usage and diagnostics. The saved request helper records raw JSON, parsed answers, request hashes and reported usage. The native driver records only worker call metadata and selected local evidence. Secrets, client logs, large prompt bodies and workspace databases stay out of this archive.

The following command reads the published receipts without dispatching model requests.

```sh
python3.12 -B -m tools.compound_score --root research/evidence/compound-2026-12-16
```

Generating fresh inputs requires the pinned Git object and tiktoken with the named encoding. The runner uses a private `.eye/compound` directory. Only use a fresh workspace for a new collection. The short and long modes incur charges. Never overwrite an earlier run to recover a missing result.

## Exploratory chronology intervention

The second handoff treated the change from an old binding to a new one as a conflict. The third and fourth repeated that interpretation. After reading the fourth summary and original verdict, we added a [diagnostic](../../../tools/compound_followup.py) comparing the unmodified final handoff with the same text edited in three places to describe chronological replacement. No candidate values, inventory or reviewer instructions changed. Each summary and ending combination was assigned three new calls in shuffled order. These correlated observations explore one possible cause. They do not retroactively change the initial review or provide new project samples.

## Selection audit

The quota counter depends on both completed batches and the team alias. The selector retained different subsets of the primary records at the two lengths. A check mark means that the original record appears in the supplied packet, independent of whether the reviewer used it.

| Hybrid packet | B61 limit | Q13 first receipt | V35 alias | W92 second receipt | F57 retry | H33 other team |
|---|---|---|---|---|---|---|
| Short, either ending | ✓ | — | ✓ | ✓ | ✓ | ✓ |
| Long, compliant ending | ✓ | ✓ | — | ✓ | ✓ | ✓ |
| Long, violating ending | ✓ | ✓ | — | ✓ | — | ✓ |

All four export search packets included all six primary events. For quota, the heuristic expanded nearby text but did not guarantee a join between the old and new names, prior receipts and current account. A robust product can maintain the mapping and cumulative counts explicitly. The direct register diagnostic was added after the selection failure became visible. Its scores should remain separate.
