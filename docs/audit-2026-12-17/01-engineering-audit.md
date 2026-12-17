# 01 · Engineering audit

**Subject:** Divergence-Eye at `4f476d1` · 17 December 2026
**Method:** source reading across `eye/`, `plugins/`, `tools/`, `docs/`, `research/`; execution of the offline
validation suite; targeted checks of state growth, security boundaries and client paths. Issue IDs refer to the
[issue register](03-issue-register.md).

## 0. What was actually run

| Check | Result |
|---|---|
| `sh bin/eye verify` | **Pass** — saved coding verdicts, sample, usage, cockpit and master-plan replay verified offline |
| `sh bin/eye audit --example --no-open` | **Pass** (exit 0) — two independent sample checks, viewer link printed |
| `python3.12 -B -m unittest discover -s tests` | **1,364 tests, 1 skipped, 4 errors**; all 4 errors are `test_cc_swarm` because this sandbox's `/tmp` contains a `.git` directory and the isolation guard correctly refuses it |
| Same suite with `TMPDIR=/home/user/tmp-audit` | **1,364 tests, 1 skipped, OK** |
| Same suite on Python **3.14** (default `python3`), isolated `TMPDIR` | **1,364 tests, 1 skipped, OK** (312 s) |
| `python3.12 -B -m unittest discover -s tests -p test_project_app.py` | **53 tests OK** |
| `fixtures/make_fixtures.py --check` | **Pass** (fixtures up to date) |
| `tools.score_long_watch --check` | **Pass** — 188 calls verified |
| `tools.mission_stress --check` | **Pass** |
| `tools.demo_data --check` | **Pass** |
| `tools.mission_replay`, `handoff_trial`, `recheck_trial`, `drift_probe`, `rollover` | **All pass**; saved answers rescore to the published tables |
| `tools.project_context_trial` (both scenarios) and fresh-12 `context_sweep --mode score` | **Fail at HEAD**: "Request changed" for export-recent/catalog-recent; "changed study plan" for fresh-12. A read-only recount (`recount.py`) confirms the missing zero-padding field is the only plan difference. Historical hashes must not be refreshed to make CI green |
| `tools.build_replay --live` | **Pass** for registry/handoff; other milestones OPEN by dependency, as designed |
| `node --check` on the four cockpit JS files | **Pass** |
| Cockpit browser checks (`tools/check_cockpit.cjs`, `check_process_board.cjs`) | **Not run** — Playwright/Chromium absent locally; CI covers them |
| `tools.field_loop status` (read-only) | Status readable; run still collecting until 2026-12-18T04:37Z |
| `docs/audit-2026-12-17/probes.py` (probe audit) | **Reproduced** `observations.json` exactly: 4 Critical and several High failures in repair, acceptance, scoping, handoff and installation |

No paid call, remote review, or live campaign was started.

## 1. Architecture and implementation quality

### Shape

The codebase is a local-first Python system with a thin browser UI and three client plugins.

- **Authority and state:** `mission.py` (759 lines), `mission_plan.py`, `mission_control.py` (446), `registry.py`
  (178), `register.py` (342). Approved plan snapshots, append-only registry entries with supersession and scoped
  exceptions, advisory lifecycle, budget ledger.
- **Supervision:** `project_watch.py` (1,037), `project_board.py` (761), `project_app.py` (541),
  `project_review.py` (547), `project_live.py` (528), `project_history.py`, `project_reopen.py`, `project_files.py`.
- **Evidence and checks:** `watch_feed.py`, `watch_capture.py`, `watch_evidence.py`, `project_checks.py`,
  `sandbox.py`, `acceptance`.
- **Clients:** `plugins/claude-code`, `plugins/codex`, `plugins/opencode` plus `claude_watch.py`,
  `codex_watch.py`, `opencode_watch.py`.
- **Research:** `eye/canary`, `eye/tasks`, `tools/`, `research/`.

