// Draw docs/media/xray.png from the saved findings of the first x-ray trial run.
// Run from the project root with Playwright Chromium.
const { chromium } = require("playwright");
const { execFileSync } = require("node:child_process");
const printed = execFileSync("python3", ["-B", "-m", "tools.xray_trial", "show"], { encoding: "utf8" });
const all = printed.trim().split(/\n\n+/).map(block => block.split("\n").map(line => line.trim()));
const escape = text => text.replace(/&/g, "&amp;").replace(/</g, "&lt;");
const pick = (word, count) => all.filter(([head]) => head.includes(`  ${word} `)).slice(0, count);
const card = ([head, ...quotes], word) => {
  const [place, rest] = head.split(`  ${word} `);
  const other = word === "contradicts" ? rest : "";
  return `<div class="card"><p class="place">${escape(place)}</p><code>${escape(quotes[0])}</code>` +
    (other ? `<p class="place">${escape(other)}</p><code>${escape(quotes[1])}</code>`
      : `<p class="rule">${escape(rest)}</p>`) + "</div>";
};
const column = (title, word, note) => `<section><h2>${title}</h2><p class="note">${note}</p>
  ${pick(word, 3).map(item => card(item, word)).join("")}</section>`;
const css = `* {box-sizing:border-box; margin:0}
body {width:1280px; padding:40px 44px; background:#0f2236; color:#e8f0f5; font:20px/1.4 'Ubuntu Sans',sans-serif}
h1 {font:600 26px 'Ubuntu Mono',monospace; color:#7fe0c8; margin-bottom:8px}
.lead {font-size:22px; margin-bottom:26px}
main {display:grid; grid-template-columns:1fr 1fr; gap:32px}
h2 {font-size:25px} .note {color:#b4c8d6; margin-bottom:14px}
.card {background:#183450; border-radius:8px; padding:15px 18px; margin-bottom:14px; min-height:164px}
.place {color:#b4c8d6; font:17px 'Ubuntu Mono',monospace}
code {display:block; font:18px/1.35 'Ubuntu Mono',monospace; color:#ffd9a0; margin:3px 0 9px; overflow-wrap:anywhere}
.rule {color:#7fe0c8}
footer {color:#b4c8d6; font-size:18px; margin-top:8px}`;
(async () => {
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
    await page.setContent(`<html lang="en"><style>${css}</style><body><h1>$ eye xray</h1>
      <p class="lead">One read of 284 files found all ${all.length} planted problems. Six of them:</p><main>
      ${column("Breaks an approved rule", "breaks", "The file, and the rule it breaks")}
      ${column("Two files contradict each other", "contradicts", "Both lines, quoted from the files")}</main>
      <footer>Saved findings from a synthetic repository, about 350,000 tokens. The cards are drawn for this picture.</footer>
      </body></html>`);
    await page.evaluate(() => document.fonts.ready);
    await page.screenshot({ path: "docs/media/xray.png", fullPage: true });
  } finally { await browser.close(); }
})().catch(err => { console.error(err); process.exitCode = 1; });
