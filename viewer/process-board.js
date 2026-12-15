"use strict";

const get = id => document.getElementById(id);
const token = location.hash.slice(1);
const workspaceForm = get("workspace-form");
const settingsForm = get("settings-form");
let state = null;
let working = false;
let tab = "findings";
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

function notice(text, error = false) {
  const message = get("message");
  message.dataset.kind = error ? "error" : "notice";
  message.textContent = text;
  message.hidden = !text;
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
  const lines = id => get(id).value.split("\n").map(line => line.trim()).filter(Boolean);
  return {
    project: state.project,
    client: get("client").value,
    planning_client: get("planning-client").value,
    model: get("model").value,
    measure: get("measure").checked,
    auto_check: get("auto-check").checked,
    remote: get("remote").checked,
    review_history: get("remote").checked && get("review-history").checked,
    steer: get("steer").checked && get("remote").checked && get("client").value === "claude-code",
    protect: lines("protect"),
    share: lines("share"),
    allowance: get("allowance").value.trim(),
  };
}

function fillForm(config) {
  get("client").value = config.client || "codex";
  get("planning-client").value = config.planning_client || "subq";
  get("model").value = config.model || "";
  for (const [id, key] of [["measure", "measure"], ["auto-check", "auto_check"], ["remote", "remote"],
    ["review-history", "review_history"], ["steer", "steer"]]) {
    get(id).checked = Boolean(config[key]);
  }
  get("share").value = (config.share || []).join("\n");
  get("protect").value = (config.protect || []).join("\n");
}

function renderControls() {
  if (!state?.project) return;
  const elsewhere = state.active && state.active !== state.project;
  const preparing = state.active === state.project && !state.live;
  const legacy = state.live && !state.status.settings;
  const applying = state.live && state.applied && state.applied !== state.status.settings?.applied;
  get("open-workspace").disabled = Boolean(state.starting || working);
  get("launch-settings").disabled = Boolean(state.live || preparing || state.starting || working);
  get("live-settings").disabled = Boolean(legacy || preparing || state.starting || working);
  get("review-settings").hidden = !get("remote").checked;
  get("steer-label").hidden = get("client").value !== "claude-code";
  get("steer").disabled = state.live;
  get("primary").textContent = state.live ? "Apply live settings" : "Open terminal";
  get("primary").disabled = Boolean(working || applying || elsewhere || preparing || state.starting);
  get("manual").hidden = state.live;
  get("manual").disabled = Boolean(working || state.starting || state.active);
  const launchError = get("launch-error");
  launchError.textContent = state.launch_error || "";
  launchError.hidden = !state.launch_error;
  get("review-now").hidden = !(state.live && state.status.remote);
  get("review-now").disabled = working;
  get("approve-allowance").hidden = !state.plan;
  get("approve-allowance").disabled = working;
  get("approve-allowance").textContent = legacy || preparing ? "Approve for next launch" : "Approve";
  get("allowance").disabled = working;
  const hint = get("session-hint");
  if (elsewhere) hint.textContent = `An active session is using ${state.active}.`;
  else if (preparing) hint.textContent = "Continue setup and approve the plan in the terminal.";
  else if (state.starting) hint.textContent = "Opening the terminal…";
  else if (legacy) hint.textContent = "Measurements apply now. Reopen this session from the cockpit for live review and check settings.";
  else if (applying) hint.textContent = "Waiting for the supervisor to apply settings.";
  else if (state.live) hint.textContent = "Keep working in your terminal. Exit the coding client to end the session.";
  else hint.textContent = "The interview and coding client open in your terminal.";
  const allowance = state.plan;
  const pending = state.pending_allowance;
  get("allowance-status").textContent = pending
    ? `USD $${dollars(pending.micros)} approved for the next launch. Current allowance is $${dollars(allowance?.limit || 0)}.`
    : allowance
    ? `$${dollars(allowance.remaining)} available of $${dollars(allowance.limit)} on plan v${allowance.version}.`
    : "The first plan approval includes this amount.";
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
    const badge = node("span", status, "row-state");
    badge.dataset.state = status.toLowerCase();
    head.append(badge);
  }
  return head;
}

function renderPlan(monitor, plan) {
  get("plan").textContent = plan ? `v${plan.version} · ${plan.revision.slice(0, 10)}` : "Awaiting approval";
  const vision = get("vision");
  vision.hidden = !monitor?.vision;
  vision.textContent = monitor?.vision || "";
  const items = monitor?.milestones || [];
  const key = JSON.stringify(items);
  if (key === lastMilestones) return;
  lastMilestones = key;
  const parent = get("milestones");
  const opened = new Set([...parent.querySelectorAll("details[open]")].map(el => el.dataset.milestone));
  const rows = items.map(item => {
    const details = node("details", "", "milestone");
    details.dataset.milestone = item.id;
    details.open = opened.has(item.id);
    const summary = node("summary");
    summary.append(heading(item.title, item.status));
    details.append(summary, node("p", item.goal, "row-detail"), node("p", item.reason, "row-detail"));
    if (item.receipt) {
      const inputs = item.receipt.inputs.join(", ");
      details.append(node("p", `Receipt #${item.receipt.seq} · ${item.receipt.passed ? "Passed" : "Check open"} · ${inputs}`, "row-detail"));
    }
    return details;
  });
  parent.replaceChildren(...(rows.length ? rows : [node("p", "Milestones appear after the supervisor publishes the approved plan.", "empty")]));
}

