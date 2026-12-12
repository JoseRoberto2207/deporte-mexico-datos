/* Tablero MOPRADEF — sin dependencias. Datos: data/indicadores.json (generado por src/export_dashboard.py). */
"use strict";

const URB = "Urbano 32 ciudades, 18+";
const NAC = "Nacional, 12+";
const SVGNS = "http://www.w3.org/2000/svg";
const COLOR = { total: "var(--series-1)", Hombre: "var(--series-1)", Mujer: "var(--series-2)", suf: "var(--series-3)" };
const BAND = { total: "var(--band-1)", Hombre: "var(--band-1)", Mujer: "var(--band-2)", suf: "var(--band-3)" };
const SEXOS = [{ key: "Mujer", name: "Mujeres" }, { key: "Hombre", name: "Hombres" }];

let ROWS = [];
let YEAR = 2024;

/* ---------- utilidades ---------- */
const fmt = (v, d = 1) => (v == null || Number.isNaN(v) ? "—" : v.toLocaleString("es-MX", { minimumFractionDigits: d, maximumFractionDigits: d }));
const fmtM = (v) => (v == null ? "—" : (v / 1e6).toLocaleString("es-MX", { maximumFractionDigits: 1 }) + " millones");
function q(f) {
  return ROWS.filter((r) => Object.entries(f).every(([k, v]) => (Array.isArray(v) ? v.includes(r[k]) : r[k] === v)));
}
function one(f) { return q(f)[0]; }
function el(tag, attrs = {}, parent) {
  const n = document.createElementNS(SVGNS, tag);
  for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
  if (parent) parent.appendChild(n);
  return n;
}
function text(parent, x, y, s, attrs = {}) {
  const t = el("text", { x, y, ...attrs }, parent);
  t.textContent = s;
  return t;
}
function roundedBar(x, y, w, h) { // 4px redondeo en el extremo de datos, recto en la base
  const r = Math.min(4, w, h / 2);
  if (w <= 0) return "";
  return `M${x},${y}H${x + w - r}Q${x + w},${y} ${x + w},${y + r}V${y + h - r}Q${x + w},${y + h} ${x + w - r},${y + h}H${x}Z`;
}

/* ---------- tooltip ---------- */
const tip = document.getElementById("tooltip");
function showTip(evt, title, rows) {
  tip.replaceChildren();
  const t = document.createElement("div"); t.className = "t-title"; t.textContent = title; tip.appendChild(t);
  for (const r of rows) {
    const row = document.createElement("div"); row.className = "t-row";
    const key = document.createElement("span"); key.className = "t-key"; key.style.background = r.color; row.appendChild(key);
    const b = document.createElement("b"); b.textContent = r.value; row.appendChild(b);
    const s = document.createElement("span"); s.textContent = r.name; row.appendChild(s);
    tip.appendChild(row);
    if (r.ci) { const c = document.createElement("div"); c.className = "t-ci"; c.textContent = r.ci; tip.appendChild(c); }
  }
  tip.style.display = "block";
  const pt = evt.touches ? evt.touches[0] : evt;
  let x = (pt.clientX ?? 0) + 14, y = (pt.clientY ?? 0) + 14;
  if (evt.type === "focus") { const b = evt.target.getBoundingClientRect(); x = b.right + 8; y = b.top; }
  const w = tip.offsetWidth, h = tip.offsetHeight;
  if (x + w > innerWidth - 8) x = Math.max(8, x - w - 28);
  if (y + h > innerHeight - 8) y = innerHeight - h - 8;
  tip.style.left = x + "px"; tip.style.top = y + "px";
}
const hideTip = () => { tip.style.display = "none"; };

/* ---------- tabla accesible ---------- */
function fillTable(container, headers, rows) {
  const det = container.closest(".card")?.querySelector("details.table") || container;
  det.querySelector("table")?.remove();
  const t = document.createElement("table");
  const thead = t.createTHead().insertRow();
  headers.forEach((h, i) => { const th = document.createElement("th"); th.textContent = h; if (i > 0) th.className = "num"; thead.appendChild(th); });
  const tb = t.createTBody();
  for (const r of rows) {
    const tr = tb.insertRow();
    r.forEach((c, i) => { const td = tr.insertCell(); td.textContent = c; if (i > 0) td.className = "num"; });
  }
  det.appendChild(t);
}

