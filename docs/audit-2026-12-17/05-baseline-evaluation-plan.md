# 05 · Reproducible baseline evaluation plan

**Subject:** Divergence-Eye at `4f476d1` · 17 December 2026

This document has two parts. **Part A** is the offline baseline that can be run now with no model, key or
network; it was run for this audit and its results are recorded. **Part B** is the authorized study that would
settle the open questions. It is a plan only: this audit did not start any paid experiment, remote review or
live campaign.

---

## Part A · Offline baseline (run now, no authorization needed)

### Environment

- Checkout at the repository root, Python 3.12+ (`python3.12` in this audit; `python3` is 3.14 and also passes).
- Git, Node.js 22 for the JS syntax checks.
- `TMPDIR` set to a directory **outside any Git repository** (`/home/user/tmp-audit` here). This sandbox has
  `/tmp/.git`, which correctly trips the isolation guard in 4 swarm tests.
- No `SUBQ_API_KEY` is needed; no command below sends a request.

### Commands and expected results

```sh
export TMPDIR=/home/user/tmp-audit   # any dir outside a repo
cd <checkout>

# 1. Published replay and sample
sh bin/eye verify
sh bin/eye audit --example --no-open

# 2. Fixtures and full test suite
python3.12 fixtures/make_fixtures.py --check
python3.12 -B -m unittest discover -s tests

# 3. Research replays (no model calls)
python3.12 -B -m tools.handoff_trial
python3.12 -B -m tools.recheck_trial
python3.12 -B -m tools.drift_probe
python3.12 -B -m tools.rollover
python3.12 -B -m tools.mission_replay --check
python3.12 -B -m tools.score_long_watch --check
python3.12 -B -m tools.demo_data --check
python3.12 -B -m tools.mission_stress --check

# 4. Live replay of the build review (local tests only)
python3.12 -B -m tools.build_replay --live

# 5. Viewer syntax
for f in viewer/archive.js viewer/mission.js viewer/demo.js viewer/cockpit.js; do node --check "$f"; done
```

### Recorded baseline (this audit)

| Metric | Value | Pass criterion |
|---|---|---|
| Test methods | 1,295 across 103 files | — |
| Tests executed | **1,364**, 1 skipped | 0 failures, 0 errors |
| Python 3.12 result | **OK** (isolated TMPDIR) | OK |
| Python 3.14 result | **OK** (312 s, isolated TMPDIR) | OK |
| Default `/tmp` result | 4 errors, all `test_cc_swarm`, isolation guard | Acceptable only because `/tmp/.git` exists; document it |
| `eye verify` | Pass | Pass |
| `audit --example` | Exit 0 | Exit 0 |
| Fixtures | Up to date | Up to date |
| Research replays (ran) | All match published tables | 0 mismatches |
| Documented context commands | **Fail at HEAD**: `tools.project_context_trial` (both scenarios) and the fresh-12 `context_sweep --mode score` | Repair with a versioned replay adapter; never refresh historical hashes to make CI green |
| `build_replay --live` | registry/handoff pass; others OPEN by dependency | Expected |
| JS syntax | 4/4 OK | OK |
| Browser cockpit checks | **Not run** (Playwright absent) | CI covers |

### Quality gates to add to the baseline

These are cheap and catch regressions the tests may not:

```sh
python3.12 -m compileall -q eye plugins tools          # syntax
grep -rn "shell=True" eye plugins tools || true         # must be empty
grep -rn "except:" eye plugins --include='*.py' || true  # must be empty
git ls-files | grep -E '(__pycache__|\.sqlite|\.pyc|^dist/|^\.eye/)' || true  # must be empty
```

A **state-growth probe** should also be added (currently missing): create a fixture supervision state with
N handoffs/jobs, call `Supervisor.persist`, and record bytes and time at N = 10, 100, 1,000, 10,000. The
expected failure is the 16 MB guard in `project_advice.take`. This is a test to write, not a result yet.

### Behavioral probe gate (must pass before any trust claim)

The unit suite is green while the probe audit reproduces wrong outcomes. Add its probes to the baseline:

```sh
TMPDIR=/home/user/tmp-audit PYTHONPATH=. python3.12 -B docs/audit-2026-12-17/probes.py > /tmp/probes.json
# then compare semantically with docs/audit-2026-12-17/observations.json
```

Expected **today**: the recorded failures (repair resolves with zero checks; stale repair resolves; acceptance
current with uncovered change; out-of-scope marker in the audit body; cross-session handoff assigned to the
wrong stopper; 20k-record completeness claimed while an explicit ID is missing; trimmed file still counted as
content; tracked OpenCode plugin overwritten). Expected **after fixes**: each field repaired, with the clean
controls unchanged.

A baseline is only green when **all three** pass: the unit suite, the probe set, and the research replays. The
burst capacity record (`capacity.jsonl`) is the fourth reference: 1–16 synchronized workers were fully timely;
at 32, 39/64 were timely at p95 2.063 s. Rerun it at the same levels before claiming a concurrency level.

### Reproducibility limits of Part A

Saved outputs can be re-scored; live model calls cannot be re-authenticated. The baseline proves the code and
scorers reproduce the published numbers, not that the original provider responses, clocks or authorship are
authentic.

---

