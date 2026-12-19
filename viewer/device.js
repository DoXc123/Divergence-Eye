"use strict";

const byId = id => document.getElementById(id);
let token = "", claim = "", timer, busy = false, previous, alerts = false;
let lastRender = "";

function message(value) {
  byId("feedback").textContent = value;
}

function end(text) {
  clearTimeout(timer);
  token = claim = "";
  byId("pending").hidden = true;
  byId("phrase").textContent = byId("code").value = "";
  byId("connection").textContent = "";
  delete byId("connection").dataset.ready;
  delete byId("feedback").dataset.offline;
  previous = null;
  lastRender = "";
  alerts = false;
  byId("pair").hidden = false;
  byId("session").hidden = byId("leave").hidden = true;
  byId("alerts").textContent = "Enable device alerts";
  byId("attention").textContent = "";
  byId("alert-info").textContent = "Keep this tab and your tunnel open. Suspended tabs may miss alerts.";
  for (const id of ["name", "health", "access", "findings", "repairs", "checks", "changes"]) byId(id).replaceChildren();
  message(text);
  window.scrollTo(0, 0);
}

async function request(action, data = {}) {
  const response = await fetch("/device/" + action, {
    method:"POST", headers:{"Content-Type":"application/json", "X-Eye-Device": action === "claim" ? claim : token},
    cache:"no-store", credentials:"omit", redirect:"error", body:JSON.stringify(data),
    signal: AbortSignal.timeout(action === "check" ? 120000 : 10000)
  });
  const result = await response.json();
  if (response.status === 403 && token) end("Device access ended. Pair again for a live session.");
  if (!response.ok) throw Object.assign(new Error(result.error), {status:response.status});
  return result;
}

function node(tag, value) {
  const el = document.createElement(tag);
  el.textContent = value;
  return el;
}

function list(id, items, render, empty) {
  byId(id).replaceChildren(...(items.length ? items.map(item => {
    const row = document.createElement("article");
    render(row, item);
    return row;
  }) : [node("p", empty)]));
}

function control(row, label, action, prompt, data) {
  const button = node("button", label);
  button.onclick = () => {
    if (!busy && confirm(prompt)) perform(action, data);
  };
  row.append(button);
}

function signalChange(state) {
  const now = new Map([
    ...state.findings.map(f => ["finding:" + f.id, f.evidence]),
    ...state.repairs.map(r => ["repair:" + r.id, r.verified ? "verified" : r.passed === false ? "failed" : r.state]),
    ...state.milestones.map(m => ["check:" + m.id, m.status]),
    ["health", state.health]
  ]);
  if (previous) {
    const changed = [...now].filter(([key, value]) => previous.get(key) !== value);
    if (previous.size !== now.size || changed.length) {
      byId("attention").textContent = "Findings, repairs or checks changed. Review the current session.";
    }
    const attention = changed.some(([key, value]) => key.startsWith("finding:") || value === "failed"
      || (key.startsWith("repair:") && value === "verified"));
    if (alerts && attention) notify("Session needs attention").catch(() => {
      byId("alert-info").textContent = "System alerts unavailable. Updates still appear in this tab.";
    });
  }
  previous = now;
}

function render(state) {
  const canAct = state.access.mode === "control" && state.health === "Watching";
  const confirmed = {confirmed:true, candidate:state.candidate, revision:state.revision};
  byId("pair").hidden = true;
  byId("session").hidden = byId("leave").hidden = document.hidden;
  byId("name").textContent = state.project;
  byId("access").textContent = (state.access.mode === "control" ? "Controls enabled" : "View only")
    + " · " + Math.ceil(state.access.seconds / 60) + " min remaining";
  byId("health").textContent = state.health + " · " + new Date(state.updated).toLocaleTimeString();
  signalChange(state);
  // Preserve focus and scrolling across idle polls.
  const key = JSON.stringify({...state, updated:null, access:state.access.mode});
  if (key === lastRender) return;
  lastRender = key;
  byId("count").textContent = state.count > state.findings.length
    ? "Latest 20 of " + state.count + " active findings" : "Active findings · " + state.count;
  list("findings", state.findings, (row, f) => {
    row.append(node("small", f.rule), node("h2", f.path), node("p", f.message));
    const requested = state.repairs.some(r => r.finding === f.id && r.evidence === f.evidence && !r.stale);
    if (canAct && !requested) {
      const delivery = state.steering ? "A compatible client can pick it up at its next eligible hook."
        : "Automatic delivery is off. The request will wait in the desktop cockpit.";
      row.append(node("p", delivery));
      control(row, "Request repair", "repair", "Request a correction for " + f.path + " under the approved rule?",
        {...confirmed, id:f.id, evidence:f.evidence});
    }
  }, "No active findings in the latest snapshot.");
  list("repairs", state.repairs, (row, r) => {
    row.append(node("h2", r.path), node("small", r.id + " · " + r.state));
    const status = r.state === "requested" && !r.can_check && !r.stale
      ? "Waiting for delivery or a change to the flagged file."
      : r.verified ? "Fresh checks passed. The original finding no longer matches these files."
      : r.passed === true ? "A check passed. Verification is still outstanding."
      : r.passed === false ? "The latest check failed." : "No repair check recorded.";
    row.append(node("p", status));
    if (!r.verified && r.reasons.length) row.append(node("p", r.reasons.join(". ")));
    if (canAct && r.can_check) control(row, "Run approved checks", "check",
      "Run this repair’s approved project checks on the development computer?", {...confirmed, id:r.id});
  }, "No device requests for this run.");
  list("checks", state.milestones, (row, m) => row.append(node("b", m.title), node("p", m.status)),
    "No milestones reported.");
  list("changes", state.changes, (row, c) => row.append(node("b", c.path), node("p", c.summary)),
    "No changes recorded.");
  byId("stop").hidden = !canAct;
}

