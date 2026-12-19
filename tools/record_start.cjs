// Capture the real interactive demo with captions for silent playback on X.
const { chromium } = require("playwright");
const { execFileSync } = require("node:child_process");
const { mkdtempSync, rmSync, renameSync } = require("node:fs");
const { tmpdir } = require("node:os");
const { resolve } = require("node:path");
const { pathToFileURL } = require("node:url");

async function record(browser, dir) {
  const size = {width: 1360, height: 900};
  const page = await browser.newPage({viewport: size, recordVideo: {dir, size}, offline: true});
  page.setDefaultTimeout(5000);
  await page.goto(pathToFileURL(resolve("viewer/start.html")).href);
  await page.addStyleTag({content: `
    #caption { position:fixed; inset:auto 0 0; height:96px; display:grid; place-items:center;
      padding:0 40px; font:650 25px/1.35 system-ui; text-align:center; color:#e7fff9;
      background:#123534; border-top:2px solid #65e4c3 }
    .spot { outline: 2px solid #ffc386; outline-offset: 6px; border-radius: 6px }
  `});
  await page.evaluate(() => {
    document.body.append(Object.assign(document.createElement("div"), {id:"caption"}));
  });
  async function shot(selector, caption, ms) {
    await page.locator(selector).waitFor();
    await page.mouse.move(0, 0);
    await page.evaluate(([selector, caption]) => {
      const strip = document.querySelector("#caption");
      if (document.querySelector("footer").getBoundingClientRect().bottom > strip.getBoundingClientRect().top - 8)
        throw new Error("Caption overlaps demo at " + location.hash);
      document.querySelector(".spot")?.classList.remove("spot");
      document.querySelector(selector).classList.add("spot");
      document.activeElement.blur();
      strip.textContent = caption;
    }, [selector, caption]);
    await page.waitForTimeout(ms);
  }
  async function next() { await page.click("#next"); }
  await shot(".diff", "An agent changed the invoice deadline from 30 days to 14.", 4500);
  await next();
  await shot(".timeline [aria-current]", "Divergence-Eye warned the lead. The agent had edited the shared brief.", 4900);
  await next();
  await shot(".plus", "The lead restored the rule 11.8 seconds after the warning.", 4300);
  await next();
  await shot("#change", "How do you recover a rule that changed months ago?", 4000);
  await shot("#citation", "In this library simulation, Savant read 1.68 million tokens in one request.", 5300);
  await page.selectOption("#proposal", "2");
  await shot("#change", "It recovered a missing exception. The owner decides whether to approve it.", 5300);
  await next();
  await shot("#evidence", "In a separate test, a planted edit broke a rule 2.8 million tokens earlier.", 5500);
  await shot("#scene section:last-child", "Two full passes caught 19 of 20 planted violations. Search caught 10.", 5300);
  await next();
  await shot("#result", "Then check the actual files. Production failed its test.", 4200);
  await page.click(".tabs button:last-child");
  await shot("#result", "The same edit passed in the sandbox. The owner allowed it there.", 4700);
  await shot(".brand", "Explore the saved evidence offline at github.com/DoXc123/Divergence-Eye", 3800);
  const video = page.video();
  await page.close();
  const out = resolve("docs/media/launch.mp4");
  execFileSync("ffmpeg", ["-loglevel", "error", "-y", "-i", await video.path(), "-an",
    "-c:v", "libx264", "-threads", "3", "-crf", "17", "-pix_fmt", "yuv420p",
    "-movflags", "+faststart", out + ".tmp.mp4"]);
  renameSync(out + ".tmp.mp4", out);
}

(async () => {
  const browser = await chromium.launch();
  const dir = mkdtempSync(resolve(tmpdir(), "eye-start-"));
  try {
    await record(browser, dir);
  } finally {
    await browser.close();
    rmSync(dir, {recursive: true, force: true});
  }
})().catch(err => { console.error(err); process.exitCode = 1; });
