# Follow a coding session from a second device (experimental)

**What has been tested.** Pairing, revoking, alerts, repairs and interrupting pass in an automated check with two browser windows on one computer. We have not yet tried it with a physical phone.

Use the private cockpit to check your own session from a phone or another computer. The [public practice site](https://divergence-eye.copperbud513.chatgpt.site/practice) is a separate, static replay. It cannot reach your project.

## Try it on one computer first

1. Run `eye open` in your project, or `sh bin/eye open --project /path/to/project` from this checkout. Choose **Watch files locally** and start monitoring. On a new project, [set the goal and check first](PROJECT.md). You can do this without a coding assistant or API key.
2. In the desktop cockpit expand **Pair a device**. Open the displayed `http://127.0.0.1:PORT/device` address in a private window. Use the same computer for this rehearsal, so you can skip SSH. Try a 375-pixel viewport in the browser's device emulator.
3. Check that the desktop shows the right project and that the second window says **Connection ready**. Leave **View only** selected. Choose **Create pairing code** and type the 12 digits into the second window. The code works once for two minutes. Five incorrect guesses invalidate it.
4. Save an ordinary edit in a disposable project and check **Recent file changes**. Choose **Revoke access** on the desktop. Within a poll, the connected window should return to pairing. The supervisor keeps running.

To try the alternative, choose **Compare phrases** on the desktop, then **Compare phrases** on the device. Compare all three words in order. Check the project and access level on the desktop before approving. Reject any unexpected request or mismatch. The invitation expires after two minutes, including the time to approve and collect access. Only the requesting tab can collect it once.

You can also run `node tools/check_device.cjs` from the checkout with Playwright and Chromium installed. It creates a disposable project with a seeded finding, tests the two access levels, simulates a file correction and interrupts the test supervisor. It uses no model account.

## Connect a phone or second computer

**Before you start**, you need three things. This is the hard part, and Eye can't do it for you yet:

- **An SSH server on the computer that runs Eye.** On Ubuntu or WSL, install it with `sudo apt install openssh-server`. A Mac has **Remote Login** in its sharing settings.
- **A way for the phone to reach that computer.** On home Wi-Fi the computer's address can be enough. WSL usually sits behind Windows and needs extra network setup. A private network such as [Tailscale](https://tailscale.com/kb/1017/install), installed inside WSL and on the phone, avoids that.
- **An SSH app on the phone that can forward a local port.** Not every app can, and a phone may pause the tunnel when you leave the app.

If you don't already use SSH from your phone, skip this feature for now. The rehearsal above shows the same view.

You need existing SSH access to the development computer with local forwarding enabled. Keep the desktop cockpit running. Use a device and SSH account you trust. The permissions below apply to the Eye interface. Your SSH account has its own permissions.

1. In **Pair a device**, expand **Phone SSH app settings** or **SSH command for a terminal**. If you copy the command, replace `user@host` with your own SSH destination. On your other device, set up a local forward from `127.0.0.1` on that port to `127.0.0.1` on the same port at the development computer. Use your SSH app's forwarding settings or [OpenSSH](https://man.openbsd.org/ssh.1#L). For example, replace both occurrences of `41237` and the SSH destination here.

   ```sh
   ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:41237:127.0.0.1:41237 user@dev-host
   ```

2. Keep the tunnel open and visit `http://127.0.0.1:41237/device` with the displayed port. You can also expand **Show QR for the device address** and scan it after starting the tunnel. Eye draws the QR locally. It contains only the address. The host and port must match. Never share the desktop URL containing `#`, expose the port publicly or paste credentials into the demo.
3. Look for **Connection ready** and pair using either method above. **Enable device alerts** requests browser permission for generic alerts about new findings, failed checks and verified repairs. The tab polls about every four seconds. Keep the tab and tunnel open. After reconnecting, check the latest snapshot. Changes that came and went between polls can be missed.
4. Choose **Disconnect** on the device or **Revoke access** on the desktop, then close the SSH tunnel. One device is paired per cockpit. Access ends after eight hours at most, when the run changes, or when the server closes. The token stays in page memory. After a reload, revoke the old pairing and issue a new code. A disconnected screen may retain the last snapshot until it reconnects or you close it.

## If the connection drops

- If the page will not open, check the SSH forward and the current desktop port. If the page is already open, use **Check connection**. A connected tunnel with no healthy session means you should check the supervisor on the desktop.
- If the connection is ready but pairing fails, revoke any pending access and start again. A reload loses the device credential.
- If a command loses its reply, Eye retries status alone. Check the repair list or desktop before acting again. An interrupt may close the connection.

### Optional fixed port

For repeated trials on trusted machines, pass `--cockpit-port 41237` to `sh bin/eye open` or `sh bin/eye cockpit`. Choose an unused port dedicated to Eye on both machines. The launcher binds to loopback and fails if another service holds the port. Omit the option for automatic selection. Close old tabs and the tunnel when finished. Browser permissions and service worker registrations can persist for that address. Use the newly printed desktop URL and pair again each time.

The [local alert trial](REMOTE-PLAN.md#local-browser-results) uses Chromium test events. No push provider is configured. Closing the tab ends normal updates.

## What control allows

Both modes show the project name, file names, recent change summaries, milestone status, finding text and device repair progress. Findings can include sensitive details. Eye omits the desktop credential, raw transcripts and full command output. The view shows up to 20 active findings and the current run's device requests among the 12 most recent repairs.

**Control** adds three actions, each requiring confirmation.

- **Request repair** creates a brief from a current finding and its approved rule. With steering already enabled, an eligible Claude Code or OpenCode hook can pick it up during this run. With Codex or steering off, use the desktop for manual delivery. A request or delivery alone does not establish a fix.
- **Run approved checks** runs the plan's checks for that request on the development computer after delivery or a change that clears the finding. Checks run project code. Use this only in a trusted checkout. Verification requires current passing evidence and a cleared finding. The owner still closes the repair on the desktop.
- **Interrupt session** sends an interrupt to the identified supervisor. Unsaved work may be lost. If Eye cannot verify the process through `/proc`, use the development computer. Confirm exit there if the connection closes.

Revocation prevents further device requests. It leaves submitted repair requests and checks already in progress intact. Device access grants no general terminal, free-form prompts, new client launches, budget changes, sharing controls or plan approvals. Pairing itself does not enable Savant or conversation sharing.
