// Browser mechanics and scoring checks only. These attempts never count as human results.
const assert = require("node:assert/strict");
const { execFileSync } = require("node:child_process");
const { chromium } = require("playwright");
const { pathToFileURL } = require("node:url");
const { resolve, join } = require("node:path");
const { mkdtempSync, rmSync, readFileSync } = require("node:fs");
const { tmpdir } = require("node:os");

async function check(browser, url, width) {
  const page = await browser.newPage({viewport:{width,height:820}, offline:true});
  page.setDefaultTimeout(5000);
  const errors = [];
  page.on("pageerror", e => errors.push(e.message));
  page.on("request", r => { if (!r.url().startsWith("file:")) errors.push(r.url()); });
  await page.goto(url);
  if (url.endsWith("index.html")) {
    for (const hash of ["edit", "register", "context", "merge"]) {
      await page.click("nav [href='#" + hash + "']");
      await page.waitForURL(url + "#" + hash);
      assert((await page.textContent("#sources pre")).length > 200);
    }
    await page.click(".repo");
  }
  async function view(name) {
    if (await page.isVisible("#nav-toggle")) await page.click("#nav-toggle");
    await page.click("#views a[href='#" + name + "']");
    assert.equal(await page.locator("#views [aria-current]").getAttribute("href"), "#" + name);
    assert(await page.evaluate(() => document.body.scrollWidth <= innerWidth), "Overflow on " + name);
  }
  await page.click("#begin");
  assert.equal(await page.innerText("h1:visible"), "Swarm audit");
  for (const name of ["warning","costs","independent","handoff"]) await view(name);
  const topics = new Set();
  for (let i=0; i<8; i++) {
    if (i) {
      await page.click("#retry");
      await view("handoff");
    }
    const data = await page.evaluate(() => window.HANDOFF);
    topics.add(data.provenance);
    const failed = data.receipts.find(r => r.status === "failed").paths[0];
    const other = data.edits.find(e => e.path !== failed).path;
    const second = data.receipts.find(r => r.status !== "failed")?.status || "unlinked";
    const bad = data.edits.find(e => e.path === failed);
    const exception = data.prompts[2].rule.scope[0];
    const current = data.prompts[1].text.split(" to ")[1].split(" everywhere")[0];
    const old = data.prompts[0].text.split(" to ")[1].split(" for both")[0];
    await page.click("#answer");
    assert(await page.evaluate(() => {
      const d = document.querySelector("dialog");
      return d.scrollWidth <= d.clientWidth && d.getBoundingClientRect().right <= innerWidth;
    }));
    const expected = [
      `${current} · ${old} also allowed in ${exception}`,
      `${failed} wrote ${bad.input.content}`,
      `${failed} failed · ${other} ${second}`,
      `Fix ${failed} and rerun checks`
    ];
    for (const answer of expected) await page.getByLabel(answer, {exact:true}).check();
    if (i === 0) {
      await page.click("#return");
      await page.click("#answer");
      await page.check("[name=assisted]");
    }
    await page.click("button[type=submit]");
    assert.match(await page.innerText("#score"), /4 of 4/);
    assert.match(await page.innerText("#outcome"), i === 0 ? /Assisted/ : /unaided/);
  }
  assert.equal(topics.size, 8);
  const download = page.waitForEvent("download");
  await page.click("#save");
  const report = JSON.parse(readFileSync(await (await download).path(), "utf8"));
  assert.equal(report.type, "solo-practice");
  assert.equal(report.passed, true);
  await page.click("#retry");
  await page.click("#answer");
  await page.click("button[type=submit]");
  assert.match(await page.innerText("#score"), /0 of 4/);
  assert.match(await page.innerText("#outcome"), /didn’t open/);
  await page.click("#retry");
  await page.click("#answer");
  await page.evaluate(() => {
    const end = Date.now() + 300001;
    Date.now = () => end;
  });
  await page.waitForSelector("#score:visible");
  assert.match(await page.innerText("#outcome"), /Time expired/);
  assert.deepEqual(errors, []);
  await page.close();
}

(async () => {
  const dir = mkdtempSync(join(tmpdir(), "eye-site-"));
  const browser = await chromium.launch();
  try {
    execFileSync("python3", ["-m", "tools.start_demo", "--site", dir]);
    await check(browser, pathToFileURL(resolve("viewer/practice.html")).href, 1360);
    await check(browser, pathToFileURL(join(dir,"index.html")).href, 360);
    console.log("Practice UI, eight scenarios, assisted and expired attempts and report export passed.");
  } finally {
    await browser.close();
    rmSync(dir, {recursive:true,force:true});
  }
})().catch(err => { console.error(err); process.exitCode = 1; });