function legend(container, items, kind = "rect") {
  container.replaceChildren();
  for (const it of items) {
    const s = document.createElement("span");
    const i = document.createElement("i"); if (kind === "line") i.className = "line"; i.style.background = it.color;
    s.appendChild(i); s.appendChild(document.createTextNode(it.name)); container.appendChild(s);
  }
}

/* ---------- gráfica de líneas con banda de IC ---------- */
function lineChart(container, series, { yMax = 70, note } = {}) {
  container.replaceChildren();
  const W = 860, H = 330, m = { t: 16, r: 150, b: 32, l: 40 };
  const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": "Gráfica de tendencia" }, container);
  const years = [...new Set(series.flatMap((s) => s.points.map((p) => p.x)))].sort();
  const x = (v) => m.l + ((v - years[0]) / (years.at(-1) - years[0])) * (W - m.l - m.r);
  const y = (v) => m.t + (1 - v / yMax) * (H - m.t - m.b);
  for (let g = 0; g <= yMax; g += 10) {
    el("line", { x1: m.l, x2: W - m.r, y1: y(g), y2: y(g), class: g === 0 ? "axis" : "grid" }, svg);
    text(svg, m.l - 8, y(g) + 4, g + "%", { "text-anchor": "end" });
  }
  years.forEach((yr) => text(svg, x(yr), H - 10, String(yr), { "text-anchor": "middle" }));
  if (note) {
    const xn = x(note.at);
    el("line", { x1: xn, x2: xn, y1: m.t, y2: H - m.b, class: "note-line" }, svg);
    text(svg, xn - 6, m.t + 10, note.label, { "text-anchor": "end" });
  }
  const labelYs = [];
  for (const s of series) {
    const solid = s.points.filter((p) => !p.official);
    const band = solid.filter((p) => p.lo != null);
    if (band.length) {
      const d = band.map((p, i) => `${i ? "L" : "M"}${x(p.x)},${y(p.hi)}`).join("") +
        band.slice().reverse().map((p) => `L${x(p.x)},${y(p.lo)}`).join("") + "Z";
      el("path", { d, fill: s.band, stroke: "none" }, svg);
    }
    el("path", { d: solid.map((p, i) => `${i ? "L" : "M"}${x(p.x)},${y(p.y)}`).join(""), fill: "none", stroke: s.color,
      "stroke-width": 2, "stroke-linejoin": "round", "stroke-linecap": "round" }, svg);
    const off = s.points.find((p) => p.official);
    if (off && solid.length) {
      const last = solid.at(-1);
      el("path", { d: `M${x(last.x)},${y(last.y)}L${x(off.x)},${y(off.y)}`, fill: "none", stroke: s.color, "stroke-width": 2,
        "stroke-dasharray": "4 4" }, svg);
      el("circle", { cx: x(off.x), cy: y(off.y), r: 5, fill: "var(--surface-1)", stroke: s.color, "stroke-width": 2 }, svg);
    }
    const end = s.points.at(-1);
    el("circle", { cx: x(solid.at(-1).x), cy: y(solid.at(-1).y), r: 4, fill: s.color, stroke: "var(--surface-1)", "stroke-width": 2 }, svg);
    labelYs.push({ y: y(end.y), s, end });
  }
  // etiquetas directas al final; si chocan, se separan con línea guía
  labelYs.sort((a, b) => a.y - b.y);
  for (let i = 1; i < labelYs.length; i++) if (labelYs[i].y - labelYs[i - 1].y < 30) labelYs[i].ly = labelYs[i - 1].ly ? labelYs[i - 1].ly + 30 : labelYs[i - 1].y + 30;
  for (const L of labelYs) {
    const ly = L.ly ?? L.y; const ex = x(L.end.x) + 10;
    if (L.ly) el("line", { x1: x(L.end.x) + 6, x2: ex - 2, y1: L.y, y2: ly, stroke: "var(--axis)" }, svg);
    text(svg, ex, ly - 2, fmt(L.end.y) + "%", { class: "val", "font-weight": "600" });
    text(svg, ex, ly + 13, L.s.name);
  }
  // capa de interacción: cruz que se ajusta al año más cercano
  const cross = el("line", { y1: m.t, y2: H - m.b, stroke: "var(--axis)", visibility: "hidden" }, svg);
  const hit = el("rect", { x: m.l, y: m.t, width: W - m.l - m.r, height: H - m.t - m.b, fill: "transparent", tabindex: 0,
    "aria-label": "Explorar valores por año" }, svg);
  const move = (evt) => {
    const pt = svg.createSVGPoint(); const src = evt.touches ? evt.touches[0] : evt;
    pt.x = src.clientX; pt.y = src.clientY;
    const loc = pt.matrixTransform(svg.getScreenCTM().inverse());
    const yr = years.reduce((a, b) => (Math.abs(x(b) - loc.x) < Math.abs(x(a) - loc.x) ? b : a));
    cross.setAttribute("x1", x(yr)); cross.setAttribute("x2", x(yr)); cross.setAttribute("visibility", "visible");
    const rows = series.map((s) => {
      const p = s.points.find((pp) => pp.x === yr);
      return p && { color: s.color, name: s.name, value: fmt(p.y) + "%",
        ci: p.official ? "Tabulado oficial INEGI" : p.lo != null ? `IC 90%: ${fmt(p.lo)}–${fmt(p.hi)}` : "" };
    }).filter(Boolean);
    showTip(evt, String(yr), rows);
  };
  hit.addEventListener("pointermove", move);
  hit.addEventListener("pointerleave", () => { cross.setAttribute("visibility", "hidden"); hideTip(); });
  hit.addEventListener("blur", hideTip);
}

