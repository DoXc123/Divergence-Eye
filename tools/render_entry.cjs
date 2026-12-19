// Optional print companion to docs/COMPETITION.md. As for render_paper.cjs,
// run from the project root with Playwright Chromium and Python markdown-it-py.
const { chromium } = require("playwright");
const { execFileSync } = require("node:child_process");
const { readFileSync } = require("node:fs");
const text = readFileSync("docs/COMPETITION.md", "utf8");
const render = source => execFileSync("python3", ["-c", [
  "from markdown_it import MarkdownIt",
  "import sys",
  "print(MarkdownIt().enable('table').render(sys.stdin.read()))"
].join("\n")], { input: source, encoding: "utf8" });
const diagram = readFileSync("docs/media/rolling-register.svg", "base64");
const css = `
@page {size:A4; margin:0}
* {box-sizing:border-box}
body {margin:0; color:#203247; font:11pt/1.41 'Ubuntu Sans',sans-serif}
article {width:210mm; height:296mm; padding:15mm 17mm 17mm; position:relative; break-after:page}
article:last-of-type {break-after:auto}
header,footer {display:flex; align-items:center; justify-content:space-between; color:#166660;
 font:bold 9pt 'Ubuntu Sans',sans-serif; letter-spacing:1.2pt; text-transform:uppercase}
header {border-top:4px solid; padding-top:9pt; margin-bottom:18pt}
footer {position:absolute; bottom:11mm; left:17mm; right:17mm; padding-top:7pt; text-transform:none;
 border-top:1px solid #b1c6cb; font-size:8pt; color:#456076}
h1,h2,h3 {color:#0b2138; margin:14pt 0 7pt; font-weight:700; line-height:1.09; letter-spacing:-.4pt}
h1 {font-size:29pt; letter-spacing:-.8pt}
h2 {font-size:19pt}
h3 {font-size:15pt; color:#156861}
p,li {margin:0 0 8pt}
ol,ul {padding-left:16pt; margin:0}
li::marker {color:#14877a;font-weight:700}
strong {color:#102d45}
img {width:100%; display:block}
article:first-child h1+p strong {color:#156861}
article:first-child main>p:last-child {padding:9pt 12pt; background:#e9f5f2; border-left:3px solid #148378}
article:nth-child(2) {font-size:11.5pt}
article:nth-child(3) {font-size:10.4pt; line-height:1.31}
table {border-collapse:collapse; width:100%; margin:12pt 0; font:10.5pt/1.4 'Ubuntu Sans',sans-serif;
 font-variant-numeric:tabular-nums}
td,th {padding:7pt; border-bottom:1px solid #c9d6df}
th {color:white; background:#16334d; text-align:left}
tbody tr:last-child {background:#dff5ee}
`;
(async () => {
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage();
    // Drop navigation and trailing groups of reference links from the print edition.
    const print = text.replace(/^\[Try the offline demo\].*$/m, "")
      .replace(/(?<=\. )\[[^\]]+\]\([^)]+\)(?: · \[[^\]]+\]\([^)]+\))*$/gm, "");
    const parts = print.split(/(?=^1\. \*\*Keep the source|^### Long context can help)/m);
    if (parts.length !== 3) throw Error("Update page breaks for the revised entry");
    const sections = ["Design", "Evidence", "Supervision"];
    const pages = parts.map((part, i) => `<article><header><span>Divergence-Eye</span>
      <span>${sections[i]} &nbsp; / &nbsp; 0${i + 1}</span></header>
      <main>${render(part).replace('src="media/rolling-register.svg"', 'src="data:image/svg+xml;base64,' + diagram + '"')}</main>
      <footer><span>Linked sources in docs/COMPETITION.md</span><span>19 Dec 2026</span></footer></article>`);
    await page.setContent(`<html lang="en"><title>Divergence-Eye | DoXc</title><style>${css}</style><body>${pages.join("")}</body></html>`);
    await page.evaluate(async () => {
      await document.fonts.ready;
      // Local evidence is linked from the Markdown companion in the archive.
      document.querySelectorAll("a").forEach(a => a.removeAttribute("href"));
      for (const article of document.querySelectorAll("article")) {
        const gap = article.querySelector("footer").getBoundingClientRect().top -
          article.querySelector("main").getBoundingClientRect().bottom;
        if (gap < 10) throw Error("Text overlaps footer by " + (10-gap) + " px on " + article.querySelector("header").innerText);
      }
    });
    await page.pdf({ path: "docs/media/competition.pdf", preferCSSPageSize: true, printBackground: true, tagged: true });
  } finally { await browser.close(); }
})().catch(err => { console.error(err); process.exitCode = 1; });