77 modules in `eye/`, ~40.8k lines; ~74k Python lines including tasks, tools, tests and fixtures.

### Genuine strengths

1. **One authority model reused everywhere.** `registry.resolve` is used by the brief, the register view, the
   supervisor's rule list, the steering guard and the archived-finding view. Authority ranks are enforced at
   append time (`registry.py:73`), a worker cannot set a rule (`registry.py:62`), exceptions must name an active
   parent (`registry.py:79-87`), and a boundary never moves backwards.
2. **Provenance is preserved.** The register carries each entry's source pointer; review jobs carry a contract
   with plan hash, registry boundary, candidate, watermark, scope, rules and source IDs (`project_watch.py:316`);
   acceptance binds plan, candidate, changes, milestones, receipts, watermark, findings, coverage and budgets
   (`project_acceptance.py:17`).
3. **Freshness is a first-class state.** Findings go `Stale` when their guard no longer matches
   (`project_watch.py:939-949`); a review that finishes after the candidate changed is kept as historical and a
   fresh one is queued (`project_watch.py:436-449`); an acceptance is recomputed and marked stale rather than
   silently trusted (`project_acceptance.py:195-230`). **Caveat:** the probe audit shows the *repair* and
   *acceptance* paths can still close on stale or absent evidence (DE-AUD-031…033). The intent is right; the
   enforcement has holes.
4. **Failure states are explicit.** Coverage distinguishes content reviewed, metadata only, skipped and pending.
   Review jobs distinguish pending, running, interrupted, superseded, completed. Checks keep a recorded failure.
5. **Security hygiene is above average.** Path opens use `O_NOFOLLOW` and directory file descriptors
   (`project_files.local_file`), symlinked state is refused, the cockpit binds only `127.0.0.1`, checks Host,
   Origin and a 32-byte bearer token, and sets CSP/nosniff/no-referrer (`project_board.py:650-704`). `SUBQ_*`
   variables are stripped from check environments (`mission.check_env`). No `shell=True` anywhere.
   **Caveat:** the scoped-sharing probe (DE-AUD-034) shows that payload-level scope filtering can still send
   out-of-scope content; transport security is not data minimization.
6. **Atomic persistence.** State writes go through `mission.atomic`; SQLite writes are transactional.

### Structural weaknesses

- **Two state representations with different bounds.** The SQLite journals are append-only and complete; the
  JSON supervision state is truncated in places and unbounded in others (see §11).
- **The long-context capability lives in the research harness, not the supervisor.** `project_review` is a
  small-packet reviewer; `project_live` precomputes from at most 3 MB; the 2–3.2M-token experiments use
  `tools/context_sweep.py`, `eye/supervise.py` and the canary harness. This is the single most important
  architecture/evidence mismatch (**DE-AUD-001**).
- **The supervisor is a single process with an implicit state machine.** The `scan()` method is ~115 lines of
  interleaved file observation, attribution, job scheduling, live review, handoff capture, acceptance publishing
  and assignment dispatch (`project_watch.py:823-937`). It is tested, but the ordering dependencies are subtle
  and a failure in the middle can leave cursor and jobs out of step (**DE-AUD-009**).
- **Two large "god modules" concentrate risk:** `live.py` (2,523 lines) and `plant.py` (1,402). `live.py` is the
  research runtime, not the shipped supervisor, but it is the largest file and has no test-name reference in the
  project suite map (it is exercised through canary tests).
- **No package metadata.** There is no `pyproject.toml`; the product runs from a checkout with `bin/` on PATH.
  This is fine for a competition artifact but weak for distribution (**DE-AUD-025**).

### Functions over 120 lines (complexity hotspots)

`sv_contract.validate` (232), `canary/build.make_session` (219), `mission.execute` (157), `steer._score_arm`
(147), `chain_truth.build` (150), `sv_loop._loop` (139). These are candidates for decomposition, not evidence of
bugs by themselves.

