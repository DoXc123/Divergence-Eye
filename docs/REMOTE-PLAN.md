# Easier phone pairing and background alerts

> **Dated record or plan, not the current status.** [Which page is current](START-HERE.md#which-page-is-current)

## Saved baseline

Local tag `judge-demo-private-cockpit-v1` points to `25aaa07`. See [the working setup](REMOTE.md) for SSH forwarding, one-time codes, view-only access, optional controls and foreground alerts. The public demo stays isolated. The `judge-demo` branch now includes the pairing prototype and a local alert rehearsal. Physical testing is still open.

To inspect the saved code without disturbing another coding session, run `git worktree add --detach ../eye-cockpit-baseline judge-demo-private-cockpit-v1` from the checkout, using an unused destination. Run `sh bin/eye verify` in the new folder.

## Local browser results

On 19 December 2026, Playwright drove separate desktop and 375-pixel device windows with a disposable project. These are individual automated samples. The baseline used the tagged browser script with timers around navigation and pairing.

| Trial | Loopback page load | Manual code through desktop refresh | Phrase request through approval and device view |
|---|---:|---:|---:|
| Saved baseline, Chromium headless shell | 82 ms | 986 ms | Unavailable |
| Prototype, Chromium headless shell | 125 ms | 936 ms | 2,843 ms |
| Prototype, full Chromium in headless mode | 118 ms | 1,025 ms | 2,871 ms |

Manual timing includes the prototype’s connection check. Neither SSH setup nor human entry was timed. The first scripted pairing worked without a retry. The walkthrough also decoded the QR to the device address alone, rejected a phrase, reloaded, re-paired and simulated a lost repair reply. The server received one repair request. Status polling found it again. The verified repair generated one generic alert.

The launcher still chooses a port automatically unless given [a dedicated loopback port](REMOTE.md#optional-fixed-port). After a restart at the same origin the browser retained its service worker, the desktop credential rotated and the device needed fresh pairing and opt-in. The local sender used the worker registration and a separate pairing identifier. Revocation blocked the next send.

| Device tab closed, ten synthetic events | Worker calls | Browser accepted | Notifications retained |
|---|---:|---:|---:|
| Chromium headless shell with page permission | 10 | 0 | 0 |
| Full Chromium with origin permission in a temporary profile | 10 | 10 | 1 grouped |

The shell denied the worker notification permission. Full Chromium accepted the same calls, all with the same tag and generic text. Chromium’s debugging interface injected the events. No provider received anything. This tests browser behavior only. Persistence of a real Web Push subscription, visible delivery, tap behavior on phones, missed events and arrival delays remain unmeasured.

Run from the checkout with Playwright, its Chromium binaries and optionally `jsqr` available to Node. Omit `EYE_DECODE_QR` to skip decoding. The full browser run checks that all ten calls succeed and one notification remains.

```sh
EYE_TEST_PYTHON=python3.12 EYE_DECODE_QR=1 node tools/check_device.cjs
EYE_TEST_PYTHON=python3.12 EYE_DECODE_QR=1 EYE_FULL_CHROMIUM=1 node tools/check_device.cjs
python3.12 -B -m unittest tests.test_project_device tests.test_repair tests.test_project_app
sh bin/eye verify
```

## 1. Measure the first connection

Use a disposable project and the [two-window rehearsal](REMOTE.md). Then repeat with a physical phone over SSH. Record time to establish the private connection separately from time to pair. Record retries, help needed and any confusion about which project is live. Keep results free of codes, URLs, credentials and project details.

Give a first-time tester one task without a walkthrough. “From your phone, find the changed file, tell me whether its checks passed, then remove phone access without stopping the project.” Compare this baseline with the prototype. Browser emulation covers layout and interactions. Test lock-screen behavior and tunnel suspension on real phones.

## 2. Make pairing easier

Start with a connection check, a copyable forwarding command and separate instructions for phone SSH apps. Explain whether a failure is due to the tunnel, the code or a stopped session. Keep the existing manual flow available.

Prototype a locally generated QR code for the private device address only. Keep credentials, pairing codes and control permissions out of the QR. Once the device connects, try matching a short phrase on both screens and requiring confirmation on the desktop. Retain one-time expiry, limited attempts, one device per run, view-only defaults and explicit control approval.

If tunnel setup dominates the baseline, test a stable private address through an existing private network or a user-managed tunnel. Keep the cockpit bound to loopback. Review authentication, trusted origins and revocation before adopting any new route. Do not route sessions through the public demo.

**Proposed targets** — With connectivity ready, four of five first-time testers reach the correct read-only project in under a minute unaided. No expired code, previous run or revoked device can act. Test a rejected pairing, reload, reconnect and a lost tunnel during a command. Never replay a command automatically.

## 3. Deliver alerts when the tab sleeps

First prove that a private, stable origin can support an opt-in subscription across cockpit restarts. The fixed-port trial above establishes worker registration continuity. The next step is to verify subscription continuity separately. Keep subscriptions separate from session credentials and require fresh pairing for each run. Prototype with a local test sender and synthetic events before connecting an external push service.

Compare [Web Push with a service worker](https://developer.mozilla.org/en-US/docs/Web/API/Push_API) against the current foreground alerts. Include the [iPhone Home Screen installation and explicit permission flow](https://webkit.org/blog/13878/web-push-for-web-apps-on-ios-and-ipados/). Document which provider receives delivery metadata before enabling any external sending. Protect subscription endpoints as secrets.

Foreground polling needs an open tab and tunnel. [Web Push](https://developer.mozilla.org/en-US/docs/Web/API/Push_API) lets a browser service deliver to the worker with the page closed. Before using a real subscription, identify the endpoint’s provider and document the destination, request timing and size it can observe. Keep endpoint URLs and keys out of logs and trial reports. On [iPhone and iPad](https://webkit.org/blog/13878/web-push-for-web-apps-on-ios-and-ipados/), add the private app to the Home Screen, launch it there, pair, then tap to request permission. Apple Push Notification service handles delivery. Record the selected Android browser and its provider separately. No external service is enabled in the prototype.

Send a generic “Session needs attention” for a new finding, failed check or completed repair. Group repeats. Open the private status view on tap and require valid access before showing details. Keep code, paths, prompts, credentials and action buttons out of notifications. Stop new sends after disconnect, expiry, revocation or a run change. Previously queued alerts must confer no access.

**Acceptance test** — On physical iPhone and Android devices, record delivery counts and delays for ten synthetic events per supported state. Test foreground, locked screen, closed tab, interrupted network, disabled permissions and revocation. Distinguish provider acceptance from visible delivery. Show missed events after reconnect and retain foreground polling as a fallback. Report actual results before making reliability claims.

## 4. Decide whether to ship

Rerun the browser walkthrough, device and repair tests, project app suite and offline verification. Compare completion time, errors, missed alerts and incorrect actions against the baseline. Keep new features opt-in until the physical-device evidence supports broader use. Preserve the SSH and manual-code path if either prototype fails.
