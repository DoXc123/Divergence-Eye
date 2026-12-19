/* Two isolated browser contexts, one disposable supervisor, no model or client. */
const assert = require("node:assert/strict");
const { execFileSync, spawn } = require("node:child_process");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const readline = require("node:readline");
const { chromium } = require("playwright");

const cwd = path.resolve(__dirname, "..");
const scratch = fs.mkdtempSync(path.join(os.tmpdir(), "eye-device-"));
const project = path.join(scratch, "invoices");
const python = process.env.EYE_TEST_PYTHON || "python3";
const env = {
  ...process.env, PATH: scratch + path.delimiter + process.env.PATH,
  XDG_STATE_HOME: path.join(scratch, "state"), EYE_SANDBOX: "none",
};
delete env.SUBQ_API_KEY;

const fullBrowser = process.env.EYE_FULL_CHROMIUM === "1";
const attention = {title:"Divergence-Eye", options:{body:"Session needs attention", tag:"eye-private"}};

// Stand in for a provider with Chromium's local push simulator. The registration
// can persist across launches. A subscription in this test lasts one pairing.
async function rehearsePush(context, phone, desktop, origin) {
  const inspector = await context.newPage();
  await inspector.goto(origin + "/device.css");
  const cdp = await context.newCDPSession(inspector);
  let registrationId;
  cdp.on("ServiceWorker.workerRegistrationUpdated", ({registrations}) => {
    const target = registrations.find(r => r.scopeURL === origin + "/device/" && !r.isDeleted);
    if (target) registrationId = target.registrationId;
  });
  await cdp.send("ServiceWorker.enable");
  await phone.click("#alerts");
  await phone.getByText("Disable device alerts").waitFor();
  assert.ok(registrationId, "No local worker registration");
  const worker = context.serviceWorkers().find(w => w.url() === origin + "/device/notify.js");
  await worker.evaluate(() => {
    self.calls = [];
    self.accepted = 0;
    const show = self.registration.showNotification.bind(self.registration);
    self.registration.showNotification = async (title, options) => {
      try {
        await show(title, options);
        self.accepted++;
      } catch (error) {
        // The headless shell can grant the page permission while denying the worker.
        if (!/permission/i.test(error.message)) throw error;
      }
      self.calls.push({title, options});
    };
  });
  const pairing = await desktop.evaluate(async () => (await api("state")).device.pairing);
  assert.ok(pairing);
  async function send() {
    const current = await desktop.evaluate(async () => (await api("state")).device.pairing);
    if (current !== pairing) return false;
    await cdp.send("ServiceWorker.deliverPushMessage", {origin, registrationId, data:"ignored test payload"});
    return true;
  }
  await phone.close();
  for (let i = 1; i <= 10; i++) {
    assert.equal(await send(), true);
    for (let tries = 0; tries < 100 && await worker.evaluate(() => self.calls.length) < i; tries++) {
      await new Promise(resolve => setTimeout(resolve, 25));
    }
    assert.equal(await worker.evaluate(() => self.calls.length), i);
  }
  assert.deepEqual(await worker.evaluate(() => self.calls), Array(10).fill(attention));
  const accepted = await worker.evaluate(() => self.accepted);
  const grouped = await inspector.evaluate(async () => {
    const registration = await navigator.serviceWorker.getRegistration("/device/");
    return (await registration.getNotifications()).map(n => [n.title, n.body, n.tag]);
  });
  console.log("Closed tab: 10 worker calls,", accepted, "browser acceptances,", grouped.length, "retained.");
  if (fullBrowser) {
    assert.equal(accepted, 10);
    assert.deepEqual(grouped, [["Divergence-Eye", "Session needs attention", "eye-private"]]);
  }
  await desktop.click("#device-revoke");
  await desktop.waitForSelector("#device-issue");
  assert.equal(await send(), false);
  console.log("Same-origin restart, fresh pairing, 10 closed-tab worker calls and revocation passed.");
}

