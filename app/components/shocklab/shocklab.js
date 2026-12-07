// Shock lab: plays a scenario computed in Python (models/scenario.py) quarter by quarter.
// This file only draws and animates; it never computes economics. Controls send a config back
// to Python with setStateValue("config", ...), Python re-runs the model and sends new paths.

const NS = "http://www.w3.org/2000/svg";
const QPS = 4;                      // quarters per second at 1x
const RULES = ["ours", "taylor"];
const NAMES = { ours: "Our bank", taylor: "Taylor rule" };

const READOUT = [
  ["Policy rate", "rate", "%", 2],
  ["Inflation", "infl", "%", 1],
  ["Unemployment", "unrate", "%", 1],
  ["Bonds held (QE), % GDP", "qe_gdp", "", 1],
  ["10-year yield", "ten", "%", 2],
  ["Dollar index", "dollar", "", 1],
  ["Debt, % GDP", "debt_gdp", "", 1],
];

const CHARTS = [
  { key: "infl", title: "Inflation", unit: "core PCE, %", ref: () => 2, refLabel: "2% target", d: 1 },
  { key: "unrate", title: "Unemployment", unit: "%", ref: (D) => D.u_star, refLabel: "natural rate", d: 1 },
  { key: "rate", title: "Policy rate", unit: "%", ref: () => 0, refLabel: "floor", d: 2 },
  { key: "qe_gdp", title: "Bonds bought (QE)", unit: "% of GDP above normal", bars: true, d: 1 },
  { key: "ten", title: "10-year Treasury yield", unit: "%", d: 2 },
  { key: "dollar", title: "Dollar", unit: "index", d: 1 },
  { key: "debt_gdp", title: "Federal debt", unit: "% of GDP", d: 1 },
  { key: "interest_gdp", title: "Net interest", unit: "% of GDP", d: 2 },
];

function el(tag, attrs = {}, parent = null, text = null) {
  const e = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  if (text !== null) e.textContent = text;
  if (parent) parent.appendChild(e);
  return e;
}
function h(tag, cls, parent, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  if (parent) parent.appendChild(e);
  return e;
}
const lerp = (a, b, f) => a + (b - a) * f;
function at(arr, t) {
  const i = Math.max(0, Math.min(arr.length - 1, Math.floor(t)));
  const j = Math.min(arr.length - 1, i + 1);
  return lerp(arr[i], arr[j], t - i);
}
function niceTicks(lo, hi, n = 3) {
  const span = hi - lo, raw = span / n;
  const mag = Math.pow(10, Math.floor(Math.log10(raw)));
  const step = [1, 2, 2.5, 5, 10].map((m) => m * mag).find((s) => span / s <= n + 0.5) || raw;
  const out = [];
  for (let v = Math.ceil(lo / step) * step; v <= hi + 1e-9; v += step) out.push(+v.toFixed(6));
  return out;
}

