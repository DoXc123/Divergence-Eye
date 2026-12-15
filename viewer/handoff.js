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
    const receipt = data.receipts.find(r => r.paths.includes(edit.path));
    if (receipt) {
      add(box, "div", "Independent check · " + receipt.status, "tag " + (receipt.status === "verified" ? "ok" : "warn"));
      add(box, "p", receipt.reason, "d-info");
      if (receipt.seq) add(box, "div", "Mission receipt #" + receipt.seq + " · " + receipt.fingerprint.slice(0, 12), "d-info");
    } else add(box, "p", "No independent check receipt linked.", "d-info");
  }
  add(scene, "p", "Review completion alone cannot verify a change. Recheck the current files before merging.", "note");
};
if (document.getElementById("snapshot")) {
  window.handoffView(document.getElementById("scene"), JSON.parse(document.getElementById("snapshot").textContent));
}
