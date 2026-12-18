# BACKLOG — datos-colombia

🔴 bloqueante · 🟡 importante · 🟢 mejora · ✅ resuelto (mover a BITACORA con fecha)

## Fase 0 — Arranque

- 🟡 BanRep: catálogo `serie_id` → nombre legible y unidad (p. ej.
  `ibr:IRIBRM00.ER` = IBR overnight efectiva) en `docs/FUENTES.md` o tabla `kpi`.
- 🟡 GDELT: el Mac quedó con 429 repetidos; validar desde GitHub Actions (otra IP).
- 🟡 Banco Mundial intermitente: si persiste, evaluar API alternativa del Banco
  Mundial o dejarlo como fuente semanal con tolerancia a fallas.
- 🔴 Primera corrida manual de `extraer.yml` falló en `cargar`:
  `invalid channel_binding value: "require"` con comilla final → el secret
  `DATABASE_URL` quedó con una `"` sobrante al pegarlo. Corregir el secret
  (Settings → Secrets → DATABASE_URL → Update, sin comillas) y relanzar el
  workflow. **En pausa desde 2026-11-23 14:19.**
- 🟢 Postgres de servicio en `ci.yml` para correr `tests/test_db.py` en CI.
- 🟡 Crear Proyecto en claude.ai "Datos Colombia" con
  `docs/claude/instrucciones-proyecto.md` y sincronizar el repo.
- 🟢 Confirmar `datos-colombia-postgres` en `/mcp` de Claude Code (DBHub ya levanta desde terminal).
- 🟢 Solicitar app token de datos.gov.co.
- 🟢 Código de conducta y etiquetas de issues (`fuente`, `datos`, `buena-primera-tarea`).

## Fase 1 — Fuentes

### Eje: distribución del crecimiento y movilidad social (orden acordado 2026-11-24)

- 🔴 Probar `wid` y `gdim` en el Mac: `probar wid`; descargar GDIM CSV + PDF a
  `data/manual/gdim/` y ajustar `COLUMNAS`/`MEDIDAS` de `gdim.py` al encabezado real.
- 🔴 Revisar el salto WID 2021→2022 del top 1 % (20,9 → 27,0 %): ¿revisión
  metodológica de WID o dato extrapolado? Comparar con wid.world directo.
- 🔴 Probar y cargar `pwt` en el Mac (`probar pwt`, `extraer pwt`, `cargar`).
- 🟡 BanRep índice de salarios reales: listar dataflows desde el Mac y agregar
  el que corresponda a `DATAFLOWS` de `banrep_sdmx.py`.
- 🟢 DANE PTF: tabla de productividad por hora 2005– desde los PDFs, a `data/manual/`, como contraste de PWT.
- 🟢 Pestaña "Productividad vs. ingresos" en el artefacto de desigualdad (índice 1950=100: prod_hora vs comp_hora; labsh).
- 🟡 DANE CNTSI (PIB enfoque ingreso): descarga + parser del anexo; serie
  2005– de participación de salarios / excedente / ingreso mixto.
- 🟡 Paquete Dávalos & Monroy (BM 2025): extraer tablas departamentales a `data/manual/`.
- 🟢 GDIM ingreso (.dta, 2025). 🟢 ECV microdatos. 🟢 Matriz de Contabilidad Social (PDFs).
- 🟢 Pregunta guía 1: PIB per cápita vs. participación salarial vs. top 1 %, índice 2005=100.
- 🟢 Pregunta guía 2: movilidad educativa COL por cohorte vs. región (requiere cargar más países).

- 🟡 BanRep SDMX: validar series de IBR (varios plazos) y agregados monetarios;
  mapear `SUBJECT` → nombre legible en `docs/FUENTES.md`.
- 🟡 Salarios vs. costo de vida: registrar `ipc_*`, `ipvn_*` y `salario_minimo:*`
  en `macro.catalogo_series` (sql/02) y construir el artefacto (años de salario
  mínimo por vivienda, arriendo vs. salario, inflación por nivel de ingreso).
- 🟢 Salario mínimo: cada diciembre agregar el decreto del año siguiente a
  `fuentes/salario_minimo.py` (`probar salario_minimo` avisa si falta).
- 🟡 BanRep SDMX: IPVU e índice de salarios reales — listar dataflows cuando el
  servidor salga de mantenimiento (2026-12-02 respondía "Sitio en Mantenimiento").
- 🟡 DANE mercado laboral (GEIH): desempleo e informalidad mensual desde anexos.
- 🟡 DANE pobreza monetaria y multidimensional (anual) y ECV (anual).
- 🟡 Fedesarrollo ICC / IEC / ICE: carga manual mensual
  (`data/manual/fedesarrollo/eoc.csv`) — no hay API.
- 🟡 GDELT: acumular tono diario (la API cubre una ventana reciente).
  Validar consultas temáticas.
- 🟢 PIB trimestral e ISE mensual (DANE anexos).
- 🟢 FMI (WEO / IFS) como complemento de proyecciones.
- 🟢 DNP TerriData (indicadores municipales).

## Sugeridos (fuera de alcance fase 1)

- 🟢 Google Trends (sin API oficial; librerías no oficiales inestables).
- 🟢 Redes sociales (X / Reddit): APIs de pago o restringidas.
- 🟢 Microdatos ANDA (GEIH, ECV): procesamiento pesado; justificaría AWS (ADR nuevo).

## Publicación

- 🔴 `python -m datos_colombia aplicar-sql` en Neon (02_macro_vistas); secret
  `DATABASE_URL_LECTOR` en GitHub; Settings → Pages → Source: GitHub Actions;
  lanzar `tableros` y revisar el sitio publicado.
- 🟡 Pulso macro: inflación mensual DANE (hoy solo anual WDI) y desempleo GEIH.
- 🟢 `viz.js`: separar etiquetas directas cuando dos series terminan en valores
  cercanos.
- 🟢 Verificar múltiplo de M1/M3 (millones COP) en `catalogo_series`.
- 🟡 Tablero Sentimiento (ICC Fedesarrollo vs tono GDELT): requiere GDELT cargado y CSV de Fedesarrollo.
- 🟢 Tablero Condiciones de vida (pobreza, Gini, ECV): Gini y pobreza WDI ya están en el catálogo.
- 🟢 Calendario de publicaciones (BanRep y DANE) para programar extracciones.