function entries(monitor) {
  if (tab === "findings") return (monitor.findings || []).map(item => [
    item.rule + " · " + item.path, item.status,
    [item.message, item.history?.map(cite => `Hook ${cite.id.slice(1)} “${cite.quote}”`).join(" · "),
      item.receipt?.through ? `Candidate ${item.receipt.candidate.slice(0, 10)} · captured through hook ${item.receipt.through}` : ""]
      .filter(Boolean).join(" · "),
    item.quote
  ]);
  if (tab === "changes") return (monitor.changes || []).map(item => [item.path, item.summary,
    item.events.length ? `Hooks ${item.events.map(event => event.id).join(", ")}` : "Repository observation"]);
  if (tab === "jobs") return [...(monitor.jobs || [])].reverse().map(item => [item.kind + " · " + item.reason, item.state,
    item.result?.checks?.map(check => `${check.milestone} · ${check.reason}`).join("\n") || item.detail]);
  if (tab === "handoffs") return [...(monitor.handoffs || [])].reverse().map(item => {
    const review = monitor.jobs?.find(job => job.id === item.review);
    const check = monitor.jobs?.find(job => job.id === item.verification);
    const parts = [`${Object.keys(item.paths).length} changed files`, `plan ${item.revision.slice(0, 10)}`];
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
    return [`${item.event} · hook ${item.hook}`, "Captured", parts.join(" · ")];
  });
  return Object.entries(monitor.coverage || {}).map(([path, item]) => [path, item.outcome, item.reason]);
}

function renderActivity(monitor) {
  get("capture").textContent = monitor?.capture || "Waiting for a supervised session";
  get("review").textContent = monitor?.settings?.error || monitor?.review || "";
  get("updated").textContent = monitor?.updated ? new Date(monitor.updated).toLocaleTimeString() : "";
  const items = entries(monitor || {});
  const key = JSON.stringify([tab, items]);
  if (key === lastActivity) return;
  lastActivity = key;
  const empty = tab === "coverage" ? "No changed files to review." : `No ${tab} recorded.`;
  get("activity-rows").replaceChildren(...(items.length ? items.map(item => row(...item)) : [node("p", empty, "empty")]));
}

function render(next) {
  if (loadSettings || state?.project !== next.project) {
    get("workspace-path").value = next.project || "";
    fillForm(next.preferences || {});
    allowanceRevision = null;
    loadSettings = false;
    get("manual-command").hidden = true;
  }
  if (next.active) get("manual-command").hidden = true;
  const revision = JSON.stringify([next.plan?.revision, next.pending_allowance?.micros]);
  if (allowanceRevision !== revision) {
    get("allowance").value = String((next.pending_allowance?.micros ?? next.plan?.limit ?? 0) / 1e6);
    allowanceRevision = revision;
  }
  state = next;
  get("board").hidden = !next.project;
  get("project-path").textContent = next.project || "Select a Git workspace or an empty folder.";
  const health = get("health");
  const preparing = next.starting || (next.active && next.active === next.project && !next.live);
  health.dataset.state = next.live ? "live" : preparing ? "starting" : "idle";
  health.textContent = next.live ? next.status.health : preparing ? "Starting session" : next.status?.health || "Idle";
  renderControls();
  renderPlan(next.status, next.plan);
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
    render(next);
    if (next.launch_command) {
      get("manual-command").hidden = false;
      get("command").value = next.launch_command;
      get("command").select();
    } else if (endpoint === "allowance" && next.pending_allowance) notice("Allowance queued for the next cockpit launch. The current session is still running.");
    else if (feedback) notice(feedback);
  } catch (error) {
    notice(error.message, true);
  } finally {
    working = false;
    renderControls();
  }
}

workspaceForm.addEventListener("submit", event => {
  event.preventDefault();
  act("project", {project: get("workspace-path").value});
});
settingsForm.addEventListener("submit", event => {
  event.preventDefault();
  get("manual-command").hidden = true;
  act(state.live ? "settings" : "launch", readForm(), state.live
    ? (state.status.settings ? "Settings sent to the supervisor." : "Measurements updated.")
    : "");
});
settingsForm.addEventListener("change", renderControls);
settingsForm.addEventListener("input", event => {
  if (event.target !== get("command")) get("manual-command").hidden = true;
});
get("manual").addEventListener("click", () => act("command", readForm()));
get("approve-allowance").addEventListener("click", () => {
  act("allowance", {project: state.project, revision: state.plan.revision, allowance: get("allowance").value.trim()},
    "Review allowance approved for this project.");
});
get("review-now").addEventListener("click", () => act("review", {project: state.project}, "Savant review requested."));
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
      if (!working) render(next);
    }
  } catch (error) {
    get("health").textContent = "Disconnected";
    get("health").dataset.state = "idle";
    notice(error.message, true);
  } finally {
    setTimeout(poll, 1200);
  }
}
poll();
