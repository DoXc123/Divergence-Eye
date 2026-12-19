// Draw three callouts on the real "Before merge" view and save docs/media/cockpit-annotated.png.
// Run from the repository root with Playwright Chromium available.
const { chromium } = require("playwright");
const { resolve } = require("node:path");
const { pathToFileURL } = require("node:url");

const NOTES = [
  ["rule", "1", "What rule governs", "The owner's own words. REQ-2 replaced REQ-1, and EX-1 allows blue in the sandbox only."],
  ["edit", "2", "What changed", "The agent's edit to production.txt, linked to the rule that applies to that file."],
  ["check", "3", "What the check established", "A test run on the saved files. It failed, so this edit needs a fix before merging."],
];

(async () => {
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage({viewport: {width: 1440, height: 1000}, deviceScaleFactor: 1.5, offline: true});
    await page.goto(pathToFileURL(resolve("viewer/cockpit.html")).href + "#handoff");
    await page.waitForSelector(".handoffs article");
    const bottom = await page.evaluate(notes => {
      const article = [...document.querySelectorAll(".handoffs article")]
        .find(node => node.querySelector("b").textContent.includes("production"));
      const found = {
        rule: document.querySelector(".handoffs > section"),
        edit: article,
        check: [...document.querySelectorAll(".check-row")].find(row => row.textContent.includes("production")),
      };
      for (const [key, mark, title, text] of notes) {
        const target = found[key];
        if (!target) throw new Error("Nothing to annotate for " + title);
        target.style.outline = "2px solid #ffcd81";
        target.style.outlineOffset = "4px";
        const note = document.createElement("div");
        note.className = "callout";
        note.style.cssText = "display:flex;gap:12px;align-items:flex-start;margin:0 0 14px;padding:12px 14px;" +
          "border-radius:8px;background:#ffcd81;color:#1b1406;font:500 15px/1.45 system-ui";
        const number = document.createElement("b");
        number.textContent = mark;
        number.style.cssText = "flex:none;width:26px;height:26px;border-radius:50%;background:#1b1406;color:#ffcd81;" +
          "display:grid;place-items:center";
        const body = document.createElement("div");
        const heading = document.createElement("b");
        heading.textContent = title + ". ";
        body.append(heading, text);
        note.append(number, body);
        target.before(note);
        if (key === "rule") {
          // The rules panel is a grid cell, so keep its note inside the panel.
          target.prepend(note);
        }
      }
      return Math.ceil(article.getBoundingClientRect().bottom + scrollY + 8);
    }, NOTES);
    await page.screenshot({path: "docs/media/cockpit-annotated.png", fullPage: true,
                           clip: {x: 0, y: 0, width: 1440, height: bottom}});
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
