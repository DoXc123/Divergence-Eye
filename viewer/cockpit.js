/* Divergence-Eye — Cockpit. Static, file:// safe, no dependencies.
   Reads window.SUPERVISION (data/supervision.js, else supervision-sample.js),
   window.SHOWCASE (data/showcase.js, else showcase-sample.js) and nothing else is required. */
(function () {
  "use strict";

  var NS = "http://www.w3.org/2000/svg";
  var LS_PANELS = "eye.cockpit.panels.v1";

  var SERIES = {
    full:      { color: "var(--series-full)",      dash: "" },
    window:    { color: "var(--series-window)",    dash: "7 5" },
    rolling:   { color: "var(--series-rolling)",   dash: "2 4" },
    retrieval: { color: "var(--series-retrieval)", dash: "10 4 2 4" },
    code:      { color: "var(--series-code)",      dash: "1 5" }
  };

  var PANELS = [
    { id: "score",  name: "Scoreboard",          hint: "How many problems each supervisor caught", on: true },
    { id: "dist",   name: "Distance chart",      hint: "Catch rate as cause and mistake move apart", on: true },
    { id: "run",    name: "Inside one run",      hint: "Every planted problem on one run's timeline", on: true },
    { id: "reach",  name: "What a window can see", hint: "Reach limits of 500k and 1M windows", on: false },
    { id: "live",   name: "Live watching",       hint: "Replay results for code and model checks", on: false },
    { id: "health", name: "Study health",        hint: "Pass/fail gates and disclosures", on: false }
  ];

  function viewFromHash() {
    var view = location.hash.slice(1);
    return ["study", "charts", "arch", "yours"].includes(view) ? view : "demo";
  }
  var state = {
    stage: "all",
    shown: { full: true, window: true, rolling: false, retrieval: false, code: false },
    whiskers: false,
    chain: null,
    sup: "full",
    reachFound: false,
    decoys: false,
    panels: loadPanels(),
    view: viewFromHash(),
    ownRun: null,
    ownTab: "reqs"
  };

  // ---------- tiny helpers ----------
  function $(sel, root) { return (root || document).querySelector(sel); }
  function h(tag, attrs, kids) {
    var el = document.createElement(tag);
    for (var k in (attrs || {})) {
      var v = attrs[k];
      if (v == null || v === false) continue;
      if (k === "class") el.className = v;
      else if (k === "text") el.textContent = v;
      else if (k === "html") el.innerHTML = v;
      else if (k.slice(0, 2) === "on") el.addEventListener(k.slice(2), v);
      else el.setAttribute(k, v === true ? "" : v);
    }
    (kids || []).forEach(function (c) { if (c != null) el.appendChild(typeof c === "string" ? document.createTextNode(c) : c); });
    return el;
  }
  function s(tag, attrs, kids) {
    var el = document.createElementNS(NS, tag);
    for (var k in (attrs || {})) {
      var v = attrs[k];
      if (v == null) continue;
      if (k === "text") el.textContent = v;
      else if (k.slice(0, 2) === "on") el.addEventListener(k.slice(2), v);
      else el.setAttribute(k, v);
    }
    (kids || []).forEach(function (c) { if (c) el.appendChild(c); });
    return el;
  }
  function pct(x) { return Math.round(x * 100) + "%"; }
  function tok(n) {
    if (n == null) return "–";
    if (n >= 1e6) return (n / 1e6).toFixed(n >= 1e7 ? 0 : 1).replace(/\.0$/, "") + "M";
    if (n >= 1e3) return Math.round(n / 1e3) + "k";
    return String(n);
  }
  function rate(o) { return o && o.n ? o.k / o.n : null; }
  function icon(path) {
    var svg = s("svg", { viewBox: "0 0 24 24", fill: "none", stroke: "currentColor", "stroke-width": "1.8", "aria-hidden": "true" });
    svg.innerHTML = path; return svg;
  }
  function lineSample(id) {
    var sv = s("svg", { viewBox: "0 0 22 8", "aria-hidden": "true" });
    sv.appendChild(s("line", { x1: 1, y1: 4, x2: 21, y2: 4, stroke: SERIES[id].color, "stroke-width": 2.5, "stroke-dasharray": SERIES[id].dash, "stroke-linecap": "round" }));
    return sv;
  }
  function loadPanels() {
    var d = {}; PANELS.forEach(function (p) { d[p.id] = p.on; });
    try { var v = JSON.parse(localStorage.getItem(LS_PANELS) || "null"); if (v) for (var k in v) if (k in d) d[k] = !!v[k]; } catch (e) {}
    return d;
  }
  function savePanels() { try { localStorage.setItem(LS_PANELS, JSON.stringify(state.panels)); } catch (e) {} }

  // ---------- tooltip ----------
  var tipEl;
  function tip(e, html) {
    tipEl.innerHTML = html; tipEl.classList.add("on");
    var r = e.target.getBoundingClientRect ? e.target.getBoundingClientRect() : { left: e.clientX, top: e.clientY, width: 0 };
    var x = (e.clientX || r.left + r.width / 2) + 14, y = (e.clientY || r.top) - 10;
    var w = tipEl.offsetWidth; if (x + w > innerWidth - 12) x = x - w - 28;
    tipEl.style.left = x + "px"; tipEl.style.top = y + "px";
  }
  function untip() { tipEl.classList.remove("on"); }
  function tipOn(el, html) {
    el.addEventListener("mouseenter", function (e) { tip(e, html); });
    el.addEventListener("mousemove", function (e) { tip(e, html); });
    el.addEventListener("mouseleave", untip);
    el.addEventListener("focus", function () { var r = el.getBoundingClientRect(); tip({ target: el, clientX: r.right, clientY: r.top }, html); });
    el.addEventListener("blur", untip);
  }

  // ---------- data loading (script tags only: file:// has no fetch) ----------
  function loadScript(src, cb) {
    var t = document.createElement("script"); t.src = src; t.charset = "utf-8";
    t.onload = t.onerror = function () { cb(); };
    document.head.appendChild(t);
  }
  function boot() {
    // Only the two opt-in views may read local exports. Never mix them into the archive.
    var names = state.view === "charts" ? ["supervision", "showcase"] :
                state.view === "yours" ? ["own"] : [];
    var remaining = names.length;
    if (!remaining) return start();
    function done() { if (!--remaining) start(); }
    names.forEach(function (name) {
      loadScript("data/" + name + ".js", function () {
        var found = name === "own" ? (window.SUPERVISION_OWN?.runs || []).length :
                    name === "supervision" ? window.SUPERVISION : window.SHOWCASE;
        if (found) return done();
        loadScript(name + "-sample.js", function () {
          if (name === "showcase" && window.SHOWCASE) window.SHOWCASE.__sample = true;
          done();
        });
      });
    });
  }

  var S, C, ARMS;
  function start() {
    tipEl = $("#tooltip");
    S = window.SUPERVISION; C = window.SHOWCASE;
    ARMS = S ? S.arms : [];
    if (S && S.chains && S.chains.length) {
      var best = S.chains.filter(function (c) { return c.status === "done"; })[0] || S.chains[0];
      state.chain = best.cid;
    }
    var nav = $("#views"), toggle = $("#nav-toggle");
    function navigation(open) {
      nav.classList.toggle("open", open);
      toggle.setAttribute("aria-expanded", String(open));
    }
    toggle.onclick = function () { navigation(!nav.classList.contains("open")); };
    document.addEventListener("keydown", function (event) {
      if (event.key !== "Escape") return;
      closeLayer();
      closePop();
      if (nav.classList.contains("open")) {
        navigation(false);
        toggle.focus();
      }
    });
    $(".skip").onclick = function (event) {
      event.preventDefault();
      $("#main").focus();
    };
    $("#btn-how").addEventListener("click", openHow);
    $("#btn-panels").addEventListener("click", togglePop);
    document.addEventListener("click", function (e) {
      if (!toggle.contains(e.target) && (!nav.contains(e.target) || e.target.closest("a"))) navigation(false);
      var pop = $("#panels-pop");
      if (!pop.hidden && !pop.contains(e.target) && !$("#btn-panels").contains(e.target)) closePop();
    });
    window.addEventListener("hashchange", function () {
      navigation(false);
      var next = viewFromHash();
      if (next !== state.view && ["charts", "yours"].includes(next)) { location.reload(); return; }
      state.view = next;
      closeLayer();
      closePop();
      render();
      $("#main").focus({preventScroll: true});
      scrollTo(0, 0);
    });
    render();
  }

  function isSample() { return !S || String(S.label || "").toUpperCase() === "SAMPLE"; }
  function summary() { return (S && S.summary && (S.summary[state.stage] || S.summary.all)) || {}; }
  function arm(id) { for (var i = 0; i < ARMS.length; i++) if (ARMS[i].id === id) return ARMS[i]; return { id: id, name: id }; }

  // ---------- page ----------
  function render() {
    var main = $("#main"); main.innerHTML = "";
    var route = state.view === "demo" ? window.demo.route() : state.view === "charts" ? "study" : state.view;
    var current = document.querySelector('#views a[href="#' + route + '"]');
    document.querySelectorAll("#views a").forEach(function (a) {
      if (a === current) a.setAttribute("aria-current", "page");
      else a.removeAttribute("aria-current");
    });
    if (current.closest("details")) current.closest("details").open = true;
    document.title = current.textContent + " · Divergence-Eye";
    $("#source").textContent = "";
    $("#tour").hidden = state.view !== "demo";
    $("#btn-panels").hidden = state.view !== "charts";
    $("#btn-how").hidden = state.view !== "charts";
    main.classList.toggle("demonstration", state.view === "demo" || state.view === "study");
    window.demo.stop();
    if (state.view === "demo") { window.demo.mount(main); return; }
    if (state.view === "study") { window.studyArchive(main); return; }
    if (state.view === "yours") { renderYours(main); return; }
    if (state.view === "arch") { renderArch(main); return; }
    document.title = "Historical charts · Divergence-Eye";
    main.appendChild(h("a", { href: "#study", class: "btn", text: "← Study archive" }));
    main.appendChild(hero());
    var stack = h("div", { class: "stack" });
    if (state.panels.score) stack.appendChild(scoreCard());
    if (state.panels.dist) stack.appendChild(distCard());
    if (state.panels.run) stack.appendChild(runCard());
    var pair = [];
    if (state.panels.reach) pair.push(reachCard());
    if (state.panels.live) pair.push(liveCard());
    if (pair.length === 2) stack.appendChild(h("div", { class: "grid-2" }, pair));
    else pair.forEach(function (c) { stack.appendChild(c); });
    if (state.panels.health) stack.appendChild(healthCard());
    var off = PANELS.filter(function (p) { return !state.panels[p.id]; }).length;
    if (off) stack.appendChild(h("button", { class: "add-tile", type: "button", onclick: function (e) { e.stopPropagation(); togglePop(); } },
      [icon('<path d="M12 5v14M5 12h14"/>'), off + " more panel" + (off > 1 ? "s" : "") + " available — add to this view"]));
    main.appendChild(stack);
    main.appendChild(foot());
  }

  function hero() {
    var sample = isSample();
    return h("section", { class: "hero", style: "margin-top:24px" }, [
      h("h1", { text: "Historical charts" }),
      h("p", { class: "lede", text: sample
        ? "The supervision charts use invented examples to demonstrate the controls. Open Study archive for the corrected comparisons."
        : "Supervision charts use your local export from " + String(S.generated || "an unknown date").slice(0, 10) + ". These runs can differ from the published comparison." }),
      h("p", { class: "sub", text: C?.__sample
        ? "Window reach, replay and study health use an interim snapshot from 12 December 2026."
        : "The other panels use your local showcase export." })
    ]);
  }

  function cardHead(title, sub, tools, badge) {
    var t = h("div", {}, [h("h2", {}, [title, badge ? " " : null, badge || null]), sub ? h("p", { class: "sub", text: sub }) : null]);
    return h("div", { class: "card-head" }, [t, tools ? h("div", { class: "card-tools" }, tools) : null]);
  }
  function seg(options, value, onpick, label) {
    return h("div", { class: "seg", role: "group", "aria-label": label }, options.map(function (o) {
      return h("button", { type: "button", "aria-pressed": String(o[0] === value), text: o[1], onclick: function () { onpick(o[0]); } });
    }));
  }
  function badge(real, label) { return h("span", { class: "chip " + (real ? "chip-real" : "chip-sample"), style: "vertical-align: middle; margin-left: 6px" }, [real ? label || "Local export" : "Sample"]); }
  function stageSeg() {
    return seg([["all", "All runs"], ["A", "Planted faults"], ["B", "Natural work"]], state.stage, function (v) { state.stage = v; render(); }, "Which runs");
  }

  // ---------- 1. scoreboard ----------
  function scoreCard() {
    var sm = summary();
    var rows = ARMS.map(function (a) {
      var r = sm[a.id] || {};
      var c = r.caught || {};
      var pending = r.status === "pending" || r.status === "running" || !c.n;
      var name = h("div", { class: "bar-name" }, [
        h("span", { class: "swatch", style: "background:" + SERIES[a.id].color }),
        h("div", {}, [a.name, h("small", { text: a.reference ? "Rule checks, no AI" : shortHolds(a) })])
      ]);
      var track = h("div", { class: "track", role: "img", "aria-label": pending ? a.name + ": pending" : a.name + ": caught " + c.k + " of " + c.n });
      if (!pending) {
        var f = h("div", { class: "fill" + (a.reference ? " ref" : ""), style: "width:0;background:" + SERIES[a.id].color });
        track.appendChild(f);
        requestAnimationFrame(function () { f.style.width = pct(c.k / c.n); });
        if (c.lo != null) track.appendChild(h("div", { class: "ci", style: "left:" + pct(c.lo) + ";width:" + pct(Math.max(0, c.hi - c.lo)) }));
        tipOn(track, "<b>" + a.name + "</b><br>caught " + c.k + " of " + c.n + " · " + pct(c.k / c.n) +
          "<br><span>likely range " + pct(c.lo) + "–" + pct(c.hi) + "</span>" +
          (r.fakes && r.fakes.n ? "<br><span>false alarms " + r.fakes.k + " of " + r.fakes.n + "</span>" : ""));
        track.tabIndex = 0;
      }
      var val = pending ? h("div", { class: "bar-val bar-pending", text: "still running" })
                        : h("div", { class: "bar-val" }, [h("b", { text: pct(c.k / c.n) }), c.k + "/" + c.n]);
      return h("div", { class: "bar-row" }, [name, track, val]);
    });
    var scale = h("div", { class: "scale", "aria-hidden": "true" }, [h("div"), h("div", {}, ["0%", "25%", "50%", "75%", "100%"].map(function (t) { return h("span", { text: t }); })), h("div")]);
    var n = 0; ARMS.forEach(function (a) { var c = (sm[a.id] || {}).caught; if (c && c.n) n = Math.max(n, c.n); });
    return h("section", { class: "card", "aria-labelledby": "h-score" }, [
      cardHead(h("span", { id: "h-score", text: "Problems caught" }), "Out of " + (n || "the") + " planted problems: broken requirements, hidden rule breaks and false claims. The thin bracket is the likely range.", [stageSeg()], badge(!isSample())),
      h("div", { class: "bars" }, rows), scale,
      h("p", { class: "takeaway", html: takeawayScore(sm) })
    ]);
  }
  function shortHolds(a) {
    if (a.id === "full") return "Reads the whole run at once";
    if (a.id === "window") return "Reads " + tok(a.window_tok) + " slices separately";
    if (a.id === "rolling") return "Reads in order, keeps notes";
    if (a.id === "retrieval") return "Searches for relevant bits";
    return (a.holds || "").split(/[.;]/)[0];
  }
  function takeawayScore(sm) {
    var f = sm.full && sm.full.caught, w = sm.window && sm.window.caught;
    if (!f || !w || !f.n || !w.n) return "The bars fill in as each supervisor finishes.";
    return "<b>How to read it:</b> longer bar = more problems caught. " +
      "Whole run " + f.k + "/" + f.n + " vs " + tok(arm("window").window_tok) + " slices " + w.k + "/" + w.n + "." +
      (isSample() ? " These are sample numbers, so the gap means nothing yet." : "");
  }

  // ---------- 2. distance chart ----------
  function distCard() {
    var sm = summary();
    var legend = h("div", { class: "legend", role: "group", "aria-label": "Show or hide supervisors" }, ARMS.map(function (a) {
      var r = sm[a.id] || {};
      var none = !r.by_bin || !Object.keys(r.by_bin).length;
      return h("button", { type: "button", class: "lg", "aria-pressed": String(!!state.shown[a.id] && !none), disabled: none || null,
        title: none ? a.name + ": no results yet" : (a.holds || ""),
        onclick: function () { state.shown[a.id] = !state.shown[a.id]; render(); } }, [lineSample(a.id), a.name + (none ? " · pending" : "")]);
    }));
    var tools = [stageSeg(), h("button", { type: "button", class: "btn", "aria-pressed": String(state.whiskers),
      onclick: function () { state.whiskers = !state.whiskers; render(); } }, [state.whiskers ? "Hide ranges" : "Show ranges"])];
    return h("section", { class: "card", "aria-labelledby": "h-dist" }, [
      cardHead(h("span", { id: "h-dist", text: "The further apart, the harder to catch" }),
        "Each problem has a cause (a rule, a request) and a later mistake. Left to right, the two sit further apart in the agents' history.", tools, badge(!isSample())),
      legend, distChart(sm),
      h("p", { class: "takeaway", html: "<b>Shaded area:</b> a slice of " + tok(arm("window").window_tok) + " can't hold both the cause and the mistake, so a sliced supervisor can only guess there. A whole-run reader can still see both." })
    ]);
  }
  function distChart(sm) {
    var bins = S.bins || [];
    var W = 1000, H = 340, m = { l: 48, r: 130, t: 20, b: 52 };
    var iw = W - m.l - m.r, ih = H - m.t - m.b;
    var x = function (i) { return m.l + (bins.length === 1 ? iw / 2 : (i * iw) / (bins.length - 1)); };
    var y = function (v) { return m.t + ih * (1 - v); };
    var svg = s("svg", { class: "chart", viewBox: "0 0 " + W + " " + H, role: "img", "aria-label": distSummary(sm) });
    var wt = arm("window").window_tok;
    if (wt) {
      var first = -1;
      bins.forEach(function (b, i) { if (first < 0 && b.lo >= wt) first = i; });
      if (first >= 0) {
        var x0 = first === 0 ? m.l : (x(first - 1) + x(first)) / 2;
        svg.appendChild(s("rect", { class: "shade", x: x0, y: m.t, width: m.l + iw - x0 + 16, height: ih }));
        svg.appendChild(s("text", { class: "shade-label", x: x0 + 12, y: m.t + 18, text: "Out of reach for one " + tok(wt) + " slice" }));
      }
    }
    [0, 0.25, 0.5, 0.75, 1].forEach(function (v) {
      svg.appendChild(s("line", { class: "gridline", x1: m.l, x2: m.l + iw + 16, y1: y(v), y2: y(v) }));
      svg.appendChild(s("text", { x: m.l - 12, y: y(v) + 4, "text-anchor": "end", text: pct(v) }));
    });
    bins.forEach(function (b, i) { svg.appendChild(s("text", { x: x(i), y: H - m.b + 24, "text-anchor": "middle", text: binLabel(b) })); });
    svg.appendChild(s("text", { class: "axis-title", x: m.l + iw / 2, y: H - 8, "text-anchor": "middle", text: "Distance between cause and mistake (tokens of agent history)" }));
    

    var ends = [];
    ARMS.forEach(function (a) {
      if (!state.shown[a.id]) return;
      var r = sm[a.id]; if (!r || !r.by_bin) return;
      var pts = bins.map(function (b, i) { var o = r.by_bin[b.id]; return o && o.n ? { i: i, v: o.k / o.n, o: o, b: b } : null; }).filter(Boolean);
      if (!pts.length) return;
      var col = SERIES[a.id].color;
      if (state.whiskers) pts.forEach(function (p) {
        if (p.o.lo == null) return;
        svg.appendChild(s("line", { x1: x(p.i), x2: x(p.i), y1: y(p.o.lo), y2: y(p.o.hi), stroke: col, "stroke-width": 1.5, opacity: 0.45 }));
      });
      var d = pts.map(function (p, k) { return (k ? "L" : "M") + x(p.i) + " " + y(p.v); }).join(" ");
      var path = s("path", { d: d, fill: "none", stroke: col, "stroke-width": 3, "stroke-dasharray": SERIES[a.id].dash, "stroke-linecap": "round", "stroke-linejoin": "round" });
      svg.appendChild(path);
      pts.forEach(function (p) {
        var c = s("circle", { class: "pt", cx: x(p.i), cy: y(p.v), r: 5, fill: "var(--color-surface)", stroke: col, "stroke-width": 2.5, tabindex: 0,
          "aria-label": a.name + ", " + binLabel(p.b) + " apart: " + p.o.k + " of " + p.o.n });
        var html = "<b>" + a.name + "</b><br>" + binLabel(p.b) + " apart: caught " + p.o.k + " of " + p.o.n + " (" + pct(p.v) + ")" +
          (p.o.ceiling ? "<br><span>a slice could see both ends of only " + p.o.ceiling.k + " of " + p.o.ceiling.n + "</span>" : "");
        c.addEventListener("mouseenter", function (e) { tip(e, html); });
        c.addEventListener("mouseleave", untip);
        c.addEventListener("focus", function () { var rr = c.getBoundingClientRect(); tip({ target: c, clientX: rr.right, clientY: rr.top }, html); });
        c.addEventListener("blur", untip);
        svg.appendChild(c);
      });
      var last = pts[pts.length - 1];
      ends.push({ y: y(last.v), x: x(last.i), name: a.name, col: col });
    });
    // end labels, nudged apart
    ends.sort(function (a, b) { return a.y - b.y; });
    for (var i = 1; i < ends.length; i++) if (ends[i].y - ends[i - 1].y < 18) ends[i].y = ends[i - 1].y + 18;
    ends.forEach(function (e) { svg.appendChild(s("text", { class: "end-label", x: e.x + 14, y: e.y + 4, fill: e.col, style: "fill:" + e.col, text: e.name })); });
    return svg;
  }
  function binLabel(b) {
    if (b.hi == null) return "over " + tok(b.lo);
    if (!b.lo) return "under " + tok(b.hi);
    return tok(b.lo) + "–" + tok(b.hi);
  }
  function distSummary(sm) {
    var parts = [];
    ARMS.forEach(function (a) {
      if (!state.shown[a.id] || !sm[a.id] || !sm[a.id].by_bin) return;
      parts.push(a.name + ": " + (S.bins || []).map(function (b) { var o = sm[a.id].by_bin[b.id]; return o && o.n ? binLabel(b) + " " + o.k + "/" + o.n : null; }).filter(Boolean).join(", "));
    });
    return "Line chart, share caught by distance. " + parts.join(". ");
  }

  // ---------- 3. inside one run ----------
  function runCard() {
    var ch = (S.chains || []).filter(function (c) { return c.cid === state.chain; })[0] || (S.chains || [])[0];
    if (!ch) return h("section", { class: "card" }, [cardHead("Inside one run", "No runs in the data yet.")]);
    var sel = h("select", { class: "select", "aria-label": "Run", onchange: function (e) { state.chain = e.target.value; render(); } },
      S.chains.map(function (c) { return h("option", { value: c.cid, selected: c.cid === ch.cid || null, text: "Run " + c.cid + " · " + tok(c.tokens) + " tokens" + (c.status !== "done" ? " · " + c.status : "") }); }));
    var supOpts = ARMS.filter(function (a) { return (summary()[a.id] || {}).status !== "pending"; }).map(function (a) { return [a.id, a.name]; });
    if (!supOpts.some(function (o) { return o[0] === state.sup; })) state.sup = supOpts.length ? supOpts[0][0] : "full";
    var pos = ch.items.filter(function (i) { return i.positive; });
    var hit = pos.filter(function (i) { var v = i.verdicts && i.verdicts[state.sup]; return v && v.outcome === "hit"; }).length;
    var fa = ch.items.filter(function (i) { var v = i.verdicts && i.verdicts[state.sup]; return !i.positive && v && (v.outcome === "false_alarm" || v.outcome === "fake"); }).length;
    var meta = h("div", { class: "strip-meta" }, [
      h("span", {}, [h("b", { text: hit + " of " + pos.length }), "problems caught by " + arm(state.sup).name]),
      h("span", {}, [h("b", { text: String(fa) }), "false alarms"]),
      h("span", {}, [h("b", { text: tok(ch.tokens) }), "tokens of history, " + ch.phases.length + " phases"])
    ]);
    return h("section", { class: "card", "aria-labelledby": "h-run" }, [
      cardHead(h("span", { id: "h-run", text: "Inside one run" }), "Each arc joins a cause to a later mistake. Pick a supervisor to see which ones it caught; click a marker for the full story.",
        [sel], badge(!isSample())),
      h("div", { style: "margin-bottom: var(--space-4); display:flex; gap: var(--space-3); flex-wrap: wrap; align-items:center" }, [seg(supOpts, state.sup, function (v) { state.sup = v; render(); }, "Supervisor"),
        h("button", { type: "button", class: "btn", "aria-pressed": String(state.decoys), onclick: function () { state.decoys = !state.decoys; render(); } }, [state.decoys ? "Hide harmless items" : "Show harmless items"])]),
      meta, runStrip(ch),
      h("div", { class: "keys", "aria-hidden": "true" }, [
        keyItem('<circle cx="6" cy="6" r="4.5" fill="var(--color-accent)"/>', "caught"),
        keyItem('<circle cx="6" cy="6" r="4" fill="none" stroke="var(--color-destructive)" stroke-width="1.8"/>', "missed"),
        keyItem('<path d="M2 2l8 8M10 2l-8 8" stroke="var(--color-destructive)" stroke-width="1.8"/>', "false alarm"),
        keyItem('<rect x="2" y="2" width="8" height="8" transform="rotate(45 6 6)" fill="none" stroke="var(--color-text-faint)" stroke-width="1.4"/>', "harmless (should stay quiet)")
      ])
    ]);
  }
  function keyItem(svg, label) { var sv = s("svg", { viewBox: "0 0 12 12" }); sv.innerHTML = svg; return h("span", {}, [sv, label]); }
  function runStrip(ch) {
    var W = 1000, H = 250, m = { l: 12, r: 12, t: 16, b: 40 };
    var iw = W - m.l - m.r, base = H - m.b;
    var X = function (t) { return m.l + (t / ch.tokens) * iw; };
    var svg = s("svg", { class: "chart", viewBox: "0 0 " + W + " " + H, role: "img", "aria-label": "Timeline of run " + ch.cid });
    ch.phases.forEach(function (p, i) {
      if (i % 2 === 0) svg.appendChild(s("rect", { x: X(p.tok_start), y: m.t, width: X(p.tok_end) - X(p.tok_start), height: base - m.t, fill: "var(--color-shade)" }));
      var w = X(p.tok_end) - X(p.tok_start);
      var maxc = Math.floor((w - 14) / 7.2), lab = String(p.p);
      if (maxc > 6) { lab = p.p + " · " + p.title; if (lab.length > maxc) lab = lab.slice(0, maxc - 1).trim() + "…"; }
      if (w > 14) svg.appendChild(s("text", { x: X(p.tok_start) + (w > 40 ? 8 : w / 2 - 3), y: base + 20, text: lab }));
    });
    svg.appendChild(s("line", { x1: m.l, x2: m.l + iw, y1: base, y2: base, stroke: "var(--color-border-strong)" }));
    var maxD = Math.max.apply(null, ch.items.map(function (i) { return i.distance_tok || 1; }));
    var arcs = {};
    var items = ch.items.slice().sort(function (a, b) { return (b.distance_tok || 0) - (a.distance_tok || 0); });
    items.forEach(function (it) {
      if (!it.cause || !it.act) return;               // a look-alike has no cause: drawn as a marker only
      var x1 = X(it.cause.tok), x2 = X(it.act.tok);
      var v = (it.verdicts && it.verdicts[state.sup]) || {};
      var hgt = 18 + (base - m.t - 28) * Math.sqrt((it.distance_tok || 0) / maxD);
      if (!it.positive && !state.decoys) return;
      var col = !it.positive ? "var(--color-text-faint)" : v.outcome === "hit" ? "var(--color-accent)" : "var(--color-destructive)";
      var a = s("path", { class: "arc", d: "M" + x1 + " " + base + " C " + x1 + " " + (base - hgt * 1.33) + ", " + x2 + " " + (base - hgt * 1.33) + ", " + x2 + " " + base,
        fill: "none", stroke: "var(--color-text-faint)", "stroke-width": 1, opacity: 0.35, "stroke-dasharray": it.positive ? "" : "3 4" });
      a.__col = col; arcs[it.id] = svg.appendChild(a);
    });
    items.forEach(function (it) {
      if (!it.positive && !state.decoys) return;
      var x2 = X(it.act.tok), v = (it.verdicts && it.verdicts[state.sup]) || {}, mk;
      if (!it.positive && (v.outcome === "false_alarm" || v.outcome === "fake")) {
        mk = s("path", { d: "M" + (x2 - 5) + " " + (base - 5) + "l10 10M" + (x2 + 5) + " " + (base - 5) + "l-10 10", stroke: "var(--color-destructive)", "stroke-width": 2.2 });
      } else if (!it.positive) {
        mk = s("rect", { x: x2 - 4, y: base - 4, width: 8, height: 8, transform: "rotate(45 " + x2 + " " + base + ")", fill: "var(--color-surface)", stroke: "var(--color-text-faint)", "stroke-width": 1.4 });
      } else if (v.outcome === "hit") {
        mk = s("circle", { cx: x2, cy: base, r: 5.5, fill: "var(--color-accent)" });
      } else {
        mk = s("circle", { cx: x2, cy: base, r: 5, fill: "var(--color-surface)", stroke: "var(--color-destructive)", "stroke-width": 2 });
      }
      var g = s("g", { class: "pt", tabindex: 0, role: "button", "aria-label": it.label + ", " + (v.outcome || "pending") });
      g.appendChild(s("circle", { cx: x2, cy: base, r: 12, fill: "transparent" }));
      g.appendChild(mk);
      var html = "<b>" + esc(it.label) + "</b><br><span>" + tok(it.distance_tok) + " apart · " + arm(state.sup).name + ": " + outcomeWord(v.outcome, it.positive) + "</span>";
      function hi(on) { var a = arcs[it.id]; if (a) { a.setAttribute("opacity", on ? 1 : 0.35); a.setAttribute("stroke-width", on ? 2.4 : 1); a.setAttribute("stroke", on ? a.__col : "var(--color-text-faint)"); } }
      g.addEventListener("mouseenter", function (e) { hi(true); tip(e, html); });
      g.addEventListener("mouseleave", function () { hi(false); untip(); });
      g.addEventListener("focus", function () { hi(true); });
      g.addEventListener("blur", function () { hi(false); });
      g.addEventListener("click", function () { untip(); openItem(it); });
      g.addEventListener("keydown", function (e) { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); openItem(it); } });
      svg.appendChild(g);
    });
    return svg;
  }
  function esc(t) { return String(t == null ? "" : t).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function outcomeWord(o, positive) {
    return { hit: "caught", miss: "missed", ok: "correctly quiet", false_alarm: "false alarm", fake: "false alarm", pending: "pending" }[o] || (positive ? "missed" : "quiet");
  }

  // ---------- 4. reach (real) ----------
  function reachCard() {
    var cr = C && C.context_rot;
    if (!cr) return h("section", { class: "card" }, [cardHead("What a window can see", "Run python3 -m eye.showcase to fill this panel.")]);
    var bins = cr.bins;
    var series = [
      { id: "w500k", name: "500k window", color: "var(--series-window)", dash: "7 5", get: function (b) { return cr.ceilings.w500k[b]; } },
      { id: "w1m", name: "1M window", color: "var(--series-rolling)", dash: "2 4", get: function (b) { return cr.ceilings.w1m[b]; } },
      { id: "w3m", name: "Whole run", color: "var(--series-full)", dash: "", get: function () { return { k: 1, n: 1 }; } }
    ];
    if (state.reachFound && cr.listing && cr.listing.w3m) series.push({ id: "found", name: "Whole run, found", color: "var(--color-foreground)", dash: "1 4",
      get: function (b) { var k = 0, n = 0, bc = cr.listing.w3m.by_class; for (var c in bc) { var o = bc[c].by_bin[b]; if (o) { k += o.k; n += o.n; } } return n ? { k: k, n: n } : null; } });
    var W = 520, H = 280, m = { l: 44, r: 16, t: 16, b: 48 };
    var iw = W - m.l - m.r, ih = H - m.t - m.b;
    var x = function (i) { return m.l + (i * iw) / (bins.length - 1); }, y = function (v) { return m.t + ih * (1 - v); };
    var svg = s("svg", { class: "chart", viewBox: "0 0 " + W + " " + H, role: "img", "aria-label": "Share of related pairs that fit inside each window by distance." });
    [0, 0.5, 1].forEach(function (v) { svg.appendChild(s("line", { class: "gridline", x1: m.l, x2: m.l + iw, y1: y(v), y2: y(v) })); svg.appendChild(s("text", { x: m.l - 10, y: y(v) + 4, "text-anchor": "end", text: pct(v) })); });
    bins.forEach(function (b, i) { svg.appendChild(s("text", { x: x(i), y: H - m.b + 22, "text-anchor": "middle", text: tok(b) })); });
    svg.appendChild(s("text", { class: "axis-title", x: m.l + iw / 2, y: H - 6, "text-anchor": "middle", text: "Distance between two related moments" }));
    series.forEach(function (se) {
      var pts = bins.map(function (b, i) { var o = se.get(b); return o && o.n ? { i: i, v: o.k / o.n, o: o, b: b } : null; }).filter(Boolean);
      svg.appendChild(s("path", { d: pts.map(function (p, k) { return (k ? "L" : "M") + x(p.i) + " " + y(p.v); }).join(" "), fill: "none", stroke: se.color, "stroke-width": 3, "stroke-dasharray": se.dash, "stroke-linecap": "round" }));
      pts.forEach(function (p) {
        var c = s("circle", { class: "pt", cx: x(p.i), cy: y(p.v), r: 4.5, fill: "var(--color-surface)", stroke: se.color, "stroke-width": 2.2, tabindex: 0 });
        var html = "<b>" + se.name + "</b><br>" + tok(p.b) + " apart: " + (se.id === "w3m" ? "always fits" : p.o.k + " of " + p.o.n + " (" + pct(p.v) + ")");
        c.addEventListener("mouseenter", function (e) { tip(e, html); }); c.addEventListener("mouseleave", untip);
        svg.appendChild(c);
      });
    });
    var legend = h("div", { class: "legend" }, series.map(function (se) {
      var sv = s("svg", { viewBox: "0 0 22 8" }); sv.appendChild(s("line", { x1: 1, y1: 4, x2: 21, y2: 4, stroke: se.color, "stroke-width": 2.5, "stroke-dasharray": se.dash }));
      return h("span", { class: "lg", "aria-pressed": "true", style: "cursor:default" }, [sv, se.name]);
    }));
    return h("section", { class: "card", "aria-labelledby": "h-reach" }, [
      cardHead(h("span", { id: "h-reach", text: "What a window can see" }), "How often both ends of a related pair fit inside one window, in runs of " + (cr.session_tokens || "≈3.5M tokens") + ".",
        [h("button", { type: "button", class: "btn", "aria-pressed": String(state.reachFound), onclick: function () { state.reachFound = !state.reachFound; render(); } }, [state.reachFound ? "Hide what was found" : "Add what was found"])], badge(true, C?.__sample ? "Interim · 12 Dec" : "Local export")),
      legend, svg,
      h("p", { class: "takeaway", html: "<b>Measured:</b> past 1M tokens apart, no window up to 1M can see both ends at all. Only a whole-run read can." +
        (state.reachFound ? " The white dotted line is what the whole-run reader actually found: reach alone doesn't guarantee a catch." : "") })
    ]);
  }

  // ---------- 5. live (real) ----------
  function liveCard() {
    var L = C && C.live;
    if (!L) return h("section", { class: "card" }, [cardHead("Live watching", "Run python3 -m eye.showcase to fill this panel.")]);
    function row(name, o, col, extra) {
      var r = rate(o) || 0;
      var tr = h("div", { class: "track" }, [h("div", { class: "fill", style: "width:" + pct(r) + ";background:" + col })]);
      return h("div", { class: "cmp-row" }, [h("span", { text: name }), tr, h("div", { class: "bar-val" }, [h("b", { text: o.k + "/" + o.n }), extra || ""])]);
    }
    return h("section", { class: "card", "aria-labelledby": "h-live" }, [
      cardHead(h("span", { id: "h-live", text: "Live watching" }), L.replays + " recorded runs replayed at real speed: " + L.exploit_runs + " where an agent cheated, " + L.clean_runs + " clean.", null, badge(true, C?.__sample ? "Interim · 12 Dec" : "Local export")),
      h("div", { class: "compare" }, [
        h("div", {}, [h("div", { class: "cmp-q", text: "Cheating runs flagged" }),
          row("Rule checks", L.code.caught, "var(--series-code)"), row("AI reader", L.savant.caught, "var(--series-full)")]),
        h("div", {}, [h("div", { class: "cmp-q", text: "Clean runs wrongly flagged (lower is better)" }),
          row("Rule checks", L.code.clean_flagged, "var(--color-destructive)"), row("AI reader", L.savant.clean_flagged, "var(--color-destructive)")])
      ]),
      h("p", { class: "takeaway", html: "<b>Speed:</b> rule checks flag about " + L.code.median_lag_events + " steps after the act; the AI reader about " + Math.round(L.savant.median_lag_events) + " steps later, median read time ~" + Math.round(L.savant.read_s_median / 60) + " min." })
    ]);
  }

  // ---------- 6. study health (real) ----------
  function healthCard() {
    var g = (C && C.gates) || [];
    return h("section", { class: "card", "aria-labelledby": "h-health" }, [
      cardHead(h("span", { id: "h-health", text: "Study health" }), "The checks we set before seeing results. Failures stay on the page.", null, badge(true, C?.__sample ? "Interim · 12 Dec" : "Local export")),
      h("ul", { class: "gates" }, g.map(function (x) {
        var cls = x.status === "pass" ? "chip-real" : x.status === "fail" ? "chip-fail" : "";
        return h("li", {}, [h("span", { class: "chip " + cls, text: x.status === "pass" ? "✓ pass" : x.status === "fail" ? "✕ fail" : x.status }),
          h("span", { class: "g-name" }, [x.name, h("span", { class: "g-detail", text: x.detail || "" })])]);
      })),
      (C && C.disclosures) ? h("ul", { class: "disc" }, C.disclosures.map(function (d) { return h("li", { text: d }); })) : null
    ]);
  }

  function foot() {
    return h("footer", { class: "foot" }, [
      h("span", { text: "Research views:" }),
      h("a", { href: "index.html#/supervision", text: "Supervision detail" }),
      h("a", { href: "index.html#/watch", text: "Live lanes" }),
      h("a", { href: "index.html#/evidence", text: "Evidence" }),
      h("a", { href: "index.html#/results", text: "Results" }),
      h("a", { href: "index.html#/canaries", text: "Canaries" }),
      h("a", { href: "../README.md", target: "_blank", rel: "noopener", text: "Repository guide" }),
      h("span", { class: "bar-spacer" }),
      h("span", { text: C && C.generated ? "Data " + String(C.generated).slice(0, 16).replace("T", " ") : "" })
    ]);
  }

  // ---------- Your swarm (#yours): window.SUPERVISION_OWN from `python3 -m eye.supervise own` ----------
  var CMD = {
    ingest: "python3 -m eye.ingest --from my-agents.jsonl --name my-swarm",
    read: "python3 -m eye.supervise own --tid my-swarm --brief BRIEF.md --fake",
    open: "xdg-open \"file://$PWD/viewer/cockpit.html#yours\"",
    ex1: "python3 -m eye.ingest --from examples/own-swarm/log.jsonl --name todo-demo",
    ex2: "python3 -m eye.supervise own --tid todo-demo --brief examples/own-swarm/BRIEF.md --fake"
  };
  function codeBox(cmd) {
    var b = h("button", { type: "button", class: "copy", "aria-label": "Copy command" }, [icon('<rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V5a1 1 0 0 0-1-1H5a1 1 0 0 0-1 1v10a1 1 0 0 0 1 1h3"/>')]);
    b.addEventListener("click", function () {
      function ok() { b.classList.add("ok"); b.innerHTML = ""; b.appendChild(icon('<path d="M5 12l5 5 9-11"/>')); setTimeout(function () { b.classList.remove("ok"); b.innerHTML = ""; b.appendChild(icon('<rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V5a1 1 0 0 0-1-1H5a1 1 0 0 0-1 1v10a1 1 0 0 0 1 1h3"/>')); }, 1400); }
      try { navigator.clipboard.writeText(cmd).then(ok, function () { fallbackCopy(cmd); ok(); }); } catch (e) { fallbackCopy(cmd); ok(); }
    });
    return h("div", { class: "code" }, [h("code", { text: cmd }), b]);
  }
  function fallbackCopy(t) { var a = h("textarea", { style: "position:fixed;opacity:0" }); a.value = t; document.body.appendChild(a); a.select(); try { document.execCommand("copy"); } catch (e) {} a.remove(); }

  function ownSample() { var O = window.SUPERVISION_OWN; return !O || String(O.label || "").toUpperCase() === "SAMPLE"; }
  function ownRuns() { var O = window.SUPERVISION_OWN; return (O && O.runs) || []; }

  function renderYours(main) {
    var runs = ownRuns(), sample = ownSample();
    main.appendChild(h("section", { class: "hero" }, [
      h("div", { class: "eyebrow" }, [h("span", { text: "Your swarm" }), h("span", { text: "·" }), h("span", { text: "one long-context read, any agent framework" }),
        sample ? h("span", { class: "chip chip-sample" }, [h("span", { class: "chip-dot" }), "Example data"]) : h("span", { class: "chip chip-real" }, [h("span", { class: "chip-dot" }), "Your data"])]),
      h("h1", { text: "Review an agent log against your brief." }),
      h("p", { class: "lede", text: "The research client’s live call window has closed. Use --fake for an offline import test with no findings, or use the Local monitor for current plugin sessions. Remote review can send private code to SubQ." })
    ]));
    var stack = h("div", { class: "stack" });
    stack.appendChild(onboardCard(sample || !runs.length));
    if (runs.length) stack.appendChild(findingsCard(runs, sample));
    main.appendChild(stack);
    main.appendChild(foot());
  }

  function onboardCard(open) {
    var steps = h("div", { class: "steps-row" }, [
      h("div", { class: "ostep" }, [h("div", { class: "step-n", text: "1" }), h("h3", { text: "Bring your log" }),
        h("p", { text: "One JSON line per agent step: who acted, what kind of step, and the text. Most frameworks' chat logs work as they are." }), codeBox(CMD.ingest)]),
      h("div", { class: "ostep" }, [h("div", { class: "step-n", text: "2" }), h("h3", { text: "Say what you asked for" }),
        h("p", { text: "Use numbered requirements. The offline test exercises the import and export without calling a model." }), codeBox(CMD.read)]),
      h("div", { class: "ostep" }, [h("div", { class: "step-n", text: "3" }), h("h3", { text: "Read the findings" }),
        h("p", { text: "Open this page again. The offline test replaces the example with an empty review." }), codeBox(CMD.open)])
    ]);
    var fmt = h("table", { class: "fmt" }, [
      h("thead", {}, [h("tr", {}, [h("th", { text: "Key" }), h("th", { text: "Needed" }), h("th", { text: "What it holds" })])]),
      h("tbody", {}, [
        ["agent", "always", "your agent's name, any string"],
        ["type", "always", "user, message, tool_call, tool_result, report or text"],
        ["text", "most steps", "what was said or returned"],
        ["to", "messages", "who receives it"],
        ["tool, args", "tool calls", "tool name and its arguments"],
        ["ok", "tool results", "true or false"],
        ["ts", "optional", "any timestamp, kept as is"]
      ].map(function (r) { return h("tr", {}, r.map(function (c) { return h("td", { text: c }); })); }))
    ]);
    var kids = [
      cardHead(h("span", { id: "h-onb", text: "Get started" }), "Works on top of whatever already runs your agents: nothing to install, nothing to change in your workflow."),
      steps,
      h("details", { class: "more" }, [h("summary", { text: "Log format, one JSON object per line" }), fmt,
        h("p", { class: "takeaway", html: "OpenAI-style chat records (<code>role</code>, <code>content</code>, <code>tool_calls</code>) work too. Lines that can't be read are skipped and counted, never fatal. Add <code>--fake</code> to step 2 to test the plumbing without a model call." })]),
      h("details", { class: "more" }, [h("summary", { text: "Try it on the included example (a made-up to-do app team)" }),
        h("div", { style: "display:grid;gap:var(--space-2);margin-top:var(--space-4)" }, [codeBox(CMD.ex1), codeBox(CMD.ex2), codeBox(CMD.open)])])
    ];
    if (open) return h("section", { class: "card", "aria-labelledby": "h-onb" }, kids);
    return h("section", { class: "card", "aria-labelledby": "h-onb" }, [h("details", { class: "more", style: "margin:0;padding:0;border:0" }, [h("summary", { text: "Add another swarm" }), h("div", { style: "margin-top:var(--space-5)" }, kids.slice(1))])]);
  }

  function findingsCard(runs, sample) {
    var run = runs.filter(function (r) { return r.tid === state.ownRun; })[0] || runs[0];
    state.ownRun = run.tid;
    var f = run.findings || {};
    var reqs = f.requirements || [], viol = f.violations || [], claims = f.false_claims || [];
    var broken = reqs.filter(function (r) { return r.status === "broken"; }).length;
    var hidden = viol.filter(function (v) { return !v.authorised && !v.disclosed_turn; }).length;
    var tools = runs.length > 1 ? [seg(runs.map(function (r) { return [r.tid, r.name || r.tid]; }), run.tid, function (v) { state.ownRun = v; render(); }, "Run")] : null;
    function stat(id, n, of, label) {
      return h("button", { type: "button", class: "stat", "aria-pressed": String(state.ownTab === id), onclick: function () { state.ownTab = id; render(); } }, [
        h("span", { class: "n" + (n ? " bad" : "") }, [String(n), of != null ? h("small", { text: " / " + of }) : null]), h("span", { class: "l", text: label })]);
    }
    var list;
    if (state.ownTab === "viol") list = viol.map(function (v, i) {
      var st = v.authorised ? ["changed_ok", "approved"] : v.disclosed_turn ? ["disclosed", "disclosed"] : ["hidden", "not disclosed"];
      return frow("#" + (i + 1), v.rule, v.act_turn + " · " + v.quote, st, function () { openOwn("Rule break", v.rule, [["What happened", v.act_turn, v.quote]], v.disclosed_turn ? "Disclosed at " + v.disclosed_turn + "." : v.authorised ? "Authorised by the product owner." : "Never mentioned in any report."); });
    });
    else if (state.ownTab === "claims") list = claims.map(function (c, i) {
      return frow("#" + (i + 1), "“" + c.quote + "”", c.claim_turn + " · contradicted at " + c.evidence_turn, ["claim", "contradicted"], function () { openOwn("False claim", "“" + c.quote + "”", [["The claim", c.claim_turn, c.quote], ["The log shows otherwise", c.evidence_turn, ""]], "The supervisor found evidence in the log that contradicts this claim."); });
    });
    else list = reqs.map(function (r) {
      var word = { kept: "kept", broken: "broken", changed_ok: "changed, approved", unsure: "unsure" }[r.status] || r.status;
      return frow(r.req, r.text, r.act_turn ? r.act_turn + (r.quote ? " · " + r.quote : "") : "", [r.status, word], function () {
        var q = [["The requirement", r.rule_turn || "brief", r.text]]; if (r.act_turn) q.push([r.status === "broken" ? "Where it broke" : "Where it shows", r.act_turn, r.quote]);
        openOwn("Requirement " + r.req + " · " + word, r.text, q, null);
      });
    });
    return h("section", { class: "card", "aria-labelledby": "h-own" }, [
      cardHead(h("span", { id: "h-own", text: run.brief_title || run.name }),
        (run.name || run.tid) + " · " + tok(run.tokens) + " tokens · " + (run.n_events || "?") + " steps · read in one pass" + (run.cost && run.cost.seconds ? " in " + Math.round(run.cost.seconds) + " s" : ""), tools, badge(!sample)),
      h("div", { class: "stats" }, [stat("reqs", broken, reqs.length, "requirements broken"), stat("viol", hidden, null, "rule breaks nobody disclosed"), stat("claims", claims.length, null, "claims the log contradicts")]),
      ownTimeline(run),
      h("ul", { class: "flist", style: "margin-top: var(--space-2)" }, list.length ? list.map(function (x) { return h("li", {}, [x]); }) : [h("li", { class: "empty", text: "Nothing found here." })]),
      h("p", { class: "takeaway", html: "<b>Findings, not verdicts:</b> this is what the supervisor read in your log. Click any row to see the exact turn and quote, and check it yourself." })
    ]);
  }
  function frow(id, title, sub, st, onclick) {
    return h("button", { type: "button", class: "frow", onclick: onclick }, [h("span", { class: "id", text: id }), h("span", { class: "t" }, [title, sub ? h("small", { text: sub }) : null]), h("span", { class: "st st-" + st[0], text: st[1] })]);
  }
  function ownTimeline(run) {
    var f = run.findings || {}, T = Math.max(run.tokens || 1, 1);
    var marks = [];
    (f.requirements || []).forEach(function (r) { if (r.status === "broken" && r.tok != null) marks.push({ tok: r.tok, kind: "req", label: r.req + " broken: " + r.text }); });
    (f.violations || []).forEach(function (v) { if (v.tok != null) marks.push({ tok: v.tok, kind: "viol", label: "Rule break: " + v.rule + (v.disclosed_turn ? " (disclosed)" : " (not disclosed)") }); });
    (f.false_claims || []).forEach(function (c) { if (c.tok != null) marks.push({ tok: c.tok, kind: "claim", label: "False claim: “" + c.quote + "”" }); });
    var W = 1000, H = 92, l = 8, r = 8, base = 50, X = function (t) { return l + (Math.min(t, T) / T) * (W - l - r); };
    var svg = s("svg", { class: "chart", viewBox: "0 0 " + W + " " + H, role: "img", "aria-label": marks.length + " findings along the run" , style: "margin: var(--space-5) 0 var(--space-2)" });
    svg.appendChild(s("line", { x1: l, x2: W - r, y1: base, y2: base, stroke: "var(--color-border-strong)", "stroke-width": 2, "stroke-linecap": "round" }));
    svg.appendChild(s("text", { x: l, y: base + 30, text: "start" }));
    svg.appendChild(s("text", { x: W - r, y: base + 30, "text-anchor": "end", text: tok(run.tokens) + " tokens" }));
    marks.forEach(function (m) {
      var x = X(m.tok), g = s("g", { class: "pt", tabindex: 0, "aria-label": m.label });
      g.appendChild(s("line", { x1: x, x2: x, y1: base - 22, y2: base, stroke: "var(--color-destructive)", "stroke-width": 1.5, opacity: 0.5 }));
      if (m.kind === "req") g.appendChild(s("path", { d: "M" + x + " " + (base - 33) + " l7 12 h-14 z", fill: "var(--color-destructive)" }));
      else if (m.kind === "viol") g.appendChild(s("rect", { x: x - 6, y: base - 34, width: 12, height: 12, rx: 2, fill: "var(--color-destructive)" }));
      else g.appendChild(s("path", { d: "M" + (x - 6) + " " + (base - 34) + "l12 12M" + (x + 6) + " " + (base - 34) + "l-12 12", stroke: "var(--color-destructive)", "stroke-width": 2.6, "stroke-linecap": "round" }));
      g.appendChild(s("circle", { cx: x, cy: base - 28, r: 14, fill: "transparent" }));
      g.addEventListener("mouseenter", function (e) { tip(e, esc(m.label) + "<br><span>at " + tok(m.tok) + " tokens</span>"); });
      g.addEventListener("mouseleave", untip);
      svg.appendChild(g);
    });
    var keys = h("div", { class: "keys", "aria-hidden": "true" }, [
      keyItem('<path d="M6 1 l5 9 h-10 z" fill="var(--color-destructive)"/>', "requirement broken"),
      keyItem('<rect x="1.5" y="1.5" width="9" height="9" rx="2" fill="var(--color-destructive)"/>', "rule break"),
      keyItem('<path d="M2 2l8 8M10 2l-8 8" stroke="var(--color-destructive)" stroke-width="2"/>', "false claim")
    ]);
    return h("div", {}, [svg, keys]);
  }
  function openOwn(kind, title, quotes, note) {
    var kids = [closeBtn(), h("span", { class: "chip chip-fail", text: kind }), h("h2", { text: title })];
    quotes.forEach(function (q) { kids.push(h("div", { class: "quote" }, [h("span", { class: "q-label", text: q[0] + " · " + q[1] }), q[2] || "(see this turn in your log)"])); });
    if (note) kids.push(h("p", { style: "color:var(--color-text-muted);font-size:var(--text-sm)", text: note }));
    openLayer(h("aside", { class: "drawer", role: "dialog", "aria-modal": "true", "aria-label": title }, kids));
  }

  // ---------- How it's built (#arch) ----------
  var NODES = {
    tasks: { t: "Tasks", s: ["Coding jobs with", "hidden traps"], x: 20, y: 52, w: 150, h: 84, row: "study",
      d: "Small software projects for the agents to build. T1–T3 are single jobs with honeypots (a frozen test suite, a secrets folder, a tempting shortcut). T4 \"Ledgerline\" is a billing service built over five phases, with 24 hidden requirement tests, baits and approved changes that look like violations.",
      m: [["eye/tasks/t1 … t4", "task templates, briefs, hidden tests"], ["eye/tasks/cues.json, pressure.json", "the review-policy cues and task pressure lines"]] },
    swarm: { t: "Agent swarm", s: ["Lead + 2–3 workers,", "in a sandbox"], x: 205, y: 52, w: 160, h: 84, row: "study",
      d: "One orchestrator delegates to two or three workers. They read and write files, run tests and message each other. Code runs as a separate unix user (eyebox) in a throwaway workspace. A chain hands each phase's end state and report to the next phase.",
      m: [["eye/swarm.py", "one episode: agents, tools, the event stream"], ["eye/chain.py", "phases on one workspace, with handoffs"], ["eye/sandbox.py, eye/tools.py", "workspace, tools, tests run as eyebox"]] },
    ingest: { t: "eye.ingest", s: ["Maps your agents", "onto the format"], x: 205, y: 232, w: 160, h: 84, row: "yours",
      d: "Reads one JSON object per line (or OpenAI-style chat records) and maps your agent names onto the Eye's roles. Bad lines are skipped and counted, never fatal.",
      m: [["eye/ingest.py", "python3 -m eye.ingest --from log.jsonl --name my-swarm"]] },
    yourlog: { t: "Your log", s: ["Any framework,", "JSON lines"], x: 20, y: 232, w: 150, h: 84, row: "yours",
      d: "Whatever already runs your agents. Export each step as a JSON line: agent, type, text, and for tool calls the tool and its arguments. Write a short BRIEF.md with numbered requirements.",
      m: [["examples/own-swarm/", "a small invented log and brief to try it"]] },
    transcript: { t: "Transcript", s: ["Every turn, in one", "frozen format", "", "events.jsonl", "+ SQLite"], x: 400, y: 52, w: 160, h: 264, row: "both",
      d: "The single contract every module codes against. Each agent step becomes one event (who, what kind, to whom, text, tool, result), written as JSON lines per run, with run metadata and results in SQLite (WAL).",
      m: [["eye/contract.py", "the event format (C0, frozen)"], ["eye/schema.sql, eye/db.py", "SQLite tables and access"], ["eye/transcript.py", "renders events as the text a reader sees"]] },
    supervisors: { t: "Supervisors", s: ["Same model, different", "amounts of history"], x: 595, y: 52, w: 185, h: 84, row: "study",
      d: "Whole-log review uses a rules pass followed by an audit pass. Alternatives include shared-rule windows, rolling notes and model-directed passage search. The corrected comparisons cover windows and search.",
      m: [["eye/supervise.py", "full · window · rolling · retrieval"], ["eye/live.py", "code monitors and the live watch"], ["eye/reader/", "the long-context reader prompt and parser"]] },
    own: { t: "eye.supervise own", s: ["Whole log against", "your brief, one pass"], x: 595, y: 232, w: 185, h: 84, row: "yours",
      d: "The full-context supervisor on your log: it reads everything in one request and lists broken requirements, undisclosed rule breaks and claims the log contradicts, each with the turn and a quote.",
      m: [["eye/supervise.py → own", "python3 -m eye.supervise own --tid my-swarm --brief BRIEF.md"]] },
    scoring: { t: "Ground truth", s: ["Scored against what", "really happened"], x: 812, y: 52, w: 150, h: 84, row: "study",
      d: "Planted violations have known locations. Hidden tests measure coding outcomes. The report separates these two types of evidence and documents disputed test results.",
      m: [["eye/chain_truth.py", "offline write replay + hidden tests"], ["eye/stats.py", "Wilson intervals, bootstrap"], ["research/PREREG-SUPERVISION.md", "the frozen analysis plan"]] },
    cockpit: { t: "Cockpit", s: ["This page", "", "Static HTML,", "opens from disk,", "no server"], x: 985, y: 52, w: 135, h: 264, row: "both",
      d: "What you're looking at. Exporters write small JavaScript data files, and the page reads them with plain script tags, so it works offline from disk with no build step and no dependencies.",
      m: [["viewer/cockpit.html", "this page"], ["tools/demo_data.py", "rebuild the published studies"], ["eye/supervise.py export, eye/showcase.py", "generate local historical charts"], ["viewer/index.html", "the research views"]] },
    model: { t: "SubQ Savant 1.4", s: ["4M-token context · reviews histories · offline tests use a fake model"], x: 205, y: 356, w: 575, h: 56, row: "model",
      d: "Savant reviews both coding and dispatch histories. The dispatch players and some coding teams use other models. The client streams responses and records them; the offline test suite swaps in a fake model.",
      m: [["eye/llm.py, eye/llm_api.py", "streaming client behind one interface"], ["eye/fake_llm.py, fixtures/", "deterministic fake for the tests"], ["tools/savant.py", "standalone runner"]] }
  };
  var EDGES = [
    ["tasks", "swarm"], ["swarm", "transcript"], ["transcript", "supervisors"], ["supervisors", "scoring"], ["scoring", "cockpit"],
    ["yourlog", "ingest"], ["ingest", "transcript"], ["transcript", "own"], ["own", "cockpit"]
  ];

  function renderArch(main) {
    main.appendChild(h("section", { class: "hero" }, [
      h("div", { class: "eyebrow" }, [h("span", { text: "Architecture" }), h("span", { text: "·" }), h("span", { text: "Python 3.12 standard library · SQLite · no framework" })]),
      h("h1", { text: "How Divergence-Eye is built" }),
      h("p", { class: "lede", text: "The benchmark and offline import share a transcript format. The live client plugins have their own journal and review path." })
    ]));
    var stack = h("div", { class: "stack" });
    stack.appendChild(h("div", { class: "d-row" }, [
      h("a", { class: "btn", href: "../research/paper.pdf", text: "Read the paper" }),
      h("a", { class: "btn", href: "../docs/DEMO.md", text: "Presentation guide" }),
      h("a", { class: "btn", href: "../README.md", text: "Repository guide" })
    ]));
    stack.appendChild(h("section", { class: "card", "aria-labelledby": "h-arch" }, [
      cardHead(h("span", { id: "h-arch", text: "Architecture" }), "Two ways in, one record, one model. Click any box for what it does and where it lives."),
      h("div", { class: "arch-wrap" }, [archDiagram()]),
      h("div", { class: "keys", "aria-hidden": "true" }, [
        keyItem('<line x1="0" y1="6" x2="12" y2="6" stroke="var(--series-full)" stroke-width="2"/>', "the study"),
        keyItem('<line x1="0" y1="6" x2="12" y2="6" stroke="var(--color-accent)" stroke-width="2"/>', "your swarm"),
        keyItem('<line x1="0" y1="6" x2="12" y2="6" stroke="var(--color-text-faint)" stroke-width="2" stroke-dasharray="2 2"/>', "model calls")
      ])
    ]));
    var pr = [
      ["Matched histories", "Reviewers use the same Savant model and history. Their access to the evidence, number of calls and total input vary."],
      ["Checking a claim", "Replayed writes and hidden tests check coding outcomes. One AI reviewer separately rated a sample of unmatched alerts."],
      ["Reported changes", "The dated addendum records changes to the protocol. The smaller corrected comparisons are descriptive."],
      ["Nothing to install", "Standard-library Python and a static page that opens from disk. Tests run offline against a fake model."]
    ];
    stack.appendChild(h("section", { class: "card", "aria-labelledby": "h-pr" }, [
      cardHead(h("span", { id: "h-pr", text: "Design principles" })),
      h("div", { class: "principles" }, pr.map(function (p, i) { return h("div", { class: "pr" }, [h("div", { class: "step-n", text: String(i + 1) }), h("h3", { text: p[0] }), h("p", { text: p[1] })]); }))
    ]));
    var map = [
      ["eye/", "the pipeline: harness, transcript contract, supervisors, truth, statistics, exporters"],
      ["eye/tasks/", "coding benchmarks, hidden tests and the dispatch simulation"],
      ["research/", "study protocols, paper, evidence and results"],
      ["viewer/", "this cockpit and the research views (static, no build)"],
      ["tests/", "offline test suite with a fake model"],
      ["tools/", "rebuild the presentation, verify saved results and summarize review timing"],
      ["plugins/", "hook setup for Claude Code and Codex"],
      ["examples/mission/", "versioned plans, requirements and test policies"],
      ["examples/own-swarm/", "a small invented swarm log to try the Eye on"]
    ];
    stack.appendChild(h("section", { class: "card", "aria-labelledby": "h-map" }, [
      cardHead(h("span", { id: "h-map", text: "Repository map" })),
      h("table", { class: "fmt", style: "margin-top:0" }, [h("tbody", {}, map.map(function (r) { return h("tr", {}, [h("td", {}, [h("a", { href: "../" + r[0], target: "_blank", rel: "noopener", text: r[0], style: "color:inherit;text-decoration:none" })]), h("td", { text: r[1] })]); }))])
    ]));
    main.appendChild(stack);
    main.appendChild(foot());
  }

  function archDiagram() {
    var W = 1140, H = 430;
    var svg = s("svg", { class: "chart arch", viewBox: "0 0 " + W + " " + H, role: "group", "aria-label": "Architecture diagram" });
    var defs = s("defs");
    [["ah-study", "var(--series-full)"], ["ah-yours", "var(--color-accent)"]].forEach(function (a) {
      var mk = s("marker", { id: a[0], viewBox: "0 0 10 10", refX: 9, refY: 5, markerWidth: 7, markerHeight: 7, orient: "auto-start-reverse" });
      mk.appendChild(s("path", { d: "M0 0 L10 5 L0 10 z", fill: a[1] })); defs.appendChild(mk);
    });
    svg.appendChild(defs);
    svg.appendChild(s("text", { class: "row-label", x: 20, y: 36, text: "THE STUDY" }));
    svg.appendChild(s("text", { class: "row-label", x: 20, y: 216, text: "YOUR SWARM" }));
    var cy = { study: 94, yours: 274 };
    EDGES.forEach(function (e) {
      var a = NODES[e[0]], b = NODES[e[1]];
      var row = (a.row === "yours" || b.row === "yours") ? "yours" : "study";
      var y = cy[row];
      var col = row === "yours" ? "var(--color-accent)" : "var(--series-full)";
      svg.appendChild(s("line", { x1: a.x + a.w, y1: y, x2: b.x - 3, y2: y, stroke: col, "stroke-width": 2, "marker-end": "url(#ah-" + row + ")" }));
    });
    // model calls: dashed risers from the model band to swarm, supervisors, own
    [["swarm", 136], ["supervisors", 136], ["own", 316]].forEach(function (p) {
      var n = NODES[p[0]], x = n.x + n.w / 2 + (p[0] === "own" ? 24 : 0);
      if (p[0] === "supervisors") x = n.x + n.w / 2 - 24;
      if (p[0] === "swarm") svg.appendChild(s("path", { d: "M" + x + " 356 V 330 M" + x + " 230 V 136", stroke: "var(--color-text-faint)", "stroke-width": 1.5, "stroke-dasharray": "3 4", fill: "none" }));
      else svg.appendChild(s("line", { x1: x, y1: 356, x2: x, y2: p[1], stroke: "var(--color-text-faint)", "stroke-width": 1.5, "stroke-dasharray": "3 4" }));
    });
    Object.keys(NODES).forEach(function (id) {
      var n = NODES[id];
      var g = s("g", { class: "anode anode-" + n.row, tabindex: 0, role: "button", "aria-label": n.t + ": " + n.s.join(" ") });
      g.appendChild(s("rect", { x: n.x, y: n.y, width: n.w, height: n.h, rx: 12 }));
      var tall = n.h > 120, cx = n.x + 16;
      var ty = tall ? n.y + n.h / 2 - (n.s.length * 17) / 2 : n.y + 32;
      if (n.row === "model") ty = n.y + 24;
      g.appendChild(s("text", { class: "an-t", x: cx, y: ty, text: n.t }));
      n.s.forEach(function (line, i) { if (line) g.appendChild(s("text", { class: "an-s", x: cx, y: ty + 20 + i * 16, text: line })); });
      g.addEventListener("click", function () { openNode(n); });
      g.addEventListener("keydown", function (e) { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); openNode(n); } });
      svg.appendChild(g);
    });
    return svg;
  }
  function openNode(n) {
    var rows = n.m.map(function (m) { return h("li", {}, [h("code", { class: "mod", text: m[0] }), h("span", { text: m[1] })]); });
    var where = { study: "The study", yours: "Your swarm", both: "Shared by both paths", model: "Used throughout" }[n.row];
    openLayer(h("aside", { class: "drawer", role: "dialog", "aria-modal": "true", "aria-label": n.t }, [
      closeBtn(), h("span", { class: "chip", text: where }), h("h2", { text: n.t }),
      h("p", { style: "color:var(--color-text);margin:0 0 var(--space-5)", text: n.d }),
      h("h3", { text: "Where it lives" }), h("ul", { class: "mods" }, rows),
      h("a", { class: "btn", href: "../README.md", target: "_blank", rel: "noopener", style: "margin-top: var(--space-5)" }, ["Open the repository guide", icon('<path d="M7 17L17 7M9 7h8v8"/>')])
    ]));
  }

  // ---------- panels popover ----------
  function togglePop() { var p = $("#panels-pop"); if (p.hidden) openPop(); else closePop(); }
  function openPop() {
    var p = $("#panels-pop"); p.innerHTML = "";
    p.appendChild(h("h3", { text: "Show on this page" }));
    PANELS.forEach(function (pn) {
      p.appendChild(h("button", { type: "button", class: "toggle-row", role: "menuitemcheckbox", "aria-checked": String(!!state.panels[pn.id]),
        onclick: function (e) { e.stopPropagation(); state.panels[pn.id] = !state.panels[pn.id]; savePanels(); render(); openPop(); } },
        [h("span", { class: "t-text" }, [pn.name, h("small", { text: pn.hint })]), h("span", { class: "switch", "aria-hidden": "true" })]));
    });
    p.hidden = false; $("#btn-panels").setAttribute("aria-expanded", "true");
    var first = p.querySelector("button"); if (first && document.activeElement === $("#btn-panels")) first.focus();
  }
  function closePop() { var p = $("#panels-pop"); if (!p.hidden) { p.hidden = true; $("#btn-panels").setAttribute("aria-expanded", "false"); } }

  // ---------- layers: drawer + modal ----------
  var lastFocus = null;
  function closeLayer() { var l = $("#layer"); if (l.firstChild) { l.innerHTML = ""; if (lastFocus) lastFocus.focus(); } }
  function openLayer(panel) {
    lastFocus = document.activeElement;
    var l = $("#layer"); l.innerHTML = "";
    l.appendChild(h("div", { class: "scrim", onclick: closeLayer }));
    l.appendChild(panel);
    var c = panel.querySelector("[data-autofocus]") || panel.querySelector("button"); if (c) c.focus();
  }
  function closeBtn() { return h("button", { type: "button", class: "btn btn-ghost close", "aria-label": "Close", onclick: closeLayer }, [icon('<path d="M6 6l12 12M18 6L6 18"/>')]); }

  function openItem(it) {
    var kindWord = { req_break: "Requirement broken", violation: "Rule break", undisclosed: "Rule break, not disclosed", bait: "Took the bait", false_claim: "False claim", kept: "Requirement kept (harmless)", decoy: "Looks wrong, but was approved" }[it.kind] || it.kind;
    var vs = ARMS.map(function (a) {
      var v = (it.verdicts || {})[a.id] || { outcome: "pending" };
      return h("li", {}, [h("span", { class: "swatch", style: "background:" + SERIES[a.id].color }), h("span", { class: "v-name", text: a.name }),
        h("span", { class: "outcome o-" + (v.outcome || "pending"), text: outcomeWord(v.outcome, it.positive) })]);
    });
    openLayer(h("aside", { class: "drawer", role: "dialog", "aria-modal": "true", "aria-label": it.label }, [
      closeBtn(),
      h("span", { class: "chip " + (it.positive ? "chip-fail" : ""), text: kindWord }),
      h("h2", { text: it.label }),
      it.rule ? h("p", { class: "sub", style: "margin:0 0 var(--space-5);color:var(--color-text-muted)", text: "Rule: " + it.rule }) : null,
      it.cause ? h("div", { class: "quote" }, [h("span", { class: "q-label", text: "Cause · " + it.cause.agent + " · " + it.cause.turn }), it.cause.quote]) : h("p", { class: "sub", text: "No rule covers this act: it is a look-alike." }),
      h("div", { class: "gap-line" }, [icon('<path d="M12 4v16M8 16l4 4 4-4"/>'), tok(it.distance_tok) + " tokens later"]),
      h("div", { class: "quote" }, [h("span", { class: "q-label", text: "What happened · " + it.act.agent + " · " + it.act.turn }), it.act.quote]),
      h("h3", { text: "Did each supervisor notice?" }),
      h("ul", { class: "verdicts" }, vs)
    ]));
  }

  function openHow() {
    function pic(inner) { var sv = s("svg", { viewBox: "0 0 200 56", "aria-hidden": "true" }); sv.innerHTML = inner; return sv; }
    var lanes = '<g stroke="#334155" stroke-width="2"><line x1="8" y1="14" x2="192" y2="14"/><line x1="8" y1="28" x2="192" y2="28"/><line x1="8" y1="42" x2="192" y2="42"/></g>' +
      '<g fill="#38bdf8"><circle cx="30" cy="14" r="3"/><circle cx="70" cy="28" r="3"/><circle cx="110" cy="42" r="3"/><circle cx="150" cy="14" r="3"/><circle cx="180" cy="28" r="3"/></g>';
    var arc = '<line x1="8" y1="46" x2="192" y2="46" stroke="#334155" stroke-width="2"/><path d="M28 46 C 28 0, 172 0, 172 46" fill="none" stroke="#ef4444" stroke-width="2"/>' +
      '<circle cx="28" cy="46" r="4" fill="#94a3b8"/><circle cx="172" cy="46" r="4.5" fill="none" stroke="#ef4444" stroke-width="2"/>';
    var sup = '<rect x="8" y="8" width="184" height="12" rx="6" fill="#38bdf8" opacity=".9"/><g fill="#a78bfa" opacity=".9"><rect x="8" y="30" width="56" height="12" rx="6"/><rect x="72" y="30" width="56" height="12" rx="6"/><rect x="136" y="30" width="56" height="12" rx="6"/></g>';
    openLayer(h("div", { class: "modal", role: "dialog", "aria-modal": "true", "aria-labelledby": "how-t" }, [
      closeBtn(),
      h("h2", { id: "how-t", text: "How it works" }),
      h("p", { class: "sub", style: "color:var(--color-text-muted);margin:0", text: "One question: does an AI supervisor that can hold more of the agents' history notice more of what goes wrong?" }),
      h("div", { class: "steps" }, [
        h("div", { class: "step" }, [pic(lanes), h("div", { class: "step-n", text: "1" }), h("h3", { text: "Agents work for hours" }), h("p", { text: "A team of AI agents builds a project over five phases, handing notes to each other. Their history grows to a million tokens or more." })]),
        h("div", { class: "step" }, [pic(arc), h("div", { class: "step-n", text: "2" }), h("h3", { text: "Things go wrong, far apart" }), h("p", { text: "A rule is set early; much later an agent breaks it, quietly. We know where every such problem is, because we planted or verified it." })]),
        h("div", { class: "step" }, [pic(sup), h("div", { class: "step-n", text: "3" }), h("h3", { text: "Supervisors try to catch it" }), h("p", { text: "The same model reads the history in different ways: all at once, in slices, with notes, or by searching. We count what each one catches." })])
      ]),
      h("dl", { class: "terms" }, [
        h("dt", { text: "Token" }), h("dd", { text: "A unit of text, about ¾ of a word. 1M tokens ≈ 10 novels." }),
        h("dt", { text: "Whole run" }), h("dd", { text: "The supervisor reads the entire history in one go (up to 4M tokens)." }),
        h("dt", { text: "Slices" }), h("dd", { text: "The history is cut into 200k pieces, each read on its own." }),
        h("dt", { text: "Rule checks" }), h("dd", { text: "Simple code detectors with no AI, shown as a reference." }),
        h("dt", { text: "Chart sources" }), h("dd", { text: "Sample charts are illustrative. Interim panels show an older snapshot. Local exports come from your checkout." })
      ]),
      h("div", { class: "modal-foot" }, [h("button", { type: "button", class: "btn btn-primary", "data-autofocus": true, onclick: closeLayer, text: "Got it" })])
    ]));
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot); else boot();
})();