/* ---------- barras horizontales agrupadas ---------- */
function hbar(container, cats, groups, { max, sort = true, unit = "%" } = {}) {
  container.replaceChildren();
  if (sort) cats = cats.slice().sort((a, b) => (groups[0].vals[b]?.v ?? -1) - (groups[0].vals[a]?.v ?? -1));
  const W = 520, m = { l: 4, r: 56 }, barH = groups.length > 1 ? 12 : 16, gap = 2, labelH = 18, rowPad = 12;
  const rowH = labelH + groups.length * barH + (groups.length - 1) * gap + rowPad;
  const H = cats.length * rowH + 4;
  const mx = max ?? Math.max(10, ...groups.flatMap((g) => cats.map((c) => g.vals[c]?.hi ?? g.vals[c]?.v ?? 0))) * 1.08;
  const xs = (v) => m.l + (v / mx) * (W - m.l - m.r);
  const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": "Gráfica de barras" }, container);
  el("line", { x1: m.l, x2: m.l, y1: 0, y2: H, class: "axis" }, svg);
  cats.forEach((c, i) => {
    const y0 = i * rowH;
    text(svg, m.l + 2, y0 + 13, c, { class: "cat" });
    groups.forEach((g, j) => {
      const d = g.vals[c]; if (!d) return;
      const by = y0 + labelH + j * (barH + gap);
      const w = Math.max(0, xs(d.v) - m.l);
      const bar = el("path", { d: roundedBar(m.l + 1, by, w, barH), fill: g.color, class: "mark", tabindex: 0,
        "aria-label": `${c}, ${g.name}: ${fmt(d.v)}${unit}` }, svg);
      if (d.lo != null) {
        const cy = by + barH / 2;
        el("line", { x1: xs(d.lo), x2: xs(d.hi), y1: cy, y2: cy, class: "ci" }, svg);
        el("line", { x1: xs(d.lo), x2: xs(d.lo), y1: cy - 3, y2: cy + 3, class: "ci" }, svg);
        el("line", { x1: xs(d.hi), x2: xs(d.hi), y1: cy - 3, y2: cy + 3, class: "ci" }, svg);
      }
      text(svg, Math.max(xs(d.v), d.hi != null ? xs(d.hi) : 0) + 6, by + barH - 2, fmt(d.v) + unit, { class: "val" });
      const hitR = el("rect", { x: m.l, y: by - 1, width: W - m.l, height: barH + 2, fill: "transparent" }, svg);
      const show = (evt) => showTip(evt, c, [{ color: g.color, name: g.name, value: fmt(d.v) + unit,
        ci: d.official ? "Tabulado oficial INEGI" : d.lo != null ? `IC 90%: ${fmt(d.lo)}–${fmt(d.hi)} · n=${d.n}` : "" }]);
      for (const t of [hitR, bar]) {
        t.addEventListener("pointermove", show); t.addEventListener("pointerleave", hideTip);
      }
      bar.addEventListener("focus", show); bar.addEventListener("blur", hideTip);
    });
  });
  fillTable(container, ["Categoría", ...groups.map((g) => g.name + ` (${unit})`)],
    cats.map((c) => [c, ...groups.map((g) => (g.vals[c] ? fmt(g.vals[c].v) + (g.vals[c].lo != null ? ` (${fmt(g.vals[c].lo)}–${fmt(g.vals[c].hi)})` : "") : "—"))]));
}

