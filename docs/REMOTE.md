# Follow a coding session from a second device

Use the private cockpit to check your own session from a phone or another computer. The [public practice site](https://divergence-eye.copperbud513.chatgpt.site/practice) is a separate, static replay. It cannot reach your project.

## Try it on one computer first

1. From this checkout run `sh bin/eye open --project /path/to/project --no-client` for an existing, approved project. This runs the supervisor without starting an assistant. The usual [setup](PROJECT.md) applies, including an installed client and any previously saved review preferences.
2. In the desktop cockpit expand **Pair a device**. Open the displayed `http://127.0.0.1:PORT/device` address in a private window. Use the same computer for this rehearsal, so you can skip SSH. Try a 375-pixel viewport in the browser's device emulator.
3. Leave **View only** selected. Choose **Create pairing code** and type the 12 digits into the second window. The code works once for two minutes. Five incorrect guesses invalidate it.
4. Save an ordinary edit in a disposable project and check **Recent file changes**. Choose **Revoke access** on the desktop. Within a poll, the connected window should return to pairing. The supervisor keeps running.

You can also run `node tools/check_device.cjs` from the checkout with Playwright and Chromium installed. It creates a disposable project with a seeded finding, tests the two access levels, simulates a file correction and interrupts the test supervisor. It uses no model account.

## Connect a phone or second computer

You need existing SSH access to the development computer with local forwarding enabled. Keep the desktop cockpit running. Use a device and SSH account you trust. The permissions below apply to the Eye interface. Your SSH account has its own permissions.

1. In **Pair a device**, find the port and SSH command. On your other device, set up a local forward from `127.0.0.1` on that port to `127.0.0.1` on the same port at the development computer. Use your SSH app's forwarding settings or [OpenSSH](https://man.openbsd.org/ssh.1#L). For example, replace both occurrences of `41237` and the SSH destination here.

   ```sh
   ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:41237:127.0.0.1:41237 user@dev-host
   ```

2. Keep the tunnel open and visit `http://127.0.0.1:41237/device` with the displayed port. The host and port must match. Never share the desktop URL containing `#`, expose the port publicly or paste credentials into the demo.
3. Select the access level on the desktop and generate the code. Enter it in the device browser. **Enable device alerts** is optional. The tab polls about every four seconds and can display generic notifications when supported. A suspended tab or disconnected tunnel can miss updates. Check the last update time before acting.
4. Choose **Disconnect** on the device or **Revoke access** on the desktop, then close the SSH tunnel. One device is paired per cockpit. Access ends after eight hours at most, when the run changes, or when the server closes. The token stays in page memory. After a reload, revoke the old pairing and issue a new code. A disconnected screen may retain the last snapshot until it reconnects or you close it.

## What control allows

Both modes show the project name, file names, recent change summaries, milestone status, finding text and device repair progress. Findings can include sensitive details. Eye omits the desktop credential, raw transcripts and full command output. The view shows up to 20 active findings and the current run's device requests among the 12 most recent repairs.

**Control** adds three actions, each requiring confirmation.

- **Request repair** creates a brief from a current finding and its approved rule. With steering already enabled, an eligible Claude Code or OpenCode hook can pick it up during this run. With Codex or steering off, use the desktop for manual delivery. A request or delivery alone does not establish a fix.
- **Run approved checks** runs the plan's checks for that request on the development computer after delivery or a change that clears the finding. Checks run project code. Use this only in a trusted checkout. Verification requires current passing evidence and a cleared finding. The owner still closes the repair on the desktop.
- **Interrupt session** sends an interrupt to the identified supervisor. Unsaved work may be lost. If Eye cannot verify the process through `/proc`, use the development computer. Confirm exit there if the connection closes.

Revocation prevents further device requests. It leaves submitted repair requests and checks already in progress intact. Device access grants no general terminal, free-form prompts, new client launches, budget changes, sharing controls or plan approvals. Pairing itself does not enable Savant or conversation sharing.