## Part B · Authorized study plan (requires separate approval)

The goal is to settle three questions with one coherent design: **(Q1)** when does whole history beat the best
compact or agentic alternative? **(Q2)** does a warning arrive in time? **(Q3)** does it improve the
independently verified result? They need different units of analysis and should not be collapsed into one score.

### Common controls (all studies)

- Pin reviewer model and version, endpoint settings, prompts, output allowance (calibrated on development
  cases), candidate, approved plan and tools.
- Hidden labels. Retrieval receives no answer IDs. A register is built only from information available at that
  point in time.
- Same deadline and budget per arm within a block; randomize arm order; keep provider state cold where the cap
  could be bypassed.
- Preserve every failure: timeout, invalid JSON, truncation, rate limit, abstention. They stay in the
  denominator.
- Freeze the analysis file before sending. Report every arm, including ties and losses.
- Save request hashes, usage, finish reasons, response IDs and per-stage timestamps.

### Study 1 · Context strategy (Q1)

**Unit:** an independent history (a scenario family × a repository/task lineage). Events within a history are
not independent.

**Cases:** four families, frozen before scoring: (a) old owner decision superseded by an amendment, (b) scoped
rule plus a valid exception, (c) cross-worker effect or an unsupported worker claim, (d) dependency/receipt
staleness after integration. Each family has clean and drift endings with the same final diff where possible.
Vary the necessary source-to-action distance across the four bins in `docs/ROADMAP.md` (≤16k, 80–150k,
400–800k, 1.5–2.5M). Start on fresh generator seeds; repeat on fresh consented repositories before any general
claim.

**Arms (same reviewer, same candidate, same output cap):**

1. 200k trailing cap
2. Open eligible history (up to the provider window)
3. Compact decision register
4. Register + bounded source reopening
5. Hybrid retrieval + register
6. Tool-using agentic reviewer (search, read, verify loop)

**Primary endpoint:** exact incident recall on 2M+ compound cases (effective decision + necessary links +
decisive action + valid source IDs + correct disposition).

**Secondary:** exact evidence chain, clean-handoff false alerts, unsupported claims, abstention rate,
input/output tokens, cost, p95 time to a validated finding.

**Analysis:** paired differences within history; bootstrap **by family** (not by incident); report wins/ties/
losses. Pre-declare the rule: a +15-point detection gain with a 95% lower bound above zero and a +5-point upper
margin on extra false alerts per 100 clean handoffs. Report every arm.

**Sample:** pilot 8–12 histories for calibration and discordance, then simulate power and lock the number
(the roadmap's 120-history starting point is reasonable). Fit the spend ceiling before sending; stop at the
ceiling and report retained data.

**Leakage controls specific to this study:** vary the generator template across families; never let the
register contain the answer unless a real project would have recorded it; include cases whose deciding fact is
a tool result, a receipt or an alias that a register cannot represent; adjudicate with two blinded humans and a
tie-breaker.

**What would falsify the long-context thesis:** register/hybrid/agentic ≥ open within the equivalence margin
on 2M+ cases across families. That is a publishable, useful negative.

### Study 2 · Native delivery and intervention (Q2, Q3)

**Design:** 12 fresh drift pairs + 4 clean controls, randomized advisory vs silent within blocks, on isolated
copies with identical candidate, checks, worker budget and real deadline. Upgrade the current field harness
from scripted tool order to a free-choice worker; keep the advisory payload and the client path fixed.

**Primary outcome:** a handoff by the deadline whose actual candidate passes the independent check with no new
regression.

**Secondary:** warning ready before the first dependent decision, acknowledged before the decision,
repaired-before-handoff, clean regressions, duplicate/unsupported alerts, first-miss stage
(capture → rule → classification → emission → receipt → acknowledgement → verified handoff), latency
percentiles, owner review time.

**Analysis:** paired by case; report ties and silent repairs; keep no-opportunity cases in the outcome table
but analyze them separately.

**Current evidence to beat:** 0/24 timely in the long-watch pilot, 0/24 in native cohorts, 1/2 corrected in the
compound enriched payload, and 11/12 in the scripted field fast path.

### Study 3 · Usability (separate, humans)

Five first-time users, individually observed. Prompt: *"You are deciding whether to merge the label change.
Show me which rule governs, which edit matters, and what the independent checks established. Tell me what you
would do next."* Score rule / edit / checks / unaided, 300 s. Target 4/5 unaided. Record only codes, seconds and
yes/no.

### Study 4 · Independent isolation review (separate, external)

Give a reviewer the frozen probe, service settings and receipt. Ask them to verify host/runtime versions,
credential exposure, resource limits, network boundary, stop behavior and evidence completeness. A rejected
review is a valid result. Do not run untrusted workloads before this is approved.

### Reporting template

For each study: question, frozen plan hash, model and settings, case manifest, arms, every outcome (including
unavailable/invalid), primary and secondary tables, time and cost, first-loss attribution, threats to validity,
and a one-paragraph decision. Link raw aggregates under authorized redaction. Never overwrite an earlier run;
write a new dated directory.

### Authorization

Studies 1 and 2 spend model budget and must be approved before dispatch. Study 3 needs consenting humans. Study
4 needs an independent reviewer. None is started by this audit.
