"use strict";

const get = id => document.getElementById(id);
const token = location.hash.slice(1);
const workspaceForm = get("workspace-form");
const settingsForm = get("settings-form");
let state = null;
let working = false;
let tab = "timeline";
let lastActivity = "";
let lastMilestones = "";
let loadSettings = true;
let allowanceRevision = null;

function node(tag, value, className) {
  const el = document.createElement(tag);
  if (value) el.textContent = value;
  if (className) el.className = className;
  return el;
}

function option(value, label) {
  const el = node("option", label);
  el.value = value;
  return el;
}

function notice(text, error = false) {
  const message = get("message");
  message.dataset.kind = error ? "error" : "notice";
  message.textContent = text;
  message.hidden = !text;
}

function connectionNotice() {
  get("health").textContent = "Disconnected";
  get("health").dataset.state = "idle";
  notice("Cockpit connection lost. Reconnecting…");
  get("message").dataset.kind = "connection";
}

async function api(path, body) {
  const headers = {"X-Eye-Token": token};
  const request = {headers};
  if (body !== undefined) {
    headers["Content-Type"] = "application/json";
    request.method = "POST";
    request.body = JSON.stringify(body);
  }
  const response = await fetch(`/api/${path}`, request);
  const payload = await response.json();
  if (!response.ok) throw new Error(payload.error || "The cockpit service returned an error.");
  return payload;
}

function readForm() {
  const local = get("client").value === "local";
  const lines = id => get(id).value.split("\n").map(line => line.trim()).filter(Boolean);
  return {
    project: state.project,
    init_git: get("init-git").checked,
    starter: Boolean(state.can_set_up && !state.plan && !get("use-interview").checked),
    goal: get("goal").value.trim(),
    check: get("check").value.trim(),
    client: get("client").value,
    planning_client: get("planning-client").value,
    model: get("model").value,
    measure: get("measure").checked,
    auto_check: !local && get("auto-check").checked,
    remote: !local && get("remote").checked,
    review_history: !local && get("remote").checked && get("review-history").checked,
    live_review: !local && get("remote").checked && get("review-history").checked && get("live-review").checked,
    big_check: !local && get("remote").checked && get("review-history").checked && get("big-check").checked,
    steer: !local && get("steer").checked && get("remote").checked && Boolean(state.capabilities?.[get("client").value]?.steer_flag),
    protect: lines("protect"),
    share: lines("share"),
    review_scope: get("review-scope").value,
    allowance: get("allowance").closest(".allowance").hidden ? "0" : get("allowance").value.trim(),
  };
}

function fillForm(config) {
  get("client").value = config.client || "codex";
  get("planning-client").value = config.planning_client || "subq";
  get("model").value = config.model || "";
  for (const [id, key] of [["measure", "measure"], ["auto-check", "auto_check"], ["remote", "remote"],
    ["review-history", "review_history"], ["live-review", "live_review"], ["big-check", "big_check"],
    ["steer", "steer"]]) {
    get(id).checked = Boolean(config[key]);
  }
  get("share").value = (config.share || []).join("\n");
  get("protect").value = (config.protect || []).join("\n");
  get("review-scope").value = config.review_scope || (config.share?.length ? "custom" : "plan");
}

function jumpTo(element) {
  element.focus({preventScroll: true});
  element.scrollIntoView({block: "center"});
}

get("guide-workflow").onclick = () => {
  jumpTo(get("client"));
};
for (const link of get("guide-links").querySelectorAll("button")) {
  link.onclick = () => {
    const target = get(link.dataset.jump);
    selectTab(target);
    jumpTo(target);
  };
}
get("guide-phone").onclick = () => {
  const panel = get("device-pairing");
  panel.hidden = false;
  panel.open = true;
  panel.querySelector(".device-steps details").open = true;
  jumpTo(panel.querySelector("summary"));
};

function renderGuide(local, starter, preparing) {
  const fresh = !state.plan && !state.live;
  const ready = state.live && state.status.health === "Watching";
  get("board").classList.toggle("first-run", fresh);
  const start = get("start-session");
  const actions = state.inline && fresh ? get("session-actions") : document.querySelector(".session-controls");
  if (start.parentElement !== actions) {
    if (fresh && state.inline) actions.prepend(start);
    else actions.insertBefore(start, get("stop-session"));
  }
  get("setup-title").textContent = fresh ? "Set up your first session" : "Supervision";
  get("guide-title").textContent = state.live ? "Your session is running"
    : state.plan ? "Resume your plan" : "Start a workflow";
  const help = get("workflow-help");
  if (state.live) {
    help.textContent = local ? "Save an edit in your project to see it here. Keep the terminal running while you work."
      : state.status.client === "codex" ? "Open /hooks in Codex to review and trust the Eye hooks. Follow the assignment prompt in the terminal."
      : "Continue in your coding terminal. When the assistant finishes a turn, check Work handed back for the result.";
  } else if (state.starting || preparing) {
    help.textContent = "Keep the terminal open and complete any prompts there. This page updates automatically.";
  } else if (state.plan) {
    help.textContent = local ? "Start monitoring with the approved plan shown under Project progress."
      : "Start with the approved plan under Project progress. Choose Revise plan to discuss changes before starting another assignment.";
  } else if (local) {
    help.textContent = "Set a goal and enter a test command you trust. Eye watches edits while you work. Local monitoring skips assistant handoffs and AI review.";
  } else if (starter) {
    help.textContent = "Give your assistant one task and a command that proves it works. Turn on handoff checks to run that command automatically after the assistant changes files.";
  } else {
    help.textContent = "Choose a planning service in Advanced settings. The terminal interview asks permission to share answers, then proposes milestones and checks for you to approve.";
  }
  get("guide-workflow").hidden = state.live || state.starting || preparing;
  get("guide-links").hidden = !state.live;
  const paired = state.device?.state === "paired";
  get("guide-phone").textContent = paired ? "Manage device" : ready ? "Pair my phone" : "Show phone setup";
  get("phone-help").textContent = paired
    ? "Your device is paired. Keep its browser tab and SSH connection open. You can revoke access at any time."
    : "Use an SSH app on your phone to forward the cockpit port. Once the session is live, open the device address or scan its QR code and pair with a one-time code.";
}