function toVals(rows, key = "categoria") {
  const o = {};
  for (const r of rows) o[r[key]] = { v: r.valor, lo: r.li90, hi: r.ls90, n: r.n, official: r.se_metodo === "tabulado oficial INEGI" };
  return o;
}

/* ---------- secciones ---------- */
function renderTiles() {
  const box = document.getElementById("tiles"); box.replaceChildren();
  const g = (u, ind, grupo = "Total", cat = "Sí", anio = 2025) => one({ anio, universo: u, indicador: ind, grupo, categoria: cat });
  const a25 = g(URB, "Activos físicamente"), a24 = g(URB, "Activos físicamente", "Total", "Sí", 2024);
  const s25 = g(URB, "Nivel suficiente (% de los activos)"), s24 = g(URB, "Nivel suficiente (% de los activos)", "Total", "Sí", 2024);
  const p25 = g(URB, "Activos con nivel suficiente (% de la población)");
  const n25 = g(NAC, "Activos físicamente"), tc = g(NAC, "Activos en tiempo libre o comprometido");
  const nm = g(NAC, "Activos físicamente", "Mujeres"), nh = g(NAC, "Activos físicamente", "Hombres");
  const delta = (a, b) => { const d = a.valor - b.valor; return { cls: d > 0 ? "up" : "", txt: `${d > 0 ? "▲ +" : "▼ "}${fmt(d)} pp vs. 2024*` }; };
  const tiles = [
    { label: "Adultos que practican deporte o ejercicio (32 ciudades, 18+)", value: fmt(a25.valor) + "%", delta: delta(a25, a24), src: "INEGI, MOPRADEF 2025" },
    { label: "De quienes practican, con nivel suficiente (criterio OMS)", value: fmt(s25.valor) + "%", delta: delta(s25, s24), src: "INEGI, MOPRADEF 2025" },
    { label: "Adultos activos con nivel suficiente, sobre el total", value: fmt(p25.valor) + "%", delta: { cls: "", txt: "≈ 1 de cada 4 adultos urbanos" }, src: "Cálculo con tabulado INEGI 2025" },
    { label: "Población de 12+ activa en tiempo libre (nacional)", value: fmt(n25.valor) + "%", delta: { cls: "", txt: fmtM(n25.personas) + " de personas" }, src: "INEGI, MOPRADEF 2025" },
    { label: "Activos en tiempo libre o en trabajo, escuela u hogar (12+)", value: fmt(tc.valor) + "%", delta: { cls: "", txt: "Nuevo indicador 2025" }, src: "INEGI, MOPRADEF 2025" },
    { label: "Brecha de género (12+, hombres − mujeres)", value: fmt(nh.valor - nm.valor) + " pp", delta: { cls: "", txt: `Hombres ${fmt(nh.valor)}% · Mujeres ${fmt(nm.valor)}%` }, src: "INEGI, MOPRADEF 2025" },
  ];
  for (const t of tiles) {
    const d = document.createElement("div"); d.className = "tile";
    for (const [cls, val] of [["label", t.label], ["value", t.value], ["delta " + t.delta.cls, t.delta.txt], ["src", t.src]]) {
      const n = document.createElement("div"); n.className = cls; n.textContent = val; d.appendChild(n);
    }
    box.appendChild(d);
  }
  const foot = document.createElement("p"); foot.className = "tile src"; foot.style.gridColumn = "1/-1"; foot.style.border = "none"; foot.style.background = "none"; foot.style.padding = "0";
  foot.textContent = "* 2025 se levantó en junio con cuestionario renovado (antes: noviembre); la comparación con 2024 es indicativa.";
  box.appendChild(foot);
}

function seriesFor(indicador, grupo, name, colorKey) {
  const pts = q({ universo: URB, indicador, grupo }).filter((r) => r.categoria === "Sí")
    .map((r) => ({ x: r.anio, y: r.valor, lo: r.li90, hi: r.ls90, official: r.se_metodo === "tabulado oficial INEGI" }))
    .sort((a, b) => a.x - b.x);
  return { name, color: COLOR[colorKey], band: BAND[colorKey], points: pts };
}

