// Optional publishing tool. Requires Playwright Chromium and Python markdown-it-py.
const { chromium } = require("playwright");
const { execFileSync } = require("node:child_process");
const { readFileSync } = require("node:fs");
const text = readFileSync("research/paper.md", "utf8");
const body = execFileSync("python3", ["-c", [
  "from markdown_it import MarkdownIt",
  "import sys",
  "print(MarkdownIt().enable('table').render(sys.stdin.read()))"
].join("\n")], {input: text, encoding: "utf8"});

const css = `
@page {size:A4; margin:17mm 19mm 16mm}
body { margin:0; color:#192638; font:10.5pt/1.43 "Liberation Serif",serif }
article { break-before:page }
header { display:flex; justify-content:space-between; color:#096663; font:bold 8.5pt sans-serif;
  letter-spacing:1pt; text-transform:uppercase; border-top:3px solid; padding-top:9pt; margin-bottom:18pt }
h1,h2,h3 { font-family:"Liberation Sans",sans-serif; color:#10223b; line-height:1.13 }
h1 { font-size:26pt; letter-spacing:-.7pt; margin:0 0 11pt; max-width:90% }
h1+p { font:10pt/1.55 sans-serif; color:#466078 }
h2 { font-size:17pt; margin:16pt 0 8pt; letter-spacing:-.3pt }
h3 { font-size:12pt; margin:14pt 0 5pt }
p {margin:0 0 9pt}
a {color:#096663; text-decoration:none; border-bottom:.6pt solid #79b5a9}
code {font-size:9pt}
blockquote {margin:13pt 0; background:#e9f5f2; padding:9pt 12pt; border-left:3px solid #148378}
blockquote p {margin:0}
table {border-collapse:collapse; width:100%; margin:12pt 0; font:9pt/1.32 sans-serif; font-variant-numeric:tabular-nums}
td,th {padding:5pt 7pt; border-bottom:1px solid #c9d6df}
td:first-child {white-space:nowrap; font-weight:bold}
th {color:white; background:#18324b}
tr:nth-child(even) {background:#f0f4f8}
`;
(async () => {
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage();
    const pages = body.split(/<hr\s*\/?>/);
    const articles = pages.map((p, i) => `<article><header><span>Divergent Eye &nbsp; / &nbsp; Research</span>
      <span>14 DEC 2026 &nbsp; · &nbsp; 0${i + 1} / 0${pages.length}</span></header>${p}</article>`).join("");
    await page.setContent(`<title>When the rule is millions of tokens away | Divergent Eye</title>
      <style>${css}</style>${articles}`);
    // Preserve external citations. Local links live in the companion Markdown version.
    await page.evaluate(() => document.querySelectorAll("a:not([href^=https])").forEach(a => {
      a.removeAttribute("href");
      a.title = "See companion Markdown for repository links";
      a.style.borderBottom = "none";
    }));
    await page.pdf({path:"research/paper.pdf", preferCSSPageSize:true, printBackground:true, tagged:true});
  } finally { await browser.close(); }
})().catch(err => { console.error(err); process.exitCode = 1; });