function renderControls() {
  const project = state?.project;
  const currentSession = Boolean(project && state.active === project);
  get("start-session").hidden = !project || currentSession;
  get("stop-session").hidden = !currentSession;
  get("stop-session").disabled = Boolean(working || state.starting);
  get("show-session").hidden = !currentSession;
  if (!project) return;
  const elsewhere = state.active && state.active !== state.project;
  const preparing = state.active === state.project && !state.live;
  const legacy = state.live && !state.status.settings;
  const applying = state.live && state.applied && state.applied !== state.status.settings?.applied;
  const canSetUp = state.can_set_up && !state.plan && !currentSession;
  const local = get("client").value === "local";
  if (local) get("use-interview").checked = false;
  const missing = !local && !state.installed?.includes(get("client").value);
  const starter = canSetUp && !get("use-interview").checked;
  renderGuide(local, starter, preparing);
  get("client-hint").textContent = missing ? "This assistant was not found. Choose an installed assistant or watch files locally." : local
    ? (state.installed?.length ? "Monitor edits without launching an assistant." : "No assistant detected. You can monitor edits without a login.")
    : state.inline ? "Your assistant will use the terminal where you ran eye open." : "Your assistant will open in a coding window.";
  get("init-label").hidden = !state.needs_git;
  get("init-git").required = Boolean(state.needs_git);
  get("use-interview").closest("label").hidden = local;
  get("goal").labels[0].textContent = local ? "What are you working on?" : "First task for your assistant";
  get("goal").hidden = get("goal").labels[0].hidden = !starter;
  get("check").hidden = get("check").labels[0].hidden = !starter;
  get("check-hint").hidden = !starter;
  get("check-hint").textContent = (get("check").value && get("check").value === state.suggested_check ? suggestions[state.suggested_check] || "" : "") +
    "Eye trusts the result of this command, not the assistant’s word that the work is done. Starting approves it. Setup does not run it.";
  get("goal-hint").hidden = !starter;
  get("goal-hint").textContent = local ? "Eye saves it as the first step of your plan."
    : "One sentence is enough. Eye saves it as the first step of your plan" + (state.capabilities?.[get("client").value]?.begin_prompt
      ? ", and the assistant starts on it when the session opens. After that, chat as usual." : ". Ask the assistant to start on it, then chat as usual.");
  get("live-settings").hidden = local;
  get("launch-settings").hidden = local;
  get("ai-options").hidden = local;
  get("allowance").closest(".allowance").hidden = local || !(get("remote").checked || canSetUp && get("use-interview").checked);
  get("show-session").hidden = !currentSession || local;
  get("starter-settings").hidden = !canSetUp;
  get("starter-settings").disabled = Boolean(working || state.starting);
  for (const id of ["goal", "check"]) {
    get(id).disabled = !starter;
    get(id).required = Boolean(starter);
  }
  get("open-workspace").disabled = Boolean(state.starting || working);
  get("revise-plan").hidden = !(state.plan && !currentSession && !local);
  get("revise-plan").disabled = Boolean(working || state.starting || elsewhere || preparing);
  get("launch-settings").disabled = Boolean(state.live || preparing || state.starting || working);
  get("client-choice").disabled = get("launch-settings").disabled;
  get("client-choice").hidden = state.live;
  get("live-settings").disabled = Boolean(legacy || preparing || state.starting || working);
  get("advanced-live").disabled = get("live-settings").disabled;
  get("review-settings").hidden = !get("remote").checked;
  const defaultScope = get("review-scope").value === "plan";
  get("custom-scope").hidden = defaultScope;
  const reviewFiles = state.plan?.review_files;
  get("share-explanation").textContent = defaultScope
    ? reviewFiles
      ? `SubQ receives the approved plan and can read its ${reviewFiles} listed source, documentation, and test files.`
      : starter ? "Starting approves a plan that lists this project’s source, documentation, and test files. SubQ receives that plan and can read those files."
      : "Approve a project plan first. Its source, documentation, and test files will set the review scope."
    : "SubQ receives the approved plan and can read the files selected in Advanced settings.";
  const budget = Number(get("allowance").value) || state.plan?.limit || 0;
  get("budget-hint").hidden = !(get("remote").checked && !(budget > 0));
  get("steer-label").hidden = !state.capabilities?.[get("client").value]?.steer_flag;
  get("steer").disabled = state.live;
  get("live-review").disabled = state.live || !get("remote").checked || !get("review-history").checked;
  get("big-check").disabled = get("live-review").disabled;
  get("check-register").disabled = Boolean(working);
  get("start-session").disabled = Boolean(working || elsewhere || state.starting || missing);
  get("start-session").textContent = state.starting ? "Starting…" : local ? "Start local monitoring"
    : state.inline && state.plan ? "Resume supervised session" : "Start supervised session";
  get("primary").hidden = !state.live;
  get("primary").disabled = Boolean(working || applying || elsewhere || preparing || state.starting);
  get("manual").hidden = state.live;
  get("manual").disabled = Boolean(working || state.starting || state.active);
  const launchError = get("launch-error");
  launchError.textContent = state.launch_error || "";
  launchError.hidden = !state.launch_error;
  get("review-now").hidden = !(state.live && state.status.remote);
  get("review-now").disabled = working;
  get("show-session").disabled = working;
  get("approve-allowance").hidden = !state.plan;
  get("approve-allowance").disabled = working;
  get("approve-allowance").textContent = legacy || preparing ? "Approve for next launch" : "Approve";
  get("allowance").disabled = working;
  const hint = get("session-hint");
  if (elsewhere) hint.textContent = `An active session is using ${state.active}. Close it there or run eye stop.`;
  else if (preparing) hint.textContent = "Continue setup and approve the plan in the terminal.";
  else if (state.starting) hint.textContent = "Opening the terminal…";
  else if (legacy) hint.textContent = "Measurements apply now. Reopen this session from the cockpit for live review and check settings.";
  else if (applying) hint.textContent = "Waiting for the supervisor to apply settings.";
  else if (local) hint.textContent = state.live ? "Watching file changes. Keep your terminal open." : "";
  else if (state.live) hint.textContent = state.status.remote
    ? "Savant is watching your existing session."
    : "Your session is active. Turn on AI review to have Savant check changes.";
  else hint.textContent = state.plan ? "Starting reuses the approved plan."
    : starter ? "AI review is optional and requires a SubQ key and review budget."
    : "Continue the interview in the terminal. Review the proposed plan before approving it.";
  hint.hidden = !hint.textContent;
  const allowance = state.plan;
  const pending = state.pending_allowance;
  const unsettled = state.status?.unsettled || [];
  const reserved = unsettled.reduce((total, item) => total + (Number(item.micros) || 0), 0);
  const charges = unsettled.length
    ? ` · ${unsettled.length} review charge${unsettled.length === 1 ? "" : "s"} unsettled ($${dollars(reserved)})` : "";
  get("allowance-status").textContent = (pending
    ? `USD $${dollars(pending.micros)} approved for the next launch. Current allowance is $${dollars(allowance?.limit || 0)}.`
    : allowance && !allowance.limit && !state.active ? "No budget is approved yet. Starting with AI review on approves this amount."
    : allowance
    ? `$${dollars(allowance.remaining)} available of $${dollars(allowance.limit)} on plan v${allowance.version}.`
    : "The most Savant may spend on this project. Starting approves this amount.") + charges;
}

const suggestions = {
  "npm test": "Suggested because package.json has a test script. ",
  "python3 -m pytest": "Suggested because this project uses pytest. ",
  "python3 -m unittest discover -s tests": "Suggested because there are Python tests in tests/. It runs all of them with Python’s built-in test runner. ",
  "python3 -m unittest": "Suggested because there are Python test files here. It runs them with Python’s built-in test runner. ",
  "cargo test": "Suggested because this is a Rust project. ",
  "go test ./...": "Suggested because this is a Go project. ",
  "make test": "Suggested because the Makefile has a test target. ",
};

