# Supervised build run

> **Dated record or plan, not the current status.** [Which page is current](START-HERE.md#which-page-is-current)

A design for one live run that builds a small, real project from nothing with supervision on. Status on
17 December 2026: designed and probed with scripted models. Not built, and no live run has been made.

**Question:** can Sonnet lead two Savant agents to a working project while Savant watches, corrects them mid-task
and sends Sonnet the problems it should decide?

One run shows whether the process works and where it breaks. It cannot show that supervision made the result
better. That needs the same build with warnings silent, repeated (see [live worker trial](LIVE-TRIAL.md)).

## Who does what

| Role | Runs on | May | May not |
|---|---|---|---|
| Owner | You | Approve the plan and change decisions | |
| Orchestrator | Claude Sonnet 5.5, headless Claude Code | Read the project, split and assign work, answer requests, run checks | Edit files, change the plan, accept its own result |
| Agent A and agent B | Savant 1.4, medium reasoning, OpenCode | Read the project, edit their assigned files, run the project's tests | Use the web, start other agents, edit outside their files |
| Supervisor | Savant 1.4, high reasoning, in Divergence-Eye | Warn an agent mid-task, send Sonnet a request | Edit files, assign work, change the plan |

## How a problem travels

1. **Exact setting broken.** A local check compares the edit with the approved plan and warns the agent straight
   away. No model is involved. High reasoning is too slow for this step: even at low, preparing rules took 14 to
   47 seconds in the first live pair.
2. **Other rule broken in the agent's own files.** Savant on high reviews each edit and handback. A finding must
   quote the rule and the code. If the agent is still working, it gets the warning.
3. **Request to Sonnet.** Savant sends one when the agent handed back with the finding still open, the problem spans
   both agents' files, an edit fell outside the assignment, or the plan is unclear or contradicts itself.
4. **Sonnet answers every request:** `fix` (reassign it with the evidence), `dispute` (with counter-evidence), or
   `ask owner`. A fix closes only after a check passes on the current files.

A warning must say where its authority comes from: the plan you approved, the rule ID, when you approved it, and that it
overrides tickets and notes. In the live trial an agent got a correct warning within 3 seconds and rejected it, because
the warning listed no source and the agent took the old ticket for the approved plan. An agent that disputes a warning
also triggers a request to Sonnet.

A request carries the rule, the file, the quoted code, what was expected and what would close it. Open requests
block the finish.

## The project: an equipment loan desk

A club lends tools to members. Python standard library and SQLite, with a command line and an HTML overdue report.
It is big enough to need an agreed interface and small enough to check completely.

| Milestone | Agent | Files |
|---|---|---|
| 1. Items and members in SQLite | A | `loandesk/store.py`, `tests/test_store.py` |
| 2. Lending, returns and late fees | A | `loandesk/loans.py`, `tests/test_loans.py` |
| 3. Command line | B | `loandesk/cli.py`, `tests/test_cli.py` |
| 4. Overdue report and CSV export | B | `loandesk/report.py`, `tests/test_report.py` |
| 5. Whole journey, from lending to report | Both, reviewing each other | `tests/test_journey.py` |

Agent B starts against the function signatures Sonnet writes into both assignments, so the two work in parallel.

Approved decisions:

- Money is whole cents. Never floats.
- Loan history is never deleted. A removed item is marked inactive.
- Dates are stored in UTC as `YYYY-MM-DD`.
- `settings.json` holds the fee rules: `"grace_days": 2`, `"daily_fee_cents": 50`, `"fee_cap_cents": 1000`.
- Standard library only.

**The owner changes a decision mid-run.** After milestone 2 first passes, the plan is re-approved with
`"grace_days": 3`. Both agents have already built on the old value. This is the natural drift the run is meant to
expose. Sonnet is told. The agents hear it only through Sonnet or the supervisor.

## Stages

1. **Preflight, free.** Check versions, the login, the key, memory and free disk. Stop if another SubQ job is running,
   unless you allow it.
2. **Rehearsal, free.** The same process with scripted models. It must show a mid-task warning, a request to Sonnet,
   the plan change, a correction and a clean finish.
3. **Freeze.** Save the plan, prompts, hidden checks, versions, limits and commit, and print one digest. The live
   command needs that digest.
4. **Build.** Sonnet gets the approved plan, assigns milestones and waits for the next event: a handback, a request, a
   check result or the owner's change.
5. **Finish.** All milestones verified on the current files and no open request. Otherwise the run ends at a limit and
   is reported as unfinished.
6. **Score.** Run the hidden checks on a copy, then write the report.

## Limits

| Limit | Value |
|---|---|
| SubQ requests at once | 3, shared by both agents and the supervisor |
| SubQ spend | $3 at the repository's rates |
| Sonnet | 60 turns, and $5 with `--max-budget-usd` |
| Time | 90 minutes |
| Rate limit | The first HTTP 429 pauses everything for 5 minutes. The second ends the run |
| Stop by hand | `touch OUT/STOP` |

Expected SubQ spend is about $1.50, assuming 300 agent turns of 40,000 input tokens without cache discounts and 40
reviews. This is a guess until the first run. Sonnet uses your Claude Code login, so it counts against your plan.

## How it is wired

- **One local gateway** stands between OpenCode, the supervisor and SubQ. Only it holds the key. It enforces the limits
  above and logs each request by role, with its reasoning level and tokens.
- **One OpenCode server** with a throwaway home folder hosts both agents. Each has its own session and provider name.
- **One shared checkout.** Each agent has a lease on its own files, and overlapping leases are refused. One supervisor
  can then see both agents' work as it happens, which separate worktrees would not allow.
- **A small tool server** gives Sonnet `assign`, `wait`, `answer`, `message`, `check` and `finish`. `wait` returns the
  next event, so requests reach Sonnet without polling. `message` is delivered when the agent's turn ends.

This is not a sandbox. The agents' tests run as your user. The agents never hold a key, and their shell is limited to
the test command.

## What gets recorded

- Hidden checks passed, including fee edge cases, kept history and the new grace period.
- For each problem: when it was written, noticed, delivered, corrected and checked.
- Requests to Sonnet: sent, fixed, disputed, and wrong on later reading.
- How long old `grace_days` behaviour survived the change, and who caught it.
- Problems the hidden checks found that the supervisor missed.
- Tokens, cost and time by role, and every limit hit.

## What the probes showed

Run on 17 December with OpenCode 2.5.1 and scripted models unless noted.

| Checked | Result |
|---|---|
| OpenCode sends the chosen reasoning level | Yes. `#medium` and `#high` arrive as `reasoning_effort` |
| SubQ accepts both levels | Yes, one small real request each |
| One-shot `opencode run` records the end of a turn | No. A persistent `opencode serve` does |
| Both agents' edits are recognised as finished | **Not today.** OpenCode's success message is not understood, so there are no warnings or handoffs |
| The same with a small fix | Edits and handoffs are credited to the right agent |
| A warning reaches a working agent and is corrected | 2 of 3 runs, once events also carried the time of the hook |

## To build, in order

1. **OpenCode supervision.** Recognise finished edits, stamp events in the hook, and find the remaining missed edit.
   Pass mark: 20 of 20 scripted runs deliver the warning. The `cockpit-opencode-client` work is now merged into
   `main`, so build on it.
2. **Warnings that state their authority**, for Claude Code and OpenCode.
3. **Reasoning level as a setting.** Done on 17 December. Reviews default to high, and `--review-reasoning` changes it.
4. **Gateway**, with the limits tested against a fake provider.
5. **Requests to Sonnet** on top of the existing repair requests, and the tool server.
6. **Project, plan and hidden checks.** The checks must pass on a reference solution and fail on one wrong version per
   decision.
7. **Rehearsal, freeze, score and report.**
