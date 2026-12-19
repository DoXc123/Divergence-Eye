# Divergence-Eye architecture audit

> **Dated record or plan, not the current status.** [Which page is current](START-HERE.md#which-page-is-current)

**17 December 2026.** The [readiness audit](audit-2026-12-17/README.md) found a related coverage fault to finding 2 at a 600-token budget (a trimmed file still counted as reviewed), and four other faults in the repair, acceptance and sharing paths. They are fixed, with tests in `tests/test_audit_probes.py`. The test count and ratings below are from 15 December.

15 December 2026. Scope covers the working-tree implementation of the single-workspace Claude Code and Codex supervisor, based on commit `f2d2765` with local application changes. SubQ Savant 1.4 independently reviewed selected current source files. Local checks exercised the project test suite and the cases below.

## Verdict

Divergence-Eye has a coherent architecture for a local advisory beta. The approved plan, repository observations, Savant review, and verification now connect in the running application. Review and verification still need a durable handoff lifecycle. Coverage and liveness also need clearer signals before reports can establish how well the supervisor worked. [Launcher](../eye/project_app.py) · [Project supervisor](../eye/project_watch.py)

| Area | SubQ rating | Assessment |
|---|---:|---|
| Architecture | 6/10 | Versioned plans, evidence, and verification receipts fit together. Review and verification lifecycle handling needs work. |
| Operational readiness | 5/10 | Startup and resume are implemented. Shutdown and monitor liveness can leave misleading status. |
| Reporting and evidence | 5/10 | The monitor and opt-in JSONL collect useful data. Real-project coverage and timely delivery are still unproven. |

## Findings reproduced locally

1. **Final handoffs could skip review and verification.** A final edit and handoff started neither job. The changed path stayed queued for review on restart. The automatic check request was lost. SubQ also found that the daemon review thread could exit with its remote spend reservation unsettled. [Handoff scheduling](../eye/project_watch.py#L409) · [Shutdown](../eye/project_watch.py#L566) · [Reservation accounting](../eye/mission_control.py#L197)
2. **Reported review coverage could overstate the evidence.** A 70,016-byte file counted as a reviewed path when the reviewer received only its change metadata. An earlier change observed in local-only mode also failed to enter the review queue on a subsequent remote-enabled run. [Evidence construction](../eye/project_review.py#L145) · [File read limits](../eye/project_files.py#L159) · [Coverage accounting](../eye/project_watch.py#L397)
3. **The monitor could display a stale liveness state.** The status command reported `Watching` from a saved snapshot with no supervisor loop running. [Status reader](../eye/project_app.py#L92)
4. **Verification covered declared inputs.** An undeclared configuration override left a milestone marked `Verified`. A fresh run of its approved command failed. [Verification fingerprints](../eye/mission.py#L163) · [Approved check execution](../eye/mission.py#L283)

At the time of the audit, eight focused project tests passed, and the saved evidence verified offline. SubQ's ratings came from a source audit. The reproductions above used temporary fixture projects. [Project tests](../tests/test_project_app.py) · [Offline verification](../eye/__main__.py)

## Fix order

1. Persist review and verification jobs at handoff. Record completed, interrupted, pending, and unsettled work explicitly so the supervisor can resume or reconcile it.
2. Track content reviewed, metadata observed, and paths skipped as distinct outcomes. Preserve unreviewed changes for a later scoped review. Surface monitor freshness and the inputs covered by each verification receipt.
3. Run real projects through Claude Code and Codex, then publish run reports that name the approved revision, reviewed and skipped changes, checks that ran, and warnings delivered before handoff. Use those reports to measure coverage and delivery latency. [Measurement controls](PROJECT.md#collect-measurements)

## Follow-up

The project regression suite covers handoff job persistence, review coverage, monitor freshness, and verification receipts. Command receipts reopen when undeclared Git-visible project files change. The status command can report an imported check result when the launcher exits before publishing an updated monitor snapshot. [Project tests](../tests/test_project_app.py) · [Project controls](PROJECT.md)

The full suite ran 1,188 tests with one local-data skip. A launcher smoke test captured a handoff, published its verification receipt, and reported `Stopped` on shutdown. The saved evidence verified offline.

The native pilots used the bundled Ledgerline and Tally projects. They record approved plan digests, path coverage, executed checks, and delivery timing. Both pilots were controlled runs. Coverage and warning delivery on independent projects are still unmeasured. [Native pilot reports](PROJECT-PILOTS-2026-12-15.md)