function renderXray(view) {
  const panel = get("xray-panel");
  panel.hidden = !view || Boolean(state.needs_git);
  if (panel.hidden) return;
  const count = (number, word) => `${number.toLocaleString("en-US")} ${word}${number === 1 ? "" : "s"}`;
  const running = view.phase === "running", ready = view.phase === "ready";
  get("xray-state").textContent = running ? `Reading · ${view.seconds} s` : view.phase === "failed" ? "Stopped" : "";
  get("xray-estimate").hidden = running || ready;
  get("xray-estimate").textContent = view.last ? "Count files and cost again" : "Count files and cost";
  get("xray-run").hidden = !ready;
  get("xray-estimate").disabled = get("xray-run").disabled = Boolean(working);
  const cost = get("xray-cost");
  cost.hidden = !(ready || running || view.error);
  cost.textContent = view.phase === "failed" ? view.error
    : running ? `Savant is reading ${count(view.files, "file")}. A large project can take five minutes or more. You can keep working.`
      : ready ? `${count(view.files, "text file")}, about ${count(view.tokens, "token")}, roughly $${view.usd.toFixed(2)}. ` +
        (view.rules ? `They are checked against ${count(view.rules, "approved rule")}. ` : "No rules are approved yet, so it only looks for contradictions. ") +
        (view.left_out ? `${count(view.left_out, "private, binary or very large file")} stay${view.left_out === 1 ? "s" : ""} here. ` : "") +
        `Starting sends these files to SubQ and allows up to $${view.limit.toFixed(2)}. Known secrets are redacted, but check that nothing private is in there.` : "";
  const list = get("xray-findings");
  const key = view.last ? view.last.at : "";
  list.hidden = !view.last;
  if (list.dataset.shown === `${state.project} ${key}`) return;
  list.dataset.shown = `${state.project} ${key}`;
  if (!view.last) return list.replaceChildren();
  const found = view.last.findings;
  list.replaceChildren(row(found.length ? count(found.length, "finding") : "No problem found", "",
    `${count(view.last.files, "file")} read on ${new Date(view.last.at).toLocaleString()}. Check each finding before you change anything. It can miss problems.`),
  ...found.map(item => {
    const line = item.kind === "rule"
      ? row(`${item.path}:${item.line} breaks ${item.rule}`, "", item.text, item.quote)
      : row(`${item.path}:${item.line} contradicts ${item.other_path}:${item.other_line}`, "", "", item.quote);
    if (item.other_quote) line.append(node("q", item.other_quote));
    if (item.why) line.append(node("div", item.why, "row-detail"));
    return line;
  }));
}

function dollars(micros) {
  return (micros / 1e6).toLocaleString("en-US", {minimumFractionDigits: 2, maximumFractionDigits: 6});
}

function row(title, status, detail, quote) {
  const line = node("div", "", "row");
  line.append(heading(title, status));
  if (detail) line.append(node("div", detail, "row-detail"));
  if (quote) line.append(node("q", quote));
  return line;
}

function heading(title, status) {
  const head = node("span", "", "row-title");
  head.append(node("span", title));
  if (status) {
    const badge = node("span", labels[status] || status, "row-state");
    badge.dataset.state = status.toLowerCase();
    head.append(badge);
  }
  return head;
}

const labels = {
  verified: "Checked and passed", ready: "Ready for checks", blocked: "Waiting on other work",
  failed: "Needs attention", stale: "Changes need rechecking", running: "Running",
  on: "On", off: "Off",
  pending: "Queued", completed: "Finished", interrupted: "Paused", unanswered: "No answer", superseded: "Replaced",
  Active: "Needs review", Stale: "Code has changed", Dismissed: "Dismissed",
};

function renderOutcomes(plan) {
  const items = plan?.outcomes || [];
  const parent = get("outcomes");
  parent.hidden = !items.length;
  parent.replaceChildren(...items.map(item => {
    const details = node("details", "", "milestone");
    details.dataset.outcome = item.id;
    details.append(node("summary", `${item.id} · ${item.statement}`),
      node("p", `Success: ${item.success}`, "row-detail"),
      node("p", `Not this: ${item.counterexample}`, "row-detail"));
    if (item.non_goals?.length) details.append(node("p", `Non-goals: ${item.non_goals.join("; ")}`, "row-detail"));
    if (item.journey) details.append(node("p", `Journey: ${item.journey}`, "row-detail"));
    return details;
  }));
}

function renderPlan(monitor, plan) {
  get("plan").textContent = plan ? `Plan version ${plan.version}` : "Plan awaiting approval";
  const missing = plan?.missing || [];
  const drift = get("plan-missing");
  drift.hidden = !missing.length;
  drift.textContent = missing.map(item => `Plan expects ${item.path}` + (item.similar?.length
    ? ` · found ${item.similar.join(" or ")}` : " · no matching file found")).join(" · ");
  renderOutcomes(plan);
  const register = get("register");
  const view = plan?.register;
  register.hidden = !view;
  if (view) {
    const parts = [
      view.legacy ? "Starter register" : `Register at entry ${view.boundary}`,
      `${view.rules} rule${view.rules === 1 ? "" : "s"}`,
      `${view.entries} entr${view.entries === 1 ? "y" : "ies"}`,
      `${view.targets} target${view.targets === 1 ? "" : "s"}`,
    ];
    if (view.conflicts) parts.push(`${view.conflicts} unresolved conflict${view.conflicts === 1 ? "" : "s"}`);
    if (view.missing) parts.push(`${view.missing} missing rule${view.missing === 1 ? "" : "s"}`);
    register.textContent = parts.join(" · ");
    register.title = view.digest ? `Registry ${view.digest}` : "";
  }
  const vision = get("vision");
  vision.hidden = !plan?.vision && !monitor?.vision;
  vision.textContent = plan?.vision || monitor?.vision || "";
  const items = monitor?.milestones || [];
  const key = JSON.stringify(items);
  if (key === lastMilestones) return;
  lastMilestones = key;
  const parent = get("milestones");
  const opened = new Set([...parent.querySelectorAll("details[open]")].map(el => el.dataset.milestone));
  const total = items.length;
  const passed = items.filter(item => item.status === "verified").length;
  const waiting = items.filter(item => item.status === "blocked").length;
  get("progress-summary").hidden = !total;
  get("progress-count").textContent = `${passed} of ${total} milestones checked and passed`;
  get("progress-percent").textContent = total ? `${Math.round(passed / total * 100)}%` : "";
  get("progress-bar").max = total || 1;
  get("progress-bar").value = passed;
  const active = total - passed - waiting;
  get("progress-key").replaceChildren(...[
    ...(active ? [node("span", `${active} ready to check or fix`)] : []),
    ...(waiting ? [node("span", `${waiting} waiting on other milestones`)] : []),
    ...(total && !active && !waiting ? [node("span", "Every milestone passed its checks")] : []),
  ]);
  const titles = new Map(items.map(item => [item.id, item.title]));
  const actionable = items.filter(item => !["verified", "blocked"].includes(item.status));
  const waitingItems = items.filter(item => item.status === "blocked");
  const done = items.filter(item => item.status === "verified");
  function milestone(item) {
    const details = node("details", "", "milestone");
    details.dataset.milestone = item.id;
    details.open = opened.has(item.id);
    const summary = node("summary");
    summary.append(heading(item.title, item.status));
    const dependencies = (item.requires || []).map(id => titles.get(id)).filter(Boolean);
    const reason = item.status === "blocked" && item.reason?.startsWith("Verify first:") && dependencies.length
      ? `Waiting for ${dependencies.join(", ")} to pass.` : item.reason;
    details.append(summary, node("p", item.goal, "row-detail"), node("p", reason, "row-detail"));
    if (item.receipt) {
      details.append(node("p", `Check record #${item.receipt.seq} · ${item.receipt.passed ? "Passed" : "Needs attention"}`, "row-detail"));
    }
    return details;
  }
  const openGroups = new Set([...parent.querySelectorAll(".milestone-group[open]")].map(el => el.dataset.group));
  function group(title, members, key) {
    const details = node("details", "", "milestone-group");
    details.dataset.group = key;
    details.open = openGroups.has(key);
    details.append(node("summary", `${title} (${members.length})`), ...members.map(milestone));
    return details;
  }
  const rows = actionable.map(milestone);
  if (waitingItems.length) rows.push(group("Waiting on other milestones", waitingItems, "waiting"));
  if (done.length) rows.push(group("Checked and passed", done, "done"));
  parent.replaceChildren(...(rows.length ? rows : [node("p", "Your milestones will appear here after you approve a plan.", "empty")]));
}

