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

async function test() {
  let child, browser;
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
    child = spawn(python, ["-B", "-m", "eye", "open", "--project", project, "--client", "codex",
      "--no-client", "--no-browser"], {cwd, env, stdio:["ignore", "pipe", "inherit"]});
    const exited = new Promise(resolve => child.once("exit", resolve));
    const url = await new Promise((resolve, reject) => {
      const timeout = setTimeout(() => reject(Error("Cockpit unavailable")), 15000);
      child.once("exit", () => {clearTimeout(timeout); reject(Error("Supervisor exited"));});
      readline.createInterface({input:child.stdout}).on("line", line => {
        if (line.startsWith("Divergence-Eye cockpit http")) {
          clearTimeout(timeout);
          resolve(new URL(line.split(" ").at(-1)));
        }
      });
    });
    browser = await chromium.launch({executablePath:process.env.EYE_CHROMIUM_PATH});
    const desktop = await browser.newPage({viewport:{width:1366, height:850}});
    const phone = await browser.newPage({viewport:{width:375, height:812}, isMobile:true,
      hasTouch:true});
    await phone.context().grantPermissions(["notifications"], {origin:url.origin});
    const errors = [];
    for (const page of [phone, desktop]) {
      page.on("pageerror", e => errors.push(e.message));
      page.on("dialog", dialog => dialog.accept());
      page.setDefaultTimeout(15000);
    }
    await desktop.goto(url.href);
    await desktop.click("#device-pairing summary");
    const address = await desktop.textContent("#device-address");
    assert.equal(address, url.origin + "/device");
    await phone.goto(address);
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
    assert.match(await phone.textContent("#access"), /View only/);
    assert.equal(await phone.isVisible("#stop"), false);
    assert.equal(await phone.locator("#findings button").count(), 0);
    await desktop.click("#device-revoke");
    await phone.waitForSelector("#pair");
    await pair("control");
    await phone.reload();
    await phone.waitForSelector("#pair");
    await desktop.click("#device-revoke");
    await desktop.waitForSelector("#device-issue");
    assert.equal(await desktop.inputValue("#device-mode"), "view");
    await pair("control");
    await phone.click("#alerts");
    await phone.getByText("Disable device alerts").waitFor();
    await phone.getByText("Request repair", {exact:true}).click();
    await phone.locator("#repairs article").waitFor();
    fs.writeFileSync(path.join(project, "keep.txt"), "restored invoice");
    await phone.locator("#changes").getByText("keep.txt", {exact:true}).first().waitFor();
    await phone.getByText("Run approved checks", {exact:true}).click();
    await phone.getByText("Fresh checks passed. The original finding no longer matches these files.").waitFor();
    assert.match(await phone.textContent("#attention"), /changed/);
    await phone.click("#stop");
    await phone.waitForSelector("#pair");
    const closed = await Promise.race([exited.then(() => true),
      new Promise(resolve => setTimeout(() => resolve(false), 10000).unref())]);
    assert.ok(closed, "The temporary supervisor must exit after interrupt");
    assert.deepEqual(errors, []);
    console.log("Paired device verified at 375px. View, revoke, alerts, repair, check and interrupt passed.");
  } finally {
    if (browser) await browser.close();
    if (child && child.exitCode === null && !child.signalCode) {
      await new Promise(resolve => {child.once("exit", resolve); child.kill("SIGINT");});
    }
    fs.rmSync(scratch, {recursive:true, force:true});
  }
}

test().catch(error => {console.error(error); process.exitCode = 1;});
