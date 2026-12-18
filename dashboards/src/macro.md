---
title: Pulso macro
---

# Pulso macro

```js
import {tarjeta, lineas, parseFecha, fecha} from "./components/viz.js";
const ultimo = FileAttachment("data/ultimo_valor.json").json();
const diarias = FileAttachment("data/series_diarias.json").json();
const mensuales = FileAttachment("data/series_mensuales.json").json();
const anuales = FileAttachment("data/series_anuales.json").json();
```

```js
const porId = Object.fromEntries(ultimo.map((k) => [k.serie_id, k]));
const d = diarias.map((r) => ({...r, fecha: parseFecha(r.fecha)}));
const m = mensuales.map((r) => ({...r, fecha: parseFecha(r.mes)}));
const a = anuales.map((r) => ({...r, fecha: new Date(r.anio, 0, 1)}));
const corte = (ids) => {
  const f = ids.map((id) => porId[id]?.fecha).filter(Boolean).sort().at(-1);
  return f ? fecha(f) : "—";
};
```

<div class="tarjetas">
${["tpm:IRCBRM01.PA", "trm:CCSP.COP", "ibr:IRIBRM00.ER", "NY.GDP.MKTP.KD.ZG", "FP.CPI.TOTL.ZG"]
  .map((id) => porId[id]).filter(Boolean).map(tarjeta)}
</div>

<div class="grafica">
<h2>Tasa de política monetaria e IBR overnight</h2>
<p class="fuente">Banco de la República (SDMX) · % efectivo anual · corte ${corte(["tpm:IRCBRM01.PA", "ibr:IRIBRM00.ER"])}</p>

```js
resize((width) => lineas(d, {
  width, unidad: "%", y0: true,
  series: [
    {id: "tpm:IRCBRM01.PA", nombre: "TPM", slot: 1},
    {id: "ibr:IRIBRM00.ER", nombre: "IBR overnight", slot: 2},
  ],
}))
```
</div>

<div class="grafica">
<h2>TRM, últimos 3 años</h2>
<p class="fuente">Banco de la República · pesos por dólar · corte ${corte(["trm:CCSP.COP"])}</p>

```js
resize((width) => lineas(d, {width, unidad: "COP", series: [{id: "trm:CCSP.COP", nombre: "TRM", slot: 1}]}))
```
</div>

<div class="grafica">
<h2>Curva TES cero cupón (1, 5 y 10 años)</h2>
<p class="fuente">Banco de la República · % · mensual · corte ${corte(["tes:IRGBRY10.PT"])}</p>

```js
resize((width) => lineas(m.filter((r) => r.fecha >= new Date(2015, 0, 1)), {
  width, unidad: "%",
  series: [
    {id: "tes:IRGBRY01.PT", nombre: "1 año", slot: 1},
    {id: "tes:IRGBRY05.PT", nombre: "5 años", slot: 2},
    {id: "tes:IRGBRY10.PT", nombre: "10 años", slot: 3},
  ],
}))
```
</div>

<div class="grafica">
<h2>Crecimiento del PIB e inflación anual</h2>
<p class="fuente">Banco Mundial (WDI) · % anual · la inflación mensual del DANE está pendiente · corte ${corte(["NY.GDP.MKTP.KD.ZG"])}</p>

```js
resize((width) => lineas(a.filter((r) => r.anio >= 2000), {
  width, unidad: "%", y0: true,
  series: [
    {id: "NY.GDP.MKTP.KD.ZG", nombre: "Crecimiento PIB", slot: 1},
    {id: "FP.CPI.TOTL.ZG", nombre: "Inflación", slot: 2},
  ],
}))
```
</div>

<div class="grafica">
<h2>TRM, historia completa (fin de mes)</h2>
<p class="fuente">Banco de la República · pesos por dólar · desde ${fecha(m.find((r) => r.serie_id === "trm:CCSP.COP")?.mes ?? "1967-01-01")}</p>

```js
resize((width) => lineas(m, {width, unidad: "COP", y0: true, series: [{id: "trm:CCSP.COP", nombre: "TRM", slot: 1}]}))
```
</div>