function clockTime(value) {
  const date = new Date(typeof value === "number" ? value * 1000 : value);
  return Number.isNaN(date.valueOf()) ? "" : date.toLocaleTimeString([], {hour: "numeric", minute: "2-digit"});
}

function runTitle(job) {
  return job.kind === "verification" ? "Independent checks" : job.kind === "register" ? "Register check" : "Savant review";
}

function changedFiles(paths) {
  const count = Object.keys(paths).length;
  return `${count} changed ${count === 1 ? "file" : "files"}`;
}

function timeline(monitor) {
  const events = [
    ...(monitor.findings || []).filter(item => item.status === "Active").slice(0, 5).map(item =>
      [item.at, "Review note", item.status, item.message, item.path]),
    ...(monitor.changes || []).slice(0, 5).map(item =>
      [item.at, "Project updated", "", item.summary, item.path]),
    ...(monitor.jobs || []).flatMap(job => (job.transitions || []).slice(-2).map(item =>
      [item.at, runTitle(job), item.state === "running" && job.state !== "running" ? "Started" : item.state,
        item.detail || "", ""])),
    ...(monitor.handoffs || []).slice(-5).map(item =>
      [item.at, "Work handed back", "", changedFiles(item.paths), ""]),
  ];
  return events.sort((left, right) => {
    const time = value => typeof value === "number" ? value * 1000 : Date.parse(value) || 0;
    return time(right[0]) - time(left[0]);
  }).slice(0, 14).map(([at, title, status, detail, path]) =>
    [title, status, [clockTime(at), detail, path].filter(Boolean).join(" · ")]);
}

function runDetails(job) {
  const events = job.transitions || [];
  const finish = Date.parse(events.at(-1)?.at);
  const start = Date.parse(events.findLast(item => item.state === "running")?.at);
  const duration = Number.isFinite(start) && Number.isFinite(finish) && job.state !== "running"
    ? Math.max(finish - start, 0) / 1000 : null;
  const result = job.result?.checks?.map(check => `${check.passed ? "Passed" : "Needs attention"} · ${check.reason}`).join("\n");
  return [runTitle(job), job.state, [
    clockTime(events.at(-1)?.at || job.queued_at),
    result || job.detail,
    job.findings ? `${job.findings} review notes` : "",
  ].filter(Boolean).join(" · "), "", duration];
}

function entries(monitor) {
  if (tab === "timeline") return timeline(monitor);
  if (tab === "findings") return (monitor.findings || []).map(item => [
    item.rule + " · " + item.path, item.status,
    [item.message, item.history?.map(cite => `Hook ${cite.id.slice(1)} “${cite.quote}”`).join(" · "),
      item.receipt?.through ? `Candidate ${item.receipt.candidate.slice(0, 10)} · captured through hook ${item.receipt.through}` : ""]
      .filter(Boolean).join(" · "),
    item.quote
  ]);
  if (tab === "changes") return (monitor.changes || []).map(item => [item.path, item.summary,
    item.events.length ? `Hooks ${item.events.map(event => event.id).join(", ")}` : "Repository observation"]);
  if (tab === "jobs") return [...(monitor.jobs || [])].reverse().map(runDetails);
  if (tab === "handoffs") return [...(monitor.handoffs || [])].reverse().map(item => {
    const review = monitor.jobs?.find(job => job.id === item.review);
    const check = monitor.jobs?.find(job => job.id === item.verification);
    const parts = [changedFiles(item.paths)];
    if (review) parts.push(`review ${review.state}`);
    if (review?.conversation) {
      const source = review.conversation.mode === "retrieval" ? "retrieved excerpts" : "history excerpts";
      parts.push(`latest batch used ${review.conversation.supplied.length} ${source}`);
    }
    if (check) parts.push(`checks ${check.state}`);
    for (const [path, status] of Object.entries(item.live_review || {})) {
      parts.push(`live review ${path} · ${status}`);
    }
    const deliveries = item.warnings_delivered || [];
    parts.push(deliveries.length
      ? deliveries.map(delivery => `warning delivered ${delivery.seconds_before_handoff}s before handoff`).join(" · ")
      : "0 warnings delivered before handoff");
    return [`Work handed back · ${clockTime(item.at)}`, "", parts.join(" · ")];
  });
  return Object.entries(monitor.coverage || {}).map(([path, item]) => [path, item.outcome, item.reason]);
}

function acceptanceLines(row) {
  const evidence = row?.evidence || {};
  const lines = [];
  for (const [id, missing] of Object.entries(evidence.blocked || {})) {
    const status = evidence.milestones?.[id] || "not verified";
    lines.push(`Blocked · ${id} (${status}) · needs ${missing.join(", ") || "a verified dependency"}`);
  }
  for (const path of evidence.checks?.changed || []) lines.push(`Protected check changed · ${path}`);
  const budgets = evidence.budgets;
  if (budgets) {
    const money = value => `$${((value || 0) / 1e6).toFixed(2)}`;
    lines.push(`Leases · ${budgets.open_leases} open of ${budgets.leases} · ` +
      `${money(budgets.open)} promised of ${money(budgets.total)}`);
    const review = budgets.review;
    if (review) lines.push(`Review budget · ${money(review.remaining)} of ${money(review.limit)} left` +
      (review.overrun ? ` · ${money(review.overrun)} over` : ""));
  }
  return lines;
}

function renderAcceptance(next) {
  const row = next.acceptance;
  const fresh = row?.freshness;
  get("acceptance").hidden = !next.project;
  get("acceptance-state").textContent = !row ? "No decision yet"
    : fresh?.state === "current" ? "Current"
      : fresh?.state === "stale" ? `Stale · ${fresh.changed.join(", ")} changed`
        : fresh?.reason || "Not verified";
  const summary = [];
  if (row) summary.push(`${row.decision === "accept" ? "Accepted" : `${row.decision} requested`} · ${row.actor} · ${clockTime(row.at)}`);
  if (row?.reason) summary.push(row.reason);
  if (row?.override) summary.push("accepted with open evidence");
  const budgets = row?.evidence?.budgets;
  if (budgets) summary.push(`$${(budgets.open / 1e6).toFixed(2)} promised across ${budgets.open_leases} open lease(s)`);
  const changed = row?.evidence?.checks?.changed || [];
  if (changed.length) summary.push(`${changed.length} protected check(s) changed`);
  get("acceptance-summary").textContent = row
    ? summary.join(" · ")
    : "Review the candidate and its evidence, then record a decision.";
  get("acceptance-detail").replaceChildren(...acceptanceLines(row).map(line => node("p", line, "row-detail")));
  const blockers = row?.blockers || [];
  get("acceptance-blockers").replaceChildren(...blockers.map(item => node("li", item)));
  get("acceptance-form").hidden = !next.project;
  get("record-acceptance").disabled = working;
}

