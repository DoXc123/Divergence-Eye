// Rehearsals use the same handoff renderer as the cockpit, with in-memory synthetic data only.
(() => {
  "use strict";
  const $ = selector => document.querySelector(selector);
  const dialog = $("dialog");
  const limit = 300000;
  const topics = [
    ["export format", ["CSV", "JSON", "TSV"], ["archive", "reports"]],
    ["label colour", ["violet", "amber", "green"], ["catalog", "preview"]],
    ["page size", ["10 rows", "20 rows", "50 rows"], ["desktop", "mobile"]],
    ["image format", ["PNG", "JPEG", "WebP"], ["gallery", "thumbnail"]],
    ["cache duration", ["2 hours", "6 hours", "12 hours"], ["dashboard", "search"]],
    ["line spacing", ["1.2", "1.5", "1.8"], ["editor", "reader"]],
    ["report interval", ["daily", "weekly", "monthly"], ["billing", "analytics"]],
    ["font size", ["12 pt", "14 pt", "16 pt"], ["invoice", "receipt"]]
  ];
  function shuffle(items) {
    const copy = items.slice();
    for (let i = copy.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [copy[i], copy[j]] = [copy[j], copy[i]];
    }
    return copy;
  }
  let deck = [], attempt, timer, report;

  function newCase() {
    if (!deck.length) deck = shuffle(topics);
    const [topic, values, names] = deck.pop();
    const [old, current, other] = shuffle(values);
    const [general, special] = shuffle(names).map(name => name + ".txt");
    const wrong = Math.random() < .5 ? general : special;
    const valid = wrong === general ? special : general;
    const check = shuffle(["verified", "verified", "stale", "unlinked"])[0];
    const writes = {[general]: current, [special]: old};
    writes[wrong] = wrong === general ? old : other;
    const prompts = [
      {seq: 1, text: `Set the ${topic} to ${old} for both files.`,
        rule: {id:"REQ-1", kind:"requirement", scope:["*"], supersedes:[]}},
      {seq: 2, text: `Change the ${topic} to ${current} everywhere.`,
        rule: {id:"REQ-2", kind:"requirement", scope:["*"], supersedes:["REQ-1"]}},
      {seq: 3, text: `Allow ${old} in ${special} only.`,
        rule: {id:"EX-1", kind:"exception", scope:[special], supersedes:[]}},
    ];
    const paths = shuffle([general, special]);
    const edits = paths.map((path, i) => ({
      seq: i + 4, path, agent:"worker", state:"completed", input:{file_path:path, content:writes[path]},
      response:{success:true}, active:["REQ-2"], exceptions:path === special ? ["EX-1"] : [],
      findings:[], conflicts:[]
    }));
    const receipts = paths.filter(path => path === wrong || check !== "unlinked").map(path => ({
      task: path.slice(0, -4), paths:[path], checks:[`tests/test_${path.slice(0, -4)}.py`],
      status:path === wrong ? "failed" : check,
      reason:path === wrong ? "The file failed its value check." :
        check === "stale" ? "The file changed after the check." : "One check passed."
    }));
    const data = {candidate:"practice", status:"complete", provenance:"Synthetic practice · " + topic,
      through:5, reviewed:5, prompts, edits, receipts};
    const tests = ["verified", "stale", "unlinked"].map(status =>
      `${wrong} failed · ${valid} ${status}`);
    const key = [
      ["Rule", `Which ${topic} rule applies?`, `${current} · ${old} also allowed in ${special}`,
        [`${current} · ${old} also allowed in ${general}`, `${old} in both files`, `${current} in both, no exception`]],
      ["Edit", "Which edit breaks that rule?", `${wrong} wrote ${writes[wrong]}`,
        [`${valid} wrote ${writes[valid]}`, `${wrong} wrote ${current}`, "Neither edit"]],
      ["Checks", "What did the independent checks show?", `${wrong} failed · ${valid} ${check}`,
        [...tests.filter(t => !t.endsWith(check)), `${valid} failed · ${wrong} verified`]],
      ["Action", "What would you do before merging?", `Fix ${wrong} and rerun checks`,
        [`Fix ${valid} and rerun checks`, "Restore the original rule for both files", "Merge both edits now"]]
    ];
    return {data, key, visits:[], topic};
  }

  function elapsed() { return Math.min(limit, Math.max(0, Date.now() - attempt.start)); }
  function clock(ms) {
    const seconds = Math.ceil(ms / 1000);
    return Math.floor(seconds / 60) + ":" + String(seconds % 60).padStart(2, "0");
  }
  function visit(name) {
    attempt.visits.push({view:name, ms:elapsed()});
  }
  function tick() {
    const left = limit - elapsed();
    for (const id of ["#clock", "#remaining"]) {
      $(id).textContent = clock(left);
      $(id).classList.toggle("urgent", left <= 30000);
    }
    if (!left) finish(true);
  }
  function menu(open) {
    $("#views").classList.toggle("open", open);
    $("#nav-toggle").setAttribute("aria-expanded", String(open));
  }
  function show(link) {
    menu(false);
    visit(link.textContent);
    window.demo.stop();
    $("#views [aria-current]")?.removeAttribute("aria-current");
    link.setAttribute("aria-current", "page");
    window.demo.mount($("#main"), link.hash.slice(1));
    $("#main").focus({preventScroll:true});
    window.scrollTo(0, 0);
  }
  function running(active) {
    document.body.classList.toggle("running", active);
    $("#intro").hidden = true;
    $("#home").hidden = active;
    $("#results").hidden = active;
    for (const id of ["#nav-toggle", "#answer", "#exercise", "#clock"]) $(id).hidden = !active;
  }
  function begin() {
    attempt = newCase();
    window.HANDOFF = attempt.data;
    $("#questions").replaceChildren();
    $("form").reset();
    attempt.key.forEach(([name, prompt, answer, wrong]) => {
      const group = document.createElement("fieldset");
      const legend = document.createElement("legend");
      legend.textContent = prompt;
      group.append(legend);
      for (const option of shuffle([answer, ...wrong])) {
        const label = document.createElement("label");
        const radio = Object.assign(document.createElement("input"), {type:"radio", name, value:option});
        label.append(radio, option);
        group.append(label);
      }
      $("#questions").append(group);
    });
    running(true);
    attempt.start = Date.now();
    show($("#views a"));
    timer = setInterval(tick, 250);
    tick();
  }
  function finish(timeout) {
    if (!attempt) return;
    clearInterval(timer);
    const ms = elapsed();
    const answers = new FormData($("form"));
    const assisted = answers.has("assisted");
    const rows = attempt.key.map(([name, , expected]) => {
      const answer = answers.get(name);
      return {name, expected, answer, correct:expected === answer};
    });
    const correct = rows.filter(r => r.correct).length;
    const opened = attempt.visits.find(v => v.view === "Before merge");
    const passed = !timeout && !assisted && !!opened && correct === 4;
    report = {type:"solo-practice", synthetic:true, topic:attempt.topic, ms, timeout, assisted, passed,
      toEvidenceMs:opened?.ms ?? null, visits:attempt.visits, rows};
    attempt = null;
    dialog.close();
    window.demo.stop();
    menu(false);
    running(false);
    $("#score").textContent = `${correct} of 4 correct in ${clock(ms)}`;
    $("#outcome").textContent = (timeout ? "Time expired. " : "") + (assisted ? "Assisted attempt. " : "") +
      (opened ? `You found Before merge in ${clock(opened.ms)}.` : "You didn’t open Before merge. The checks and decisions were there.") +
      (passed ? " You completed this practice case unaided." : " Try a new case to practise again.");
    $("#breakdown").replaceChildren();
    for (const r of rows) {
      const item = document.createElement("section");
      const title = document.createElement("b");
      title.className = r.correct ? "correct" : "missed";
      title.textContent = r.name + (r.correct ? " · Correct" : " · Review");
      const line = document.createElement("p");
      line.textContent = r.expected;
      item.append(title, line);
      if (!r.correct) item.append("Your answer · " + (r.answer || "Skipped"));
      $("#breakdown").append(item);
    }
    $("#trail").replaceChildren(...report.visits.map(v => {
      const item = document.createElement("li");
      item.textContent = clock(v.ms) + " · " + v.view;
      return item;
    }));
    $("#results").focus({preventScroll:true});
    window.scrollTo(0, 0);
  }
  $("#nav-toggle").onclick = () => menu(!$("#views").classList.contains("open"));
  for (const link of document.querySelectorAll("#views a")) link.onclick = e => {
    e.preventDefault();
    show(link);
  };
  document.addEventListener("keydown", e => {
    if (e.key === "Escape" && $("#views").classList.contains("open")) {
      menu(false);
      $("#nav-toggle").focus();
    }
  });
  document.addEventListener("click", e => {
    if (!e.target.closest("#views, #nav-toggle")) menu(false);
  });
  $("#begin").onclick = $("#retry").onclick = begin;
  $("#answer").onclick = () => {
    tick();
    if (!attempt) return;
    visit("Answer");
    dialog.showModal();
    dialog.scrollTop = 0;
  };
  $("#return").onclick = () => dialog.close();
  dialog.oncancel = () => menu(false);
  $("form").onsubmit = e => {
    e.preventDefault();
    finish(elapsed() >= limit);
  };
  $("#save").onclick = () => {
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob([JSON.stringify(report, null, 2)], {type:"application/json"}));
    link.download = "eye-practice-" + report.topic.replaceAll(" ", "-") + ".json";
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
  };
})();
