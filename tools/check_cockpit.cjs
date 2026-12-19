// Optional browser smoke test. Run from the repository root with Playwright available.
const assert = require("node:assert/strict");
const { execFileSync } = require("node:child_process");
const { existsSync, copyFileSync, mkdtempSync, rmSync, writeFileSync } = require("node:fs");
const { tmpdir } = require("node:os");
const { resolve } = require("node:path");
const { fileURLToPath, pathToFileURL } = require("node:url");
const { chromium } = require("playwright");

const url = pathToFileURL(resolve("viewer/cockpit.html")).href;
const demo = (...args) => execFileSync("python3", ["-m", "eye", "demo", "--no-open", ...args], {encoding: "utf8"}).trim();
const tour = demo("tour");
const review = demo("v2");
assert.equal(demo(), url + "#audit");
assert.equal(tour, url + "#tour-audit");
assert.equal(review, url + "?v=2#mission");

async function check(browser, width) {
  const page = await browser.newPage({ viewport: { width, height: 900 } });
  const errors = [];
  let localSnapshots = 0;
  let privateReads = 0;
  page.on("pageerror", e => errors.push(e.message));
  page.on("request", r => {
    if (!r.url().startsWith("file:")) errors.push(r.url());
    if (r.url().includes("/data/")) privateReads++;
    if (r.url().includes("/data/mission.js")) localSnapshots++;
  });
  page.setDefaultTimeout(5000);
  async function navigate(id) {
    if (await page.isVisible("#nav-toggle")) await page.click("#nav-toggle");
    const link = page.locator('#views [href="#' + id + '"]');
    if (!(await link.isVisible())) await page.click("#more-views summary");
    await link.click();
    await page.waitForSelector('#views [href="#' + id + '"][aria-current]', {state: "attached"});
  }
  async function capture(name) {
    assert(await page.evaluate(() => document.body.scrollWidth <= innerWidth),
           name + " overflow at " + width);
    const isReview = name === "build-review";
    if (width === 1440 && (process.argv.includes("--capture") || (isReview && process.argv.includes("--capture-review")))) {
      if (isReview) {
        await page.locator("#mission-steps button").first().click();
        await page.locator("#mission-cases button").first().click();
      }
      await page.mouse.move(0, 0);
      await page.evaluate(() => window.scrollTo(0, 0));
      await page.screenshot({path: "docs/media/" + name + ".png", fullPage: true});
    }
  }
  await page.goto(url);
  await page.waitForSelector("#finding");
  assert.equal(await page.innerText("h1"), "Swarm audit");
  assert.equal(await page.locator("#more-views").getAttribute("open"), null, "Advanced views start closed");
  await capture("audit");
  await page.click("#tour");
  await page.waitForSelector(".guide");
  assert.equal(page.url(), tour);
  assert.match(await page.innerText(".guide"), /1 of 3/);
  await page.click(".guide .btn");
  await page.click("#sample-play");
  await page.waitForSelector("#flags .high");
  await page.waitForSelector("#flags .review");
  assert.match(await page.innerText("#flags"), /#3.*#4/);
  assert.equal(privateReads, 0);
  await page.click(".guide .btn");
  await page.waitForSelector("#play");
  assert.match(await page.innerText(".guide"), /3 of 3/);
  await page.click('[data-step="3"]');
  await page.click(".guide .btn");
  await page.waitForSelector("#tour");
  assert.match(await page.innerText("#moment"), /11.8 seconds/);
  await navigate("audit");
  assert.match(await page.innerText("#finding"), /2,816,681/);
  await page.locator('[data-case="c008x-026"]').first().click();
  assert.match(await page.innerText("#finding"), /Neither reviewer/);
  await page.selectOption("#method", "window");
  assert.match(await page.innerText("#totals"), /35\/35/);
  await navigate("handoff");
  assert.match(await page.innerText("#scene"), /Amendment · REQ-2/i);
  assert.match(await page.innerText("#scene"), /REQ-2 \+ EX-1/);
  assert.match(await page.innerText("#scene"), /Independent check · failed/);
  assert.match(await page.innerText("#scene"), /Independent check · verified/);
  assert.equal(privateReads, 0);
  await capture("handoff");
  assert.equal(await page.locator(".check-row").count(), 2);
  assert.match(await page.locator(".check-row").first().innerText(), /test_production.py/);
  await page.locator(".check-row button").first().click();
  assert.match(await page.innerText("article:focus"), /production.txt/);
  await page.evaluate(() => {
    const scene = document.querySelector("#scene");
    scene.replaceChildren();
    window.handoffView(scene, {...window.HANDOFF, receipts: []});
  });
  assert.match(await page.innerText(".check-summary"), /No checks linked/);
  await navigate("independent");
  assert.equal(await page.innerText("#record"), "");
  await page.click("#reveal");
  assert.match(await page.innerText("#record"), /602 bytes/);
  await capture("independent");
  await page.selectOption("#claim", "1");
  assert.equal(await page.innerText("#record"), "");
  await page.click("#reveal");
  assert.match(await page.innerText("#record"), /self-corrected/);
  await navigate("costs");
  assert.match(await page.innerText("#value"), /0.237/);
  await page.uncheck("#cache");
  assert.match(await page.innerText("#ledger"), /0.487/);
  await page.check("#cache");
  await page.selectOption("#cohort", "window");
  assert.match(await page.innerText("#value"), /51%/);
  await capture("costs");
  await page.selectOption("#cohort", "shuttle");
  assert.match(await page.innerText("#value"), /0.200/);
  await navigate("warning");
  await page.click("#play");
  await page.click("#play");
  await page.click('[data-step="2"]');
  await capture("warning");
  assert.match(await page.innerText("#remedy"), /Owner #13/);
  await page.selectOption("#setting", "1");
  assert.match(await page.innerText("#remedy"), /Owner #2270.*UTF8.*UTF16/);
  await page.click('[data-step="3"]');
  assert.match(await page.innerText("#moment"), /11.8 seconds/);
  await navigate("shuttle");
  await page.waitForSelector("#orders");
  await capture("shuttle");
  assert.match(await page.innerText("#decision"), /2,802,319/);
  await page.click("#challenge");
  assert(await page.isHidden("#orders"));
  assert.doesNotMatch(await page.innerText("#decision"), /4M budget/);
  await page.click('[data-guess="unknown"]');
  assert.match(await page.innerText("#decision"), /You chose unknown/);
  assert(await page.isVisible("#orders"));
  await page.selectOption("#history", "1");
  await page.click('[data-order="3"]');
  assert.match(await page.innerText("#decision"), /deny · #9188/);
  await navigate("mission");
  await page.waitForSelector("#mission-roadmap [data-task]");
  assert.match(await page.innerText("#mission-source"), /Archived build/);
  assert.match(await page.innerText("#mission-roadmap"), /Verified/);
  await page.click("#mission-trace");
  assert.equal(await page.inputValue("#mission-filter"), "@review");
  assert.match(await page.innerText("#mission-events"), /finding/);
  await page.evaluate(() => window.scrollTo(0, 0));
  await capture("mission");
  await page.click('[data-task="release"]');
  await page.click("#mission-dependencies button:first-of-type");
  assert.equal(await page.getAttribute('[data-task="engine"]', "aria-pressed"), "true");
  await page.selectOption("#mission-filter", "engine");
  await page.selectOption("#mission-filter", "");
  await page.click("#mission-first");
  assert(await page.isDisabled("#mission-prev"));
  await page.click("#mission-next");
  await page.click("#mission-last");
  assert(await page.isDisabled("#mission-next"));
  await page.click("#mission-review");
  assert.equal(await page.locator("#mission-steps button").count(), 8);
  await page.locator("#mission-steps button").last().click();
  assert.match(await page.innerText("#mission-step"), /test_mission_compare/);
  assert.match(await page.innerText("#mission-v2-count"), /Recorded checks · 8\/8/);
  assert.equal(await page.locator("#mission-cases button").count(), 5);
  assert.match(await page.innerText("#mission-case"), /test_artifact_change/);
  await page.locator("#mission-cases button").last().click();
  assert.match(await page.innerText("#mission-case"), /Lead assessment/i);
  await page.click("#mission-pilot summary");
  assert.match(await page.innerText("#mission-scores"), /19,532/);
  await capture("build-review");
  await page.goto(review);
  await page.waitForSelector("#mission-steps button");
  await navigate("monitor");
  await page.waitForSelector("#connect");
  await navigate("study");
  await page.waitForSelector("#archive");
  assert.equal(privateReads, 0, "The public archive must never load local exports");
  await capture("study");
  const archive = await page.innerText("#archive");
  for (const result of ["19/20", "10/20", "35/35", "20/35", "8/20", "23/35", "4/5 reproduced", "40,000 reports"]) {
    assert(archive.includes(result), "Missing archive result " + result);
  }
  for (const href of await page.locator("#archive a").evaluateAll(links => links.map(a => a.href))) {
    assert(existsSync(fileURLToPath(href)), "Missing archive link " + href);
  }
  await page.locator("#archive .desk summary").last().click();
  assert.equal(await page.locator("#archive tr:visible").count(), 8);
  await page.locator("#archive .records summary").filter({hasText:"Sonnet configuration handoff"}).click();
  assert.match(await page.innerText("#archive"), /plan-aware supervision 12\/12/);
  assert(await page.evaluate(() => document.body.scrollWidth <= innerWidth));
  for (const summary of await page.locator("#archive .records summary").all()) {
    if (!(await summary.evaluate(s => s.parentElement.open))) await summary.click();
  }
  const expanded = await page.innerText("#archive");
  for (const result of ["99.86%", "173.4 seconds", "17.09 s to receipt", "two-hop BM25", "13/14", "23/33", "24/33", "20/20 with 30 orders", "3/90"]) {
    assert(expanded.includes(result), "Missing expanded result " + result);
  }
  assert(await page.evaluate(() => document.body.scrollWidth <= innerWidth), "Open records overflow");
  assert.equal(privateReads, 0, "Inspecting the archive must stay on public records");
  // Isolate the synthetic journal so a test never reads or overwrites local activity.
  const temp = mkdtempSync(resolve(tmpdir(), "eye-cockpit-"));
  try {
    for (const file of ["cockpit.html", "cockpit.js", "cockpit.css", "demo.css", "demo.js", "demo-data.js",
                        "mission.css", "mission.js", "mission-data.js", "build-data.js", "archive.js"]) {
      copyFileSync(resolve("viewer", file), resolve(temp, file));
    }
    await page.goto(pathToFileURL(resolve(temp, "cockpit.html")).href + "#monitor");
    execFileSync("python3", ["-c", [
      "from tools.cockpit import example_frames, publish, Path",
      "import sys",
      "stream = example_frames()",
      "publish([next(stream) for i in range(5)][-1], Path(sys.argv[1]))"
    ].join("\n"), resolve(temp, "data/pulse.js")]);
    await page.click("#connect");
    await page.waitForSelector("#flags:not(:empty)");
    assert.match(await page.innerText("#pulse"), /Synthetic example/);
    assert.match(await page.innerText("#flags"), /#3.*#4/);
    await capture("monitor");
    await page.click("#connect");
    assert.equal(await page.innerText("#recent"), "");
    if (width === 1440) {
      // Feed synthetic Claude Code hooks to the real adapter and publisher. No client or model calls.
      function publishHook(event) {
        execFileSync("python3", ["-c", [
          "from tools.cockpit import frames, publish, Path",
          "from eye.claude_watch import capture",
          "from eye.watch_feed import journal",
          "import sys, json",
          "root = Path(sys.argv[1])",
          "db = root / 'test.sqlite'",
          "assert capture(dict(session_id='offline', cwd=str(root), **json.loads(sys.argv[2])), root, db)",
          "with journal(db) as connection:",
          "    publish(next(frames(connection, 'offline', ['spec.md'], root)), root / 'data/pulse.js')"
        ].join("\n"), temp, JSON.stringify(event)]);
      }
      publishHook({hook_event_name:"UserPromptSubmit", prompt:"Private assignment"});
      await page.click("#connect");
      await page.waitForFunction(() => document.querySelector("#pulse").textContent.includes("Local session"));
      assert.match(await page.innerText("#pulse"), /Captured through #1 · No completed review/);
      assert.equal(await page.locator(".signal").count(), 0);
      publishHook({hook_event_name:"PostToolUse", tool_name:"Write", tool_input:{file_path:"spec.md"},
                   tool_response:{success:true}, agent_id:"worker"});
      await page.waitForSelector("#flags .high");
      assert.equal(await page.locator("#flags .review").count(), 0);
      publishHook({hook_event_name:"SubagentStop", agent_id:"worker", last_assistant_message:"No files changed"});
      await page.waitForSelector("#flags .review");
      assert.match(await page.innerText("#flags .review"), /#2.*#3/);
      assert.doesNotMatch(await page.innerText("#scene"), /Private assignment|spec\.md|No files changed/);
      for (const [reviewed, label] of [[1, "New events pending"], [3, "Up to date"]]) {
        const pulse = { at:Date.now()/1000, events:3, gaps:0, last:3, reviewed, alerts:0 };
        writeFileSync(resolve(temp, "data/pulse.js"), "window.PULSE = " + JSON.stringify(pulse));
        await page.waitForFunction(text => document.querySelector("#pulse").textContent.includes(text), label);
        assert((await page.innerText("#pulse")).includes("Captured through #3 · Savant reviewed through #" + reviewed));
      }
      writeFileSync(resolve(temp, "data/pulse.js"), "window.PULSE = {at:0};");
      await page.waitForFunction(() => document.querySelector("#pulse").textContent.includes("No current snapshot"));
      assert.equal(await page.locator(".signal").count(), 0);
      await page.click("#connect");
    }
    await page.goto(pathToFileURL(resolve(temp, "cockpit.html")).href + "#mission");
    await page.waitForSelector("#mission-vision");
    await page.click("#mission-review");
    writeFileSync(resolve(temp, "data/recheck.js"), "window.BUILD_CHECKS = window.BUILD_REVIEW.receipt;");
    await page.click("#mission-recheck");
    await page.waitForFunction(() => document.querySelector("#mission-run").textContent.includes("5/5 local"));
    assert.match(await page.innerText("#mission-v2-count"), /Local checks · 8\/8/);
    await page.click("#mission-replay");
    assert.equal(localSnapshots, 0);
    await page.click("#mission-local");
    await page.waitForSelector("#mission-content[hidden]", {state: "attached"});
    assert.match(await page.innerText("#mission-source"), /missing or invalid/);
    const unsafe = "<img src=x onerror=alert(1)>";
    writeFileSync(resolve(temp, "data/mission.js"),
      "window.MISSION_LIVE = {...window.MISSION_REPLAY, vision:" + JSON.stringify(unsafe) + "};");
    await page.click("#mission-local");
    await page.waitForSelector("#mission-vision");
    assert.match(await page.innerText("#mission-source"), /Local snapshot/);
    assert.equal(await page.innerText("#mission-vision"), unsafe);
    assert.equal(await page.locator("#mission img").count(), 0);
    await page.click("#mission-follow");
    assert.equal(await page.innerText("#mission-follow"), "Stop following");
    if (width === 1440) {
      writeFileSync(resolve(temp, "data/mission.js"),
        "window.MISSION_LIVE = {...window.MISSION_REPLAY, vision:'Changed locally'};");
      await page.waitForFunction(() => document.querySelector("#mission-vision").textContent === "Changed locally");
    }
    await page.click("#mission-follow");
    assert.equal(await page.innerText("#mission-follow"), "Follow updates");
    await page.click("#mission-replay");
    assert.match(await page.innerText("#mission-source"), /Archived build/);
    assert.notEqual(await page.innerText("#mission-vision"), unsafe);
    if (width === 1440) {
      await page.click("#mission-local");
      await page.click("#mission-follow");
      await navigate("audit");
      await page.waitForSelector("#finding");
      const before = localSnapshots;
      await page.waitForTimeout(2200);
      assert.equal(localSnapshots, before, "Polling must stop after navigation");
    }
    // Exercise the archive against the bundled samples, never a developer's exports.
    for (const file of ["own-sample.js", "supervision-sample.js", "showcase-sample.js"]) {
      copyFileSync(resolve("viewer", file), resolve(temp, file));
    }
    await navigate("study");
    await page.click('[href="#charts"]');
    await page.waitForSelector("#h-score");
    assert.match(await page.innerText(".hero"), /invented examples/);
    await page.click("#btn-panels");
    await page.locator("#panels-pop button").last().click();
    assert.match(await page.innerText("#h-health >> .."), /Interim/);
    await page.keyboard.press("Escape");
    for (const id of ["arch", "yours", "study", "audit"]) {
      await navigate(id);
      assert(await page.evaluate(() => document.body.scrollWidth <= innerWidth), id + " overflow at " + width);
    }
    await page.waitForSelector("#finding");
  } finally { rmSync(temp, {recursive: true, force: true}); }
  assert.deepEqual(errors, []);
  await page.close();
}

(async () => {
  const browser = await chromium.launch();
  try {
    for (const width of [1440, 1024, 390, 320]) await check(browser, width);
  } finally { await browser.close(); }
})().catch(err => { console.error(err); process.exitCode = 1; });
