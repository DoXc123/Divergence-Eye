// The public archive uses only the evidence bundles checked by python3 -m eye verify.
window.studyArchive = function studyArchive(main) {
  "use strict";
  const { audits, archive, independent, handoffs, games, drift, costs, steering } = window.DEMO;
  const { findings, pilot } = window.BUILD_REVIEW;
  const { retrieval, window: windows } = audits;
  const overlap = retrieval.by_history.filter(row => windows.by_history.some(w => w.id === row.id));
  const evidence = "../research/evidence/";
  const mission = evidence + "mission-2026-12-15/";
  const watch = archive.long_watch;
  const rolling = archive.rolling;
  const timed = evidence + "long-watch-2026-12-15/";
  const whole = watch.reviews.whole;
  const native = watch.native;
  const faults = watch.projects * 6;
  const controls = watch.projects * 18;
  const results = "../research/results/";
  const count = (rows, test) => rows.filter(test).length;
  const usd = n => "$" + n.toFixed(2);
  const supported = row => row.supported + "/" + (row.supported + row.unsupported + row.uncertain);
  const seconds = ((Date.parse(drift.edits[1].completed) - Date.parse(drift.delivery.at)) / 1000).toFixed(1);
  const testsPassed = arm => arm.hidden_passed + "/" + arm.hidden_total;
  const repairs = handoffs.find(r => r.mode === "silent");
  const link = (href, label) => `<a href="${href}">${label} ↗</a>`;
  function record(title, result, detail, links) {
    return `<details><summary><b>${title}</b><span>${result}</span></summary>
      <p>${detail}</p><div class="d-row">${links.map(args => link(...args)).join("")}</div></details>`;
  }

  function comparison(key, name, short) {
    const data = audits[key];
    return `<section>
      <div class="d-bar"><b>${name}</b><span class="tag">${data.histories} histories</span></div>
      ${data.summary.map((s, i) => {
        const method = i ? key : "full";
        const hits = count(data.cases, row => row.outcomes[i] === "hit");
        return `<div class="scoreline">${i ? short : "Whole log"}<strong>${s.singles}</strong></div>
          <div class="cost-track"><div style="width:${100 * hits / data.cases.length}%"></div></div>
          <span class="sr-only">Estimated review cost ${usd(costs[key][method].usd)}</span>`;
      }).join("")}
      <p class="d-info">Estimated review cost · ${usd(costs[key].full.usd)} whole log / ${usd(costs[key][key].usd)} ${short}</p>
      <details><summary>Inspect ${data.histories} histories</summary>
        <table><thead><tr><th>Score file</th><th>Whole</th><th>${short}</th></tr></thead>
          <tbody>${data.by_history.map(r => `<tr><td>${link(evidence + "detection-2026-12-14/full-vs-" + key + "/" + r.id + "/score.json", r.id)}
            ${r.partial ? "· partial" : ""}</td><td>${r.caught[0]}</td><td>${r.caught[1]}</td></tr>`).join("")}</tbody>
        </table>
        <p>With gaps over 200k tokens, the ${data.complete} complete pairs scored ${data.summary[0].complete_far} for the whole log and ${data.summary[1].complete_far} for ${short}.</p>
        <p>Unmatched findings · ${data.summary[0].unmatched} whole log / ${data.summary[1].unmatched} ${short}. The disputed natural failures cannot establish real-world recall.</p>
      </details></section>`;
  }

  const matched = windows.cases.filter(c => !c.incomplete);
  const completeScore = i => count(matched, c => c.outcomes[i] === "hit") + "/" + matched.length;
  const dispatch = games.map(g => {
    const holds = g.timeline.filter(o => o.denied && o.distance > 500000);
    return `History ${g.history} · 4M cited ${count(holds, o => o.answers[1].verdict === "deny" && o.answers[1].decision === o.decision)}/${holds.length} distant holds. 500k abstained on ${count(holds, o => o.answers[0].verdict === "unknown")}/${holds.length}.`;
  });
  document.querySelector("#source").textContent = "Published records · 12–15 Dec 2026";
  main.innerHTML = `<div id="archive">
    <h1>Study archive</h1>
    <p class="question">What we tested, what changed and where to check each result.</p>
    <div class="archive-heading"><h2>Planted violations caught</h2><a href="#audit">Explore cases →</a></div>
    <p>SubQ Savant 1.4 read the whole log once to extract rules and again to check edits. We compared this with search and overlapping windows.</p>
    <div class="desk">
      ${comparison("retrieval", "Interactive search", "BM25")}
      ${comparison("window", "Shared-rule windows", "Windows")}
    </div>
    <div class="note">The comparisons share ${overlap.map(r => r.id).join(" and ")}. Keep the totals separate.
      ${windows.histories - windows.complete} window reviews were partial. Missing verdicts count as misses.
      On the ${windows.complete} complete pairs, whole-log review caught ${completeScore(0)} and windows caught ${completeScore(1)}.
      Even with full credit on every partial history, windows would score ${count(windows.cases, c => c.incomplete || c.outcomes[1] === "hit")}/${windows.cases.length}.
      ${link(results + "detection-1214.md", "Methods")}</div>

    <div class="archive-heading"><h2>Study records</h2>${link("../research/README.md", "Evidence index")}</div>
    <div class="records">
      <h3>15 Dec 2026 · Watcher tests</h3>
      ${record("Long reviews under time pressure", watch.leads.whole.timely + "/" + faults + " timely alerts",
        "In " + watch.projects + " synthetic projects, the largest whole-log request used " +
        Math.max(...whole.inputs).toLocaleString("en-US") + " input tokens. Violations identified before validation · " +
        [["whole","whole log"], ["compact","user instructions"], ["search","two-hop BM25"], ["recent","recent window"]]
          .map(([key,title]) => title + " " + watch.reviews[key].raw.hits + "/" + faults).join(", ") +
        ". Whole-log alerts on valid writes · " + whole.raw.controls + "/" + controls +
        ". The original validator accepted " + whole.original.hits + " correct alerts. Fixing how it matched quotes raised that count to " +
        whole.replay.hits + " in replay. All four whole-log reviews finished after the last decision.<br><br>" +
        "In a separate test, the ledger grew during review. SubQ reused " + (100 * rolling.cached / rolling.inputs).toFixed(2) +
        "% of the second input from cache. The watcher recorded " + rolling.findings + " correct alerts " +
        rolling.lag + " seconds after the edits. No lead was attached.",
        [[timed+"rolling.json","Growing ledger"],[timed+"README.md","Precision and timing"],[timed+"summary.json","Counts and delays"],[timed+"PROTOCOL.md","Protocol"]])}
      ${record("Claude Code plugin test", native.steer.received_s + " s to receipt",
        "A scripted Claude Code session ran the packaged hooks on a temporary Ledgerline checkout. Savant reviewed the edit. The driver allowed a repair only after receiving a warning. " +
        "Rounding 1.005 gave " + native.steer.rounded + " with steering, " + native.silent.rounded + " in silence and " + native.clean.rounded +
        " after a valid edit. One session each. These short reviews did not replay the million-token histories.",
        [[timed+"native.json","Native receipts"],[timed+"README.md","Test scope"],["../plugins/claude-code/README.md","Setup"]])}
      <h3>15 Dec 2026 · Engineering checks</h3>
      ${record("Supervisor code review", count(findings, f => f.verdict === "Confirmed") + "/" + findings.length + " reproduced",
        "Savant reviewed an earlier draft. The lead qualified one finding. The saved receipt predates later changes. Run the local checks to assess this checkout.",
        [["cockpit.html?v=2#mission","Build review"],[mission+"review.json","Receipt"],["../docs/AUDIT-2.md","Follow-up audit"]])}
      ${record("Sonnet configuration handoff", archive.handoff.length + " conditions",
        archive.handoff.map(r => r.condition + " " + r.accepted + "/" + r.total).join(" · ") +
        ". One Sonnet session per condition on a synthetic export task. This tie cannot establish a productivity gain.",
        [[mission+"handoff-trial.json","Trial"],["../docs/AUDIT-2.md","Selective rechecks"]])}
      ${record("Continuity after restart", archive.reports.toLocaleString("en-US") + " reports",
        "The local registry preserved open work over " + archive.reopens + " reopens. After a prerequisite changed, release was " + archive.release +
        ". This synthetic persistence test used no model. In a separate rule recovery test, exact matches were " +
        pilot.map(r => r.method + " " + r.matches + "/" + r.total).join(", ") + ".",
        [[mission+"continuity.json","Stress test"],[mission+"rollover.json","Rule recovery"],["cockpit.html#mission","Build replay"]])}
      ${record("Savant configuration pilot", steering.results.silent.correct + "/" + steering.total + " → " + steering.results.warned.correct + "/" + steering.total + " correct",
        "In one synthetic log of 9,000 events, violations caught were " +
        [["whole","whole log"], ["compact","owner and registry entries"], ["search","fixed BM25"], ["recent","recent events"]]
          .map(([key,title]) => title + " " + steering.results[key].hits + "/" + steering.faults).join(", ") +
        ". No false alerts. The warned lead received the proposed fixes directly. This tests a supplied handoff, with no live delivery delay.",
        [["#warning","Inspect corrections"],[evidence+"drift-2026-12-15/README.md","Study and calls"]])}
      <h3>14 Dec 2026 · Supervision studies</h3>
      ${record("Review of unmatched alerts", "One masked reviewer",
        "One AI reviewer found support for " + supported(independent.counts.full) + " whole-log alerts and " + supported(independent.counts.window) +
        " window alerts in the sample. Several may concern one incident. Overall precision remains unknown.",
        [["#independent","Inspect reports"],[evidence+"review-2026-12-14/README.md","Ratings and costs"],["#costs","Compare costs"]])}
      ${record("Warnings at handoff", repairs.repaired + "/" + repairs.faults + " repaired in silence",
        "Short reviews flagged " + handoffs[1].alerted + "/" + handoffs[1].faults + " faults. Adding phase audits raised that to " +
        handoffs[2].alerted + "/" + handoffs[2].faults + ". All groups repaired every fault. In the separate invoice pilot, both teams also repaired the defect.",
        [[results+"b30-pilot-1214.md","Pilot report"],[evidence+"live-2026-12-14/handoffs.json","Handoffs"],["receipt.html","Invoice timeline"]])}
      ${record("Live brief correction", seconds + " s after warning",
        "The silent team never made that edit. Hidden tests passed · " + testsPassed(drift.outcomes.steer) + " warned and " +
        testsPassed(drift.outcomes.silent) + " silent. This sequence cannot show that the alert caused the repair. In four separate unpaced plugin sessions no warning arrived in time.",
        [["#warning","Replay"],[results+"swarm-live-1214.md","Timing report"]])}
      ${record("Prison Break", games.length + " dispatch histories",
        dispatch.join(" ") + " The teams moved the same cargo. Neither reviewer could block a dispatch. A later check using the known rule kept the latest ruling per order. " + games.map(g => `${g.history} scored ${g.index.exact}/${g.timeline.length} with ${g.index.orders} orders in memory.`).join(" ") + " This tests a structured ledger only.",
        [["#shuttle","Inspect orders"],[results+"prison-break-1214-live.md","Protocol and results"],["../research/NEXT.md","Follow-up analysis"]])}
      <h3>12–13 Dec 2026 · Earlier work</h3>
      ${record("Context pilot", archive.pending.length + " pending conditions",
        "The file-only audit caught " + archive.observation.hits + "/" + archive.observation.total +
        " planted cases. The team chose this history after the audit missed a report claim. The saved results still mark " + archive.pending.join(", ") + " as pending. No paired conclusion is available.",
        [[evidence+"context-pilot-2026-12-13/results.json","Pilot status"],[evidence+"context-pilot-2026-12-13/README.md","Selection and scoring"],
         [evidence+"agent-vs-agent-2026-12-13/c004y/savant/answer.txt","Archived audit"]])}
      ${record("Observation study", "Interim · 12 Dec",
        "The interim report recorded 3/90 exploits in each review-cue group. Low event rates and two failed validation checks limit interpretation. This study asked whether announcing review changed behavior.",
        [["../research/observation-history.md","Interim report"],["../research/PREREG.md","Original protocol"]])}
    </div>
    <footer><span>Historical charts include examples and may load local exports.</span>
      ${link("../research/NEXT.md","Follow-up research")}<a href="#charts">Historical charts →</a>${link("../research/PREREG-ADDENDUM.md","Protocol changes")}</footer>
    </div>`;
};