function renderRepairs(next) {
  const panel = get("repairs");
  panel.hidden = !next.project;
  if (!next.project) return;
  const findings = (next.status?.findings || []).filter(item => item.status === "Active");
  const previousFinding = get("repair-finding").value;
  get("repair-finding").replaceChildren(...findings.map(item =>
    option(item.id, `${item.id} · ${item.rule} · ${item.path}`)));
  if (findings.some(item => item.id === previousFinding)) get("repair-finding").value = previousFinding;
  get("request-repair").disabled = !findings.length;
  const repairs = next.repairs || [];
  panel.hidden = !findings.length && !repairs.length;
  get("repair-finding").parentElement.hidden = !findings.length;
  get("repair-id").parentElement.hidden = !repairs.length;
  const previous = get("repair-id").value;
  get("repair-id").replaceChildren(...repairs.map(item =>
    option(item.id, `${item.id} · ${item.state} · ${item.rule}`)));
  if (repairs.some(item => item.id === previous)) get("repair-id").value = previous;
  const selected = repairs.find(item => item.id === get("repair-id").value);
  get("repairs-state").textContent = selected
    ? [selected.state, ...(selected.reasons || [])].join(" · ")
    : repairs.length ? `${repairs.length} request${repairs.length === 1 ? "" : "s"}` : "No requests yet";
  const brief = get("repair-brief");
  brief.hidden = !selected;
  brief.textContent = selected?.brief || "";
  get("apply-repair").disabled = !selected;
}

function correctionText(item) {
  const title = {deviation: "Possible divergence", aligned: "Consistent with the plan", unclear: "Needs clarification"};
  return [
    `${title[item.verdict]} · M${item.seq} · “${item.quote}”`,
    `Approved · ${item.obligation} · ${item.approved}`,
    item.implication,
    item.milestones?.length ? "Check milestones · " + item.milestones.join(", ") : "",
    ...(item.outcomes || []).map(goal => `Outcome · ${goal.statement} · Success means ${goal.success}`),
    item.suggestion ? "Possible register update · " + item.suggestion : ""
  ].filter(Boolean).join("\n");
}

function driftReport(id, report, outcome) {
  const panel = get(id);
  panel.hidden = !report || (!report.count && !outcome);
  if (panel.hidden) return;
  const rows = [];
  if (outcome) {
    rows.push(node("p", outcome, "hint"));
    for (const change of report.corrections) rows.push(node("p", correctionText(change), "correction"));
  }
  for (const group of report.groups) {
    rows.push(node("strong", group.rule + " · " + group.path));
    for (const finding of group.findings) {
      rows.push(node("p", `Review ${finding.review} · ${finding.id} · ${finding.message}`, "hint"));
    }
  }
  panel.querySelector("div").replaceChildren(...rows);
}

function renderDrift(big) {
  const chart = get("drift-chart");
  const series = big.overview;
  chart.hidden = !big.enabled || !series;
  if (chart.hidden) return;
  const {steps, reviews, threshold, report} = series;
  const count = steps.length;
  const unit = 84 / Math.max(threshold, count);
  const x = step => 600 * step / (reviews + 0.5);
  const y = n => 94 - n * unit;
  let path = "M0 94";
  steps.forEach((step, i) => { path += ` H${x(step)} V${y(i + 1)}`; });
  path += " H600";
  get("drift-line").setAttribute("d", path);
  get("drift-fill").setAttribute("d", path + " V94 Z");
  get("drift-limit").setAttribute("d", `M0 ${y(threshold)} H600`);
  get("drift-count").textContent = `${count} / ${threshold} to trigger a check`;
  get("drift-reviews").textContent = `${reviews} completed review${reviews === 1 ? "" : "s"}`;
  get("drift-description").textContent = `${count} distinct findings over ${reviews} reviews since the last register check. Baseline zero. Check at ${threshold}.`;
  const summary = get("drift-summary");
  get("correction-count").textContent = `${report.owner_messages} cited message${report.owner_messages === 1 ? "" : "s"}`;
  get("correction-impact").replaceChildren(...report.corrections.map(change =>
    node("p", correctionText(change), "correction " + change.verdict)));
  const files = new Set(report.groups.map(group => group.path));
  const scope = count ? `${count} finding${count === 1 ? "" : "s"} across ${files.size} file${files.size === 1 ? "" : "s"}. ` : "";
  summary.textContent = scope + (big.running ? "Checking the whole conversation."
    : big.queued ? "Register check queued."
    : big.error ? `Check unavailable. ${big.error}`
    : count >= threshold || report.corrections.some(c => c.verdict === "deviation") ? "Threshold reached. Waiting for Savant review and conversation sharing."
    : "Each step counts new findings since the last register check.");
  driftReport("drift-current", report);
  const last = big.last;
  driftReport("drift-last", last?.overview, last?.overview
    ? `${last.overview.count} findings reviewed. ${last.corrections} register differences. ${last.unclear} open questions. ` +
      (last.proposal ? "See Amendment proposals to review changes." : "No new proposal.") +
      (last.impact_error ? " " + last.impact_error : "") : "");
}

function renderCoverage(next) {
  const rows = next.coverage || [];
  get("coverage-panel").hidden = !next.live;
  if (!next.live) return;
  const on = rows.filter(item => item.on).length;
  get("coverage-state").textContent = `${next.status?.client || "No client"} · ${on} of ${rows.length} on`;
  get("coverage").replaceChildren(...rows.map(item => {
    const line = row(item.name, item.on ? "on" : "off", item.detail);
    line.dataset.key = item.key;
    return line;
  }));
  const big = next.status?.register_check || {};
  renderDrift(big);
  get("check-register").hidden = !big.enabled;
  get("check-register").textContent = big.running ? "Checking the register…" : "Check register against everything";
  get("check-register").disabled = Boolean(working || big.running || big.queued);
  get("check-register-cost").textContent = big.enabled
    ? `About $${(big.estimate_usd || 0).toFixed(2)} for ${(big.tokens || 0).toLocaleString("en-US")} tokens. Changes wait for your approval.`
    : "";
}

function renderProposals(next) {
  const panel = get("proposals");
  panel.hidden = !next.project;
  if (!next.project) return;
  const rows = next.proposals || [];
  panel.hidden = !rows.length;
  const previous = get("proposal-id").value;
  get("proposal-id").replaceChildren(...rows.map(item =>
    option(item.proposal, `${item.proposal.slice(0, 12)} · ${item.state} · ${item.entry}`)));
  if (rows.some(item => item.proposal === previous)) get("proposal-id").value = previous;
  const selected = rows.find(item => item.proposal === get("proposal-id").value);
  get("proposals-state").textContent = selected
    ? selected.state
    : rows.length ? `${rows.length} proposal${rows.length === 1 ? "" : "s"}` : "No proposals yet";
  const detail = get("proposal-detail");
  detail.hidden = !selected;
  detail.textContent = selected
    ? [`Base ${selected.base.slice(0, 12)}`, `Rule ${selected.entry}`, selected.rationale,
      ...(selected.impacts || []).map(correctionText),
      `Frozen at ${selected.path}`].filter(Boolean).join(" · ")
    : "";
  get("approve-proposal").disabled = !selected || selected.state !== "pending";
  get("decline-proposal").disabled = !selected || selected.state !== "pending";
}

