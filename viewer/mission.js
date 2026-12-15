// The build record ships with the cockpit. Read local snapshots only on explicit request.
window.missionView = function missionView(scene) {
  "use strict";
  scene.innerHTML = `
    <div id="mission">
      <div class="m-toolbar">
        <div class="d-row" role="group" aria-label="Project source">
          <button id="mission-replay">Build replay · v1</button>
          <button id="mission-review">SubQ build review</button>
          <button id="mission-local">Load local project</button>
          <button id="mission-follow" hidden>Follow updates</button>
        </div>
        <span id="mission-source" role="status"></span>
      </div>
      <div id="mission-build" hidden>
        <section id="mission-v2">
          <div class="d-bar"><b>Divergent Eye 2.0 · Draft</b><span id="mission-v2-count" class="tag"></span></div>
          <div id="mission-steps" aria-label="Eight development milestones"></div>
          <div id="mission-step" aria-live="polite"></div>
          <div class="m-toolbar">
            <code>python3 -m tools.build_replay --live</code>
            <button id="mission-recheck">Load local test results</button>
          </div>
          <div id="mission-run" role="status" class="d-info"></div>
        </section>
        <div class="m-columns">
          <section>
            <div class="d-bar"><b>SubQ Savant 1.4</b><span class="d-label">Draft v2</span></div>
            <p>We asked Savant to review the code that supervises this build. Four of its five findings reproduced in local tests.</p>
            <div class="steps-list" id="mission-cases"></div>
            <div class="d-info">Choose a finding to inspect its evidence and rerun the check.</div>
          </section>
          <section id="mission-case" aria-live="polite"></section>
        </div>
        <details id="mission-pilot">
          <summary>Separate synthetic test · Can a replacement lead recover the right decision?</summary>
          <p>Eight actions across three phases, including a missing original. An exact match requires the correct rule status and every source ID. The full history includes 600 repetitive worker reports.</p>
          <table><thead><tr><th>Method</th><th>Exact matches</th><th>Input tokens</th></tr></thead>
          <tbody id="mission-scores"></tbody></table>
          <p class="d-info">One small pilot with structured records. It measures rule recovery. It cannot establish a productivity gain or an advantage for long context.</p>
        </details>
      </div>
      <div id="mission-content" hidden>
        <div class="m-brief">
          <div>
            <div class="d-label" id="mission-version"></div>
            <p id="mission-vision"></p>
            <details><summary>Project constraints</summary><ul id="mission-constraints"></ul></details>
          </div>
          <div class="m-meter">
            <strong id="mission-count"></strong>
            <progress id="mission-progress" aria-label="Milestones verified"></progress>
          </div>
        </div>
        <div class="m-columns">
          <section>
            <div class="d-bar"><b>Roadmap</b><span class="d-label">At snapshot</span></div>
            <div id="mission-roadmap"></div>
          </section>
          <section id="mission-detail" aria-live="polite">
            <div class="d-bar"><b id="mission-title"></b><span id="mission-status" class="tag"></span></div>
            <p id="mission-goal"></p>
            <div id="mission-reason"></div>
            <div id="mission-dependencies" class="d-row"></div>
            <div class="d-label">Required checks</div>
            <div id="mission-checks"></div>
            <details id="mission-rules-panel" hidden><summary>Approved rules and advisories</summary><div id="mission-rules"></div></details>
            <details><summary>Files in scope</summary><div id="mission-files"></div></details>
          </section>
        </div>
        <section>
          <div class="d-bar">
            <label for="mission-filter">Evidence and steering</label>
            <div class="d-row">
              <button id="mission-trace" hidden>Trace a correction</button>
              <select id="mission-filter"></select>
            </div>
          </div>
          <div id="mission-events" aria-live="polite"></div>
          <div class="m-toolbar">
            <div class="d-row">
              <button id="mission-first">First</button>
              <button id="mission-prev">Earlier</button>
              <button id="mission-next">Later</button>
              <button id="mission-last">Latest</button>
            </div>
            <span id="mission-position"></span>
          </div>
        </section>
      </div>
      <div class="note">
        <span id="mission-help"></span>
        <a href="../docs/MISSION.md">Supervisor guide ↗</a>
        <a id="mission-plan-link" href="../examples/mission/plan.json">Example plan ↗</a>
      </div>
    </div>`;

  const get = name => scene.querySelector("#mission-" + name);
  const local = get("local");
  const replay = get("replay");
  const follow = get("follow");
  const filter = get("filter");
  let timer, pending, lastSnapshot;
  const text = (element, value) => { element.textContent = value; };
  function add(parent, tag, value, className = "") {
    const element = document.createElement(tag);
    text(element, value);
    element.className = className;
    parent.append(element);
    return element;
  }
  function time(iso) {
    const stamp = new Date(iso);
    return Number.isNaN(stamp.valueOf()) ? "Time unavailable" :
      stamp.toISOString().slice(0, 19).replace("T", " ") + " UTC";
  }

  const statusLabels = {
    verified: "Verified", stale: "Stale", blocked: "Blocked", failed: "Failed", ready: "Ready"
  };
  function valid(project) {
    return project && typeof project.vision === "string" && typeof project.plan_hash === "string" &&
      Array.isArray(project.constraints) && Array.isArray(project.events) && project.events.every(Boolean) &&
      Array.isArray(project.milestones) && project.milestones.length &&
      project.milestones.every(m => m && Object.hasOwn(statusLabels, m.status) &&
        Array.isArray(m.checks) && Array.isArray(m.files) && Array.isArray(m.requires));
  }

  const review = get("review");
  review.hidden = !window.BUILD_REVIEW;
  let checking;
  function showReview() {
    stop();
    const data = window.BUILD_REVIEW;
    get("build").hidden = false;
    get("content").hidden = follow.hidden = true;
    replay.setAttribute("aria-pressed", "false");
    local.setAttribute("aria-pressed", "false");
    review.setAttribute("aria-pressed", "true");
    text(get("source"), "Recorded code review · " + time(data.reviewed_at));
    text(get("help"), "The operator has not activated the v2 draft. Local checks run without a model call. ");
    get("plan-link").href = "../examples/mission/plan-v2.json";
    text(get("plan-link"), "Draft plan ↗");
    const cases = get("cases");
    cases.replaceChildren();
    function select(item, index) {
      [...cases.children].forEach((el, i) => el.setAttribute("aria-pressed", String(index === i)));
      const panel = get("case");
      panel.replaceChildren();
      const head = add(panel, "div", "", "d-bar");
      add(head, "b", item.title);
      add(head, "span", item.task, "tag");
      add(panel, "div", "Reviewer excerpt", "d-label");
      add(panel, "div", item.quote.replaceAll("`", ""), "snippet");
      add(panel, "div", item.verdict === "Confirmed" ? "Reproduced before repair" : "Lead assessment", "d-label");
      add(panel, "p", item.observation);
      add(panel, "div", "Change", "d-label");
      add(panel, "p", item.change);
      const result = data.receipt.results[index];
      add(panel, "span", (item.verdict === "Confirmed" ? "Regression passed · " :
          "Explicit rule lookup passed · ") + time(result.at), "tag ok");
      add(panel, "code", "python3 -m unittest " + item.test);
    }
    data.findings.forEach((item, index) => {
      const row = add(cases, "button", "");
      add(row, "b", (index + 1) + ". " + item.title);
      add(row, "span", item.verdict, item.verdict === "Confirmed" ? "tag ok" : "tag warn");
      row.onclick = () => select(item, index);
    });
    select(data.findings[0], 0);
    const scores = get("scores");
    scores.replaceChildren();
    const labels = {local: "Local rules", retrieval: "Savant · retrieved rules", whole: "Savant · full history"};
    for (const run of data.pilot) {
      const row = add(scores, "tr", "");
      add(row, "td", labels[run.method]);
      add(row, "td", run.matches + " / " + run.total);
      add(row, "td", run.tokens.toLocaleString("en-US"));
    }
    const steps = get("steps");
    let chosen = 0;
    function roadmap(receipt, source) {
      const byId = new Map(receipt.steps.map(r => [r.id, r]));
      const passed = receipt.steps.filter(r => r.passed === true).length;
      text(get("v2-count"), source + " · " + passed + "/" + data.roadmap.length + " passed");
      steps.replaceChildren();
      function pick(index) {
        chosen = index;
        [...steps.children].forEach((el, i) => el.setAttribute("aria-pressed", String(index === i)));
        const item = data.roadmap[index];
        const detail = get("step");
        detail.replaceChildren();
        const head = add(detail, "div", "", "d-label");
        text(head, item.owner + " · " + byId.get(item.id).reason);
        add(detail, "p", item.goal);
        add(detail, "code", item.checks.join(" · "));
      }
      data.roadmap.forEach((item, index) => {
        const row = add(steps, "button", "");
        add(row, "span", String(index + 1).padStart(2, "0"), "d-label");
        add(row, "b", item.title);
        const pass = byId.get(item.id).passed;
        add(row, "span", pass ? "Pass" : "Open", pass ? "tag ok" : "tag warn");
        row.onclick = () => pick(index);
      });
      pick(chosen);
    }
    roadmap(data.receipt, "Recorded checks");
    text(get("run"), "Run the command from the project root to check all eight milestones and the five findings below.");
    get("recheck").onclick = () => {
      if (checking) return;
      const script = document.createElement("script");
      checking = script;
      window.BUILD_CHECKS = undefined;
      text(get("run"), "Opening local results…");
      script.src = "data/recheck.js?t=" + Date.now();
      script.onload = script.onerror = event => {
        checking = null;
        script.remove();
        const run = event.type === "load" && window.BUILD_CHECKS;
        window.BUILD_CHECKS = undefined;
        if (!run || run.plan !== data.receipt.plan || !run.stable ||
            !Array.isArray(run.steps) || run.steps.length !== data.roadmap.length ||
            !data.roadmap.every(m => run.steps.some(r => r?.id === m.id && typeof r.passed === "boolean")) ||
            !Array.isArray(run.results) || run.results.length !== data.findings.length ||
            !run.results.every((r, i) => r?.test === data.findings[i].test)) {
          roadmap(data.receipt, "Recorded checks");
          text(get("run"), "No matching, stable local run. Run the command above and reload.");
          return;
        }
        roadmap(run, "Local checks");
        const failed = run.results.filter(r => r.passed !== true || r.exit !== 0);
        const summary = (run.results.length - failed.length) + "/" + run.results.length +
          " local checks passed · " + time(run.at);
        text(get("run"), summary + (failed.length ? " · Open checks " + failed.map(r => r.test).join(", ") : ""));
      };
      document.head.appendChild(script);
    };
  }
  review.onclick = showReview;

  function show(project, isLocal) {
    get("build").hidden = true;
    review.setAttribute("aria-pressed", "false");
    get("plan-link").href = "../examples/mission/plan.json";
    text(get("plan-link"), "Example plan ↗");
    const selected = scene.querySelector("[data-task][aria-pressed=true]")?.dataset.task;
    const samePlan = isLocal && lastSnapshot?.plan_hash === project?.plan_hash;
    const previousFilter = filter.value;
    lastSnapshot = isLocal ? project : null;
    follow.hidden = !isLocal;
    local.textContent = isLocal ? "Reload local project" : "Load local project";
    replay.setAttribute("aria-pressed", String(!isLocal));
    local.setAttribute("aria-pressed", String(isLocal));
    text(get("help"), isLocal
      ? "Run python3 -m eye mission status --publish for one snapshot or python3 -m eye mission watch --publish for changes. Follow reads the file every two seconds. The timestamp shows the last published change. "
      : "This replay shows Divergent Eye’s own build. Step through its history below the recorded roadmap. ");
    get("content").hidden = !valid(project);
    if (get("content").hidden) {
      text(get("source"), isLocal ? "Local snapshot missing or invalid." : "Build record missing or invalid.");
      return;
    }
    text(get("source"), (isLocal ? "Local snapshot" : "Archived build") + " · " + time(project.at));
    text(get("version"), "Plan v" + project.version + " · " + project.plan_hash.slice(0, 12));
    get("version").title = project.plan_hash;
    text(get("vision"), project.vision);
    get("constraints").replaceChildren();
    for (const rule of project.constraints) add(get("constraints"), "li", rule);

    const tasks = project.milestones;
    const verified = tasks.filter(m => m.status === "verified").length;
    text(get("count"), verified + "/" + tasks.length + " verified");
    get("progress").max = tasks.length;
    get("progress").value = verified;
    const byId = new Map(tasks.map(m => [m.id, m]));
    const buttons = new Map();
    get("roadmap").replaceChildren();
    for (const m of tasks) {
      const row = add(get("roadmap"), "button", "");
      row.dataset.task = m.id;
      row.setAttribute("aria-controls", "mission-detail");
      const label = add(row, "span", "");
      add(label, "b", m.title);
      add(label, "small", m.owner);
      add(row, "span", statusLabels[m.status], "tag m-" + m.status);
      row.onclick = () => select(m);
      buttons.set(m.id, row);
    }

    // History navigation changes the evidence card only. Never infer past states from event text.
    const history = project.events.slice(-100);
    const corrections = history.filter(e => ["finding", "steering", "repair"].includes(e.kind));
    const trace = get("trace");
    trace.hidden = !corrections.length;
    filter.replaceChildren(new Option("All milestones", ""));
    if (corrections.length) filter.add(new Option("Review trail", "@review"));
    for (const m of tasks) filter.add(new Option(m.title, m.id));
    const links = [["first", () => 0], ["prev", i => i - 1], ["next", i => i + 1], ["last", () => events.length - 1]];
    let events, current;
    function inspect(index) {
      current = index;
      const event = events[index];
      const panel = get("events");
      panel.replaceChildren();
      if (event) {
        const heading = add(panel, "div", "", "d-row");
        add(heading, "span", "#" + event.seq + " · " + event.kind, "tag");
        const revision = event.version ? " · Plan v" + event.version : "";
        add(heading, "span", event.source + revision + " · " + time(event.at));
        add(panel, "p", event.message);
        const target = (!event.version || event.version === project.version) && byId.get(event.task);
        if (target) {
          const jump = add(panel, "button", "Inspect " + target.title + " ↑");
          jump.onclick = () => { select(target); buttons.get(target.id).focus(); };
        }
      } else {
        text(panel, "No matching events in this snapshot.");
      }
      text(get("position"), events.length ? (index + 1) + " of " + events.length + " recent events" : "");
      for (const [id, step] of links) {
        const next = step(current);
        get(id).disabled = next < 0 || next >= events.length || current === next;
        get(id).onclick = () => inspect(next);
      }
    }
    filter.onchange = () => {
      if (filter.value === "@review") {
        events = corrections;
        inspect(0);
        return;
      }
      events = history.filter(e => !filter.value || e.task === filter.value);
      inspect(events.length - 1);
    };
    trace.onclick = () => { filter.value = "@review"; filter.onchange(); };

    function select(m) {
      for (const [id, row] of buttons) row.setAttribute("aria-pressed", String(id === m.id));
      text(get("title"), m.title + " · " + m.owner);
      text(get("status"), statusLabels[m.status]);
      get("status").className = "tag m-" + m.status;
      text(get("goal"), m.goal);
      text(get("reason"), m.reason);
      const deps = get("dependencies");
      deps.replaceChildren();
      add(deps, "span", m.requires.length ? "Requires" : "No prerequisites", "d-label");
      for (const id of m.requires) {
        const task = byId.get(id);
        if (!task) { add(deps, "span", id + " unavailable"); continue; }
        const link = add(deps, "button", task.title + " · " + statusLabels[task.status]);
        link.onclick = () => { select(task); buttons.get(id).focus(); };
      }
      const rules = get("rules");
      rules.replaceChildren();
      for (const [file, body] of Object.entries(m.rules || {})) {
        add(rules, "b", file);
        add(rules, "pre", body, "snippet");
      }
      for (const item of m.advisories || []) {
        add(rules, "p", "#" + item.id + " · " + item.state + " · " + item.rule + " · " + item.remedy);
      }
      get("rules-panel").hidden = !rules.children.length;
      for (const field of ["checks", "files"]) {
        get(field).replaceChildren();
        for (const path of m[field]) add(get(field), "code", path);
      }
    }
    if (samePlan && [...filter.options].some(o => o.value === previousFilter)) filter.value = previousFilter;
    select((samePlan && byId.get(selected)) || tasks.find(m => ["stale", "failed"].includes(m.status)) ||
           tasks.find(m => m.status === "ready") || tasks[tasks.length - 1]);
    filter.onchange();
  }

  // Local exports are trusted scripts generated by the CLI. Never fall back to another source.
  function stop() {
    if (checking) {
      checking.onload = checking.onerror = null;
      checking.remove();
      checking = null;
    }
    clearInterval(timer);
    timer = null;
    if (pending) {
      pending.onload = pending.onerror = null;
      pending.remove();
      pending = null;
    }
    window.MISSION_LIVE = undefined;
    local.disabled = false;
    follow.textContent = "Follow updates";
    follow.setAttribute("aria-pressed", "false");
  }
  function load() {
    if (pending) return;
    if (!timer) {
      local.disabled = true;
      text(get("source"), "Opening local snapshot…");
    }
    const script = document.createElement("script");
    pending = script;
    window.MISSION_LIVE = undefined;
    script.src = "data/mission.js?t=" + Date.now();
    script.onload = script.onerror = event => {
      script.remove();
      pending = null;
      if (!scene.isConnected) return;
      const snapshot = event.type === "load" ? window.MISSION_LIVE : null;
      window.MISSION_LIVE = undefined;
      if (!timer || JSON.stringify(snapshot) !== JSON.stringify(lastSnapshot)) show(snapshot, true);
      local.disabled = Boolean(timer);
    };
    document.head.appendChild(script);
  }
  replay.onclick = () => { stop(); show(window.MISSION_REPLAY, false); };
  local.onclick = () => { stop(); load(); };
  follow.onclick = () => {
    if (timer) { stop(); return; }
    local.disabled = true;
    follow.textContent = "Stop following";
    follow.setAttribute("aria-pressed", "true");
    timer = setInterval(load, 2000);
    load();
  };
  if (new URLSearchParams(location.search).get("v") === "2" && !review.hidden) showReview();
  else replay.onclick();
  return stop;
};