async function perform(action, data) {
  if (busy) return;
  busy = true;
  clearTimeout(timer);
  byId("connect").disabled = byId("probe").disabled = byId("compare").disabled = true;
  if (action !== "state") byId("session").inert = true;
  byId("leave").disabled = true;
  try {
    if (action === "probe") {
      const {ready, invited} = await request("probe");
      byId("connection").dataset.ready = String(ready);
      byId("connection").textContent = ready
        ? "Connection ready." + (invited ? " Choose Compare phrases below." : "")
        : "Tunnel connected. Start or resume a healthy session on the desktop.";
      return message("");
    }
    if (action === "compare") {
      const result = await request(action);
      claim = result.claim;
      byId("phrase").textContent = result.phrase;
      byId("pair").hidden = true;
      byId("pending").hidden = false;
      return message("");
    }
    if (action === "pair" || action === "claim") {
      const result = await request(action, data);
      if (result.pending) return message("");
      token = result.token;
      byId("pair").hidden = true;
      claim = "";
      byId("pending").hidden = true;
      byId("phrase").textContent = "";
      byId("code").value = "";
      message("");
    } else if (action !== "state") {
      message("Waiting for the development computer…");
      const result = await request(action, data);
      if (action === "disconnect") return end("Disconnected. Device access revoked.");
      if (action === "stop") return end("Interrupt sent. Check the development computer to confirm exit.");
      message(result.id + " · " + result.state);
    }
    const state = await request("state");
    if (byId("feedback").dataset.offline) message("");
    delete byId("feedback").dataset.offline;
    render(state);
  } catch (error) {
    if (token && error.status === 409 && ["check", "repair", "stop"].includes(action)) {
      return message(error.message);
    }
    if (action === "stop" && token) return end("Connection closed. Confirm session status on the development computer.");
    if (claim && error.status === 403) return end("Request rejected, expired or revoked. Start again on the desktop.");
    if (!token && error.status === 403 && action !== "probe") {
      if (action === "compare") return message("Choose Compare phrases on the desktop first. Revoke any earlier request.");
      if (action === "pair") return message("Code incorrect, expired or already used. Check the connection or create a fresh code.");
      return;
    }
    if (token) {
      byId("feedback").dataset.offline = "1";
      byId("health").textContent = "Update unavailable · Last known state";
      message("Unable to confirm the update. Retrying status only.");
    } else if (claim) {
      message("Connection lost. Restore the tunnel. Checking approval again…");
    } else {
      byId("connection").dataset.ready = "false";
      byId("connection").textContent = error.status
        ? "Cockpit reached. Check the running session on the desktop."
        : "Cannot reach the cockpit. Check the SSH tunnel, port and desktop launcher.";
      message(action === "probe" ? "" : "Pairing unconfirmed. Revoke any pending access before trying again.");
    }
  } finally {
    busy = false;
    byId("session").inert = !!byId("feedback").dataset.offline;
    byId("connect").disabled = byId("probe").disabled = byId("compare").disabled = byId("leave").disabled = false;
    if (claim) timer = setTimeout(() => perform("claim"), 1200);
    if (token) timer = setTimeout(() => perform("state"), 4000);
  }
}

async function notify(text) {
  const session = token;
  const options = {body:text, tag:"eye-private"};
  try {
    const worker = await navigator.serviceWorker.register("/device/notify.js");
    if (worker.active?.state !== "activated") await new Promise((resolve, reject) => {
      const installing = worker.installing || worker.waiting || worker.active;
      const timeout = setTimeout(reject, 5000);
      function ready() {
        if (worker.active?.state === "activated") {
          clearTimeout(timeout);
          resolve();
        }
      }
      installing?.addEventListener("statechange", ready);
      ready();
    });
    if (session === token && alerts) await worker.showNotification("Divergence-Eye", options);
  } catch {
    // Desktop browsers may support tab notifications without a service worker.
    if (session === token && alerts) {
      const notice = new Notification("Divergence-Eye", options);
      notice.onclick = () => window.focus();
    }
  }
}

byId("alerts").onclick = async () => {
  const session = token;
  const button = byId("alerts");
  if (alerts) {
    alerts = false;
    button.textContent = "Enable device alerts";
    return;
  }
  button.disabled = true;
  try {
    if (await Notification.requestPermission() !== "granted") throw new Error();
    if (!session || session !== token) return;
    alerts = true;
    await notify("Session alerts are on while this tab is connected.");
    if (session === token) button.textContent = "Disable device alerts";
  } catch {
    if (session !== token) return;
    alerts = false;
    byId("alert-info").textContent = "Notifications unavailable. Watch this tab for updates.";
  } finally {
    button.disabled = false;
  }
};
byId("pair").onsubmit = event => {
  event.preventDefault();
  const code = byId("code").value.replace(/\s/g, "");
  if (!/^\d{12}$/.test(code)) return message("Enter all 12 digits.");
  perform("pair", {code});
};
byId("leave").onclick = () => perform("disconnect");
byId("stop").onclick = () => {
  if (confirm("Interrupt this supervised session on the development computer? Unsaved work may be lost.")) {
    perform("stop", {confirmed:true});
  }
};
document.addEventListener("visibilitychange", () => {
  if (!token) return;
  // A notification can outlive a pairing. Recheck access before revealing a background tab.
  if (document.hidden) {
    byId("session").hidden = byId("leave").hidden = true;
  } else {
    perform("state");
  }
});

byId("probe").onclick = () => perform("probe");
byId("compare").onclick = () => perform("compare");
perform("probe");
