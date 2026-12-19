# Start here

Updated 19 December 2026. This page gives you a five-minute path, the idea in one picture, the words we use, and which pages are current.

## Five minutes

Nothing to install and no login. You can stop after any step.

| Time | Open | What to look for |
|---|---|---|
| 0–2 min | [Interactive demo](https://divergence-eye.copperbud513.chatgpt.site/), or `viewer/start.html` from the [ZIP](https://github.com/DoXc123/Divergence-Eye/archive/refs/heads/main.zip) | An agent rewrites a requirement and reports no deviations. Follow the warning, the repair, the long read and the merge check |
| 2–3 min | [Claim sheet](../README.md#claim-sheet) | Each claim with its status and its limit in the same row |
| 3–3½ min | [One result we missed](../research/evidence/cold-review-ended-2026-12-19/README.md) | Short checks got about half the decisions right where a full reread got them all. So read a draft before you approve it |
| 3½–4 min | [The annotated cockpit](#the-cockpit-in-one-picture) | Which rule governs, what changed, what the check established |
| 4–5 min | [The x-ray on this repository](../research/evidence/xray-2026-12-19/README.md#a-real-repository-this-one) | One read of 442 files found a real mistake in our own docs. We had not planted it |

With Python 3.12, `sh bin/eye verify` checks the saved replays against their source records in a few seconds. It calls no model.

## Concept map

```mermaid
flowchart TD
    H[Conversation history] -->|long read drafts changes| D[Draft with owner quotes]
    D -->|owner approves| R[Register]
    R -->|rule, scope, exceptions| V[Review of one edit]
    E[Agent's edit] --> V
    L[Lease] -.->|records who works where| E
    V --> F[Finding]
    E -->|your own checks run| C[Receipt]
    F --> A[Acceptance]
    C --> A
    F -.->|can trigger another long read| H
```

The cockpit brings these together. A long read writes or repairs the register. Short reads apply it.

## Glossary

| Word | Meaning | Example or limit |
|---|---|---|
| **Register** | The append-only list of decisions the owner approved. Nothing is edited or deleted | It can be incomplete. A draft may miss rules, so read it before approving |
| **Authority** | Who may set or replace a rule: the owner first, then the architect, then the supervisor | A worker's report can never set a rule |
| **Scope** | The files a rule covers: everything, a folder or one file | `sandbox.txt` |
| **Exception** | Permission that narrows a rule for a stated scope. The rule stays in force elsewhere | “Allow blue labels in sandbox.txt only” |
| **Supersession** | A later entry replaces an earlier one by naming it. Earlier work is still judged by the rule of its time | “Change all labels to orange” replaces “use blue labels” |
| **Receipt** | The saved result of running your check on exact files. It goes stale when a listed input changes | It proves that check passed, not that the work is right. A weak test can pass |
| **Finding** | A reviewer's claim that an edit conflicts with a rule, citing both | It can be wrong. You can dismiss or dispute it |
| **Acceptance** | Your recorded decision to take a handoff, with its files, receipts and open items | Overriding open items needs a written reason |
| **Lease** | A time-limited record that one agent is working on certain files. Overlapping leases are refused unless the work is joint | It is a record. It does not stop a write |
| **Repo x-ray** | `eye import` recovers the rules from old sessions. `eye xray` then reads the whole repository for files that break them or contradict each other | [33 of 33 planted problems](../research/evidence/xray-2026-12-19/README.md) on synthetic repositories. It is advice and can miss problems |
| **Cockpit** | The browser view of rules, changes, findings and receipts | `viewer/cockpit.html` shows saved examples. `eye open` shows your project |

The register's exact rules are in [`eye/registry.py`](../eye/registry.py).

## The cockpit in one picture

![The Before merge view with three callouts: the rules that govern, the edit that changed production.txt, and the failed check.](media/cockpit-annotated.png)

Open `viewer/cockpit.html` and choose **Before merge** to try it. This example is synthetic and its finding is scripted. The two checks really ran. Evidence, costs, the master plan and the archive are under **More**.

## Which page is current

| For | Canonical page |
|---|---|
| What we claim, and how sure we are | [CLAIMS.md](CLAIMS.md) |
| What went against us | [LIMITS.md](LIMITS.md) |
| The argument, as entered in the competition | [COMPETITION.md](COMPETITION.md) |
| Setup and daily use | [PROJECT.md](PROJECT.md), and [REMOTE.md](REMOTE.md) for a phone |
| The main register trial, final | [REGISTER-LIFECYCLE-EVALUATION-2026-12-18.md](REGISTER-LIFECYCLE-EVALUATION-2026-12-18.md) |
| Known problems | [KNOWN-ISSUES.md](KNOWN-ISSUES.md) |
| What is built and what is planned | [ROADMAP.md](ROADMAP.md#build-status) |
| Presenting it | [DEMO.md](DEMO.md) |
| Raw runs and how to rescore them | [research/README.md](../research/README.md) |

If another page disagrees with one of these, trust the page in this table. Audits, scorecards, pilots and design plans in this folder are dated records. Each one says so at the top.