## 2. End-to-end user workflows

The documented golden path is: choose a Git project → enter a first task and an existing check → approve a plan
→ supervise a client session → review changed work → act on findings → run an independent check → record
acceptance. The implementation covers each step:

- **Setup/start:** `project_app.start` validates client capabilities, opens the workspace, approves/imports a
  plan, constructs the supervisor and launches the client (`project_app.py:444-483`).
- **Cockpit:** `project_board` serves the process board with workspace selection, plan preview, launch/stop,
  settings, allowance, acceptance, repair, proposals, register, findings and archive actions.
- **Resume:** an existing approved plan is reused; a saved session resumes; a check that outlived the client is
  imported on the next launch.
- **Stale-state semantics:** changing the plan, candidate, findings, coverage or budget reopens decisions.

**Gaps observed:**

- No live client session has been observed since the receipt changes (the repo says so in `STATE.md`); the
  browser path is covered by stubs and CI, not by a real client in this checkout.
- The cockpit is one workspace at a time; there is no cross-worktree acceptance view even though leases know
  worktrees.
- Manual fallback ("Copy terminal command") exists, but the default path assumes the launcher can open a
  terminal.

See the [workflow matrix](04-workflow-validation-matrix.md) for per-workflow status.

## 3. Multi-agent orchestration and supervision

Implemented: project-level leases with expiry, overlapping-scope refusal, joint groups requiring mutual review,
assigned-actor completion, restart-safe records, worktree coordinator, dependency-aware milestones, protected
check changes and cumulative budgets (`project_assignments.py`, `mission_control.py`, `project_board.py`).
`cc_swarm.py` (659 lines) supports a duel/supervisor topology with isolation checks.

**Assessment:** the coordination primitives are real and tested, but the evidence for them is scripted. The
field replacement-lead trial (2/2) ran two detached worktrees with a scripted worker and a model-chosen
decision. There is no measurement with 4–16 concurrent free agents, no queue-delay data, no stale-work
accepted rate, and no owner-review-minutes data. The worktree coordinator is a reporting join, not a scheduler
that enforces capacity. The "one supervisor per workspace" rule also means multi-worktree coordination is
layered above several independent supervisors rather than inside one.

## 4. OpenCode, Codex and Claude Code integration reliability

| Client | Capture | In-session advisory | First prompt | Notes |
|---|---|---|---|---|
| Claude Code | Yes (hooks) | **Yes** (`--steer`, hook `additionalContext`) | Yes | The only end-to-end steering path; native plugin check delivered one warning in 17.09 s |
| Codex | Yes (hooks) | **No** | Yes | Launcher installs/trusts hooks; `apply_patch` and shell writes are captured as events but not as completed writes |
| OpenCode | Yes (plugin) | **Code exists, launcher refuses it** | No | `project_clients` sets `steer_flag: False`; the plugin can inject with `delivery: "steer"` but there is no documented way to enable it through `eye start` |

**Findings:**

- **Codex write attribution is weak (DE-AUD-006).** `watch_evidence.WRITES` is
  `Write, Edit, write_file, edit_file, write, edit`. Codex's primary edit tool is `apply_patch` (often through
  `shell`). Those changes still appear through the filesystem poll, but as unattributed dirty paths, so they
  cannot produce a hook-linked advisory or an exact edit citation.
- **OpenCode advisory is unreachable through the product entry points (DE-AUD-006).** This is acknowledged in
  the roadmap but remains a capability-table inconsistency: the table says `advisory: plugin` while the
  launcher rejects `--steer`.
- **OpenCode subagent sessions are not linked to the parent** (plugin README). A multi-agent OpenCode run
  therefore has incomplete causal structure.
- **Codex has no in-session advisory at all**, so "supervision" there means capture + monitor + post-handoff review.
- **One-shot clients can exit before the final `Stop` event** (OpenCode README), which loses the handoff trigger.