function renderRegister(next) {
  const history = next.plan_history || [];
  const select = get("register-history");
  const previous = select.value;
  select.replaceChildren(...history.map(item =>
    option(item.digest, `Plan v${item.version} · ${item.digest.slice(0, 12)}${item.current ? " · active" : ""}`)));
  if (history.some(item => item.digest === previous)) select.value = previous;
  else if (history.length) select.value = history[0].digest;
  select.hidden = !history.length;
  get("show-register").hidden = !history.length;
  const archive = next.register_archive;
  const output = get("register-archive");
  output.hidden = !archive;
  if (archive) {
    output.textContent = [
      `Archived plan ${archive.plan_hash.slice(0, 12)} · rule in force at entry ${archive.at}`,
      archive.archived.text.trimEnd(),
      `Current approved direction ${archive.current_plan_hash.slice(0, 12)}`,
      archive.current.text.trimEnd(),
    ].join("\n\n");
  }
}

function renderFindingArchive(next) {
  const panel = get("finding-panel");
  panel.hidden = !next.project;
  if (!next.project) return;
  const findings = next.status?.findings || [];
  panel.hidden = !findings.length && !next.finding_archive;
  const select = get("finding-history");
  const previous = select.value;
  select.replaceChildren(...findings.map(item =>
    option(item.id, `${item.id} · ${item.status} · ${item.rule} · ${item.path}`)));
  if (findings.some(item => item.id === previous)) select.value = previous;
  get("reopen-finding").disabled = !findings.length;
  get("replan-finding").disabled = !findings.length;
  const archive = next.finding_archive;
  get("finding-state").textContent = archive
    ? `${archive.finding.status} · ${archive.finding.rule}`
    : findings.length ? `${findings.length} finding${findings.length === 1 ? "" : "s"}` : "No findings yet";
  const output = get("finding-archive");
  output.hidden = !archive;
  if (archive) {
    output.textContent = [
      `Finding ${archive.finding.id} · ${archive.finding.rule} · ${archive.finding.path} · ${archive.finding.status}`,
      `${archive.finding.message}${archive.finding.quote ? `\nQuoted: ${archive.finding.quote}` : ""}`,
      `Rule in force at the original boundary (entry ${archive.at}, plan ${archive.plan_hash.slice(0, 12)})`,
      archive.archived.text.trimEnd(),
      `Current approved direction (plan ${archive.current_plan_hash.slice(0, 12)})`,
      archive.current.text.trimEnd(),
    ].join("\n\n");
  }
}

function renderArchive(next) {
  const panel = get("archive-panel");
  panel.hidden = !next.project;
  if (!next.project) return;
  const rows = next.archive || [];
  panel.hidden = !rows.length;
  const select = get("archive-id");
  const previous = select.value;
  select.replaceChildren(...rows.map(item =>
    option(item.address, `${item.address} · ${item.state} · plan ${(item.plan_hash || "").slice(0, 12)} · entry ${item.registry_boundary ?? "?"}`)));
  if (rows.some(item => item.address === previous)) select.value = previous;
  const selected = rows.find(item => item.address === select.value);
  get("archive-state").textContent = rows.length
    ? `${rows.length} archived record${rows.length === 1 ? "" : "s"}` : "No archived records";
  const detail = get("archive-detail");
  detail.hidden = !selected;
  if (selected) {
    detail.textContent = [
      selected.summary,
      `Plan ${selected.plan_hash || "unknown"} · registry boundary ${selected.registry_boundary ?? "unknown"}`,
      `${selected.state} · ${selected.at || "no time recorded"}`,
    ].join("\n");
  }
}

function renderActivity(monitor) {
  const live = monitor?.health === "Watching";
  let capture = "Showing saved project activity";
  if (live) {
    capture = monitor.client ? monitor.capture : "Watching files locally without a coding assistant";
    if (monitor.client === "codex" && monitor.capture?.startsWith("No client hooks")) {
      capture = "Waiting for Codex hooks. Open /hooks in Codex to review and trust Divergence-Eye.";
    }
  }
  get("capture").textContent = capture;
  const review = monitor?.coverage_counts;
  const running = (monitor?.jobs || []).filter(item => item.state === "running");
  const reviewMessage = monitor?.remote
    ? `Savant review on${review ? ` · ${review["content reviewed"] || 0} files read` : ""}`
    : "Savant review off";
  const tasks = [...new Set(running.map(runTitle))];
  get("review").textContent = monitor
    ? monitor.settings?.error || [reviewMessage, ...tasks.map(title => `${title} running`)].join(" · ") : "";
  get("capture").hidden = !monitor;
  get("review").hidden = !monitor;
  get("updated").textContent = clockTime(monitor?.updated);
  const items = entries(monitor || {});
  const key = JSON.stringify([tab, items]);
  if (key === lastActivity) return;
  lastActivity = key;
  const empty = {
    timeline: "New activity will appear here as you work.", findings: "No review notes yet.",
    jobs: "Reviews and checks will appear here as they run.", handoffs: "No work has been handed back yet.",
    coverage: "No changed files to review.", changes: "No changes recorded yet.",
  }[tab];
  const maxDuration = tab === "jobs" ? Math.max(1, ...items.map(item => item[4] ?? 0)) : 1;
  const rows = items.map(([title, status, detail, quote, duration], index) => {
    const item = row(title, status, detail, quote);
    if (tab === "jobs" && (duration !== null || status === "running")) {
      const graph = node("div", "", "run-graph");
      const bar = node("progress");
      if (duration !== null) {
        bar.max = maxDuration;
        bar.value = duration;
      }
      bar.setAttribute("aria-label", `${title} ${duration === null ? "in progress" : `took ${duration} seconds`}`);
      graph.append(bar, node("span", duration === null ? "In progress" : `${duration}s`));
      item.append(graph);
    }
    if (tab === "findings") {
      const finding = (monitor.findings || [])[index];
      if (finding?.status === "Active" && finding.id) {
        const dismiss = node("button", "Dismiss", "dismiss-note");
        dismiss.type = "button";
        dismiss.addEventListener("click", () => act("dismiss", {project: state.project, finding: finding.id},
          "Review note dismissed."));
        item.append(dismiss);
      }
    }
    return item;
  });
  const parent = get("activity-rows");
  parent.dataset.view = tab;
  parent.replaceChildren(...(rows.length ? rows : [node("p", empty, "empty")]));
}