async function test() {
  let child, browser, context;
  try {
    fs.writeFileSync(path.join(scratch, "codex"), "#!/bin/sh\nexit 1\n", {mode:0o700});
    execFileSync(python, ["-B", "-c", [
      "import shutil, sys",
      "from tests.test_repair import RepairFixture",
      "fixture = RepairFixture()",
      "fixture.setUp()",
      "shutil.move(fixture.root, sys.argv[1])",
      "fixture.doCleanups()",
    ].join("\n"), project], {cwd, env});
    let exited;
    function launch(port) {
      child = spawn(python, ["-B", "-m", "eye", "open", "--project", project, "--client", "codex",
        "--no-client", "--no-browser", ...(port ? ["--cockpit-port", port] : [])], {cwd, env, stdio:["ignore", "pipe", "inherit"]});
      exited = new Promise(resolve => child.once("exit", resolve));
      return new Promise((resolve, reject) => {
        const timeout = setTimeout(() => reject(Error("Cockpit unavailable")), 15000);
        child.once("exit", () => {clearTimeout(timeout); reject(Error("Supervisor exited"));});
        readline.createInterface({input:child.stdout}).on("line", line => {
          if (line.startsWith("Divergence-Eye cockpit http")) {
            clearTimeout(timeout);
            resolve(new URL(line.split(" ").at(-1)));
          }
        });
      });
    }
    const url = await launch();
    browser = await chromium.launch({executablePath:process.env.EYE_CHROMIUM_PATH});
    const desktop = await browser.newPage({viewport:{width:1366, height:850}});
    const mobile = {viewport:{width:375, height:812}, isMobile:true, hasTouch:true};
    if (fullBrowser) {
      // Only the disposable profile gets a permission entry for the exact loopback origin.
      const profile = path.join(scratch, "mobile");
      fs.mkdirSync(path.join(profile, "Default"), {recursive:true});
      const notifications = {[url.origin + ",*"]:{setting:1}};
      fs.writeFileSync(path.join(profile, "Default", "Preferences"),
        JSON.stringify({profile:{content_settings:{exceptions:{notifications}}}}));
      context = await chromium.launchPersistentContext(profile, {...mobile, channel:"chromium", headless:true});
    } else {
      context = await browser.newContext(mobile);
      await context.grantPermissions(["notifications"], {origin:url.origin});
    }
    const phone = await context.newPage();
    const errors = [];
    for (const page of [phone, desktop]) {
      page.on("pageerror", e => errors.push(e.message));
      page.on("dialog", dialog => dialog.accept());
      page.setDefaultTimeout(15000);
    }
    await desktop.goto(url.href);
    await desktop.click("#device-pairing > summary");
    const address = await desktop.textContent("#device-address");
    assert.equal(address, url.origin + "/device");
    const start = performance.now();
    await phone.goto(address);
    const loaded = performance.now();
    await phone.locator('#connection[data-ready="true"]').waitFor();
    async function pair(mode) {
      await desktop.waitForSelector("#device-issue");
      if (mode === "control") await desktop.selectOption("#device-mode", mode);
      await desktop.click("#device-issue");
      await desktop.waitForFunction(() => document.getElementById("pair-code").textContent.length === 14);
      await phone.fill("#code", await desktop.textContent("#pair-code"));
      await phone.click("#connect");
      await phone.waitForSelector("#session");
      assert.equal(await phone.textContent("#name"), "invoices");
      assert.equal(await phone.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
      assert.equal(await phone.evaluate(() => sessionStorage.length + localStorage.length), 0);
      await desktop.waitForFunction(() => !document.getElementById("pair-code").textContent);
    }
    await pair("view");
    console.log("Loopback load (ms)", Math.round(loaded-start), "manual pairing incl. refresh (ms)",
      Math.round(performance.now()-loaded));
    assert.match(await phone.textContent("#access"), /View only/);
    assert.equal(await phone.isVisible("#stop"), false);
    assert.equal(await phone.locator("#findings button").count(), 0);
    await phone.click("#leave");
    await phone.getByText("Disconnected. Device access revoked.").waitFor();
    await desktop.waitForSelector("#device-issue");
    await desktop.click("#device-qr summary");
    const qr = desktop.locator("#device-qr canvas");
    await qr.waitFor();
    if (process.env.EYE_DECODE_QR) {
      const pixels = await qr.evaluate(canvas => ({
        size:canvas.width,
        rgba:Array.from(canvas.getContext("2d").getImageData(0, 0, canvas.width, canvas.height).data)
      }));
      const decoded = require("jsqr")(Uint8ClampedArray.from(pixels.rgba), pixels.size, pixels.size);
      assert.ok(decoded?.data === address, "QR must contain only the device address");
    }
    await phone.context().setOffline(true);
    await phone.click("#probe");
    await phone.getByText(/Cannot reach the cockpit/).waitFor();
    await phone.context().setOffline(false);
    await phone.click("#probe");
    await phone.locator('#connection[data-ready="true"]').waitFor();
    await phone.fill("#code", "0000 0000 0000");
    await phone.click("#connect");
    await phone.getByText(/Code incorrect/).waitFor();

    async function compare(decision) {
      const began = performance.now();
      await desktop.click("#device-invite");
      await desktop.getByText("Choose Compare phrases on the other device.").waitFor();
      await phone.click("#compare");
      await phone.waitForSelector("#pending");
      await desktop.waitForSelector("#device-approve");
      assert.ok(await phone.textContent("#phrase") === await desktop.textContent("#device-phrase"));
      assert.equal(await phone.isVisible("#session"), false);
      await desktop.click("#device-" + decision);
      if (decision === "reject") {
        await phone.getByText(/Request rejected/).waitFor();
        return;
      }
      await phone.waitForSelector("#session");
      assert.match(await phone.textContent("#access"), /View only/);
      assert.equal(await phone.textContent("#name"), "invoices");
      console.log("Phrase pairing incl. approval (ms)", Math.round(performance.now()-began));
    }
    await compare("reject");
    await compare("approve");
    await phone.reload();
    await phone.waitForSelector("#pair");
    await desktop.click("#device-revoke");
    await desktop.waitForSelector("#device-issue");
    assert.equal(await desktop.inputValue("#device-mode"), "view");
    await pair("control");
    await phone.evaluate(() => {
      const show = ServiceWorkerRegistration.prototype.showNotification;
      window.notices = [];
      ServiceWorkerRegistration.prototype.showNotification = function(title, options) {
        window.notices.push({title, options});
        return show.call(this, title, options);
      };
    });
    await phone.click("#alerts");
    await phone.getByText("Disable device alerts").waitFor();
    let submissions = 0;
    await phone.route("**/device/repair", async route => {
      submissions++;
      const response = await route.fetch();
      assert.equal(response.status(), 200);
      await route.abort("connectionreset"); // Lost reply after the action was accepted.
    });
    await phone.getByText("Request repair", {exact:true}).click();
    await phone.getByText(/Retrying status only/).waitFor();
    assert.ok(await phone.locator("#session").evaluate(element => element.inert));
    await phone.locator("#repairs article").waitFor();
    fs.writeFileSync(path.join(project, "keep.txt"), "restored invoice");
    await phone.locator("#changes").getByText("keep.txt", {exact:true}).first().waitFor();
    await phone.getByText("Run approved checks", {exact:true}).click();
    await phone.getByText("Fresh checks passed. The original finding no longer matches these files.").waitFor();
    assert.match(await phone.textContent("#attention"), /changed/);
    assert.equal(submissions, 1, "The browser must never replay a command");
    await phone.waitForFunction(() => window.notices.length >= 2);
    assert.deepEqual(await phone.evaluate(() => window.notices.slice(1)), [attention]);
    await phone.click("#stop");
    await phone.waitForSelector("#pair");
    const closed = await Promise.race([exited.then(() => true),
      new Promise(resolve => setTimeout(() => resolve(false), 10000).unref())]);
    assert.ok(closed, "The temporary supervisor must exit after interrupt");
    // Keep the browser profile and worker, replace the entire server and supervisor.
    const restarted = await launch(url.port);
    assert.equal(restarted.origin, url.origin);
    assert.ok(restarted.hash !== url.hash, "desktop credentials must rotate");
    await desktop.goto(restarted.href);
    await desktop.reload(); // A change to just the fragment leaves the previous JS running.
    await desktop.click("#device-pairing > summary");
    await phone.reload();
    await phone.locator('#connection[data-ready="true"]').waitFor();
    assert.equal(await phone.isVisible("#session"), false);
    assert.equal(await phone.evaluate(async () =>
      (await navigator.serviceWorker.getRegistration("/device/"))?.active?.state), "activated");
    await pair("view");
    await phone.getByText("Enable device alerts").waitFor();
    await rehearsePush(context, phone, desktop, restarted.origin);
    assert.deepEqual(errors, []);
    console.log("Paired device verified at 375px. View, revoke, alerts, repair, check and interrupt passed.");
  } finally {
    if (context) await context.close();
    if (browser) await browser.close();
    if (child && child.exitCode === null && !child.signalCode) {
      await new Promise(resolve => {child.once("exit", resolve); child.kill("SIGINT");});
    }
    fs.rmSync(scratch, {recursive:true, force:true});
  }
}

test().catch(error => {console.error(error); process.exitCode = 1;});
