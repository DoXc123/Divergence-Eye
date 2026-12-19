/* Exercise the user-facing command without a GUI terminal, model key or assistant. */
const assert = require("node:assert/strict");
const {spawn, execFileSync} = require("node:child_process");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const readline = require("node:readline");
const {chromium} = require("playwright");

async function test() {
  const home = fs.mkdtempSync(path.join(os.tmpdir(), "eye-open-"));
  const project = path.join(home, "example");
  const command = process.argv[2] || path.resolve(__dirname, "../bin/eye");
  const python = execFileSync(process.env.EYE_TEST_PYTHON || "python3",
    ["-c", "import sys; print(sys.executable)"], {encoding:"utf8"}).trim();
  const env = {HOME: home, PATH:"/usr/bin:/bin", DIVERGENCE_EYE_PYTHON:python,
    XDG_STATE_HOME:path.join(home, "state"), PYTHONDONTWRITEBYTECODE:"1"};
  fs.mkdirSync(project);
  fs.writeFileSync(path.join(project, "value.py"), "value = 1\n");
  fs.writeFileSync(path.join(project, "test_value.py"), "import unittest\n");
  const server = spawn(command, ["open", "--no-browser"], {cwd:project, env, stdio:["ignore","pipe","inherit"]});
  const exited = new Promise(resolve => server.once("exit", resolve));
  let browser;
  try {
    const url = await new Promise((resolve, reject) => {
      server.once("error", reject);
      server.once("exit", code => reject(Error("eye open exited " + code)));
      readline.createInterface({input:server.stdout}).on("line", line => {
        if (line.startsWith("Divergence-Eye cockpit http")) resolve(new URL(line.split(" ").at(-1)));
      });
    });
    browser = await chromium.launch({executablePath:process.env.EYE_CHROMIUM_PATH});
    const page = await browser.newPage({viewport:{width:1280, height:850}});
    const errors = [];
    page.on("pageerror", e => errors.push(e.message));
    page.on("dialog", dialog => dialog.accept());
    page.setDefaultTimeout(12000);
    await page.goto(url.href);
    await page.waitForSelector("#guide[open]");
    assert.equal(await page.inputValue("#client"), "local");
    assert.equal(await page.inputValue("#check"), "python3 -m unittest");
    assert.equal(await page.isChecked("#remote"), false);
    assert.equal(await page.isChecked("#review-history"), false);
    if (process.env.EYE_OPEN_SHOT) await page.screenshot({path:process.env.EYE_OPEN_SHOT, fullPage:true});
    await page.setViewportSize({width:375, height:780});
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    await page.click("#guide-phone");
    assert.equal(await page.isVisible("#device-issue"), false);
    assert.equal(await page.textContent("#device-address"), url.origin + "/device");
    await page.click("#guide-workflow");
    await page.fill("#goal", "Keep value at 1");
    await page.click("#start-session");
    assert(!fs.existsSync(path.join(project, ".git")));
    assert(!fs.existsSync(path.join(project, ".eye")));
    await page.check("#init-git");
    await page.click("#start-session");
    await page.waitForSelector('#health[data-state="live"]');
    const status = () => JSON.parse(fs.readFileSync(path.join(project, ".eye/status.json")));
    const first = status();
    assert.equal(first.client, null);
    assert.equal(first.remote, false);
    assert.equal(first.health, "Watching");
    await page.click("#guide-phone");
    await page.waitForSelector("#device-issue");
    assert.equal(await page.inputValue("#device-mode"), "view");
    await page.click("#device-issue");
    await page.waitForFunction(() => document.querySelector("#pair-code").textContent.length === 14);
    const phone = await browser.newPage({viewport:{width:375,height:780}});
    await phone.goto(url.origin + "/device");
    await phone.fill("#code", await page.textContent("#pair-code"));
    await phone.click("#connect");
    await phone.waitForSelector("#session");
    await page.getByText("Manage device", {exact:true}).waitFor();
    await page.click("#device-revoke");
    await page.click('[data-jump="changes-tab"]');
    fs.writeFileSync(path.join(project, "value.py"), "value = 2\n");
    await page.locator("#activity-rows").getByText("value.py", {exact:true}).waitFor();
    await page.click("#stop-session");
    await page.waitForSelector('#health[data-state="idle"]');
    await page.reload();
    await page.waitForSelector("#start-session");
    assert.equal(await page.isVisible("#goal"), false);
    assert.equal(await page.isVisible("#guide[open]"), false);
    await page.click("#start-session");
    await page.waitForSelector('#health[data-state="live"]');
    assert.equal(first.revision, status().revision);
    assert.notEqual(first.run, status().run);
    assert.deepEqual(errors, []);
    console.log("Guided eye open passed with Git opt-in, local monitoring, paired phone, file changes and resume.");
  } finally {
    if (browser) await browser.close();
    try { execFileSync(command, ["stop", "--project", project], {cwd:project, env, timeout:35000}); }
    finally {
      server.kill("SIGINT");
      await exited;
      fs.rmSync(home, {recursive:true, force:true});
    }
  }
}

test().catch(error => {console.error(error); process.exitCode = 1;});