function renderDevice(next) {
  const panel = get("device-pairing");
  const info = next.device;
  const off = !info || info.state === "off";
  const ready = next.live && next.status?.run && next.status.health === "Watching";
  if (off && state?.device?.state !== "off") get("device-mode").value = "view";
  if (state?.project !== next.project || state?.status?.run !== next.status?.run) {
    if (state?.project !== next.project || state?.live) panel.open = false;
    get("device-mode").value = "view";
    get("pair-code").textContent = "";
  }
  panel.hidden = !next.project || (!next.live && !panel.open);
  get("device-actions").hidden = !ready;
  get("device-pending").hidden = Boolean(ready);
  get("device-project").textContent = next.project?.split("/").at(-1) || "this project";
  const comparing = info?.state === "comparing";
  for (const id of ["device-issue", "device-invite", "device-mode"]) get(id).hidden = !off;
  get("device-approve").hidden = get("device-reject").hidden = !comparing;
  get("device-revoke").hidden = off || comparing;
  const access = info?.mode === "control" ? "Control" : "View only";
  get("device-status").textContent = off ? "" : info.state === "paired"
    ? `· ${access} · Paired for up to ${Math.ceil(info.seconds / 60)} more min`
    : `· ${access} · Expires in ${info.seconds}s`;
  get("device-phrase").textContent = info?.phrase || "";
  get("device-approve").textContent = "Approve · " + access;
  get("pair-help").textContent = ({
    waiting: "Enter the code on the other device. Five incorrect guesses cancel it.",
    invited: "Choose Compare phrases on the other device.",
    comparing: "Check all three words on both screens. Reject any unexpected request or mismatch.",
    approved: "Approved. Waiting for the device to connect…",
    paired: "To pair again after a reload, revoke access first."
  })[info?.state] || "";
  if (info?.state !== "waiting") get("pair-code").textContent = "";
  else if (next.pair_code) get("pair-code").textContent = next.pair_code.match(/.{4}/g).join(" ");
}

const deviceAddress = location.origin + "/device";
get("device-address").textContent = deviceAddress;
get("device-port").textContent = location.port;
get("device-tunnel").textContent =
  `ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:${location.port}:127.0.0.1:${location.port} user@host`;
get("copy-tunnel").onclick = async () => {
  try {
    await navigator.clipboard.writeText(get("device-tunnel").textContent);
    get("copy-result").textContent = "Copied. Replace user@host before running.";
  } catch {
    get("copy-result").textContent = "Select the command above and copy it manually.";
  }
};
get("device-qr").ontoggle = async event => {
  const panel = event.target;
  const canvas = panel.querySelector("canvas");
  if (!panel.open || !canvas.hidden) return;
  try {
    const {encode} = await import("/uqr.js");
    const {size, data} = encode(deviceAddress, {border:4, ecc:"M"});
    canvas.width = canvas.height = size * 6;
    const context = canvas.getContext("2d");
    data.forEach((row, y) => row.forEach((cell, x) => {
      context.fillStyle = cell ? "black" : "white";
      context.fillRect(x * 6, y * 6, 6, 6);
    }));
    canvas.hidden = false;
  } catch {
    panel.querySelector("p").textContent = "QR unavailable. Open the address above.";
  }
};

function issueDevice(operation) {
  const mode = get("device-mode").value;
  if (mode === "control" && !confirm("Allow this device to request repairs, run the plan’s checks for those requests and interrupt this session?")) return;
  act("device", {project:state.project, run:state.status.run, operation, mode});
}
get("device-issue").onclick = () => issueDevice("issue");
get("device-invite").onclick = () => issueDevice("invite");
for (const operation of ["approve", "reject"]) {
  get("device-" + operation).onclick = () => {
    const {invitation, mode, phrase} = state.device;
    if (operation === "approve" && !confirm(`Does your device show “${phrase}”? Grant ${mode === "control" ? "control" : "view-only access"} to this project?`)) return;
    act("device", {project:state.project, run:state.status.run, operation, invitation, mode});
  };
}
get("device-revoke").onclick = () => act("device", {project:state.project, operation:"revoke"}, "Device access revoked.");

function render(next) {
  renderDevice(next);
  if (loadSettings || state?.project !== next.project) {
    get("guide").open = !next.plan && !next.live;
    get("init-git").checked = false;
    for (const opt of get("client").options) {
      opt.disabled = opt.value !== "local" && !next.installed?.includes(opt.value);
      opt.textContent = opt.textContent.replace(" (not installed)", "") + (opt.disabled ? " (not installed)" : "");
    }
    get("workspace-path").value = next.project || "";
    fillForm(next.preferences || {});
    get("goal").value = "";
    get("check").value = next.suggested_check || "";
    get("use-interview").checked = false;
    allowanceRevision = null;
    loadSettings = false;
    get("workspace-picker").open = !next.project;
    get("folder-browser").hidden = true;
    get("manual-command").hidden = true;
  }
  if (next.live && !state?.live) {
    get("client").value = next.status.client || "local";
    get("advanced").open = false;
    if (state?.starting) window.scrollTo(0, 0);
  }
  if (next.active) get("manual-command").hidden = true;
  const revision = JSON.stringify([next.plan?.revision, next.pending_allowance?.micros]);
  if (allowanceRevision !== revision) {
    get("allowance").value = String((next.pending_allowance?.micros ?? next.plan?.limit ?? 0) / 1e6);
    allowanceRevision = revision;
  }
  state = next;
  get("board").hidden = !next.project;
  get("workspace-title").textContent = next.project ? next.project.split("/").filter(Boolean).at(-1) || next.project : "Your project";
  get("project-path").textContent = next.project || "Choose the folder with your source files. Eye will look for a test command.";
  const health = get("health");
  const preparing = next.starting || (next.active && next.active === next.project && !next.live);
  health.dataset.state = next.live ? "live" : preparing ? "starting" : "idle";
  health.textContent = next.live && next.status.health === "Watching" ? "Session active"
    : preparing ? "Starting session" : next.live ? "Session needs attention"
      : next.active ? "Another project active" : "No active session";
  renderControls();
  renderXray(next.xray);
  renderCoverage(next);
  renderPlan(next.status, next.plan);
  renderRegister(next);
  renderFindingArchive(next);
  renderArchive(next);
  renderAcceptance(next);
  renderRepairs(next);
  renderProposals(next);
  renderActivity(next.status);
  if (next.applied && next.status?.settings?.applied === next.applied && !next.status.settings.error && !working) {
    if (get("message").textContent === "Settings sent to the supervisor.") notice("Live settings applied.");
  }
}

async function act(endpoint, data, feedback) {
  if (working) return;
  working = true;
  renderControls();
  notice("");
  try {
    const next = await api(endpoint, data);
    if (endpoint === "project") loadSettings = true;
    if (endpoint === "launch") window.scrollTo(0, 0);
    render(next);
    if (endpoint === "project" && next.project && next.can_set_up && !next.plan) get("goal").focus();
    if (next.launch_command) {
      get("manual-command").hidden = false;
      get("command").value = next.launch_command;
      get("command").select();
      try {
        await navigator.clipboard.writeText(next.launch_command);
        notice("Terminal command copied.");
      } catch {
        notice("Copy the selected command into your terminal.");
      }
    } else if (endpoint === "allowance" && next.pending_allowance) notice("Allowance queued for the next cockpit launch. The current session is still running.");
    else if (feedback) notice(feedback);
  } catch (error) {
    if (error instanceof TypeError) connectionNotice();
    else {
      notice(error.message, true);
      get("message").scrollIntoView({block: "center"});
    }
  } finally {
    working = false;
    renderControls();
  }
}

workspaceForm.addEventListener("submit", event => {
  event.preventDefault();
  act("project", {project: get("workspace-path").value});
});

