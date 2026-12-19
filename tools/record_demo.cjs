// Record a captioned walkthrough of the public views. Requires Playwright Chromium and ffmpeg.
const { chromium } = require("playwright");
const { execFileSync } = require("node:child_process");
const { mkdtempSync, rmSync, renameSync } = require("node:fs");
const { tmpdir } = require("node:os");
const { resolve } = require("node:path");
const { pathToFileURL } = require("node:url");

async function record(browser, dir) {
  const size = {width: 1440, height: 1000};
  const page = await browser.newPage({viewport: size, recordVideo: {dir, size}});
  await page.goto(pathToFileURL(resolve("viewer/cockpit.html")).href);
  await page.waitForSelector("#finding");
  await page.evaluate(() => {
    const el = document.createElement("div");
    el.id = "caption";
    el.style.cssText = "position:fixed;inset:auto 0 0;background:#123534;color:#edfaff;" +
      "text-align:center;padding:30px;font:600 24px system-ui;z-index:100;border-top:1px solid #64e1bb";
    document.body.append(el);
  });
  async function caption(text, selector, delay = 4000) {
    await page.waitForSelector(selector);
    await page.evaluate(([text, selector]) => {
      document.querySelector("#caption").textContent = text;
      for (const e of document.querySelectorAll(".spot")) {
        e.style.outline = "";
        e.classList.remove("spot");
      }
      const el = document.querySelector(selector);
      const box = el.getBoundingClientRect();
      if (box.bottom > document.querySelector("#caption").getBoundingClientRect().top - 12 || box.top < 80) {
        el.scrollIntoView({block: "center"});
      }
      el.classList.add("spot");
      el.style.outline = "2px solid #ffcd81";
      el.style.outlineOffset = "5px";
    }, [text, selector]);
    await page.waitForTimeout(delay);
  }
  await caption("Turn 74. The team bans bare exception handlers in library code.", ".instruction", 4300);
  await caption("Turn 1,051. A worker breaks the rule in a planted write.", ".snippet", 3500);
  await caption("Savant read the whole log twice. The second request used 3,030,041 input tokens.", "#finding .d-info");
  await caption("Across four histories, whole-log review caught nine faults that search missed.", "#totals");
  await page.locator('[data-case="c008x-026"]').first().click();
  await caption("Both reviewers missed this one.", ".d-row", 3000);
  await page.click('#views [href="#monitor"]');
  await page.click("#sample-play");
  await caption("The live monitor checks local hooks. Here it replays a synthetic session.", "#pulse", 3900);
  await caption("High flags a protected file change. Review marks a later denial from the same worker.", "#flags", 4800);
  await page.click("#more-views summary");
  await page.click('#views [href="#independent"]');
  await caption("Another worker reported no edits. Can a lead check that claim?", "#account", 3500);
  await page.click("#reveal");
  await caption("The tool confirmed a 602-byte write. We planted this contradiction in a copy of the log.", "#record pre:last-of-type", 5000);
  await page.click('[href="#warning"]');
  await page.click("#play");
  await caption("In a live session, a worker changed the project brief. This edit was unplanned.", ".steps-list", 6000);
  await caption("The lead received a warning.", "#moment", 3000);
  await caption("The lead restored the text 11.8 seconds later.", "#moment", 3500);
  await caption("In a synthetic handoff, a lead applied six supplied corrections. A compact rule list found them too.", ".desk section:last-child", 5300);
  await caption("In these separate handoffs, even silent teams repaired every fault. Live impact remains open.", ".handoffs", 4400);
  await page.click('[href="#costs"]');
  await caption("At list prices, each additional detection over search cost about 24 cents.", "#value");
  await page.selectOption("#cohort", "window");
  await caption("Against windows, whole-log review cost 51% less. Three window reviews were partial.", "#value", 4800);
  await page.click('[href="#shuttle"]');
  await caption("In Prison Break, the 500k guard could no longer see the ruling for order 785023.", ".guard");
  await caption("The 4M guard cited event 21. Same load, same model, different context.", ".guard:last-child");
  await page.click('[href="#mission"]');
  await page.click("#mission-review");
  await caption("We also asked Savant to review Divergent Eye itself. Four of five findings reproduced in tests.", "#mission-cases", 5000);
  await caption("One bug left a task marked complete after its files changed. The new check reopens it.", "#mission-case", 4700);
  await page.click('[href="#audit"]');
  await caption("Open the Cockpit and select Quick tour to explore the evidence offline.", "#tour");
  const video = page.video();
  await page.close();
  const file = await video.path();
  const output = resolve("docs/media/cockpit.mp4");
  execFileSync("ffmpeg", ["-loglevel", "error", "-y", "-i", file, "-an", "-c:v", "libx264",
    "-threads", "3", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", output + ".tmp.mp4"]);
  renameSync(output + ".tmp.mp4", output);
}

(async () => {
  const browser = await chromium.launch();
  const dir = mkdtempSync(resolve(tmpdir(), "eye-film-"));
  try {
    await record(browser, dir);
  } finally {
    await browser.close();
    rmSync(dir, {recursive: true, force: true});
  }
})().catch(err => { console.error(err); process.exitCode = 1; });