function createApp(root, setStateValue, first) {
  const $ = (role) => root.querySelector(`[data-role="${role}"]`);
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const S = {
    D: null, cfg: JSON.parse(JSON.stringify(first.config)), view: "both",
    t: 0, playing: false, speed: 1, last: 0, nonce: null, pushTimer: null, qi: -1, set: setStateValue,
  };

  // ---- Controls ------------------------------------------------------------------------------
  function push() {
    clearTimeout(S.pushTimer);
    root.classList.add("pending");
    S.pushTimer = setTimeout(() => S.set("config", JSON.parse(JSON.stringify(S.cfg))), 280);
  }

  const presets = $("presets");
  for (const name of Object.keys(first.presets)) {
    const b = h("button", "chip", presets, name);
    b.onclick = () => {
      for (const k of Object.keys(S.cfg.shocks)) S.cfg.shocks[k].on = false;
      for (const [k, [size, q, start]] of Object.entries(first.presets[name])) {
        Object.assign(S.cfg.shocks[k], { on: true, size, quarters: q, start: start || 1 });
      }
      S.cfg.preset = name;
      syncControls(); push();
    };
  }
  $("clear").onclick = () => {
    for (const k of Object.keys(S.cfg.shocks)) S.cfg.shocks[k].on = false;
    S.cfg.preset = null; syncControls(); push();
  };

  const cards = $("cards"), cardEls = {};
  for (const sp of first.shocks) {
    const c = h("div", "card", cards);
    const head = h("div", "card-head", c);
    h("span", "tick", head);
    const tt = h("div", "", head);
    h("div", "card-title", tt, sp.label);
    h("div", "card-blurb", tt, sp.blurb);
    const body = h("div", "card-body", c);
    const mk = (label, min, max, step, field, fmt) => {
      const row = h("label", "sl", body);
      h("span", "", row, label);
      const inp = h("input", "", row); Object.assign(inp, { type: "range", min, max, step });
      const val = h("b", "num", row);
      inp.oninput = () => { S.cfg.shocks[sp.key][field] = +inp.value; val.textContent = fmt(+inp.value); S.cfg.preset = null; markPresets(); };
      inp.onchange = push;
      return { inp, val, fmt };
    };
    cardEls[sp.key] = {
      c,
      size: mk("Size", 0.25, sp.max, 0.25, "size", (v) => v.toFixed(2)),
      quarters: mk("Lasts", 1, 8, 1, "quarters", (v) => `${v} qtr${v > 1 ? "s" : ""}`),
      start: mk("Starts", 1, 12, 1, "start", (v) => `+${v} qtr${v > 1 ? "s" : ""}`),
      unit: h("small", "", body, sp.unit),
    };
    head.onclick = () => { S.cfg.shocks[sp.key].on = !S.cfg.shocks[sp.key].on; S.cfg.preset = null; syncControls(); push(); };
  }

  function seg(role, current, onPick) {
    const box = $(role);
    for (const b of box.querySelectorAll("button")) {
      b.classList.toggle("on", b.dataset.v === String(current));
      b.onclick = () => onPick(b.dataset.v);
    }
  }
  const pref = $("pref");
  for (const name of Object.keys(first.prefs)) { const b = h("button", "", pref, name); b.dataset.v = name; }
  const pb = $("pb"), pbv = $("pbv");
  pb.oninput = () => { S.cfg.pb = +pb.value; pbv.textContent = `${(+pb.value).toFixed(1)}% of GDP`; };
  pb.onchange = push;

  function markPresets() {
    for (const b of presets.querySelectorAll(".chip")) b.classList.toggle("on", b.textContent === S.cfg.preset);
  }
  function syncControls() {
    for (const [k, e] of Object.entries(cardEls)) {
      const s = S.cfg.shocks[k];
      e.c.classList.toggle("on", !!s.on);
      for (const f of ["size", "quarters", "start"]) { e[f].inp.value = s[f]; e[f].val.textContent = e[f].fmt(s[f]); }
    }
    seg("start", S.cfg.from_today ? "today" : "target", (v) => { S.cfg.from_today = v === "today"; syncControls(); push(); });
    seg("gradual", S.cfg.gradual ? "1" : "0", (v) => { S.cfg.gradual = v === "1"; syncControls(); push(); });
    seg("pref", S.cfg.pref, (v) => { S.cfg.pref = v; syncControls(); push(); });
    seg("view", S.view, (v) => { S.view = v; root.classList.toggle("view-ours", v === "ours"); root.classList.toggle("view-taylor", v === "taylor"); syncControls(); drawStatic(); frame(); });
    seg("speed", String(S.speed), (v) => { S.speed = +v; syncControls(); });
    pb.value = S.cfg.pb; pbv.textContent = `${(+S.cfg.pb).toFixed(1)}% of GDP`;
    markPresets();
  }

  // ---- Transport -----------------------------------------------------------------------------
  const playBtn = $("play"), scrub = $("scrub");
  function setPlaying(p) {
    const was = S.playing;
    S.playing = p; playBtn.textContent = p ? "❚❚" : "▶"; playBtn.setAttribute("aria-label", p ? "Pause" : "Play");
    if (p && !was) { S.last = performance.now(); requestAnimationFrame(tick); }   // one animation loop at a time
  }
  playBtn.onclick = () => { if (S.t >= S.D.labels.length - 1.001) S.t = 0; setPlaying(!S.playing); };
  $("restart").onclick = () => { S.t = 0; frame(); setPlaying(!reduce); };
  scrub.oninput = () => { setPlaying(false); S.t = +scrub.value; frame(); };
  root.addEventListener("keydown", (e) => {
    if (e.target.tagName === "INPUT" || e.target.tagName === "BUTTON") return;
    if (e.key === " ") { e.preventDefault(); playBtn.click(); }
    if (e.key === "ArrowRight") { setPlaying(false); S.t = Math.min(S.D.labels.length - 1, Math.floor(S.t) + 1); frame(); }
    if (e.key === "ArrowLeft") { setPlaying(false); S.t = Math.max(0, Math.ceil(S.t) - 1); frame(); }
  });
  function tick(now) {
    if (!S.playing) return;
    const H = S.D.labels.length - 1;
    S.t = Math.min(H, S.t + ((now - S.last) / 1000) * QPS * S.speed);
    S.last = now;
    frame();
    if (S.t >= H) setPlaying(false); else requestAnimationFrame(tick);
  }

  // ---- Static layers (redrawn when data or view changes) -------------------------------------
  const plane = $("plane"), mult = $("multiples");
  const P = { size: 460, l: 44, r: 14, t: 14, b: 40 };
  let planeDyn = null, minis = [];

  function visible() { return S.view === "both" ? RULES : [S.view]; }

  function drawStatic() {
    const D = S.D, tk = D.tokens;
    // Phase plane
    plane.innerHTML = "";
    let E = 1.5;
    for (const r of RULES) for (const k of ["x", "n"]) for (const v of D.runs[r][k]) E = Math.max(E, Math.abs(v) * 1.15);
    E = Math.ceil(E * 2) / 2;
    const W = P.size - P.l - P.r, Hh = P.size - P.t - P.b;
    const sx = (n) => P.l + ((n + E) / (2 * E)) * W, sy = (x) => P.t + ((E - x) / (2 * E)) * Hh;
    S.sx = sx; S.sy = sy;
    el("rect", { x: P.l, y: P.t, width: W, height: Hh, fill: tk.BG, stroke: tk.RULE }, plane);
    const quad = [["Overheating", -1, 1], ["Stagflation", 1, 1], ["Slump", 1, -1], ["Cool prices, tight jobs", -1, -1]];
    for (const [lab, a, b] of quad) {
      el("text", { x: sx(a * E * 0.94), y: sy(b * E * 0.9), fill: tk.MUTED, "font-size": 12.5, "text-anchor": a < 0 ? "start" : "end", opacity: 0.85 }, plane, lab);
    }
    const om = D.prefs[S.cfg.pref] || 1;
    for (const c of [0.25, 1, 2.25, 4, 6.25, 9, 16, 25]) {
      const rx = Math.sqrt(c / om), ry = Math.sqrt(c);
      if (ry > E * 1.5 && rx > E * 1.5) break;
      el("ellipse", { cx: sx(0), cy: sy(0), rx: (rx / (2 * E)) * W, ry: (ry / (2 * E)) * Hh, fill: "none", stroke: tk.GRID, "stroke-width": 1 }, plane);
    }
    const clip = el("clipPath", { id: "planeclip" }, el("defs", {}, plane));
    el("rect", { x: P.l, y: P.t, width: W, height: Hh }, clip);
    el("line", { x1: sx(-E), x2: sx(E), y1: sy(0), y2: sy(0), stroke: tk.MUTED, "stroke-dasharray": "4 4", "stroke-width": 1 }, plane);
    el("line", { x1: sx(0), x2: sx(0), y1: sy(E), y2: sy(-E), stroke: tk.MUTED, "stroke-dasharray": "4 4", "stroke-width": 1 }, plane);
    el("circle", { cx: sx(0), cy: sy(0), r: 5, fill: "none", stroke: tk.TEXT, "stroke-width": 1.5 }, plane);
    el("text", { x: sx(0) + 8, y: sy(0) - 8, fill: tk.TEXT, "font-size": 12.5 }, plane, "Target");
    for (const v of niceTicks(-E, E, 4)) {
      el("text", { x: sx(v), y: P.size - P.b + 15, fill: tk.MUTED, "font-size": 11.5, "text-anchor": "middle", "font-family": "IBM Plex Mono" }, plane, (v > 0 ? "+" : "") + v);
      el("text", { x: P.l - 6, y: sy(v) + 4, fill: tk.MUTED, "font-size": 11.5, "text-anchor": "end", "font-family": "IBM Plex Mono" }, plane, (v > 0 ? "+" : "") + v);
    }
    el("text", { x: P.l + W / 2, y: P.size - 6, fill: tk.BODY, "font-size": 12.5, "text-anchor": "middle" }, plane, "Unemployment vs its natural rate (pts) →");
    el("text", { x: 12, y: P.t + Hh / 2, fill: tk.BODY, "font-size": 12.5, "text-anchor": "middle", transform: `rotate(-90 12 ${P.t + Hh / 2})` }, plane, "Inflation vs 2% target (pts) →");
    planeDyn = el("g", { "clip-path": "url(#planeclip)" }, plane);

    // Shock windows on the scrubber
    const win = $("windows"); win.innerHTML = "";
    const H = D.labels.length - 1;
    for (const w of D.windows) {
      const i = h("i", "", win); i.style.left = `${(w.start / H) * 100}%`; i.style.width = `${(Math.max(0.6, w.end - w.start) / H) * 100}%`; i.title = w.label;
    }
    scrub.max = H;

    // Small multiples
    mult.innerHTML = ""; minis = [];
    for (const spec of CHARTS) minis.push(drawMini(spec));
  }

  function drawMini(spec) {
    const D = S.D, tk = D.tokens, H = D.labels.length - 1;
    const box = h("div", "mini", mult);
    const head = h("div", "mini-h", box);
    h("span", "", head, spec.title); h("small", "", head, spec.unit);
    const svg = el("svg", { viewBox: "0 0 300 132" }, box);
    const M = { l: 36, r: 48, t: 8, b: 20 }, W = 300 - M.l - M.r, Hh = 132 - M.t - M.b;
    let lo = Infinity, hi = -Infinity;
    for (const r of visible()) for (const v of D.runs[r][spec.key]) { lo = Math.min(lo, v); hi = Math.max(hi, v); }
    const ref = spec.ref ? spec.ref(D) : null;
    if (ref !== null) { lo = Math.min(lo, ref); hi = Math.max(hi, ref); }
    if (spec.bars) lo = 0;
    const pad = Math.max((hi - lo) * 0.12, spec.key === "dollar" ? 1 : 0.15);
    lo -= spec.bars ? 0 : pad; hi += pad;
    const x = (q) => M.l + (q / H) * W, y = (v) => M.t + (1 - (v - lo) / (hi - lo)) * Hh;
    for (const v of niceTicks(lo, hi, 3)) {
      el("line", { x1: M.l, x2: M.l + W, y1: y(v), y2: y(v), stroke: tk.GRID }, svg);
      el("text", { x: M.l - 5, y: y(v) + 3.5, fill: tk.MUTED, "font-size": 11, "text-anchor": "end" }, svg, v);
    }
    D.labels.forEach((lab, q) => {
      if (lab.endsWith("Q1")) el("text", { x: x(q), y: 132 - 4, fill: tk.MUTED, "font-size": 11, "text-anchor": "middle" }, svg, lab.slice(0, 4));   // year at each Q1
    });
    for (const w of D.windows) {
      el("rect", { x: x(w.start), y: M.t, width: Math.max(2, x(w.end) - x(w.start)), height: Hh, fill: tk.SHOCK, opacity: 0.1 }, svg);
    }
    if (ref !== null) {
      el("line", { x1: M.l, x2: M.l + W, y1: y(ref), y2: y(ref), stroke: tk.MUTED, "stroke-dasharray": "3 3" }, svg);
      el("text", { x: M.l + 3, y: y(ref) - 3, fill: tk.MUTED, "font-size": 11, "font-family": "IBM Plex Sans" }, svg, spec.refLabel);
    }
    const ghosts = {}, lines = {}, dots = {}, tags = {}, bars = {};
    for (const r of visible()) {
      const col = r === "ours" ? tk.OURS : tk.TAYLOR;
      if (spec.bars) {
        bars[r] = D.runs[r][spec.key].map((v, q) => el("rect", {
          x: x(q) - (r === "ours" ? 3 : 0), width: 3, y: y(Math.max(0, v)), height: Math.max(0, y(0) - y(Math.max(0, v))),
          fill: r === "ours" ? tk.QE : "none", stroke: r === "ours" ? "none" : tk.QE, "stroke-width": 0.8, opacity: 0.18,
        }, svg));
      } else {
        ghosts[r] = el("polyline", { points: D.runs[r][spec.key].map((v, q) => `${x(q)},${y(v)}`).join(" "), fill: "none", stroke: col, "stroke-width": 1.2, opacity: 0.18 }, svg);
        lines[r] = el("polyline", { fill: "none", stroke: col, "stroke-width": r === "ours" ? 2.6 : 2, "stroke-linejoin": "round" }, svg);
      }
      dots[r] = el("circle", { r: 3.2, fill: spec.bars ? tk.QE : col }, svg);
      tags[r] = el("text", { "font-size": 12, fill: spec.bars ? tk.QE : col, "font-weight": 500 }, svg);
    }
    const play = el("line", { y1: M.t, y2: M.t + Hh, stroke: tk.TEXT, "stroke-width": 1, opacity: 0.55 }, svg);
    svg.addEventListener("pointermove", (e) => {
      if (S.playing) return;
      const rect = svg.getBoundingClientRect();
      const px = ((e.clientX - rect.left) / rect.width) * 300;
      const q = Math.max(0, Math.min(H, ((px - M.l) / W) * H));
      S.t = q; frame();
    });
    svg.addEventListener("pointerdown", (e) => {
      const rect = svg.getBoundingClientRect();
      const q = Math.max(0, Math.min(H, ((((e.clientX - rect.left) / rect.width) * 300 - M.l) / W) * H));
      setPlaying(false); S.t = q; frame();
    });
    return { spec, x, y, lines, dots, tags, bars, play };
  }

  // ---- Per-frame updates ---------------------------------------------------------------------
  const ro = $("ro"), rows = {};
  for (const [label, key] of READOUT) {
    const tr = h("tr", "", ro); h("td", "", tr, label);
    rows[key] = { ours: h("td", "v c-ours col-ours", tr), taylor: h("td", "v c-taylor col-taylor", tr) };
  }
  const ticker = $("ticker");

  function frame() {
    const D = S.D, tk = D.tokens, t = S.t, H = D.labels.length - 1, qi = Math.floor(t + 1e-9);
    scrub.value = t;
    $("qlabel").textContent = D.labels[Math.min(H, Math.round(t))];
    const active = D.windows.filter((w) => t >= w.start && t < w.end + 0.5).map((w) => w.label);
    $("qsub").textContent = Math.round(t) === 0 ? "latest data" : (active.length ? `shock hitting: ${active.join(", ")}` : `${Math.round(t)} quarter${Math.round(t) > 1 ? "s" : ""} ahead`);

    // Phase plane
    planeDyn.innerHTML = "";
    for (const r of visible()) {
      const col = r === "ours" ? tk.OURS : tk.TAYLOR, run = D.runs[r];
      const pts = [];
      for (let q = 0; q <= Math.min(qi, H); q++) pts.push([S.sx(run.n[q]), S.sy(run.x[q])]);
      const cur = [S.sx(at(run.n, t)), S.sy(at(run.x, t))];
      pts.push(cur);
      el("polyline", { points: pts.map((p) => p.join(",")).join(" "), fill: "none", stroke: col, "stroke-width": r === "ours" ? 2.6 : 2, "stroke-linejoin": "round", opacity: 0.9 }, planeDyn);
      pts.slice(0, -1).forEach((p, q) => el("circle", { cx: p[0], cy: p[1], r: 2.3, fill: col, opacity: 0.35 + 0.65 * (q / Math.max(1, qi)) }, planeDyn));
      el("circle", { cx: S.sx(run.n[0]), cy: S.sy(run.x[0]), r: 6, fill: "none", stroke: tk.MUTED, "stroke-width": 1.2 }, planeDyn);
      el("circle", { cx: cur[0], cy: cur[1], r: 11, fill: col, opacity: 0.18 }, planeDyn);
      el("circle", { cx: cur[0], cy: cur[1], r: 6.5, fill: col, stroke: tk.BG, "stroke-width": 2 }, planeDyn);
      const right = cur[0] < P.size - 120;
      el("text", { x: cur[0] + (right ? 13 : -13), y: cur[1] + (r === "ours" ? -9 : 15), fill: col, "font-size": 13, "font-weight": 600, "text-anchor": right ? "start" : "end" }, planeDyn, NAMES[r]);
    }
    for (const w of D.windows) {
      const age = t - w.start;
      if (age >= 0 && age < 1.2) {
        const r0 = visible()[0], run = D.runs[r0];
        const cx = S.sx(at(run.n, t)), cy = S.sy(at(run.x, t));
        el("circle", { cx, cy, r: 8 + age * 40, fill: "none", stroke: tk.SHOCK, "stroke-width": 2.5, opacity: Math.max(0, 1 - age / 1.2) }, planeDyn);
        el("text", { x: P.l + (P.size - P.l - P.r) / 2, y: P.t + 22 + 17 * D.windows.indexOf(w), fill: tk.SHOCK, "font-size": 14, "font-weight": 600, "text-anchor": "middle", opacity: Math.max(0, 1 - age / 1.2) }, planeDyn, `${w.label} hits`);
      }
    }

    // Readout and race
    for (const [, key, unit, d] of READOUT) {
      for (const r of RULES) {
        const v = at(D.runs[r][key], t), v0 = D.runs[r][key][0];
        const dv = v - v0;
        rows[key][r].innerHTML = `${v.toFixed(d)}${unit ? `<small>${unit}</small>` : ""}` +
          `<span class="dlt">${Math.round(t) === 0 ? "now" : (dv >= 0 ? "+" : "−") + Math.abs(dv).toFixed(d) + " since start"}</span>`;
      }
    }
    const maxLoss = Math.max(1e-6, ...RULES.map((r) => D.runs[r].loss[H]));
    for (const r of RULES) {
      const v = at(D.runs[r].loss, t);
      $(`race-${r}`).style.width = `${(v / maxLoss) * 100}%`;
      $(`race-${r}-v`).textContent = v.toFixed(1);
    }

    // Small multiples
    for (const m of minis) {
      const { spec, x, y } = m;
      for (const r of Object.keys(m.dots)) {
        const arr = D.runs[r][spec.key], v = at(arr, t);
        if (spec.bars) {
          m.bars[r].forEach((b, q) => b.setAttribute("opacity", q <= t + 1e-9 ? 0.95 : 0.15));
        } else {
          const pts = [];
          for (let q = 0; q <= Math.min(qi, H); q++) pts.push(`${x(q)},${y(arr[q])}`);
          pts.push(`${x(t)},${y(v)}`);
          m.lines[r].setAttribute("points", pts.join(" "));
        }
        m.dots[r].setAttribute("cx", x(t)); m.dots[r].setAttribute("cy", y(v));
        const other = Object.keys(m.dots).find((o) => o !== r);
        let dy = 3.5;
        if (other) { const vo = at(D.runs[other][spec.key], t); if (Math.abs(y(v) - y(vo)) < 11) dy = y(v) <= y(vo) ? -3 : 10; }
        m.tags[r].setAttribute("x", x(t) + 6); m.tags[r].setAttribute("y", y(v) + dy);
        m.tags[r].textContent = v.toFixed(spec.d);
      }
      m.play.setAttribute("x1", x(t)); m.play.setAttribute("x2", x(t));
    }

    // Ticker
    if (qi !== S.qi) {
      S.qi = qi;
      const items = ticker.children;
      for (let i = 0; i < items.length; i++) items[i].className = i < qi ? "past" : i === qi ? "now" : "future";
      const now = items[qi];
      if (now) ticker.scrollTop = now.offsetTop - ticker.clientHeight / 2 + now.clientHeight / 2;
    }
  }

  function buildTicker() {
    const who = S.view === "taylor" ? "taylor" : "ours";
    $("ticker-who").textContent = NAMES[who];
    ticker.innerHTML = "";
    for (const line of S.D.logs[who]) {
      const li = h("li", "", ticker);
      const cut = line.indexOf(":");
      h("b", "", li, line.slice(0, cut));
      li.appendChild(document.createTextNode(line.slice(cut + 1)));
    }
    S.qi = -1;
  }

  // ---- Data in -------------------------------------------------------------------------------
  function update(D, setStateValue) {
    if (setStateValue) S.set = setStateValue;    // always report through the latest mount's callback
    const fresh = D.nonce !== S.nonce;
    S.D = D;
    root.classList.remove("pending");
    if (!fresh) return;
    S.nonce = D.nonce;
    drawStatic();
    buildTicker();
    $("summary").innerHTML = D.summary.map((p) => `<p>${p}</p>`).join("");
    S.t = reduce ? D.labels.length - 1 : 0;
    frame();
    if (!reduce && D.autoplay) setPlaying(true);
  }

  syncControls();
  // the view toggle also rebuilds the ticker
  $("view").addEventListener("click", () => { if (S.D) { buildTicker(); frame(); } });
  return { update };
}

export default function (component) {
  const { data, parentElement, setStateValue } = component;
  const root = parentElement.querySelector(".lab");
  if (!root || !data) return;
  if (!root.__app) root.__app = createApp(root, setStateValue, data);
  root.__app.update(data, setStateValue);
}