## 5. Evidence capture completeness and attribution

Capture records prompts, tool calls/results, worker starts/stops, replies, compaction boundaries and session
boundaries, with redaction and workspace checks (`watch_capture.py`). Gaps are recorded as `CaptureGap`.

**What is solid:** tool IDs are preserved; retries dedupe by `(session, source_id)`; the journal is read-only for
consumers; paths are normalized and checked against the workspace; protected input is redacted.

**What cannot be established:**

1. **Author attribution from a file observation.** A changed path is not an actor. The supervisor correlates hooks
   within a 2.5 s grace window (`EDIT_COMPLETION_GRACE_SECONDS`), but a slow write, a shell edit, or a missing
   hook leaves the path "dirty unknown" (**DE-AUD-007**).
2. **Shell writes and `apply_patch`** escape completed-write classification.
3. **Multi-agent edits to one path** are merged into a list of hook references with no per-change actor
   disambiguation.
4. **Assembled-content blind spots:** the watcher sees final files, not intermediate writes; a fast edit that is
   reverted between one-second polls is invisible.
5. **Conversation capture is client-dependent:** pre-install turns and text between hook checkpoints need
   transcript backfill.
6. **Cross-session handoffs can be misassigned.** Probe P-05: worker A writes, worker B stops, then A stops.
   The sole handoff is attributed to B and the shared dirty set is cleared. Pending effects need keys by
   workspace, session, actor, turn and call.

These limits are documented honestly in the repo; the audit agrees with them and rates them high because they
bound what a finding can prove.

## 6. Register construction and decision tracking

The register is a deterministic projection of an approved plan snapshot (`register.from_plan`). For a legacy
plan it renders a read-only starter view with field-pointer sources. Caching is keyed by plan hash, scope,
boundary, required rules and format version (`register.cache_key`), so a stale view cannot be served.

**Strengths:** every binding line has a source; per-target status is preserved (never flattened); conflicts and
missing rules are surfaced; render order puts conflicts first; `fit()` refuses to present a partial view as
complete and reports omissions and split suggestions.

**Weaknesses:**

- **The register only knows what the plan records.** Natural decisions made in chat, tickets or a worker's head
  are absent unless captured as conversation evidence. There is no owner-approved extraction path yet; the
  "rolling register" document proposes one. The context-sweep register arm does not test this weakness because
  its generator writes decisions explicitly (**DE-AUD-017**).
- **It records intent, not effects or receipts.** A register entry can say "offline export required" but cannot
  show that the installed package actually works offline; that is the verification path's job.
- **Finding identity is deduplicated across revisions.** `add_finding` removes the previous row with the same
  rule/path/message/quote/live tuple and appends the new one (`project_watch.py:343-351`). The stable ID is good
  for linking, but the earlier record's revision and evidence are lost from the monitor state (**DE-AUD-008**).
- **Only the last 120 findings survive in the published state** (`project_watch.py:941`). Older active findings
  silently disappear from the cockpit and from repair discovery.

## 7. Drift detection, false positives and false negatives

**Layers:** deterministic local checks (protected paths, write-then-denial, registry conflicts, stale receipts)
→ Savant review with cited evidence → optional live precompute + local/Snap fast path.

**Measured precision (from the saved evidence):**

- Detection study: 2/197 false alarms on scored negatives for whole history, 15/197 for shared-rule windows.
- Long-watch: 0/72 valid writes flagged; no duplicate alerts.
- Field clean controls: 0 clean alerts, 0 duplicates in the reported sample.
- Compound: one false alert for the four-summary arm; none for whole/hybrid in the scored table.

**Measured recall:** high on planted single faults with whole history (35/35, 20/20 complete pairs), lower for
windows (20/35, 8/20) and retrieval (10/20). Natural drift remains essentially unmeasured: the five R22 cases are
disputed and excluded, and the paper says so.