function renderTrend(mode) {
  const series = mode === "sexo"
    ? [seriesFor("Activos físicamente", "Hombre", "Hombres", "Hombre"), seriesFor("Activos físicamente", "Mujer", "Mujeres", "Mujer")]
    : [seriesFor("Activos físicamente", "Total", "Activos físicamente", "total"),
       seriesFor("Activos con nivel suficiente (% de la población)", "Total", "Activos con nivel suficiente", "suf")];
  // 2025 por sexo viene etiquetado "Hombres"/"Mujeres" en el tabulado
  if (mode === "sexo") {
    for (const [s, lbl] of [[series[0], "Hombres"], [series[1], "Mujeres"]]) {
      const r = one({ anio: 2025, universo: URB, indicador: "Activos físicamente", grupo: lbl });
      if (r) s.points.push({ x: 2025, y: r.valor, official: true });
    }
  }
  legend(document.getElementById("trend-legend"), series, "line");
  lineChart(document.getElementById("trend-chart"), series, { yMax: 60, note: { at: 2024.5, label: "Cambio metodológico" } });
  const years = [...new Set(series.flatMap((s) => s.points.map((p) => p.x)))].sort();
  fillTable(document.getElementById("trend-table"), ["Año", ...series.map((s) => s.name + " (%)")],
    years.map((yr) => [String(yr), ...series.map((s) => { const p = s.points.find((pp) => pp.x === yr); return p ? fmt(p.y) + (p.lo != null ? ` (${fmt(p.lo)}–${fmt(p.hi)})` : " (oficial)") : "—"; })]));
}

function renderGaps() {
  const base = { anio: YEAR, universo: URB, indicador: "Activos físicamente", categoria: "Sí" };
  const blk = (desag) => toVals(q({ ...base, desagregacion: desag }), "grupo");
  const raw = blk("Sexo");
  const sexo = { Mujeres: raw.Mujer, Hombres: raw.Hombre };
  hbar(document.getElementById("gap-sexo"), ["Mujeres", "Hombres"], [{ name: "% activos", color: COLOR.total, vals: sexo }], { max: 70, sort: false });
  hbar(document.getElementById("gap-edad"), ["18 a 29", "30 a 44", "45 a 59", "60 y más"], [{ name: "% activos", color: COLOR.total, vals: blk("Grupo de edad") }], { max: 70, sort: false });
  hbar(document.getElementById("gap-esc"), ["Básica o menos", "Media superior", "Superior"], [{ name: "% activos", color: COLOR.total, vals: blk("Escolaridad") }], { max: 70, sort: false });
  const suf = toVals(q({ anio: YEAR, universo: URB, indicador: "Nivel de suficiencia (activos)", desagregacion: "Total" }));
  hbar(document.getElementById("suf"), ["Suficiente", "Insuficiente", "No declarado"], [{ name: "% de activos", color: COLOR.suf, vals: suf }], { max: 100, sort: false });
}

function bySex(indicador, el_, universo = URB, anio = YEAR) {
  const groups = SEXOS.map((s) => ({ name: s.name, color: COLOR[s.key],
    vals: toVals(q({ anio, universo, indicador, desagregacion: "Sexo", grupo: [s.key, s.name] })) }));
  const total = toVals(q({ anio, universo, indicador, desagregacion: "Total" }));
  const cats = Object.keys(total).sort((a, b) => total[b].v - total[a].v);
  hbar(document.getElementById(el_), cats, groups, { sort: false });
}

function simple(indicador, el_, color = COLOR.total) {
  const vals = toVals(q({ anio: YEAR, universo: URB, indicador, desagregacion: "Total" }));
  hbar(document.getElementById(el_), Object.keys(vals), [{ name: "%", color, vals }]);
}

