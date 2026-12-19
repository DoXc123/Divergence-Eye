// Shared by the public replay and private, local HTML snapshots.
window.handoffView = function (scene, data) {
  "use strict";
  data = data || window.HANDOFF;
  const add = (parent, tag, text, style) => {
    const node = document.createElement(tag);
    if (style) node.className = style;
    node.textContent = text;
    parent.append(node);
    return node;
  };
  const top = add(scene, "div", "", "d-bar");
  add(top, "span", data.provenance);
  add(top, "span", "Review · " + data.status.replaceAll("_", " "),
      "tag " + (data.status === "complete" ? "ok" : "warn"));
  add(scene, "p", "Captured through #" + data.through + "  ·  Review checkpoint " +
      (data.reviewed ? "#" + data.reviewed : "unavailable") + "  ·  Candidate " +
      data.candidate.slice(0, 12), "d-info");
  // Receipts describe a checked task snapshot, even when many edits touched the same path.
  const checks = add(scene, "section", "", "check-summary");
  add(checks, "h2", "Independent checks");
  if (!data.receipts.length) {
    add(checks, "p", "No checks linked. Run your project checks on the current files before merging.");
  }
  const targets = new Map();
  const receipts = [...data.receipts].sort((a, b) => Number(a.status === "verified") - Number(b.status === "verified"));
  for (const receipt of receipts) {
    const row = add(checks, "div", "", "check-row");
    const verified = receipt.status === "verified";
    add(row, "b", receipt.status, "tag " + (verified ? "ok" : "warn"));
    const info = add(row, "div", "");
    add(info, "b", receipt.task);
    add(info, "p", verified ? "Passed on the saved files. Recheck after changes." :
        receipt.status === "failed" ? "Inspect the edit and rerun the failing check." :
        "Check the current files again before merging.");
    if (receipt.checks.length) add(info, "code", receipt.checks.join(", "), "d-info");
    const changes = add(row, "div", "", "d-row");
    const paths = new Set(receipt.paths);
    // Link each file once, to its last captured edit. This does not attribute a test failure to that edit.
    const latest = new Map();
    for (const edit of data.edits) if (paths.has(edit.path)) latest.set(edit.path, edit);
    for (const edit of latest.values()) {
      const button = add(changes, "button", edit.path);
      button.title = "Jump to the latest edit";
      button.onclick = () => {
        const target = targets.get(edit);
        target.focus({preventScroll: true});
        target.scrollIntoView({block: "center"});
      };
    }
  }
  const desk = add(scene, "div", "", "desk handoffs");
  const rules = add(desk, "section", "");
  add(rules, "div", "Instruction history", "d-bar");
  for (const {seq, text, rule} of data.prompts) {
    const box = add(rules, "div", "", "guard");
    const label = !rule ? "Unregistered" : rule.kind === "exception" ? "Scoped exception" :
                  rule.supersedes.length ? "Amendment" : "Instruction";
    add(box, "div", "#" + seq + " · " + label + (rule ? " · " + rule.id : ""), "d-label");
    add(box, "p", text, "instruction");
    if (rule) add(box, "div", "Scope " + rule.scope.join(", ") +
      (rule.supersedes.length ? " · Replaces " + rule.supersedes.join(", ") : ""), "d-info");
  }
  if (!data.prompts.length) add(rules, "p", "No parent instruction captured.");
  const list = add(desk, "section", "");
  add(list, "div", "Captured changes and checks", "d-bar");
  if (!data.edits.length) add(list, "p", "No supported file edit captured.");
  for (const edit of data.edits) {
    const box = add(list, "article", "", "guard");
    targets.set(edit, box);
    box.tabIndex = -1;
    add(box, "b", "#" + edit.seq + " · " + (edit.path || "Unknown path"));
    add(box, "span", edit.state, "tag");
    add(box, "pre", JSON.stringify(edit.input, null, 2), "snippet");
    const details = add(box, "details", "");
    add(details, "summary", "Tool response · " + edit.agent);
    add(details, "pre", JSON.stringify(edit.response ?? null, null, 2), "snippet");
    const applied = [...edit.active, ...edit.exceptions];
    add(box, "p", applied.length ? "Governing evidence · " + applied.join(" + ") :
        "No registered instruction applies.", "d-info");
    if (edit.conflicts.length) add(box, "p", "Conflicting rules · " + edit.conflicts.join(", "));
    for (const finding of edit.findings) {
      add(box, "p", "Review #" + finding.related_seq + " · " + finding.why);
      add(box, "div", "Disposition · " + (data.status === "complete" ? finding.status : data.status), "d-info");
    }
    const linked = receipts.filter(r => r.paths.includes(edit.path));
    if (!linked.length) add(box, "p", "No independent check receipt linked.", "d-info");
    for (const receipt of linked) {
      add(box, "div", "Independent check · " + receipt.status, "tag " + (receipt.status === "verified" ? "ok" : "warn"));
      add(box, "p", receipt.reason, "d-info");
      if (receipt.seq) add(box, "div", "Mission receipt #" + receipt.seq + " · " + receipt.fingerprint.slice(0, 12), "d-info");
    }
  }
  add(scene, "p", "Review completion alone cannot verify a change. Recheck the current files before merging.", "note");
};
if (document.getElementById("snapshot")) {
  window.handoffView(document.getElementById("scene"), JSON.parse(document.getElementById("snapshot").textContent));
}
