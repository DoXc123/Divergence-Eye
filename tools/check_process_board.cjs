/* Exercise the first-run cockpit and the shipped supervisor without a model account. */
const assert = require("node:assert/strict");
const { execFileSync, spawn } = require("node:child_process");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const readline = require("node:readline");
const { chromium } = require("playwright");

const checkout = path.resolve(__dirname, "..");
const scratch = fs.mkdtempSync(path.join(os.tmpdir(), "eye-onboarding-"));
const project = path.join(scratch, "new project");
const stopFile = path.join(scratch, "stop");
const clientMarker = path.join(scratch, "assistant");
const python = process.env.EYE_TEST_PYTHON || "python3";
const guided = process.env.EYE_TEST_OPEN === "1";
const client = process.env.EYE_TEST_CLIENT || "claude-code";
const env = {
  ...process.env,
  PATH: scratch + path.delimiter + process.env.PATH,
  XDG_STATE_HOME: path.join(scratch, "state"),
  DIVERGENCE_EYE_PYTHON: python,
  PYTHONDONTWRITEBYTECODE: "1",
  EYE_TEST_STOP: stopFile,
  EYE_TEST_ASSISTANT: clientMarker,
  EYE_TEST_MARKET: path.join(scratch, "market"),
  EYE_TEST_PLUGIN: path.join(scratch, "plugin"),
};
delete env.SUBQ_API_KEY;

function runPython(code) {
  return execFileSync(python, ["-B", "-c", code, project], {cwd: checkout, env, encoding: "utf8"});
}

function prepareProject() {
  fs.mkdirSync(project);
  execFileSync("git", ["init", "-q", project], {env});
  fs.writeFileSync(path.join(project, "value.py"), "value = 1\n");
  fs.mkdirSync(path.join(project, "tests"));
  fs.writeFileSync(path.join(project, "tests", "test_value.py"), [
    "import unittest",
    "from value import value",
    "",
    "class ValueTest(unittest.TestCase):",
    "    def test_value(self):",
    "        self.assertEqual(value, 1)",
    "",
  ].join("\n"));
  fs.writeFileSync(path.join(scratch, "claude"), [
    "#!/bin/sh",
    "set -eu",
    'test "$1" = "--plugin-dir"',
    'test -n "$DIVERGENCE_EYE_STATE"',
    'printf "%s" "$DIVERGENCE_EYE_STATE" > "$EYE_TEST_ASSISTANT"',
    'while [ ! -f "$EYE_TEST_STOP" ]; do sleep 0.1; done',
    "",
  ].join("\n"), {mode: 0o700});
  fs.writeFileSync(path.join(scratch, "codex"), [
    "#!/bin/sh",
    "set -eu",
    'if [ "$1" = plugin ]; then',
    '  case "$2:$3" in',
    '    marketplace:list)',
    '      if [ -f "$EYE_TEST_MARKET" ]; then',
    '        printf \'{"marketplaces":[{"name":"divergence-eye-local","root":"%s"}]}\\n\' "$(cat "$EYE_TEST_MARKET")"',
    '      else printf \'{"marketplaces":[]}\\n\'; fi ;;',
    '    marketplace:add) printf "%s" "$4" > "$EYE_TEST_MARKET" ;;',
    '    list:--marketplace)',
    '      if [ -f "$EYE_TEST_PLUGIN" ]; then',
    '        printf \'{"installed":[{"pluginId":"divergence-eye@divergence-eye-local","enabled":true}]}\\n\'',
    '      else printf \'{"installed":[]}\\n\'; fi ;;',
    '    add:divergence-eye@divergence-eye-local) touch "$EYE_TEST_PLUGIN"; printf \'{}\\n\' ;;',
    '    *) exit 2 ;;',
    '  esac',
    '  exit 0',
    'fi',
    'test "$1" = "--no-daemon"',
    'test -n "$DIVERGENCE_EYE_STATE"',
    'printf "%s" "$DIVERGENCE_EYE_STATE" > "$EYE_TEST_ASSISTANT"',
    'while [ ! -f "$EYE_TEST_STOP" ]; do sleep 0.1; done',
    "",
  ].join("\n"), {mode: 0o700});
  fs.writeFileSync(path.join(scratch, "opencode"), [
    "#!/bin/sh",
    "set -eu",
    'printf "%s" "$DIVERGENCE_EYE_STATE" > "$EYE_TEST_ASSISTANT"',
    'while [ ! -f "$EYE_TEST_STOP" ]; do sleep 0.1; done',
    "",
  ].join("\n"), {mode: 0o700});
  fs.writeFileSync(path.join(scratch, "terminal"), '#!/bin/sh\nexec "$@"\n', {mode: 0o700});
}

