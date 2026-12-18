---
title: Datos Colombia
toc: false
---

# Datos Colombia

Observatorio abierto de datos macroeconómicos, de sentimiento y de condiciones
de vida de Colombia, construido solo con fuentes públicas. Cada cifra muestra su
fuente y su fecha de corte.

```js
const frescura = FileAttachment("data/frescura.json").json();
```

```js
import {tabla, fecha} from "./components/viz.js";
```

## Tableros

- [**Pulso macro**](./macro): tasa de política, TRM, IBR, TES, crecimiento e inflación.
- Sentimiento (índice de confianza del consumidor y tono de noticias): en construcción.
- Condiciones de vida (pobreza, Gini, desempleo): en construcción.

## Frescura de los datos

${tabla(frescura, [
  {campo: "fuente", titulo: "Fuente"},
  {campo: "series_publicadas", titulo: "Series publicadas", num: true},
  {campo: "filas", titulo: "Observaciones", num: true, fmt: (v) => Number(v).toLocaleString("es-CO")},
  {campo: "ultima_fecha", titulo: "Último dato", fmt: fecha},
  {campo: "ultima_extraccion", titulo: "Última extracción", fmt: (v) => new Date(v).toLocaleString("es-CO", {dateStyle: "medium", timeStyle: "short"})},
])}

<p class="muted">Este sitio se reconstruye a diario con los datos cargados por el
pipeline. Fuentes y términos de uso: ver <a href="./fuentes">Fuentes</a>.</p>
