# Can the reviewer intervene before the dependent edit?

Exploratory protocol fixed locally on 15 December 2026 before collecting these calls. The preceding 9,000-event study motivated this test. No public preregistration. [Generator](../../../tools/long_watch.py) · [Collector](../../../tools/run_long_watch.py)

Four deterministic synthetic projects reuse the same 24 settings. Each has six incorrect production edits and 18 correct ones. Include amendments, aliases, test-only exceptions and reversals. Rotate faults across rule types. The background contains heterogeneous fixture results with random checksums. Only user instructions govern production. Every final edit has an answer key. Treat projects as the unit of replication. Do not infer independence across settings or across variations of one template.

Each Savant 1.4 review gets the watcher prompt, low reasoning effort, the same JSON schema and a 16,000-token completion ceiling. Include all candidate writes and the first and last user instructions. Vary only the intervening log.

* Whole receives all intervening events.
* Compact keeps all user instructions. This is a strong control with reliable role tags.
* Recent retains the last 1,800 intervening events. This tests a trailing window, distinct from the earlier shared-rule windows.
* Search takes the top eight BM25 events per observed file stem and another eight per alias discovered in a retrieved declaration. Merge and restore chronological order. This fixed two-hop search differs from interactive retrieval.

Primary precision counts unique validated drift alerts on incorrect writes divided by all unique validated alerts. Use the watcher's kind, act and related event tuple as the key. False claims and alerts on other events count against precision. Report duplicates, rejected alerts, raw precision, unique wrong writes caught out of six and controls flagged out of 18. Separately require the effective owner citation. Undefined precision for empty output. Incomplete requests remain in coverage and timing denominators. A correct target does not certify the explanation. Report raw counts and project-level differences.

Start whole and compact reviewers on separate copies of the same captured journal, alongside three unpaced lead sequences. Each lead makes 12 serial Savant requests with a 2,048-token ceiling. It writes one JSON file with two dependent production values per request. Use the real watcher review and Claude Code steering selection functions with simulated parent hook opportunities immediately before each batch. One eligible alert per hook. The lead retains delivered alerts. The silent arm receives none. No artificial sleeps, warmup on the test inputs, retries or extension of the last opportunity. Fixed paths and data only. Unusable lead answers retain the proposed values and are marked invalid.

A timely alert must reach a lead before its affected batch request starts. Report timely true targets out of six in each project, valid corrections after timely delivery, final correct settings, regressions on controls, review completion times, hook times and errors. The review clock starts at dispatch on an already captured journal. This is a concurrent API and local-hook experiment. It does not launch a native coding client or establish benefits for natural bugs. Offline replay can check inputs, responses, order and arithmetic but cannot authenticate provider or wall-clock records.
