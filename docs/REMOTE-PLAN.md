# Easier phone pairing and background alerts

## Saved baseline

Local tag `judge-demo-private-cockpit-v1` points to `25aaa07`. See [the working setup](REMOTE.md) for SSH forwarding, one-time codes, view-only access, optional controls and foreground alerts. The public demo stays isolated. This plan adds no runtime behavior.

To inspect the saved code without disturbing another coding session, run `git worktree add --detach ../eye-cockpit-baseline judge-demo-private-cockpit-v1` from the checkout, using an unused destination. Run `sh bin/eye verify` in the new folder.

## 1. Measure the first connection

Use a disposable project and the [two-window rehearsal](REMOTE.md). Then repeat with a physical phone over SSH. Record time to establish the private connection separately from time to pair. Record retries, help needed and any confusion about which project is live. Keep results free of codes, URLs, credentials and project details.

Give a first-time tester one task without a walkthrough. “From your phone, find the changed file, tell me whether its checks passed, then remove phone access without stopping the project.” Compare this baseline with the prototype. Browser emulation covers layout and interactions. Test lock-screen behavior and tunnel suspension on real phones.

## 2. Make pairing easier

Start with a connection check, a copyable forwarding command and separate instructions for phone SSH apps. Explain whether a failure is due to the tunnel, the code or a stopped session. Keep the existing manual flow available.

Prototype a locally generated QR code for the private device address only. Keep credentials, pairing codes and control permissions out of the QR. Once the device connects, try matching a short phrase on both screens and requiring confirmation on the desktop. Retain one-time expiry, limited attempts, one device per run, view-only defaults and explicit control approval.

If tunnel setup dominates the baseline, test a stable private address through an existing private network or a user-managed tunnel. Keep the cockpit bound to loopback. Review authentication, trusted origins and revocation before adopting any new route. Do not route sessions through the public demo.

**Proposed targets** — With connectivity ready, four of five first-time testers reach the correct read-only project in under a minute unaided. No expired code, previous run or revoked device can act. Test a rejected pairing, reload, reconnect and a lost tunnel during a command. Never replay a command automatically.

## 3. Deliver alerts when the tab sleeps

First prove that a private, stable origin can support an opt-in subscription across cockpit restarts. The current launcher chooses a port per launch. Keep subscriptions separate from session credentials and require fresh pairing for each run. Prototype with a local test sender and synthetic events before connecting an external push service.

Compare [Web Push with a service worker](https://developer.mozilla.org/en-US/docs/Web/API/Push_API) against the current foreground alerts. Include the [iPhone Home Screen installation and explicit permission flow](https://webkit.org/blog/13878/web-push-for-web-apps-on-ios-and-ipados/). Document which provider receives delivery metadata before enabling any external sending. Protect subscription endpoints as secrets.

Send a generic “Session needs attention” for a new finding, failed check or completed repair. Group repeats. Open the private status view on tap and require valid access before showing details. Keep code, paths, prompts, credentials and action buttons out of notifications. Stop new sends after disconnect, expiry, revocation or a run change. Previously queued alerts must confer no access.

**Acceptance test** — On physical iPhone and Android devices, record delivery counts and delays for ten synthetic events per supported state. Test foreground, locked screen, closed tab, interrupted network, disabled permissions and revocation. Distinguish provider acceptance from visible delivery. Show missed events after reconnect and retain foreground polling as a fallback. Report actual results before making reliability claims.

## 4. Decide whether to ship

Rerun the browser walkthrough, device and repair tests, project app suite and offline verification. Compare completion time, errors, missed alerts and incorrect actions against the baseline. Keep new features opt-in until the physical-device evidence supports broader use. Preserve the SSH and manual-code path if either prototype fails.