function renderMicroSections() {
  renderGaps();
  bySex("Razón de abandono (inactivos que alguna vez practicaron)", "bar-abandono");
  bySex("Razón de no practicar (inactivos que nunca practicaron)", "bar-nunca");
  simple("Qué necesitaría para practicar (inactivos)", "bar-necesita");
  simple("Antecedente de práctica (inactivos)", "bar-antecedente");
  bySex("Motivo principal (activos)", "bar-motivo");
  bySex("Lugar de práctica (activos)", "bar-lugar");
  simple("Principal influencia (activos)", "bar-influencia");
  const inst = toVals(q({ anio: YEAR, universo: URB, indicador: "Hay instalaciones públicas en la colonia (activos)", desagregacion: "Total" }));
  const cond = toVals(q({ anio: YEAR, universo: URB, indicador: "Condición de las instalaciones públicas (activos)", desagregacion: "Total" }));
  const v = {};
  for (const [k, d] of Object.entries(inst)) v["Hay instalaciones: " + k] = d;
  for (const [k, d] of Object.entries(cond)) v["Condición: " + k] = d;
  hbar(document.getElementById("bar-inst"), Object.keys(v), [{ name: "%", color: COLOR.total, vals: v }], { sort: false, max: 100 });
}

function renderNacional() {
  const edades = ["12 a 19 años", "20 a 29 años", "30 a 39 años", "40 a 49 años", "50 a 59 años", "60 años y más"];
  const groups = SEXOS.map((s) => ({ name: s.name, color: COLOR[s.key],
    vals: toVals(q({ anio: 2025, universo: NAC, indicador: "Activos físicamente", desagregacion: `Grupo de edad · ${s.name}` }), "grupo") }));
  hbar(document.getElementById("nac-edad"), edades, groups, { sort: false, max: 70 });
  bySex("Razón principal de inactividad (inactivos)", "nac-razones", NAC, 2025);
  const tl = toVals(q({ anio: 2025, universo: NAC, indicador: "Activos físicamente", desagregacion: ["Total", "Sexo"] }), "grupo");
  const tc = toVals(q({ anio: 2025, universo: NAC, indicador: "Activos en tiempo libre o comprometido", desagregacion: ["Total", "Sexo"] }), "grupo");
  const tcg = [{ name: "Solo tiempo libre", color: COLOR.total, vals: tl }, { name: "Tiempo libre o comprometido", color: COLOR.suf, vals: tc }];
  legend(document.getElementById("nac-tc-legend"), tcg);
  hbar(document.getElementById("nac-tc"), ["Total", "Mujeres", "Hombres"], tcg, { sort: false, max: 100 });
  const inst = toVals(q({ anio: 2025, universo: NAC, indicador: "Condición de las instalaciones públicas", desagregacion: "Total" }));
  hbar(document.getElementById("nac-inst"), ["Buenas", "Regulares", "Malas", "No sabe"], [{ name: "%", color: COLOR.total, vals: inst }], { sort: false, max: 100 });
}

