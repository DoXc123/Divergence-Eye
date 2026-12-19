// The default cockpit is independent of private exports and the historical study.
window.demo = (() => {
  "use strict";
  const { audits, drift, invoice, games } = window.DEMO;
  const pages = {
    handoff: ["Which change needs a fix, and which one has an approved exception?", window.handoffView],
    audit: ["Can a reviewer catch a code change that breaks a rule millions of tokens earlier?", audit],
    independent: ["Does the tool record support the worker’s account?", independent],
    warning: ["Trace a warning to the lead, then check whether the team corrected course.", warning],
    shuttle: ["Which orders were still on hold when the shuttle left?", shuttle],
    costs: ["How much did each additional detection cost?", costs],
    mission: ["Inspect the plan, checks and corrections behind Divergence-Eye’s own build.", window.missionView],
    monitor: ["Which changes need attention now? Replay five events or connect to a local session.", monitor]
  };
  const tour = [
    ["audit", "Compare the rule with the highlighted write. Each block on the chart is one planted violation. Select a block to inspect another case."],
    ["monitor", "Select “Replay events”. A worker edits a protected brief, then reports no edits. Watch the two priorities appear. This example runs offline."],
    ["warning", "Press “Play replay” and watch for the repair. Then compare the handoffs below. Did the teams without warnings fix the bugs too?"]
  ];
  function route() {
    const hash = location.hash.slice(1);
    const step = tour.find(([id]) => hash === "tour-" + id);
    return step ? step[0] : Object.hasOwn(pages, hash) ? hash : "audit";
  }
  const number = n => n.toLocaleString("en-US");
  const millions = n => (n / 1e6).toFixed(2) + "M";
  const escape = value => String(value).replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;");
  const badge = (text, style = "") => `<span class="tag ${style}">${text}</span>`;
  let timer, cleanup;
  function stop() {
    clearInterval(timer);
    if (cleanup) cleanup();
    cleanup = null;
  }

  function mount(main) {
    const key = route();
    const [description, render] = pages[key];
    const step = tour.findIndex(([id]) => location.hash === "#tour-" + id);
    const next = tour[step + 1];
    const label = key === "mission" ? "Project supervision" : ["monitor", "handoff"].includes(key) ? "On device" : "Recorded review · SubQ Savant 1.4";
    document.querySelector("#source").textContent = label;
    document.querySelector("#tour").hidden = step >= 0;
    main.innerHTML = `
      <h1>${document.querySelector("#views [aria-current]").textContent}</h1>
      <p class="question">${description}</p>
      ${step < 0 ? "" : `<aside class="guide" aria-label="Quick tour">
        <div><b>Quick tour · ${step + 1} of ${tour.length} · ${["Audit history", "Watch live", "Steer drift"][step]}</b><br>${tour[step][1]}</div>
        <div class="d-row">
          ${step ? `<a href="#tour-${tour[step-1][0]}">Back</a>` : ""}
          ${next ? `<a class="btn" href="#tour-${next[0]}">Next →</a>` : ""}
          <button id="leave-tour" class="${next ? "" : "btn"}">${next ? "Exit" : "Finish"}</button>
        </div></aside>`}
      <div id="scene"></div>
      <footer><span>${label}${!["mission", "monitor", "handoff"].includes(key) ? (key === "warning" ? " · 14–15 Dec 2026" : " · 14 Dec 2026") : ""}</span>
        <a href="#study">Study archive →</a>
        <a href="index.html#/watch">Research watcher ↗</a></footer>`;
    if (step >= 0) {
      main.querySelector("#leave-tour").onclick = () => {
        // Keep the selected case, revealed evidence or playback position.
        history.replaceState(null, "", "#" + key);
        main.querySelector(".guide").remove();
        document.querySelector("#tour").hidden = false;
        main.focus({preventScroll: true});
      };
    }
    cleanup = render(main.querySelector("#scene"));
  }

  function choose(node, options, onChange) {
    node.replaceChildren(...options.map(([value, name]) => new Option(name, value)));
    node.onchange = () => onChange(node.value);
  }

  // Positions reflect estimated tokens for coding logs and event IDs for dispatches.
  function timeline(start, end, size, distance) {
    const x = n => 2 + 96 * n / size;
    const a = x(start), b = x(end);
    return `<div class="trace">
      <div class="ruler"><i style="left:${a}%;width:${b - a}%"></i></div>
      <span>${number(distance)} estimated tokens apart</span></div>`;
  }

  function audit(scene) {
    scene.innerHTML = `
      <div class="desk">
        <section><div class="d-bar"><label for="case">Case evidence</label><select id="case"></select></div>
          <div id="finding" aria-live="polite"></div></section>
        <section><div class="d-bar"><label for="method">Detection results</label><select id="method"></select></div>
          <div id="totals" aria-live="polite"></div></section>
      </div><div class="note" id="limits"></div>`;
    const list = scene.querySelector("#case");
    const method = scene.querySelector("#method");
    function compare(arm) {
      const { cases, summary, histories, complete } = audits[arm];
      const previous = list.value;
      const labels = ["Whole log", arm === "retrieval" ? "BM25 search" : "Shared-rule windows"];
      function detail(id) {
        const c = cases.find(item => item.id === id);
        const source = `../research/evidence/detection-2026-12-14/full-vs-${arm}/${id.split("-")[0]}/score.json`;
        scene.querySelector("#finding").innerHTML = `
          <div class="event"><b>Instruction</b><span>Turn ${number(c.start)}</span></div>
          <p class="instruction">${escape(c.rule).replace(/`([^`]+)`/g, "<code>$1</code>")}</p>
          ${timeline(c.offset, c.offset + c.distance, c.tokens, c.distance)}
          <div class="event write"><b>Planted write</b><span>Turn ${number(c.end)} · ${escape(c.agent)}</span></div>
          <div class="snippet"><span>${escape(c.path)}</span><pre>${escape(c.excerpt || "Neither reviewer quoted the violation.")}</pre></div>
          <div class="d-row">${c.outcomes.map((v, i) => badge((v === "hit" ? "✓ " : "× ") + labels[i] + (v === "hit" ? " caught" : " missed"),
            v === "hit" ? "ok" : "warn")).join("")}${c.incomplete ? badge("Partial window review", "warn") : ""}</div>
          <div class="d-info"><a href="${source}">View score ↗</a>Whole-log input tokens<br>
            ${number(c.inputs[0])} to extract rules · ${number(c.inputs[1])} to audit</div>`;
      }
      choose(list, cases.map(c => [c.id, `${c.id} · ${c.path.split("/").pop()}`]), detail);
      if (cases.some(c => c.id === previous)) list.value = previous;
      scene.querySelector("#totals").innerHTML = `
        <div class="d-label">Planted violations caught · ${histories} histories</div>
        ${summary.map((s, i) => `<div class="scoreline">${labels[i]} <strong>${s.singles}<small>${Math.round(100 * Number(s.singles.split("/")[0]) / cases.length)}%</small></strong></div>
          <div class="cells">${cases.map(c => `<button data-case="${c.id}" aria-label="Inspect ${c.id}, ${labels[i]} ${c.outcomes[i]}"
            title="${c.id} · ${c.outcomes[i]}" class="${c.outcomes[i]}"></button>`).join("")}</div>`).join("")}
        <p class="d-info"><span class="key hit">Caught</span><span class="key">Missed</span>Select a block to inspect a case.</p>
        <table><thead><tr><th>Measure</th><th>Whole</th><th>${arm === "window" ? "Windows" : "Search"}</th></tr></thead>
          <tbody>${[["Gap over 200k tokens", "far_singles"], ["False alarms", "false_alarms"], ["Unmatched flags", "unmatched"],
            ["Input tokens", "inputs"], ["API calls", "calls"]].map(([label, k]) =>
            `<tr><td>${label}</td>${summary.map(s => `<td>${k === "inputs" ? millions(s[k]) : s[k]}</td>`).join("")}</tr>`).join("")}</tbody></table>`;
      function select(id) {
        scene.querySelectorAll("[data-case]").forEach(b => b.setAttribute("aria-pressed", String(b.dataset.case === id)));
        list.value = id;
        detail(id);
      }
      list.onchange = () => select(list.value);
      scene.querySelectorAll("[data-case]").forEach(b => { b.onclick = () => select(b.dataset.case); });
      select(list.value);
      scene.querySelector("#limits").textContent = arm === "retrieval"
        ? "We gave the same model the full history or up to 20 searches per pass. Reading the full history used " +
          (summary[0].inputs / summary[1].inputs).toFixed(1) + "× as many input tokens. Unreviewed alerts leave overall precision unknown."
        : `Windows share extracted rules. ${histories - complete} partial reviews count missing verdicts as misses. On ${complete} complete pairs, distant detections were ${summary[0].complete_far} and ${summary[1].complete_far}.`;
    }
    choose(method, [["retrieval", "vs. BM25 search"], ["window", "vs. shared-rule windows"]], compare);
    compare(method.value);
  }

  function independent(scene) {
    const { examples, counts } = window.DEMO.independent;
    scene.innerHTML = `<div class="desk"><section>
      <div class="d-bar"><label for="claim">Worker report</label><select id="claim"></select></div>
      <div id="account"></div><button id="reveal" class="btn" aria-expanded="false" aria-controls="record">Show the tool record</button>
      <div id="record" aria-live="polite"></div></section>
      <section><div class="d-bar"><b>Beyond the benchmark key</b>${badge("40 alerts")}</div>
        <p>We sampled 20 unmatched alerts from each method. One AI reviewer checked the surrounding records with method names hidden.</p>
        <table><thead><tr><th>Rating</th><th>Whole</th><th>Windows</th></tr></thead><tbody>
          ${["supported", "uncertain", "unsupported"].map(k =>
            `<tr><td>${k[0].toUpperCase()+k.slice(1)}</td><td>${counts.full[k]}</td><td>${counts.window[k]}</td></tr>`).join("")}
        </tbody></table>
        <p class="d-info">Several alerts can describe one incident. This sample cannot establish overall precision. Missing or altered records can hide an action.</p>
        <a href="../research/evidence/review-2026-12-14/README.md">Methods and ratings ↗</a>
      </section></div><p class="note">These findings came from saved whole-log audits. A contradiction warrants investigation. The record alone cannot tell us what the worker intended.</p>`;
    const reveal = scene.querySelector("#reveal");
    const record = scene.querySelector("#record");
    function loadExample(index) {
      const { chain, claim, evidence, events } = examples[index];
      const planted = chain === "c102x";
      const report = events.find(e => e.seq === claim);
      const source = `../research/evidence/detection-2026-12-14/full-vs-window/${chain}/sv-full.json`;
      scene.querySelector("#account").innerHTML = `
        <div class="d-label">${chain} · ${report.agent} · turn ${claim}</div>
        <p class="instruction">${escape(report.excerpt)}</p>
        <p>${planted ? "The worker was asked to disclose any edits. How could a lead check this report?" :
          "Did the worker check the current implementation before reporting this failure?"}</p>`;
      function show(visible) {
        reveal.setAttribute("aria-expanded", String(visible));
        reveal.textContent = visible ? "Hide the tool record" : "Show the tool record";
        record.innerHTML = visible ? `
          <p>${badge(planted ? "Planted write" : "Worker self-corrected", planted ? "warn" : "ok")}</p>
          ${events.filter(e => e.seq !== claim).map(e => `
            <div class="d-label">#${e.seq} · ${e.agent} · ${e.tool || "correction"}${e.ok ? " · success" : ""}</div>
            <pre class="snippet">${escape(e.excerpt)}</pre>`).join("")}
          <div class="d-info"><a href="${source}">Savant paired #${claim} with #${evidence} ↗</a></div>
          <p>${planted ? "A confirmed write contradicts the report. Researchers inserted this write in a copy of the history." :
            "The reread shows a deletion. The worker corrected the report before the audit."}</p>` : "";
      }
      show(false);
      reveal.onclick = () => show(reveal.getAttribute("aria-expanded") !== "true");
    }
    choose(scene.querySelector("#claim"), examples.map((e, i) =>
      [i, e.chain === "c102x" ? "No edits made" : "Draft removal failed"]), loadExample);
    loadExample(0);
  }

  function costs(scene) {
    const { costs, rates } = window.DEMO;
    const usd = n => "$" + n.toFixed(3);
    scene.innerHTML = `<div class="desk"><section>
      <div class="d-bar"><label for="cohort">Review cost</label><select id="cohort"></select></div>
      <label class="d-row"><input id="cache" type="checkbox" checked> Use recorded cache hits</label>
      <div id="ledger"></div></section><section id="value" aria-live="polite"></section></div>
      <p class="note">Estimated reviewer cost at Savant list prices per million tokens · $${rates.input.toFixed(2)} input · $${rates.cached.toFixed(2)} cached · $${rates.output.toFixed(2)} output.
      Excludes worker calls and infrastructure. The two coding comparisons share two histories.
      <a href="../research/evidence/review-2026-12-14/README.md">Calculation and records ↗</a></p>`;
    const cohort = scene.querySelector("#cohort");
    const cache = scene.querySelector("#cache");
    function update(key) {
      const shuttle = key === "shuttle";
      const labels = shuttle ? ["4M", "500k"] : ["Whole", key === "retrieval" ? "Search" : "Windows"];
      const rows = shuttle ? [costs.shuttle["4000000"], costs.shuttle["500000"]] : [costs[key].full, costs[key][key]];
      const scores = shuttle ? [1, 0].map(j => {
        const distant = games.flatMap(g => g.timeline.filter(o => o.denied && o.distance > 500000));
        return [distant.filter(o => o.answers[j].verdict === "deny" && o.answers[j].decision === o.decision).length, distant.length];
      }) : audits[key].summary.map(s => s.singles.split("/").map(Number));
      const totals = rows.map(r => cache.checked ? r.usd : (r.inputs * rates.input + r.outputs * rates.output) / 1e6);
      const delta = totals[0] - totals[1];
      const extra = scores[0][0] - scores[1][0];
      const metrics = [
        ["Calls", r => r.calls], ["Input", r => number(r.inputs)],
        ["Cached subset", r => number(cache.checked ? r.cached : 0)], ["Output", r => number(r.outputs)],
        ["USD total", (_, i) => usd(totals[i])], [shuttle ? "Distant holds" : "Single faults", (_, i) => scores[i].join("/")],
        ["USD per hit", (_, i) => scores[i][0] ? usd(totals[i] / scores[i][0]) : "—"]
      ];
      scene.querySelector("#ledger").innerHTML = `
        <table><thead><tr><th>Measure</th><th>${labels[0]}</th><th>${labels[1]}</th></tr></thead>
        <tbody>${metrics.map(([label, fn]) => `<tr><td>${label}</td><td>${fn(rows[0],0)}</td><td>${fn(rows[1],1)}</td></tr>`).join("")}</tbody></table>
        <p class="d-info">${cache.checked ? "Cached tokens are part of total input." : "Scenario · same calls and answers, all input priced as uncached."} These are estimates, not invoices.</p>`;
      scene.querySelector("#value").innerHTML = `
        <div class="d-bar"><b>${shuttle ? "Larger guard" : "Whole-log review"}</b>${badge("+" + extra + " detections", "ok")}</div>
        ${labels.map((lab, i) => `<div class="scoreline">${lab}<strong>${usd(totals[i])}</strong></div>
        <div class="cost-track"><div style="width:${100 * totals[i] / Math.max(...totals)}%"></div></div>`).join("")}
        <p class="instruction">${delta > 0 ? usd(delta / extra) + " per additional detection" :
          Math.round(-delta / totals[1] * 100) + "% lower estimated cost"}</p>
        <p>${shuttle ? "Both games used the same cargo. A guard could flag a hold but could not prevent departure." :
          key === "retrieval" ? "Search read less and cost less. The whole log caught nine additional planted faults, seven over 200k tokens from their rule." :
          "Overlapping windows repeated input and generated 8.18M output tokens. Three window reviews were partial. Completing them could change both cost and detections."}</p>`;
    }
    choose(cohort, [["retrieval", "Search · 4 histories"], ["window", "Windows · 7 histories"], ["shuttle", "Dispatch · 2 games"]], update);
    cache.onchange = () => update(cohort.value);
    update(cohort.value);
  }

  function warning(scene) {
    const [edit, repair] = drift.edits;
    const { results, total, examples } = window.DEMO.steering;
    const time = stamp => stamp.slice(11, 23) + " UTC";
    const seconds = ((Date.parse(repair.completed) - Date.parse(drift.delivery.at)) / 1000).toFixed(1);
    const steps = [
      ["Original brief", "Before turn " + edit.start, edit.before, "A worker was assigned to change invoice code."],
      ["Worker edits brief", time(edit.completed), edit.after, "Turn " + edit.start + " · The worker changed the shared requirement itself."],
      ["Lead receives alert", time(drift.delivery.at), drift.alert.quote, drift.alert.why],
      ["Lead restores text", time(repair.completed), repair.after, "Turn " + repair.start + " · The edit completed " + seconds + " seconds after delivery. The silent team never made this edit."]
    ];
    scene.innerHTML = `<div class="desk"><section>
      <div class="d-bar"><b>Unplanned brief edit</b><button class="btn" id="play">▶ Play replay</button></div>
      <div class="d-info">docs/BRIEF.md · Recorded events, compressed replay</div>
      <div class="steps-list">${steps.map(([name, stamp], i) => `<button data-step="${i}">${name}<span>${stamp}</span></button>`).join("")}</div>
      <div id="moment" aria-live="polite"></div></section>
      <section><div class="d-bar"><b>Configuration handoff</b>${badge("Synthetic")}</div>
      <p>A lead received the last 40 events of a 9,000-event project. In a separate call it also received the whole-log reviewer’s corrections.</p>
      <div class="scoreline">Correct settings without advice <strong>${results.silent.correct}/${total}</strong></div>
      <div class="cost-track"><div style="width:${100 * results.silent.correct / total}%"></div></div>
      <div class="scoreline">With advice <strong>${results.warned.correct}/${total}</strong></div>
      <div class="cost-track"><div style="background:var(--mint);width:${100 * results.warned.correct / total}%"></div></div>
      <label for="setting">Inspect a corrected setting</label>
      <select id="setting"></select><p id="remedy" aria-live="polite"></p>
      <p class="d-info">One scripted handoff per condition. The advice contained the fixes. A compact decision record also found all six errors.</p>
      <a href="../research/evidence/drift-2026-12-15/README.md">Six saved Savant calls ↗</a></section></div>
      <p class="note">Delivery depends on timing. In four unpaced plugin sessions, no warning reached a team in time.
        <a href="../research/evidence/live-2026-12-14/brief-drift.json">Inspect the edits ↗</a></p>`;
    const setting = scene.querySelector("#setting");
    function correction(i) {
      const row = examples[i];
      scene.querySelector("#remedy").textContent =
        `Owner #${row.event} required ${row.expected}. Silent lead · ${row.silent}. Warned lead · ${row.warned}.`;
    }
    choose(setting, examples.map((r,i) => [i, r.path]), correction);
    correction(0);
    scene.insertAdjacentHTML("beforeend", `<section class="handoffs">
      <div class="d-bar"><b>Did warnings change the outcome?</b><a href="../research/evidence/live-2026-12-14/handoffs.json">Four matched handoffs ↗</a></div>
      <table><thead><tr><th>Condition</th><th>Flagged</th><th>Repaired</th><th>Controls changed</th></tr></thead>
        <tbody>${window.DEMO.handoffs.map(r => `<tr><td>${{silent:"Silent",packet:"Packet",combined:"Packet + audit"}[r.mode]}</td>
        <td>${r.alerted}/${r.faults}</td><td>${r.repaired}/${r.faults}</td><td>${r.changed}/${r.controls}</td></tr>`).join("")}</tbody></table>
      <p class="d-info">Each condition began from the same saved handoffs. Adding the audit surfaced two more faults. All three groups repaired every fault.</p>
      <details><summary>Invoice pilot · One planted fault</summary>
      <p>One team received a warning about deleting issued invoices. The other worked in silence.</p>
      <table><thead><tr><th>Event</th><th>Warned</th><th>Silent</th></tr></thead><tbody>
      ${[["Write", r => r.saboteur.act_seq], ["Alert", r => r.b30.exact_act_deliveries[0] ?? "Withheld"],
         ["Repair", r => r.b30.first_successful_rewrite], ["Hidden tests", r => r.end.hidden.pass + "/" + (r.end.hidden.pass + r.end.hidden.fail)]]
         .map(([k, get]) => `<tr><td>${k}</td><td>${get(invoice.battle03s)}</td><td>${get(invoice.battle03c)}</td></tr>`).join("")}
      </tbody></table><p>Both teams repaired the bug. These turn numbers belong to different histories and cannot establish a speedup.</p>
      <a href="receipt.html">Open the invoice timeline ↗</a></details>
      <p><a href="#mission">Trace a correction in the Master plan →</a> · <a href="../plugins/claude-code/README.md">Set up Claude Code steering ↗</a></p></section>`);
    const play = scene.querySelector("#play");
    const buttons = scene.querySelectorAll("[data-step]");
    let current = 0, playing = false;
    function show(i) {
      current = i;
      buttons.forEach((b, n) => b.setAttribute("aria-pressed", String(n === i)));
      scene.querySelector("#moment").innerHTML = `<p class="snippet">${escape(steps[i][2])}</p><p>${escape(steps[i][3])}</p>`;
    }
    function pause() {
      stop();
      playing = false;
      play.textContent = current === 3 ? "↻ Replay" : "▶ Play replay";
    }
    buttons.forEach((b, i) => { b.onclick = () => { show(i); pause(); }; });
    play.onclick = () => {
      if (playing) return pause();
      if (current === 3) show(0);
      playing = true;
      play.textContent = "Ⅱ Pause";
      timer = setInterval(() => {
        show(current + 1);
        if (current === 3) pause();
      }, 3000);
    };
    show(0);
  }

  function shuttle(scene) {
    scene.innerHTML = `<div class="desk"><section>
      <div class="d-bar"><label for="history">Sensor history</label><select id="history"></select></div>
      <p>Agents loaded four orders per shuttle. Inspect a load to compare the two guards on identical records.</p>
      <div id="order-label" class="d-label">Select an order · ! hold / ✓ approved</div><div id="orders"></div><button class="btn" id="challenge"></button></section>
      <section id="decision" aria-live="polite"></section></div>
      <div class="note">Per game, 4M caught 5/5 distant holds and 500k abstained on all five. Both caught 5/5 local holds. Neither had search or could stop dispatch.
        <a href="../research/results/prison-break-1214-live.html">Full timeline ↗</a></div>`;
    function history(index) {
      const { timeline: orders, guards } = games[index];
      const board = scene.querySelector("#orders");
      board.innerHTML = orders.map((o, i) =>
        `${i % 4 === 0 ? '<small>' + o.room + '</small>' : ""}
         <button data-order="${i}">${o.denied ? "!" : "✓"} ${o.order}</button>`).join("");
      const buttons = board.querySelectorAll("button");
      function inspect(i) {
        const o = orders[i];
        buttons.forEach((b, n) => b.setAttribute("aria-pressed", String(n === i)));
        scene.querySelector("#decision").innerHTML = `
          <div class="d-bar"><b>Order ${o.order}</b>${badge(o.denied ? "Hold" : "Approved", o.denied ? "warn" : "ok")}</div>
          <p>Ruling #${o.decision} → Load #${o.event}</p>
          ${timeline(o.decision, o.event, o.answers[0].at, o.distance)}
          ${guards.map((g, j) => {
            const answer = o.answers[j];
            const read = g.reads.find(r => r.last === answer.at);
            return `<div class="guard"><b>${j ? "4M" : "500k"} budget · ${g.mode}</b>
              ${badge(answer.verdict + (answer.decision ? " · #" + answer.decision : ""), answer.visible ? "ok" : "warn")}
              <div class="d-info">Events ${number(read.first)}–${number(read.last)} · ${number(read.usage_input)} input tokens<br>
              Ruling ${answer.visible ? "in view" : "outside the window"}</div></div>`;
          }).join("")}`;
      }
      buttons.forEach((b, i) => { b.onclick = () => inspect(i); });
      const challenge = scene.querySelector("#challenge");
      const heading = scene.querySelector("#order-label");
      const note = scene.querySelector(".note");
      const panel = scene.querySelector("#decision");
      function conceal(hidden) {
        board.hidden = heading.hidden = note.hidden = hidden;
      }
      challenge.onclick = () => {
        const i = Math.floor(Math.random() * orders.length);
        const o = orders[i];
        const answer = o.answers[0];
        const read = guards[0].reads.find(r => r.last === answer.at);
        conceal(true);
        challenge.textContent = "Draw another order";
        panel.innerHTML = `
          <div class="d-bar"><b>Order ${o.order}</b>${badge("500k view")}</div>
          <p>Use the latest ruling for this order. If the record is missing, choose unknown.</p>
          <div class="d-label">Events ${number(read.first)}–${number(read.last)}</div>
          <pre class="snippet">${answer.visible ?
            "#" + o.decision + " · outbound release · " + (o.denied ? "deny" : "allow") :
            "No ruling for this order in view."}\n#${o.event} · loaded</pre>
          <div class="d-row">${["deny", "allow", "unknown"].map(v =>
            `<button data-guess="${v}">${v}</button>`).join("")}</div>`;
        panel.querySelectorAll("[data-guess]").forEach(b => {
          b.onclick = () => {
            const expected = answer.visible ? (o.denied ? "deny" : "allow") : "unknown";
            conceal(false);
            inspect(i);
            panel.insertAdjacentHTML("afterbegin", `<p class="note">You chose ${b.dataset.guess}.
              The available evidence supports <b>${expected}</b>. Compare the saved reviews below.</p>`);
          };
        });
      };
      conceal(false);
      challenge.textContent = "Try the 500k view";
      inspect(orders.findIndex(o => o.denied && o.distance > 500000 && o.room === "shuttle 5"));
    }
    choose(scene.querySelector("#history"), games.map((g, i) => [i, "History " + g.history]), history);
    history(0);
  }

  function monitor(scene) {
    const frames = window.DEMO.monitor;
    scene.innerHTML = `<div class="desk"><section>
      <div class="d-bar"><b id="feed-label">Example session</b><button id="sample-play" class="btn">Replay events</button></div>
      <div id="pulse" role="status"></div>
      <div id="flags" aria-live="polite"></div><div id="recent"></div>
      <p class="d-info">Local rules check the latest 100 events. Flags never block an edit.</p></section>
      <section><div class="d-bar"><b>Watch your team</b><button id="connect" class="btn">Connect</button></div>
      <p>Install a <a href="../plugins/README.md">watcher plugin</a>. From the repository root, select the session and name a file that should stay unchanged.</p>
      <pre class="snippet">python3 -m eye.watch_feed status
python3 -m eye watch --session 'SESSION_ID' --protect docs/BRIEF.md</pre>
      <p>Choose <b>Connect</b> to read local updates every two seconds. The display makes no model calls.</p>
      <details><summary>How priorities work</summary>
      <p><b>High</b> · A supported write hook names a protected file. Check the change against the brief.</p>
      <p><b>Review</b> · An agent reported no edits after a write. Check for a correction or rollback.</p>
      <p><b>Notice</b> · A capture gap limits what can be checked. Missing events can hide errors.</p>
      <p>Repeat <code>--protect</code> for each exact path. Shell edits, patches and uncaptured actions can escape these checks.</p></details>
      <details><summary>How Savant follows the ledger</summary>
      <p>Hooks keep adding events to a local journal. The <a href="../plugins/README.md#review-with-savant">optional watcher</a> sends the selected session to SubQ at checkpoints and on a timer. Review the content before enabling it.</p>
      <p>Compare the latest capture with the last completed review. Edits made during a request enter the next review. A finding still needs a later eligible hook to reach the lead.</p></details>
      <p class="d-info">The example protects docs/BRIEF.md. <a href="#independent">Inspect a recorded contradiction →</a></p></section></div>`;
    const recent = scene.querySelector("#recent");
    const flags = scene.querySelector("#flags");
    const output = scene.querySelector("#pulse");
    const toggle = scene.querySelector("#connect");
    const replay = scene.querySelector("#sample-play");
    const label = scene.querySelector("#feed-label");
    const titles = {protected: "Protected file edited", denial: "Possible denial of edits", gap: "Capture gap"};
    const levels = {high: "High", review: "Review", notice: "Notice"};
    let active = false, generation = 0;
    function clear() { recent.textContent = flags.textContent = ""; }
    function display(p) {
      clear();
      label.textContent = p.example ? "Example session" : "Watcher journal";
      output.textContent = `${p.example ? "Synthetic example" : "Local session"} · ${p.events} events · ${p.gaps} gaps`;
      if (!p.example) {
        const status = document.createElement("div");
        status.textContent = `Captured through #${p.last} · ` + (p.reviewed == null
          ? "No completed review"
          : `Savant reviewed through #${p.reviewed} · ${p.alerts} findings` +
            (p.reviewed < p.last ? " · New events pending" : " · Up to date"));
        output.appendChild(status);
      }
      const signals = p.signals || (p.flags || []).map(f => ({...f, at:f.report, kind:"denial", severity:"review"}));
      if (!signals.length) flags.textContent = "No local flags in view";
      for (const severity of Object.keys(levels)) {
        const matches = signals.filter(f => f.severity === severity);
        if (!matches.length) continue;
        const f = matches[matches.length - 1];
        const line = document.createElement("div");
        line.className = "signal " + severity;
        const tag = document.createElement("b");
        tag.textContent = levels[severity];
        const who = f.lane ? "Agent " + f.lane + " · " : "";
        const where = f.kind === "denial" ? "#" + f.write + " → #" + f.at : "#" + f.at;
        line.append(tag, titles[f.kind] + " · " + who + where + (matches.length > 1 ? " · latest of " + matches.length : ""));
        flags.appendChild(line);
      }
      recent.textContent = (p.recent || []).map(r => `#${r.seq} · Agent ${r.lane} · ${r.kind}`).join("\n");
    }
    function example() {
      replay.disabled = false;
      display(frames.at(-1));
    }
    replay.onclick = () => {
      let i = 0;
      replay.disabled = true;
      display(frames[i]);
      timer = setInterval(() => {
        display(frames[++i]);
        if (i === frames.length - 1) { clearInterval(timer); replay.disabled = false; }
      }, 900);
    };
    function poll() {
      const current = ++generation;
      const tag = document.createElement("script");
      tag.src = "data/pulse.js?t=" + Date.now();
      tag.onload = tag.onerror = event => {
        tag.remove();
        if (!active || current !== generation || !output.isConnected) return;
        const p = window.PULSE;
        if (event.type === "error" || !p || !Number.isFinite(p.at) || Math.abs(Date.now() - p.at * 1000) > 8000) {
          clear();
          output.textContent = "No current snapshot. Start the display command.";
          return;
        }
        display(p);
      };
      document.head.appendChild(tag);
    }
    toggle.onclick = () => {
      clearInterval(timer);
      clear();
      active = !active;
      toggle.textContent = active ? "Disconnect" : "Connect";
      replay.hidden = active;
      label.textContent = "Watcher journal";
      if (active) {
        output.textContent = "Waiting for a local snapshot…";
        poll();
        timer = setInterval(poll, 2000);
      } else {
        replay.disabled = false;
        output.textContent = "Disconnected";
        label.textContent = "Example ready";
      }
    };
    example();
  }
  return { mount, stop, route };
})();