function handoff() {
  runPython([
    "from pathlib import Path",
    "import sys, time",
    "from eye import watch_feed",
    "root = Path(sys.argv[1])",
    "event = dict(session='onboarding', event='Stop', agent='parent', data={}, received_at=time.time())",
    "watch_feed.record(root / '.eye/watch.sqlite', event, None)",
  ].join("\n"));
}

async function main() {
  prepareProject();
  let browser, server;
  try {
    const args = guided ? ["open", "--project", project, "--client", client, "--no-browser"]
      : ["cockpit", "--client", client, "--terminal", path.join(scratch, "terminal"), "--no-open"];
    server = spawn(python, ["-B", "-m", "eye", ...args], {cwd: checkout, env, stdio: ["ignore", "pipe", "pipe"]});
    server.stderr.on("data", data => process.stderr.write(data));
    const input = readline.createInterface({input: server.stdout});
    const url = await new Promise((resolve, reject) => {
      input.once("line", line => resolve(line.trim().split(" ").at(-1)));
      server.once("exit", code => reject(new Error("Cockpit exited " + code)));
    });
    const parsed = new URL(url);
    assert.equal((await fetch(parsed.origin + "/api/state")).status, 403);
    browser = await chromium.launch({executablePath: process.env.EYE_CHROMIUM_PATH});
    const page = await browser.newPage({viewport: {width: 1280, height: 800}});
    const errors = [];
    page.on("pageerror", error => errors.push(error.message));
    await page.goto(url);
    if (!guided) {
      await page.getByLabel("Project folder").fill(scratch);
      await page.getByRole("button", {name: "Browse…"}).click();
      await page.getByRole("button", {name: "new project", exact: true}).click();
      await page.waitForFunction((path) => document.querySelector("#browse-path")?.textContent === path, project);
      await page.getByRole("button", {name: "Use this folder"}).click();
      assert.equal(await page.getByLabel("Project folder").inputValue(), project);
      await page.getByRole("button", {name: "Open project"}).click();
    }
    const start = page.locator("#start-session");
    await start.waitFor();
    assert.equal(await page.inputValue("#client"), client);
    if (guided) {
      await page.waitForSelector("#guide[open]");
      await page.check("#use-interview");
      assert(await page.isVisible("#planning-client"));
      assert(!await page.isVisible("#goal"));
      await page.uncheck("#use-interview");
      await page.getByText("Advanced settings", {exact: true}).click();
    } else assert((await start.boundingBox()).y < 110, "Start button belongs in the top bar");
    await page.getByLabel("First task for your assistant").fill("Preserve the expected value");
    await page.getByLabel("Command that tests your project").fill("python3 -m unittest discover -s tests");
    assert.match(await page.locator("#check-hint").textContent(), /Python tests in tests\//);
    await page.getByRole("button", {name: "Count files and cost"}).click();
    await page.getByText(/2 text files, about/).waitFor();
    assert(await page.getByRole("button", {name: "Send files and start"}).isVisible(), "Nothing is sent before this step");
    await page.getByLabel("Run checks when work is handed back").check();
    await page.getByText("Advanced settings", {exact: true}).click();
    const live = page.getByLabel("Check edits during the session");
    assert.equal(await live.isChecked(), false, "Live review is off until the owner asks for it");
    assert.equal(await live.isDisabled(), true);
    const big = page.getByLabel("Check the register against the whole conversation");
    assert.equal(await big.isChecked(), false, "The whole-record check is off until the owner asks for it");
    assert.equal(await big.isDisabled(), true);
    assert.equal(await page.getByLabel("Review budget for Savant (USD)").isVisible(), false);
    await page.getByLabel("AI review with Savant").check();
    assert.equal(await page.getByLabel("Review budget for Savant (USD)").inputValue(), "2");
    await page.getByLabel("Include related conversations").check();
    assert.equal(await live.isDisabled(), false);
    assert.equal(await big.isDisabled(), false);
    if (process.env.EYE_TEST_SHOT) await page.screenshot({path: process.env.EYE_TEST_SHOT, fullPage: true});
    await page.getByLabel("Include related conversations").uncheck();
    assert.equal(await live.isDisabled(), true);
    assert.equal(await big.isDisabled(), true);
    await page.getByLabel("AI review with Savant").uncheck();
    await page.getByText("Advanced settings", {exact: true}).click();
    await start.click();
    await page.getByText("Session active", {exact: true}).waitFor();
    const coverage = page.locator("#coverage-panel");
    await coverage.getByText("What is live", {exact: true}).waitFor();
    await coverage.locator('[data-key="errors"]').getByText("On", {exact: true}).waitFor();
    await coverage.locator('[data-key="drift"]').getByText("Off: needs Savant review").waitFor();
    assert.equal(await page.getByRole("button", {name: "Check register against everything"}).isVisible(), false);
    if (process.env.EYE_TEST_SHOT_LIVE) await page.screenshot({path: process.env.EYE_TEST_SHOT_LIVE, fullPage: true});
    assert.equal(fs.readFileSync(clientMarker, "utf8"), path.join(project, ".eye", "watch.sqlite"));
    if (client === "codex") {
      assert(fs.existsSync(env.EYE_TEST_PLUGIN));
      await page.locator("#capture").filter({hasText: "Open /hooks"}).waitFor();
    }
    if (client === "opencode") assert(fs.existsSync(path.join(project, ".opencode/plugins/divergence-eye.js")));

    await page.route("**/api/state", route => route.abort(), {times: 1});
    await page.getByText("Cockpit connection lost. Reconnecting…").waitFor();
    await page.getByText("Session active", {exact: true}).waitFor();
    assert.equal(await page.locator("#message").isVisible(), false);

    fs.writeFileSync(path.join(project, "value.py"), "value = 2\n");
    handoff();
    await page.getByText("Needs attention", {exact: true}).first().waitFor();
    if (client === "codex") await page.locator("#capture").filter({hasText: "hook events this run"}).waitFor();
    fs.writeFileSync(path.join(project, "value.py"), "value = 1\n");
    handoff();
    await page.getByText("1 of 1 milestones checked and passed", {exact: true}).waitFor();

    await page.getByRole("tab", {name: "Runs", exact: true}).click();
    await page.getByRole("progressbar", {name: /Independent checks took/}).first().waitFor();
    await page.setViewportSize({width: 390, height: 650});
    await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight));
    const focus = await page.getByRole("button", {name: "Show coding window"}).boundingBox();
    assert(focus && focus.y >= 0 && focus.y < 110, "Session action stays visible on mobile");
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));

    fs.writeFileSync(stopFile, "");
    await page.getByText("No active session", {exact: true}).waitFor();
    assert.equal(await page.getByLabel("First task for your assistant").isVisible(), false);
    fs.unlinkSync(stopFile);
    fs.unlinkSync(clientMarker);
    await start.click();
    await page.getByText("Session active", {exact: true}).waitFor();
    assert.equal(fs.readFileSync(clientMarker, "utf8"), path.join(project, ".eye", "watch.sqlite"));
    await page.getByText("1 of 1 milestones checked and passed", {exact: true}).waitFor();
    await page.getByLabel("Acceptance decision").selectOption("accept");
    await page.getByPlaceholder("Reason", {exact: true}).fill("Integrated candidate reviewed");
    await page.getByLabel("Override open evidence").check();
    await page.getByRole("button", {name: "Record decision"}).click();
    await page.getByText(/Accepted · owner/).waitFor();
    await page.waitForFunction(() => document.querySelector("#acceptance-state")?.textContent === "Current");
    fs.writeFileSync(path.join(project, "value.py"), "value = 3\n");
    await page.waitForFunction(() => document.querySelector("#acceptance-state")?.textContent?.startsWith("Stale"));
    fs.writeFileSync(path.join(project, "value.py"), "value = 1\n");
    fs.writeFileSync(stopFile, "");
    await page.getByText("No active session", {exact: true}).waitFor();
    assert.deepEqual(errors, []);
    console.log(`Cockpit verified with ${client} stub: first launch, connection recovery, live coverage, failing and passing checks, mobile controls, resume, and acceptance freshness.`);
  } finally {
    fs.writeFileSync(stopFile, "");
    if (browser) await browser.close();
    if (server) server.kill("SIGINT");
  }
}

main().then(() => fs.rmSync(scratch, {recursive: true, force: true})).catch(error => {
  console.error(error);
  console.error("Temporary test project:", scratch);
  process.exitCode = 1;
});
