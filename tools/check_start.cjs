// Exercise both file:// entry points without a network or local project data.
const assert = require("node:assert/strict");
const { chromium } = require("playwright");
const { pathToFileURL } = require("node:url");
const { resolve } = require("node:path");
const { execFileSync } = require("node:child_process");

async function check(browser, url, width, bundled) {
  const page = await browser.newPage({viewport: {width, height: 800}, offline: true});
  page.setDefaultTimeout(5000);
  const errors = [];
  const requests = [];
  page.on("pageerror", e => errors.push(e.message));
  page.on("request", r => requests.push(r.url()));
  await page.goto(url);
  const content = selector => page.innerText(selector);
  async function checkLayout() {
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth),
           "Page overflow at " + width + " on " + page.url());
  }
  async function advance(hash) {
    await page.click("#next");
    await page.waitForURL(url + "#" + hash);
    // The address changes before the page redraws. The link moves on once it has.
    await page.waitForFunction(step => document.querySelector("#next").hash !== "#" + step, hash);
    await checkLayout();
  }
  assert.match(await content(".plus"), /14 days/);
  await checkLayout();
  await advance("warning");
  assert.match(await content(".timeline [aria-current]"), /5 min 45 s/);
  await advance("repair");
  assert.match(await content("h1"), /11.8 seconds/);
  assert.match(await content(".plus"), /30 days/);
  await advance("register");
  assert.match(await content("h1"), /1,680,792/);
  assert.match(await content("#citation"), /28 days/);
  assert.match(await content("#note"), /35 of 40/);
  for (let i = 0; i < 5; i++) {
    await page.selectOption("#proposal", String(i));
    assert.match(await content("#citation"), /event:\d+/);
    await checkLayout();
  }
  await advance("context");
  assert.match(await content("#evidence"), /2,816,681/);
  assert.equal(await page.locator(".bar .hit").count(), 29);
  for (let i = 0; i < 20; i++) {
    await page.selectOption("#case", String(i));
    assert.equal(await page.locator(".bar .selected").count(), 2);
    assert.doesNotMatch(await content("#evidence"), /undefined|null|NaN/);
    await checkLayout();
  }
  await advance("merge");
  assert.match(await content("#result"), /Check failed/);
  await page.click(".tabs button:last-child");
  assert.equal(await page.locator(".quote.active").count(), 2);
  assert.match(await content("#result"), /Check passed/);
  await checkLayout();
  await advance("edit");
  await page.goBack();
  await page.waitForSelector("#result");
  await page.click("nav a[href='#register']");
  await page.reload();
  await page.waitForSelector("#proposal");
  assert.deepEqual(errors, []);
  const allowed = new Set([url]);
  if (!bundled) for (const asset of ["start.css", "demo-data.js", "handoff-data.js", "register-data.js", "start.js"])
    allowed.add(new URL(asset, url).href);
  assert.deepEqual(new Set(requests.map(r => r.split("#")[0])), allowed);
  await page.close();
}

(async () => {
  const run = (...args) => execFileSync("python3", ["-m", ...args], {encoding:"utf8"}).trim();
  const url = run("eye", "demo", "start", "--no-open");
  assert.equal(url, pathToFileURL(resolve("viewer/start.html")).href);
  const bundle = pathToFileURL(run("tools.start_demo")).href;
  const browser = await chromium.launch();
  try {
    await check(browser, url, 1280, false);
    await check(browser, url, 320, false);
    await check(browser, bundle, 390, true);
    await check(browser, bundle, 1440, true);
    console.log("Verified all four chapters offline, both standalone and from the checkout.");
  } finally {
    await browser.close();
  }
})().catch(err => { console.error(err); process.exitCode = 1; });
