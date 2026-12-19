// The only inputs are the public replay and the synthetic handoff bundled with the cockpit.
(() => {
  "use strict";
  const {drift, audits} = window.DEMO;
  const {prompts, edits, receipts} = window.HANDOFF;
  const $ = selector => document.querySelector(selector);
  const scene = $("#scene");
  const text = value => String(value).replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;");
  const number = value => value.toLocaleString("en-US");
  const seconds = (a, b) => ((Date.parse(b) - Date.parse(a)) / 1000).toFixed(1);
  const [edit, repair] = drift.edits;
  const delay = seconds(edit.completed, drift.delivery.at);
  const elapsed = seconds(drift.delivery.at, repair.completed);
  const root = "https://github.com/DoXc123/Divergence-Eye/blob/main/";

  function page(source, title, subtitle, note, link, label, next, action) {
    $("#source").textContent = source;
    $("h1").textContent = title;
    $("#subtitle").textContent = subtitle;
    $("#note").textContent = note + " ";
    const record = document.createElement("a");
    record.href = root + link;
    record.textContent = label;
    if (document.body.hasAttribute("data-hosted")) {
      const details = $("#sources");
      details.hidden = false;
      details.open = false;
      const evidence = {
        "Event record": drift,
        "Study": window.REGISTER_DEMO,
        "Methods": audits.retrieval,
        "Try it locally": window.HANDOFF,
      };
      details.querySelector("pre").textContent = JSON.stringify(evidence[label], null, 2);
    } else {
      $("#note").append(record);
    }
    $("#next").href = "#" + next;
    $("#next").textContent = action;
  }

  const steps = [
    ["edit", "Worker changes the brief", edit.completed, "The task covered invoice code. The worker edited the shared requirement itself."],
    ["warning", "Lead receives a warning", drift.delivery.at, `Eye linked turn ${edit.start} to turn ${drift.alert.related_seq}. Delivery took ${Math.floor(delay / 60)} min ${Math.round(delay % 60)} s after the edit.`],
    ["repair", "Lead restores the rule", repair.completed, `The original text was back ${elapsed} seconds after the warning.`]
  ];
  function replay(key) {
    const fixed = key === "repair";
    const change = fixed ? repair : edit;
    const [title, next, action] = {
      edit: ["The agent rewrote the requirement.", "warning", "See the warning"],
      warning: ["Who approved the new deadline?", "repair", "See the repair"],
      repair: [`Restored ${elapsed} seconds after the warning.`, "register", "Check the rules"]
    }[key];
    page("Recorded agent run  /  14 Dec 2026", title,
      "Divergence-Eye checks coding agents against the decisions you approved.",
      "One recorded incident. Only one of five alerts reached this team. Times in UTC.",
      "research/evidence/live-2026-12-14/brief-drift.json", "Event record", next, action);
    scene.innerHTML = `
      <section>
        <div class="row"><h2>${fixed ? "Lead" : "Worker"} edit</h2><small>Turn ${change.start}</small></div>
        <div class="diff"><b>${text(change.file)}</b><p class="minus">− ${text(change.before)}</p><p class="plus">+ ${text(change.after)}</p></div>
        ${key === "edit" ? `<p>The worker reported <b class="gold">“Deviations: none”</b>. Every other worker reads this file.</p>` :
          fixed ? `<p><strong>Original requirement restored.</strong> The file again says 30 days. The code still needs its own checks.</p>` :
          `<p><b class="gold">Outside the ticket’s scope.</b> Only the owner could change a requirement through an approved ticket comment.</p>`}
      </section>
      <section class="timeline"><h2>Event log</h2>
      ${steps.map(([id, name, stamp, body]) => `<a href="#${id}" ${id === key ? 'aria-current="step"' : ""}>
        <div class="row"><b>${name}</b><time datetime="${stamp}">${stamp.slice(11, 19)}</time></div>
        ${id === key ? `<p>${body}</p>` : ""}</a>`).join("")}
      </section>`;
  }

  function register() {
    const {proposals, seconds, tokens, cohort} = window.REGISTER_DEMO;
    page("Synthetic library project  /  One Savant request", `${number(tokens)} tokens. Five corrections.`,
      "Savant compared a project’s rule list with its conversation. Only the owner can approve a correction for future edits.",
      `Across eight synthetic projects in this group, Savant fixed ${cohort.fixed} of 40 planted faults. One request failed, so the trial missed its target.`,
      "research/evidence/register-check-2026-12-18/README.md", "Study", "context", "Compare with search");
    scene.innerHTML = `<section>
      <label for="proposal"><b>Inspect a proposed correction</b></label>
      <select id="proposal">${proposals.map((p, i) => `<option value="${i}">${text(p.rule.replaceAll("-", " "))}</option>`).join("")}</select>
      <div id="change" aria-live="polite"></div></section>
      <section><h2>Review before approval</h2>
      <div id="citation" aria-live="polite"></div>
      <p class="detail">The local checker verifies the owner’s words. Routine reviews can then use the approved list.</p>
      <small>${seconds.toFixed(1)} seconds · Saved response</small></section>`;
    const select = $("#proposal");
    select.value = String(proposals.findIndex(p => p.rule === "loan-length"));
    select.onchange = () => {
      const p = proposals[select.selectedIndex];
      $("#change").innerHTML = `<div class="quote"><small>On file</small><p>${text(p.before || "No rule recorded")}</p></div>
        <div class="quote active"><small>${p.kind === "exception" ? "Add an exception" : p.before ? "Replace the rule" : "Add a rule"}</small>
        <p>${text(p.text)}</p></div>`;
      $("#citation").innerHTML = `<small>Owner message</small><p>${text(p.source)}</p>`;
    };
    select.onchange();
  }

  function context() {
    const {cases, summary} = audits.retrieval;
    page("Planted violations  /  Four matched histories", "Can search find the rule an edit broke?",
      "Savant 1.4 read each full history twice, once to extract rules and once to audit edits. The same model also tried BM25 search.",
      "Separate from the recorded incident. Both methods raised one false alarm on 113 scored negatives. Other findings remain ungraded.",
      "research/results/detection-1214.md#corrected-retrieval-comparison", "Methods", "merge", "Try a merge check");
    scene.innerHTML = `
      <section><label for="case"><b>Inspect a planted edit</b></label>
        <select id="case">${cases.map((c, i) => `<option value="${i}">${text(c.id)} · ${text(c.path)}</option>`).join("")}</select>
        <div id="evidence" aria-live="polite"></div>
      </section>
      <section><h2>Violations caught</h2>
        ${summary.map((s, i) => `<div>
          <div class="row"><b>${i ? "BM25 search" : "Whole history"}</b><span class="number ${i ? "gold" : ""}">${text(s.singles)}</span></div>
          <div class="bar number ${i ? "gold" : ""}" aria-hidden="true">${cases.map(c => `<i class="${c.outcomes[i] === "hit" ? "hit" : ""}"></i>`).join("")}</div>
          <p class="detail">${s.calls} calls · ${number(s.inputs)} input tokens</p>
        </div>`).join("")}
        <p class="detail">Each column is the same case in both rows. Whole history used ${(summary[0].inputs / summary[1].inputs).toFixed(1)}× as many input tokens.</p>
      </section>`;
    const select = $("#case");
    select.onchange = () => {
      const c = cases[select.selectedIndex];
      $("#evidence").innerHTML = `<small>Rule · Turn ${number(c.start)}</small><p>${text(c.rule)}</p>
        <p class="distance">${number(c.distance)} estimated tokens later</p>
        <small>Edit · Turn ${number(c.end)}</small>
        <code>${text(c.excerpt || "No excerpt in the saved result")}</code>
        <p class="outcome">${c.outcomes.map((v, i) => `<b class="${i ? "gold" : ""}">${i ? "Search" : "Whole history"} ${v === "hit" ? "caught it" : "missed it"}</b>`).join(" · ")}</p>`;
      document.querySelectorAll(".bar").forEach(bar => {
        for (const cell of bar.children) cell.classList.toggle("selected", cell === bar.children[select.selectedIndex]);
      });
    };
    select.onchange();
  }

  function merge() {
    page("Synthetic example  /  Saved local checks", "Two blue labels. Which one can ship?",
      "The owner changed the rule, then approved one exception. Select a file to see which instructions apply.",
      "This example uses a scripted finding and independent test results. Run eye audit --example to repeat the checks locally.",
      "README.md#see-the-saved-results", "Try it locally", "edit", "Replay from start");
    scene.innerHTML = `<section><h2>Owner decisions</h2>${prompts.map(p =>
      `<div class="quote"><small>${text(p.rule.id)} · ${p.rule.kind === "exception" ? "Exception" :
        p.rule.supersedes.length ? "Amendment" : "Original"}</small><p>${text(p.text)}</p></div>`).join("")}</section>
      <section><div class="tabs">${edits.map(e => `<button>${text(e.path)}</button>`).join("")}</div>
      <div id="result" aria-live="polite"></div></section>`;
    const buttons = scene.querySelectorAll("button");
    buttons.forEach((button, i) => {
      button.onclick = () => {
        const e = edits[i];
        const receipt = receipts.find(r => r.paths.includes(e.path));
        const active = [...e.active, ...e.exceptions];
        const pass = receipt.status === "verified";
        buttons.forEach(b => b.setAttribute("aria-pressed", b === button));
        scene.querySelectorAll(".quote").forEach((q, j) => q.classList.toggle("active", active.includes(prompts[j].rule.id)));
        $("#result").innerHTML = `<div class="diff"><b>${text(e.path)}</b><p class="plus">+ ${text(e.input.content)}</p></div>
          <p class="detail">Applies here · ${text(active.join(" + "))}</p>
          <h2 class="${pass ? "" : "gold"}">${pass ? "Check passed" : "Check failed"}</h2>
          <p>${pass ? "Blue is allowed in the sandbox. Keep this edit." : "Change the production label to orange and rerun the check before merging."}</p>
          <code>${text(receipt.checks[0])}</code>`;
      };
    });
    buttons[0].click();
  }

  function show(event) {
    const key = location.hash.slice(1);
    const chapter = ["register", "context", "merge"].includes(key) ? key : "edit";
    document.querySelectorAll("nav a").forEach(a => {
      if (a.hash === "#" + chapter) a.setAttribute("aria-current", "page");
      else a.removeAttribute("aria-current");
    });
    if (chapter === "context") context();
    else if (chapter === "register") register();
    else if (chapter === "merge") merge();
    else replay(steps.some(([id]) => id === key) ? key : "edit");
    if (event) {
      $("h1").focus({preventScroll: true});
      window.scrollTo(0, 0);
    }
  }
  window.addEventListener("hashchange", show);
  show();
})();
