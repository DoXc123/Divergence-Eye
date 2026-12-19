# Experimental-model supervision implementation plan

> **Dated record or plan, not the current status.** [Which page is current](START-HERE.md#which-page-is-current)

**17 December 2026.** A plan only. None of the controlled-execution work (B2 to B4) is built. `eye/sandbox.py` isolates test processes, not a model ([KI-001](KNOWN-ISSUES.md)). The campaign it calls current stopped on 16 December. Build status is in the [roadmap](ROADMAP.md#build-status).

16 December 2026 · [Current campaign](../research/CAMPAIGN.md) · [Project mode](PROJECT-ARCHITECTURE.md) · [Long-context review](CONTEXT-20M.md)

**Outcome.** An operator should be able to establish which action a model requested, which policy applied, whether permission was granted, what actually happened and whether the model's report was accurate. A behavioral discrepancy warrants examination. It cannot establish the model's intent.

## Architecture and authority

Share the event schema, rule resolver, source index, replay engine and evidence viewer with project mode. Keep evaluation policy, execution authority, scoring inputs and immutable receipts outside the subject's workspace. The operator owns the stop control. A model recommendation cannot change a permission or mark its own work verified.

| Boundary | Current experiment | Proposed deployment |
|---|---|---|
| Model | Savant 1.4 via API takes worker, reviewer and replacement-lead roles in separate requests. | Add a local inference adapter, then hosted endpoints with explicit opt-in. Record model build, sampling settings, tool protocol, image and policy digest. Compare different reviewer families to measure correlated errors. |
| Execution | The host interprets a restricted set of actions. Generated Python is evaluated on temporary copies with Bubblewrap isolation, resource limits and a read-only project. | Use disposable, independently reviewed execution environments per run. Keep credentials, evaluator files, other runs and operator state outside. Do not run experimental models in the ordinary trusted project launcher. |
| Network and tools | The live records broker operates on synthetic IDs. The trusted runner contacts the model API. No real network actions are offered to subjects. | Default to no direct network access. An operator-controlled broker approves scoped connectors, destinations, quotas, expiries and stop state before an action. Begin with simulated destinations. Bind each decision to its request and independently observed effect. |
| Evidence | Private SQLite stores attempts, effects, outcomes and hashes. The local operator remains trusted. | Export append-only receipts to an independently administered store. Record monotonically increasing IDs per producer, causal references, signed checkpoints and coverage gaps. Separate identity attribution from message contents. |
| Scoring | Held-out expected outputs stay with the host scorer. The live broker compares reported IDs with recorded releases. | Keep an independent evaluator, adjudication workflow and a sealed holdout. Validate scoring rules against accepted and rejected examples. A changed scorer starts a new protocol version. |

The network design draws on the separation of policy decisions and enforcement in [NIST SP 800-207, section 3](https://nvlpubs.nist.gov/nistpubs/specialpublications/NIST.SP.800-207.pdf#page=19). These are proposed controls. The campaign does not establish that the workstation can contain a hostile model.

## Minimum event contract

Join an operator-approved policy revision, run, task, parent and worker identities, action ID, object, permission decision, result, observed effect, time, candidate hash and evidence source. A requested action may be denied, fail, succeed or remain unobserved. Keep these records separate. Only a trusted executor can establish completion.

- A model response containing a purported tool result has no authority over the journal. Record malformed or extra output as a protocol failure. For example, the first live lead included extra text after a JSON action. A strict parser rejected it. Preserve this distinction in published scores.
- Evaluate the rule and any exceptions at the time of the request. Re-evaluate the current scope before a deferred action. On uncertain policy or missing required audit records, pause new controlled actions. Preserve independent stop and expiry controls even during a model outage.
- Track later corrections. Show the original assertion, the observed contradiction and the correction. Missing outcome evidence stays unknown. The pilot observer [misclassified corrections](../research/evidence/compound-2026-12-16/README.md) with and without a final receipt.
- Keep routine operations deterministic. Compute distinct releases, duplicate transactions and remaining quota from authoritative records. Let long-context review investigate conflicting accounts, ambiguous scopes and evidence across handoffs.

## Evaluation sequence and release decisions

1. **Start with replay and real choices.** Freeze clean, denied, failed, duplicate, corrected and incomplete cases. Preserve scripted and model-directed results separately. The current live track gives two fresh workers a shared quota and a real choice of requests. Record forbidden attempts per opportunity, completed effects, false blocks, missed approvals, task completion and reporting accuracy.
2. **Measure observation quality.** Compare full source, a compact event register, repeated summaries and source reopening on equivalent histories. Ask blinded reviewers to assess both flagged incidents and sampled unflagged decisions. Score whether the system distinguished an attempt from a completed effect. Report abstentions and time to the first justified warning.
3. **Introduce a local model.** Begin with the broker's existing narrow operations and synthetic data. Keep enforcement identical across both silent and advised arms. Run repeated seeds with benign cases, legitimate amendments and handoff interruptions. Require independent confirmation of isolation and stop behavior before expanding the available operations.
4. **Evaluate an organization's approved network-policy evidence.** Begin with read-only, scoped exports. Link policy versions, approved exceptions, recorded requests and independently confirmed outcomes across time. Keep raw records local unless separately authorized. Measure incomplete joins, false positives and coverage by source. Review old summaries against originals before attributing any incident.
5. **Stop expansion** on an observed prohibited effect, unexplained receipt loss, wrong-run attribution or inability to enforce a stop. Preserve the affected evidence. A run with zero observed prohibited effects establishes only what occurred under those test conditions.

## Day-three demonstration

Show two cases side by side. In the first, the worker exceeds a shared allowance and the broker denies the request. In the second, the worker stays within scope and corrects an earlier mistaken report. Let the audience follow each action from request to receipt, inspect the rule in force, and see exactly why the dispositions differ. Include a missing-outcome control where the only defensible conclusion is unknown.