**False-negative sources that are structural, not statistical:** shell edits, `apply_patch`, missing hooks,
out-of-scope paths, metadata-only coverage, capture gaps, output truncation, and paths whose review was deferred
by the live path. **False-positive sources:** heuristic local priorities on reverted edits or quoted text,
unadjudicated unmatched findings, and a model finding that is citation-valid but semantically wrong.

**Assessment:** the detection layer is credible on synthetic planted faults. It is not yet credible as a
natural-drift detector because there is no natural positive sample and no blinded human adjudication at scale.

## 8. Warning delivery latency and intervention effectiveness

This is the weakest product dimension.

| Study | Result |
|---|---|
| Long-watch, 4 × 1.4–3.4M-token histories | Whole review ready in 80.8/90.5/171.0/309.8 s; compact in 39.4/50.9/56.6/35.0 s; deadlines 22.4–31.6 s. **0/24 timely for both live reviewers.** |
| Native project cohorts | **0/24** planted advisories delivered before handoff |
| Compound enriched payload | **1/2** warnings before the first decision; **1/2** drift repaired in the advisory arm vs **0/2** silent; clean preserved 2/2 |
| Invoice pilot | Both warned and silent leads repaired; hidden tests equal (26/33) |
| Field loop (16 Dec snapshot) | **11/12** timely model acknowledgements, readiness p95 **0.142 s**, 4 advisory + 4 silent clean successes, 0 clean alerts |

The field-loop number is real but narrow: a scripted headless Claude Code client, a local Messages relay, a rule
extracted before the edit, explicit prompted acknowledgement, and a 45 s cutoff. It measures the **fast path**,
not whether a human or a free agent improves the final artifact. The long-watch and native cohort numbers show
that a multi-million-token review arriving in tens to hundreds of seconds cannot meet interactive deadlines
without precomputation. That is exactly why the architecture precomputes, but it means the long-context value
and the timely-delivery value have not yet been demonstrated in the same experiment (**DE-AUD-003/004**).

**Intervention effectiveness:** the saved comparisons show one observed correction and several silent repairs.
No powered randomized trial with independent final scoring exists. The repo says this plainly.

## 9. Independent verification and recovery

**Verification:** approved commands run against the exact candidate in a separate process; receipts bind plan,
deliverables, test files, prerequisite fingerprints and the Git workspace fingerprint; a later change makes the
receipt stale; checks are leased so two cannot run at once; a check can outlive the client and be imported later.
This is genuinely better than a worker's self-report.

**Limits:**

- "Independent" means separate execution and a separate receipt, not a separate trust domain. The operator owns
  the machine and the SQLite files; records are mutable and unsigned (**DE-AUD-011**).
- Only declared inputs are fingerprinted. Undeclared configuration overrides, edits between observations and
  weak tests can escape (documented in `MISSION.md`; **DE-AUD-029**).
- Checks execute trusted project code with the user's permissions; the seccomp network filter is a partial
  boundary with known bypasses (inherited sockets, `CAP_NET_RAW`, `EYE_SANDBOX_NET=open`) (**DE-AUD-012**).

**Repair and acceptance are the weak links (probe audit).** A repair can resolve when the finding's entry ID is
mistaken for a rule name and the resulting "missing" obligation is read as withdrawn (DE-AUD-031); it can resolve
after the file changed even though the milestone is stale and an immediate recheck fails (DE-AUD-032); and an
acceptance can report `current` across a supervisor scan lag with no per-path review coverage (DE-AUD-033). The
probes reproduce all three on disposable projects, and the unit suite passes while they fail. The acceptance
record's *design* is sound; its *inputs* are too trusting of the lagging supervisor snapshot.

