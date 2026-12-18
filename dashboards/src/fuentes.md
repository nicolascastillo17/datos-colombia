---
title: Fuentes y frescura
---

# Fuentes y frescura

```js
import {tabla, fecha} from "./components/viz.js";
const ultimo = FileAttachment("data/ultimo_valor.json").json();
```

Series publicadas, con su último dato. El catálogo completo, los métodos de
acceso y los términos de uso de cada fuente están en
[`docs/FUENTES.md`](https://github.com/nicolascastillo17/datos-colombia/blob/main/docs/FUENTES.md).

${tabla(ultimo, [
  {campo: "tema", titulo: "Tema"},
  {campo: "nombre", titulo: "Serie"},
  {campo: "serie_id", titulo: "Identificador"},
  {campo: "unidad", titulo: "Unidad"},
  {campo: "frecuencia", titulo: "Frecuencia"},
  {campo: "fecha", titulo: "Último dato", fmt: fecha},
  {campo: "valor", titulo: "Valor", num: true, fmt: (v) => v?.toLocaleString("es-CO", {maximumFractionDigits: 2})},
])}

## Fuentes

| Fuente | Acceso | Términos |
|---|---|---|
| Banco de la República | Servicios web SDMX | Datos públicos del banco central |
| datos.gov.co | API SODA (Socrata) | Datos abiertos del Estado colombiano |
| Banco Mundial | API v2 (WDI) | CC BY 4.0 |
| DANE | Anexos publicados | Datos públicos; parser en construcción |
| Fedesarrollo | Boletín mensual (carga manual) | Uso con cita de la fuente |
| GDELT | DOC 2.0 API | Uso libre con atribución |
