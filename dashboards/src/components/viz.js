// Componentes de visualización (método dataviz): tarjeta de cifra, línea con
// crosshair + tooltip, tabla. Colores por rol via CSS custom properties
// (ver styles.css); las series reciben un slot fijo, nunca por posición.

import * as Plot from "@observablehq/plot";

// `html` mínimo (tagged template → DOM): evita depender de htl fuera de las páginas.
// Valores: Node, arrays de Node/strings, o texto (escapado).
function html(strings, ...values) {
  const marcas = [];
  let s = strings[0];
  values.forEach((v, i) => {
    const vals = Array.isArray(v) ? v : [v];
    s += vals.map((x) => {
      if (x instanceof Node) { marcas.push(x); return `<!--viz-${marcas.length - 1}-->`; }
      return String(x ?? "").replace(/[&<>"]/g, (c) => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c]));
    }).join("") + strings[i + 1];
  });
  const tpl = document.createElement("template");
  tpl.innerHTML = s.trim();
  const it = document.createNodeIterator(tpl.content, NodeFilter.SHOW_COMMENT);
  let c; const pend = [];
  while ((c = it.nextNode())) { const m = /^viz-(\d+)$/.exec(c.data); if (m) pend.push([c, marcas[+m[1]]]); }
  pend.forEach(([c, n]) => c.replaceWith(n));
  return tpl.content.childNodes.length === 1 ? tpl.content.firstChild : tpl.content;
}

const fmtFecha = new Intl.DateTimeFormat("es-CO", {year: "numeric", month: "short", day: "numeric"});
const fmtMes = new Intl.DateTimeFormat("es-CO", {year: "numeric", month: "short"});

export function fmtNum(v, unidad = "") {
  if (v == null) return "—";
  const abs = Math.abs(v);
  const dec = abs >= 1000 ? 0 : abs >= 100 ? 1 : 2;
  return v.toLocaleString("es-CO", {minimumFractionDigits: dec, maximumFractionDigits: dec});
}

export function fecha(d) {
  return fmtFecha.format(d instanceof Date ? d : new Date(d + "T00:00:00"));
}

export function parseFecha(s) {
  return new Date(s.slice(0, 10) + "T00:00:00");
}

/** Tarjeta de cifra: último valor, fecha de corte y variación frente al dato anterior. */
export function tarjeta(k) {
  const var_ = k.variacion;
  const signo = var_ == null ? "" : var_ > 0 ? "▲" : var_ < 0 ? "▼" : "=";
  const clase = var_ == null ? "" : var_ > 0 ? "sube" : var_ < 0 ? "baja" : "";
  return html`<div class="tarjeta">
    <div class="tarjeta-nombre">${k.nombre}</div>
    <div class="tarjeta-valor">${fmtNum(k.valor)} <span class="tarjeta-unidad">${k.unidad}</span></div>
    <div class="tarjeta-pie">
      <span class="${clase}">${signo} ${var_ == null ? "" : fmtNum(var_)} </span>
      <span class="muted">frente a ${k.fecha_anterior ? fecha(k.fecha_anterior) : "—"} · corte ${fecha(k.fecha)}</span>
    </div>
  </div>`;
}

/**
 * Línea(s) con crosshair y tooltip. series: [{id, nombre, slot}], datos: [{serie_id, fecha(Date), valor}].
 * Una serie: sin leyenda (el título la nombra). ≥2: leyenda + etiqueta directa al final.
 */
export function lineas(datos, {series, titulo, unidad = "", width, height = 300, y0 = false} = {}) {
  const ids = series.map((s) => s.id);
  const nombres = Object.fromEntries(series.map((s) => [s.id, s.nombre]));
  // Plot necesita colores concretos: se leen los tokens del CSS en tiempo de ejecución
  // (así respetan el modo claro/oscuro sin duplicar la paleta aquí).
  const css = getComputedStyle(document.documentElement);
  const token = (n) => css.getPropertyValue(n).trim();
  const colores = series.map((s) => token(`--series-${s.slot}`));
  const d = datos.filter((r) => ids.includes(r.serie_id) && r.valor != null);
  const ultimos = series.map((s) => d.filter((r) => r.serie_id === s.id).at(-1)).filter(Boolean);
  return Plot.plot({
    title: titulo,
    width,
    height,
    marginLeft: 56,
    marginRight: series.length > 1 ? 110 : 20,
    style: {fontFamily: "inherit", background: "transparent"},
    x: {label: null, grid: false},
    y: {label: unidad, grid: true, zero: y0, tickFormat: (v) => fmtNum(v)},
    color: {domain: ids, range: colores, legend: series.length > 1, tickFormat: (id) => nombres[id]},
    marks: [
      Plot.ruleY([0], {stroke: token("--axis"), strokeOpacity: 0.6}),
      Plot.lineY(d, {x: "fecha", y: "valor", stroke: "serie_id", strokeWidth: 2, curve: "monotone-x"}),
      series.length > 1
        ? Plot.text(ultimos, {x: "fecha", y: "valor", text: (r) => nombres[r.serie_id], dx: 6, textAnchor: "start", fill: token("--text-secondary"), fontSize: 11})
        : null,
      Plot.ruleX(d, Plot.pointerX({x: "fecha", stroke: token("--text-secondary"), strokeOpacity: 0.4})),
      Plot.dot(d, Plot.pointerX({x: "fecha", y: "valor", z: "serie_id", stroke: "serie_id", fill: token("--surface-1"), r: 4, strokeWidth: 2})),
      Plot.tip(d, Plot.pointerX({
        x: "fecha", y: "valor", z: "serie_id",
        title: (r) => `${nombres[r.serie_id]}\n${fecha(r.fecha)}\n${fmtNum(r.valor)} ${unidad}`,
        fill: token("--surface-1"), stroke: token("--border"),
      })),
    ],
  });
}

export function tabla(filas, columnas) {
  return html`<table class="tabla">
    <thead><tr>${columnas.map((c) => html`<th>${c.titulo}</th>`)}</tr></thead>
    <tbody>${filas.map((f) => html`<tr>${columnas.map((c) => html`<td class="${c.num ? "num" : ""}">${c.fmt ? c.fmt(f[c.campo], f) : f[c.campo] ?? "—"}</td>`)}</tr>`)}</tbody>
  </table>`;
}

export {fmtMes};