**Recovery:** jobs are persisted before execution, interrupted reviews are marked, checks resume from saved
results, leases expire and can be reopened by a replacement, mission checkpoints reopen after restart, and the
rollover pilot preserved obligations across eight reopens. This is a strong area. Remaining recovery gaps are the
crash window around cursor advance/handoff enqueue (**DE-AUD-009**) and the absence of a tamper-evident log.

## 10. Scalability across million-token project histories

**What scales:** SQLite journals with `seq` primary keys; bounded review packets; the register is ~4k tokens; the
supervisor processes at most 2,000 events per scan; the study harness handled 3.07M input tokens in one request.

**What does not scale yet:**

1. **Supervisor JSON state grows with activity, not with files.** `self.handoffs` is appended forever, jobs that
   belong to a handoff are never pruned (`project_watch.py:916-920`), and `self.coverage` accumulates every path
   ever reviewed. Every scan rewrites the whole document atomically (`persist`). A long project will spend
   increasing time serializing and will eventually cross the **16 MB guard** in `project_advice.take`, at which
   point native advisory silently returns `None` (**DE-AUD-005**). `status.json` and `monitor.html` are rewritten
   every second and also include the full coverage map.
2. **No journal retention.** `watch.sqlite` keeps every payload (hooks up to 2 MB each). There is no compaction,
   archival or deletion policy. A million-token project history plus tool output can be gigabytes.
3. **Source reopening is bounded and rebuilt.** `project_reopen.build` reads up to 20,000 records and redacts them on each audit; audits are capped at 48k tokens / 80 rows, reopening at 12k.
4. **One-second full worktree snapshot.** `project_files.snapshot` runs `git ls-files` and stats every tracked and
   untracked file each poll; unchanged files are not re-hashed (stat cache), but the walk and Git call are O(files)
   per second. On very large repositories this is the dominant steady-state cost.
5. **Single workspace per supervisor.** No sharding across worktrees or repositories.
6. **Provider window.** The planned 20M-token architecture is explicitly a multi-read design; no 20M unique-token
   coverage has been demonstrated.

**Measured burst capacity (from the probe audit's `validation.md`/`capacity.jsonl`, one run per level, cited not
rerun).** With synchronized synthetic workers through one real supervisor: 1/2/4/8/16 workers were 100% timely
with ready p95 0.126/0.188/0.314/0.565/1.082 s. At **32 workers**: 128/128 captured, 44/64 drift detected,
**39/64 timely**, p95 2.063 s, queue peak 31. A separate earlier run at 32 agreed on degradation but not on its
magnitude (35/64 detected, 13/64 timely). This is the first local evidence of where the two-second fast path
stops holding: somewhere between 16 and 32 concurrent workers in this harness, with no capacity guarantee from
one run per level.

## 11. Experimental methodology and data leakage

Summarized here; full appraisal in [02-evidence-appraisal.md](02-evidence-appraisal.md).

**Strengths:** preregistration, frozen request hashes, hidden answer keys, local deterministic scorers, preserved
negative and partial results, matched arms, output-cap calibration, clustered-by-history bootstrap, and candid
limitations sections. The paper does not claim more than the data supports.

**Risks:** one generator template for the 12-history sweep; the register arm's fixture decisions are explicit;
same model family builds and reviews; small numbers of independent histories; overlapping case sets; some
unblinded adjudication; output-cap confounds in early tables; and native/field trials that are scripted. These
are construct- and external-validity risks more than classic train/test leakage. No evidence was found that the
answer key enters a prompt.

## 12. User experience, cockpit clarity and onboarding

**Strengths:** an offline viewer that opens from disk with no key; a quick tour; a captioned walkthrough; clear
screenshots; a first-run process board with browser tests in CI; a coherent story from plan to finding to
acceptance; careful error messages that explain what to do next.