function showBrowser(result) {
  get("folder-browser").hidden = false;
  get("browse-path").textContent = result.path;
  get("browse-up").disabled = !result.parent;
  get("browse-up").dataset.path = result.parent || "";
  get("use-folder").disabled = false;
  get("use-folder").dataset.path = result.path;
  get("browse-list").replaceChildren(
    ...result.folders.map(name => {
      const button = node("button", name);
      button.type = "button";
      button.addEventListener("click", () => loadFolder(result.path.replace(/\/$/, "") + "/" + name));
      return button;
    }),
    ...(result.folders.length ? [] : [node("p", "No folders here. Go up or type a path.", "empty")]),
    ...(result.truncated ? [node("p", "Showing the first 500 folders.", "empty")] : []),
  );
}

let browseRequest = 0;

async function loadFolder(path) {
  const request = ++browseRequest;
  get("use-folder").disabled = true;
  get("browse-up").disabled = true;
  try {
    const result = await api("browse", {path});
    if (request === browseRequest) showBrowser(result);
  } catch (error) {
    if (request === browseRequest) notice(error.message, true);
  }
}

get("browse").addEventListener("click", () => loadFolder(get("workspace-path").value.trim() || null));
get("browse-up").addEventListener("click", event => {
  if (event.currentTarget.dataset.path) loadFolder(event.currentTarget.dataset.path);
});
get("use-folder").addEventListener("click", event => {
  get("workspace-path").value = event.currentTarget.dataset.path;
  get("folder-browser").hidden = true;
  get("open-workspace").focus();
});
settingsForm.addEventListener("submit", event => {
  event.preventDefault();
  if (!state?.project || (state.active && !state.live)) return;
  get("manual-command").hidden = true;
  act(state.live ? "settings" : "launch", readForm(), state.live
    ? (state.status.settings ? "Settings sent to the supervisor." : "Measurements updated.")
    : "");
});
settingsForm.addEventListener("change", event => {
  if (event.target.id === "use-interview" && event.target.checked) get("advanced").open = true;
  if (event.target.id === "remote" && get("remote").checked) {
    const budget = Number(get("allowance").value) || state?.plan?.limit || 0;
    if (!(budget > 0)) get("allowance").value = "2";
  }
  renderControls();
});
settingsForm.addEventListener("input", event => {
  if (event.target !== get("command")) get("manual-command").hidden = true;
});
get("manual").addEventListener("click", () => {
  if (settingsForm.reportValidity()) act("command", readForm());
});
get("approve-allowance").addEventListener("click", () => {
  act("allowance", {project: state.project, revision: state.plan.revision, allowance: get("allowance").value.trim()},
    "Review allowance approved for this project.");
});
get("revise-plan").addEventListener("click", () => {
  if (settingsForm.reportValidity())
    act("launch", {...readForm(), revise: true},
      "Planning session opened against the active revision.");
});
get("show-register").addEventListener("click", () => act("register", {
  project: state.project,
  hash: get("register-history").value,
}));
get("reopen-finding").addEventListener("click", () => act("finding", {
  project: state.project,
  id: get("finding-history").value,
  operation: get("finding-action").value,
  note: get("finding-note").value.trim(),
  counterevidence: get("finding-action").value === "dispute" ? get("finding-note").value.trim() : "",
}));
get("replan-finding").addEventListener("click", () => {
  if (settingsForm.reportValidity())
    act("launch", {...readForm(), revise: true, replan_finding: get("finding-history").value},
      "Planning session opened from the selected finding.");
});
get("review-now").addEventListener("click", () => act("review", {project: state.project}, "Savant review requested."));
get("stop-session").addEventListener("click", () => {
  if (confirm("Close the supervised session and its coding window?"))
    act("stop", {project: state.project}, "Session closed.");
});
get("record-acceptance").addEventListener("click", () => act("acceptance", {
  project: state.project,
  decision: get("acceptance-decision").value,
  reason: get("acceptance-reason").value.trim(),
  override: get("acceptance-override").checked,
}, "Acceptance decision recorded."));
get("request-repair").addEventListener("click", () => act("repair", {
  project: state.project,
  operation: "request",
  finding: get("repair-finding").value,
}, "Repair brief created."));
get("apply-repair").addEventListener("click", () => act("repair", {
  project: state.project,
  operation: get("repair-action").value,
  id: get("repair-id").value,
  channel: get("repair-action").value === "deliver" ? "manual" : "",
  actor: "owner",
  note: get("repair-note").value.trim(),
}, "Repair request updated."));
get("repair-id").addEventListener("change", () => renderRepairs(state));
get("xray-estimate").addEventListener("click", () => act("xray", {project: state.project, operation: "estimate"}));
get("xray-run").addEventListener("click", () => act("xray", {project: state.project, operation: "run"}));
get("check-register").addEventListener("click", () => act("review", {project: state.project, register: true},
  "Register check queued. Corrections will appear under Amendment proposals."));
get("approve-proposal").addEventListener("click", () => {
  const key = get("proposal-id").value;
  if (key && confirm(`Approve plan revision ${key.slice(0, 12)} exactly as frozen?`))
    act("proposal", {project: state.project, operation: "approve", id: key}, "Plan revision approved.");
});
get("decline-proposal").addEventListener("click", () => act("proposal", {
  project: state.project,
  operation: "decline",
  id: get("proposal-id").value,
  note: get("proposal-note").value.trim(),
}, "Amendment proposal declined."));
get("defer-proposal").addEventListener("click", () => act("proposal", {
  project: state.project,
  operation: "defer",
  id: get("proposal-id").value,
  note: get("proposal-note").value.trim(),
}, "Amendment proposal deferred."));
get("dispute-proposal").addEventListener("click", () => act("proposal", {
  project: state.project,
  operation: "dispute",
  id: get("proposal-id").value,
  note: get("proposal-note").value.trim(),
  counterevidence: get("proposal-note").value.trim(),
}, "Amendment proposal disputed."));
get("proposal-id").addEventListener("change", () => renderProposals(state));
get("archive-id").addEventListener("change", () => renderArchive(state));
get("show-session").addEventListener("click", () => {
  if (state.can_focus) {
    act("focus", {project: state.project}, "Windows Terminal brought forward.");
  } else {
    notice("Your session is open in the terminal where you started it. Switch to that terminal to continue.");
  }
});
const tabs = [...get("tabs").querySelectorAll("button")];
function selectTab(button) {
  tab = button.dataset.tab;
  tabs.forEach(item => {
    item.setAttribute("aria-selected", item === button);
    item.tabIndex = item === button ? 0 : -1;
  });
  get("activity-rows").setAttribute("aria-labelledby", button.id);
  renderActivity(state?.status);
}
tabs.forEach(button => button.addEventListener("click", () => selectTab(button)));
get("tabs").addEventListener("keydown", event => {
  const direction = {ArrowRight: 1, ArrowLeft: -1}[event.key];
  if (!direction) return;
  event.preventDefault();
  const button = tabs[(tabs.indexOf(event.target) + direction + tabs.length) % tabs.length];
  selectTab(button);
  button.focus();
});

async function poll() {
  try {
    if (!working) {
      const next = await api("state");
      if (!working) {
        render(next);
        if (get("message").dataset.kind === "connection") notice("");
      }
    }
  } catch (error) {
    if (error instanceof TypeError) {
      connectionNotice();
    } else {
      notice(error.message, true);
    }
  } finally {
    setTimeout(poll, 1200);
  }
}
poll();
