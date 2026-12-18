# 0005 — Tableros públicos con Observable Framework (reemplaza a 0003)

- **Estado:** aceptada
- **Fecha:** 2026-11-23
- **Ámbito:** `dashboards/`, workflow `tableros.yml`, GitHub Pages

## Contexto

ADR 0003 eligió Evidence como generador de sitio estático. Al inicializarlo
(2026-11-23) se encontró que el producto cambió: la plantilla oficial marca
`npm run build` como deprecado; el autoalojamiento documentado es un contenedor
`evidencedev/serve` (servidor con conexión directa a la base, costo de
infraestructura) y el resto pasa por Evidence Studio (de pago, con cuenta).
La línea estática sobrevive como "Legacy Evidence", en desuso. Un servidor
público consultando Neon en vivo gastaría CU-h del plan Free con el tráfico.

## Decisión

Observable Framework (open source, generador estático) en `dashboards/`:
- *Data loaders* en Python (`src/data/*.json.py`) consultan `kpi.*` y `macro.*`
  con el rol `lector` **durante el build**; el sitio publicado es solo HTML/JS/JSON.
- Gráficas con Observable Plot, componentes propios en `src/components/viz.js`
  (tarjeta, líneas con crosshair y tooltip, tabla) y tokens de color por rol
  (paleta validada, modo claro/oscuro).
- Build y despliegue por `tableros.yml` a GitHub Pages: tras cada corrida de
  `extraer` y en cada push a `main` que toque `dashboards/` o `sql/`.
- Dependencias desde `node_modules` (no CDN) para builds reproducibles.

Descartados: Evidence `serve` en contenedor (servidor + base expuesta al
tráfico); sitio estático a mano (reinventa lo que Framework da).

## Consecuencias

- US$0/mes; Neon solo recibe una tanda de consultas por build.
- Frescura = último build (diario tras la carga).
- Las páginas se escriben en Markdown + JS, no en SQL puro: la lógica de datos
  vive en las vistas SQL (`sql/02_macro_vistas.sql`) y los loaders son consultas
  simples. Agregar una serie al tablero exige registrarla en
  `macro.catalogo_series`.
- Secret nuevo en GitHub: `DATABASE_URL_LECTOR`.

## Referencias

ADR 0003 (reemplazado); `dashboards/README.md`; BITACORA 2026-11-23.