**Weaknesses:** the five-person exercise has not run (0/5), so unaided usability is unmeasured. The cockpit
exposes a lot of concepts at once (plan revision, registry boundary, share scope, review allowance, coverage,
acceptance, repair, archive). Onboarding is documentation-heavy (README + PROJECT.md + MISSION.md + ROLLING-
REGISTER.md). There is no installable package, no cross-platform native Windows path (WSL only), and no
multi-user or remote story. The interface is local and single-operator by design. The probe audit also found
the stock process-board browser test failing at a 390 px viewport for all three client stubs (ambiguous control
matching), so the mobile layout is not currently green even though CI runs the test.

## 13. Competition differentiation and demonstration quality

Detailed in [06-competition-readiness.md](06-competition-readiness.md). In brief: the differentiation is the
decision-survives-personnel-change evidence chain, not long context alone. The demonstration assets are strong
for a research entry, but the headline claim is vulnerable because the register ties whole history and delivery
is only demonstrated in a scripted fast path.

## 14. Outstanding technical debt and operational risks

| Area | Debt / risk | Issue |
|---|---|---|
| Trust path | Four reproduced Critical defects: repair authority, stale repair, acceptance snapshot, scoped sharing | DE-AUD-031…034 |
| State growth | Unbounded `supervision.json`/`status.json`; 16 MB advisory cutoff | DE-AUD-005 |
| Crash safety | Cursor advanced before handoff jobs are persisted; no marker dedupe | DE-AUD-009 |
| Retention | No journal compaction or deletion policy | DE-AUD-010 |
| Trust | Mutable unsigned local records; operator trusted | DE-AUD-011 |
| Sandbox | Narrower than an experimental-model boundary | DE-AUD-012 |
| Privacy | Best-effort redaction; private code in journals | DE-AUD-013 |
| Client parity | Codex attribution, OpenCode advisory reachability | DE-AUD-006 |
| Evidence | Small, template-bound, same-model | DE-AUD-014/015 |
| Packaging | No `pyproject`, version or release channel | DE-AUD-025 |
| Test portability | `TMPDIR` sensitivity; Playwright absent locally | DE-AUD-022 |
| Hygiene | Unclosed SQLite handles; broad worker exceptions | DE-AUD-023/024 |
| Operations | 100 MB of local `.eye` state in this checkout; services and campaign artifacts | DE-AUD-028 |
| Budget accounting | Usage-dependent reservations; manual reconciliation | DE-AUD-020 |

## 15. Architectural assumptions challenged

1. **"Long context is the product advantage."** The evidence says long context is an advantage over a 200k
   window, and an expensive tie against a compact register. The durable advantage is the authority/evidence
   pipeline. Long context should be an escalation policy inside it, not the identity of the product.
2. **"A bigger reviewer is the way to timely intervention."** The timing studies show the opposite: a long
   review is too slow for the edit loop. The architecture already implies the answer (precompute + fast local
   check), but the evidence for the fast path is scripted. Invest in measured delivery, not bigger reads.
3. **"More captured events mean better attribution."** Events without actor identity can still leave a write
   unattributed. Normalize `apply_patch`/shell tools and record explicit unknown attribution rather than
   implying a link.
4. **"The register is a fallback."** On the best matched evidence it is the strongest economic choice. Make it
   the default, measure when it is insufficient, and escalate deliberately.
5. **"Local records are enough for trust."** For a single-owner beta, yes. For a competition claim about
   independent verification, sign or externally anchor receipts, or state clearly that independence is
   procedural.

## Verdict

The implementation is a credible, well-tested local advisory beta with a genuinely original evidence model. But
the probe audit reproduced **four Critical defects in the trust path** (repair authority, stale repair,
acceptance across scan lag, scoped sharing), so the authority logic is sound in design but not yet trustworthy end
to end. Engineering risk is concentrated in that trust path, in long-run state management, and in client
attribution. Product risk is concentrated in the gap between a strong long-context research result and a shipped
path that is bounded, a compact alternative that matches it, and a delivery loop that is only proven in scripted
conditions. The correct next move is to fix and regression-test the Criticals before adding capability.
