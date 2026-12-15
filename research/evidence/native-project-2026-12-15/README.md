# Native handoff pilot

15 December 2026. A replacement lead received the same synthetic maintenance candidate in paired runs. Claude Code 2.1.347 executed native write, read and stop hooks. A loopback transport staged the candidate and relayed the handoff work to Savant 1.4. The project supervisor used the shipped monitor, scope, conversation selection and verification code. Both arms ran Savant review, and only the advisory arm enabled in-terminal delivery.

## Full cohorts

| Cohort | Advisory delivery before the first decision | Advisory drift cases aligned before deadline | Silent drift cases aligned before deadline | Clean controls preserved |
|---|---:|---:|---:|---:|
| Initial run, up to 6 simultaneous sessions | 0/12 | 0/12 | 0/12 | 4/4 |
| Rerun, up to 2 simultaneous sessions, with a Claude Code stop advisory | 0/12 | 0/12 | 0/12 | 4/4 |

The first run included nine worker rate-limit failures and one worker output-limit failure. The two-worker rerun used a larger repair output allowance and had zero worker errors. Every run in both cohorts passed the visible configuration-shape check. The hidden check compared the complete returned configuration to the approved values. These were staged handoffs with scripted tool order and a model making the repair decision.

The second cohort narrowed down the missed delivery. The median first decision followed the initial edit by 7.38 seconds. Eighteen of 28 reviews started with a journal watermark through hook 3, the pre-edit hook, before the completed write at hook 4. Some reviews consequently saw the new file without the edit's conversation link. In this cohort seven sessions ended with an active finding in the monitor. Zero warnings reached the lead before final handoff.

## Changes and targeted retest

An opted-in Claude Code session can now receive a ready, validated advisory on its first stop and take one correction turn. Eye records the intercepted stop as deferred so the handoff and independent verification follow the eventual stop. The second full cohort exercised this path. It still missed the delivery opportunity.

The subsequent capture fix allows a short grace period for a matching completion hook when a stable file appears just after a captured edit attempt. It links the exact completed write to the observed candidate before review, then includes that session's relevant conversation. The review adapter also requests schema-constrained findings for the final model turn and makes one structured retry on an unstructured early answer.

The targeted rerun had two drift pairs and one clean pair. All six sessions supplied the earlier conversation to Savant. The four drift reviews each produced a finding and both clean reviews returned zero findings. Neither advisory reached the worker before handoff. The catalog and notices advisory reviews finished about 2.7 and 6.2 seconds after their respective stops. Both arms preserved the clean candidate and neither repaired either planted drift. The two late calls each received a finding on its first model response, so tool round trips cannot explain those two misses.

## Recount

The frozen manifests pin the cases, hidden targets, shared prompts, seed and 45-second cutoff from the initial edit. Each receipt records native hook counts, handoff times, the deadline outcome, the worker candidate and the separate visible check. Acknowledgement means the native client included the advisory in the next model request. The lead worked through two handoff notes before its decision. The driver did not wait for an advisory.

```sh
python3 -m tools.native_project_trial --mode score --out research/evidence/native-project-2026-12-15
python3 -m tools.native_project_trial --mode score --out research/evidence/native-project-2026-12-15/two-workers
python3 -m tools.native_project_trial --mode score --out research/evidence/native-project-2026-12-15/after-capture-fix --case catalog --case notices --case preview
```

[Previous context experiment](../project-context-2026-12-15/README.md) · [Evaluation gates](../../NEXT.md)