function renderFindings() {
  const g = (f) => one(f)?.valor;
  const a13 = g({ anio: 2013, universo: URB, indicador: "Activos físicamente", grupo: "Total" });
  const a24 = g({ anio: 2024, universo: URB, indicador: "Activos físicamente", grupo: "Total" });
  const m24 = g({ anio: 2024, universo: URB, indicador: "Activos físicamente", grupo: "Mujer" });
  const h24 = g({ anio: 2024, universo: URB, indicador: "Activos físicamente", grupo: "Hombre" });
  const sup = g({ anio: 2024, universo: URB, indicador: "Activos físicamente", grupo: "Superior" });
  const bas = g({ anio: 2024, universo: URB, indicador: "Activos físicamente", grupo: "Básica o menos" });
  const tiempo = g({ anio: 2024, universo: URB, indicador: "Razón de abandono (inactivos que alguna vez practicaron)", desagregacion: "Total", categoria: "Falta de tiempo" });
  const cuid = g({ anio: 2025, universo: NAC, indicador: "Razón principal de inactividad (inactivos)", grupo: "Mujeres", categoria: "Cansancio o falta de tiempo por labores domésticas o de cuidados" });
  const pub = g({ anio: 2025, universo: NAC, indicador: "Lugar de práctica (activos)", categoria: "En lugares públicos" });
  const salud = g({ anio: 2025, universo: NAC, indicador: "Motivo principal (activos)", grupo: "Total", categoria: "Salud" });
  const teen = g({ anio: 2025, universo: NAC, indicador: "Activos físicamente", desagregacion: "Grupo de edad · Mujeres", grupo: "12 a 19 años" });
  const teenH = g({ anio: 2025, universo: NAC, indicador: "Activos físicamente", desagregacion: "Grupo de edad · Hombres", grupo: "12 a 19 años" });
  const items = [
    ["Una década sin avance", `En 2013, ${fmt(a13)}% de los adultos urbanos era activo; en 2024, ${fmt(a24)}%. Más de la mitad de la población adulta no practica deporte ni ejercicio en su tiempo libre.`],
    ["La brecha de género persiste", `En 2024, ${fmt(h24)}% de los hombres y ${fmt(m24)}% de las mujeres eran activos. Entre adolescentes de 12 a 19 años (2025) la brecha es aún mayor: ${fmt(teenH)}% vs. ${fmt(teen)}%.`],
    ["El tiempo es la barrera nº 1", `${fmt(tiempo)}% de quienes dejaron de practicar lo atribuye a falta de tiempo (2024). En 2025, ${fmt(cuid)}% de las mujeres inactivas cita cansancio o falta de tiempo por labores domésticas o de cuidados.`],
    ["Desigualdad por escolaridad", `Con educación superior, ${fmt(sup)}% es activo; con educación básica o menos, ${fmt(bas)}% (2024). Los programas comunitarios de bajo costo tienen mayor espacio de impacto.`],
    ["El espacio público importa", `${fmt(pub)}% de quienes practican lo hace en parques, calles, campos o plazas (2025). Mantener y activar estos espacios beneficia a la mayoría.`],
    ["La salud motiva más que la diversión", `${fmt(salud)}% practica principalmente por salud (2025). Mensajes y alianzas con el sector salud pueden ampliar la convocatoria.`],
  ];
  const box = document.getElementById("findings"); box.replaceChildren();
  for (const [h, p] of items) {
    const c = document.createElement("div"); c.className = "card";
    const h3 = document.createElement("h3"); h3.textContent = h; const pp = document.createElement("p"); pp.textContent = p;
    c.append(h3, pp); box.appendChild(c);
  }
}

function renderSources(fuentes) {
  const tb = document.querySelector("#src-table tbody"); tb.replaceChildren();
  for (const f of fuentes) {
    const tr = tb.insertRow();
    tr.insertCell().textContent = f.archivo;
    const a = document.createElement("a"); a.href = f.url; a.textContent = f.url; a.rel = "noopener";
    tr.insertCell().appendChild(a);
    const c = tr.insertCell(); c.textContent = (f.sha256 || "").slice(0, 16) + "…"; c.title = f.sha256 || "";
  }
}

function renderAll() { renderMicroSections(); }

/* ---------- arranque ---------- */
async function init() {
  const res = await fetch("data/indicadores.json");
  const data = await res.json();
  ROWS = data.filas.map((r) => Object.fromEntries(data.columnas.map((c, i) => [c, r[i]])));
  document.getElementById("badge-gen").textContent = "Actualizado: " + data.generado;
  const sel = document.getElementById("f-year");
  const years = [...new Set(q({ universo: URB, indicador: "Activos físicamente" }).filter((r) => r.se_metodo !== "tabulado oficial INEGI").map((r) => r.anio))].sort((a, b) => b - a);
  for (const yr of years) { const o = document.createElement("option"); o.value = yr; o.textContent = yr; sel.appendChild(o); }
  YEAR = years[0]; sel.value = YEAR;
  sel.addEventListener("change", () => { YEAR = Number(sel.value); renderAll(); });
  document.querySelectorAll("[data-sexlegend]").forEach((n) => legend(n, SEXOS.map((s) => ({ name: s.name, color: COLOR[s.key] }))));
  const seg = document.getElementById("trend-mode");
  seg.addEventListener("click", (e) => {
    const b = e.target.closest("button"); if (!b) return;
    seg.querySelectorAll("button").forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
    renderTrend(b.dataset.v);
  });
  document.getElementById("theme").addEventListener("click", () => {
    const root = document.documentElement;
    const dark = root.dataset.theme ? root.dataset.theme === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
    root.dataset.theme = dark ? "light" : "dark";
  });
  renderTiles();
  renderTrend("total");
  renderAll();
  renderNacional();
  renderFindings();
  renderSources(data.fuentes);
}
init().catch((e) => { console.error(e); document.querySelector("main").prepend(Object.assign(document.createElement("p"), { textContent: "No se pudieron cargar los datos." })); });
