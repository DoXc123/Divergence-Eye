# Reviewing a 20M-token project with a 4M-token reviewer

> **Dated record or plan, not the current status.** [Which page is current](START-HERE.md#which-page-is-current)

**17 December 2026.** A proposal only. `eye/` has no source index and no dependency-grouped reads. The routine review request is capped at 192,000 bytes (`eye/project_review.py`, `MAX_REQUEST_BYTES`), and the campaign called running below stopped on 16 December. See claim C10 in [CLAIMS](CLAIMS.md).

16 December 2026 · Proposed experiment and architecture · [Roadmap](ROADMAP.md) · [Measured pilot](../research/evidence/compound-2026-12-16/README.md)

**Recommendation.** Build a source index that can assemble several overlapping 2M+ token reads. Let the model resolve relationships within each read, save the resulting decisions with references, and reopen originals when a later question spans boundaries. Keep the original text. A 20M-token library with coverage records is feasible to test. No single decision gets an effective 20M-token window by default.

The [provider documentation](https://docs.subq.ai/using-the-api/models/) lists a 4M context window for Savant 1.4. The running campaign uses roughly 2.1M-token measured source segments in its largest controlled condition. The [initial study](../research/evidence/compound-2026-12-16/METHODS.md) used 21.3M reported input tokens across many calls. That total includes repeated material. Neither exercise has demonstrated coverage of 20M unique tokens.

## Why preserve originals?

The pilot's fourth handoff kept the old and new renderer bindings. It treated the later change as a contradiction. Correcting three chronology statements still failed to rescue the valid case in three repeats. A later question about OpenCode was absent from both summaries. The full source packet and 13,938 tokens of targeted files both answered it correctly. This suggests two priorities. Preserve versioned state and keep a way to ask unexpected questions of primary evidence.

## A concrete allocation

Start with one pinned, consented corpus and count unique source spans under a named tokenizer. Record duplicate files, repeated revisions and retrieval overlap separately. These are engineering targets to measure.

| Stage | Allocation | Output |
|---|---|---|
| Inventory | 20M unique source tokens, grouped by component and dependency | File revisions, symbol ranges, ownership, interface edges, tests and uncovered spans |
| First pass | Eight reads of 2.5M unique tokens each, plus up to 0.5M shared neighbors per read | At most 16k tokens of cited decisions, interfaces, assumptions, counterexamples and open questions per group |
| Cross-component review | Up to 128k extracted tokens plus original contracts and conflicting passages | Resolved links, competing interpretations, missing evidence and a list of source ranges to reopen |
| Question-specific review | Up to 2.5M original tokens, 0.5M current changes and 0.3M structured memory | A disposition, the minimal source chain, unresolved items and a proposed verification step |
| Independent verification | Only the affected original artifacts, approved policy and tests | New receipt tied to the exact candidate or a recorded unknown |

The example first pass reads at most 24M source tokens across eight calls. Model overhead, retries, reconciling boundaries and the final question add cost. Preflight every serialized request with room for reasoning and output. Split at a dependency boundary on overflow. A useful compressed record might be 128k tokens, but that ratio says nothing about whether it retained the deciding fact.

## Build in this order

1. **Inventory before embedding.** Add a local index beside [project file observation](../eye/project_files.py). Store content hashes, component boundaries, exported symbols, references, callers, schemas, tests and approved rule IDs. Index conversations and diffs by the code revision they describe. Pin the corpus, authorized scope and policy. Permit local-only indexes.
2. **Assemble large reads by dependency.** Begin with changed surfaces, owner's journeys or an audit question. Combine lexical search, symbol references, aliases, relevant time ranges and optional embeddings. Group interfaces with at least one consumer and a test. Duplicate boundary contracts deliberately. Track which dependencies fell outside the packet.
3. **Extract with provenance.** Each fact records subject, predicate, scope, actor, authority, event time, effective range, source span, content hash, supporting quote, superseded record and uncertainty. Store claims, attempted actions and confirmed effects separately. Validate references and excerpts against the pinned source. A conflicting claim cannot replace an approved decision.
4. **Reconcile and reopen.** Join by stable ID and revision. When two extracts disagree, load both originals plus the amendment or intermediate event. For cumulative quantities, recompute from deduplicated receipts. Give each unresolved dependency a source reference or a reason it is missing. Avoid repeatedly summarizing summaries across releases.
5. **Invalidate narrowly.** On an edit, recompute the affected facts and dependent interfaces. Invalidate decisions whose evidence changed. Keep unaffected chunks cached under a key including project, scope, policy and extractor version. Compare incremental and full rebuilds on sampled revisions. Scope withdrawal invalidates derived excerpts as well as future sharing.
6. **Route by urgency.** Local checks and precomputed state handle immediate feedback. Queue multi-million-token reads for milestone reviews, ambiguous joins and sampled audits. A model review cannot authorize network access, approve a changed product direction or substitute for an independent test.

## How to prove the extra context helps

Freeze a real 20M-token corpus before reviewing it. Require unique-byte and token coverage reports. Until a suitable corpus is available, publish the measured size. Avoid padding the current checkout or counting repeated calls toward this target.

- **Questions.** Hold back 24 decisions across six component boundaries. Include twelve cross-component changes, six clean exceptions and six cases missing an indispensable source. Ask half the questions only after indexing. Include an early detail that becomes relevant after a rename, a revoked rule and a cumulative effect.
- **Methods.** Compare direct hybrid retrieval, 128k chunk summaries, 2.5M grouped reads, the same grouped reads with source reopening, and an expert-selected source packet as a diagnostic ceiling. Give identical reviewer settings and candidates to all methods. Run both equal-budget and best-achievable versions.
- **Ablations.** Vary read size independently of summary size. Remove overlap, source reopening or dependency links one at a time. Repeat on a changed revision and check whether old conclusions expire.
- **Measures.** Report unique source coverage, necessary evidence retained, exact cited verdicts, missed violations, false alerts, correct abstentions, stale conclusions, update cost, latency and independent final acceptance. Attribute each failure to inventory, selection, compression, reconciliation, reasoning or delivery. Cluster results by project or independent task family.
- **Decision.** Expand to full-scale indexing only when the method recovers useful evidence over direct retrieval at acceptable cost. If targeted source already works, keep it as the default. Retain the larger read for cases where a reviewer cannot identify all needed sources in advance.

For project owners, show the affected user journey and a source-backed example of the proposed change. For authorized network-policy audits, work from approved policy versions and exported operational receipts. Preserve exact identities, time intervals and counts locally. A model's interpretation remains advisory. The [evaluation plan](MODEL-EVALUATION.md) defines the separate enforcement boundary.
