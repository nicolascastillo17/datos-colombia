# BITÁCORA — datos-colombia

Registro cronológico (más reciente arriba). Cada entrada: qué pasó, por qué,
qué quedó pendiente. Formato:

```
## AAAA-MM-DD — título corto
**Fase:** extracción | carga | transformación | publicación | infraestructura | docs
**Qué pasó:** …
**Por qué:** …
**Pendiente:** … (→ BACKLOG)
```

---

## 2026-12-02 — IPC por divisiones, subclases y niveles de ingreso (DANE)

**Fase:** extracción

- Pregunta nueva: salarios vs. costo de vida (vivienda). Orden acordado:
  (1) IPC por divisiones, (2) IPVN, (3) salario mínimo histórico, (4) IPVU e
  índice de salarios vía SDMX BanRep.
- Hallazgo: el DANE no publica series históricas por división. El anexo
  `Variacion` solo trae el IPC total (una hoja, 2003+); el anexo `Indices` el
  índice de empalme total; el anexo general `anex-IPC-<mes><año>.xlsx` trae
  divisiones, grupos, subclases y niveles de ingreso **solo del mes de
  proceso**, más agregados históricos 2009+ (sin alimentos, energéticos,
  servicios, durables…). La historia por división se reconstruye bajando un
  anexo por mes desde 2019-01 (canasta COICOP, base dic-2018).
- Patrones de URL cambian por época (2019–abr-2023 `investigaciones/boletines/
  ipc/anexo_ipc_<mes><aa>.xlsx`; may-2023–2024 `operaciones/IPC/anex-IPC-…`;
  2025+ con carpeta de mes). Se obtuvieron de los `href` de la página
  "IPC histórico" (los carga con JavaScript; `curl` + `grep` desde el Mac).
- El DANE devuelve **429** tras ~30 descargas seguidas: la descarga va con
  pausa de 4 s, solo baja lo que falta y reporta Aviso si quedó bloqueada.
  Primera corrida: 63 de 94 meses; el resto en una segunda pasada.
- `fuentes/dane_ipc.py`: localiza las hojas por encabezado (su número cambió
  en 2020), parsea grupos (códigos de 8 dígitos; divisiones = `xx000000`),
  subclases (índice + variaciones; 2019 trae Año/Mes/Ciudad delante) y niveles
  de ingreso (pobres, vulnerables, clase media, ingresos altos, total). Series
  `ipc_grupos`, `ipc_subclases`, `ipc_ingreso`, `ipc_agregados`, `ipc_total`.
  Nombres código → descripción en `data/raw/dane/ipc_nombres/nombres.csv`.
  Subclase clave para vivienda: `04130100` Arriendo efectivo, `04230100`
  Arriendo imputado; división `04000000` Alojamiento y servicios públicos.
- Probado contra anexos reales de 2019-01, 2020-01, 2022-01, 2025-01 y
  2026-10: 1.091 observaciones por mes, sin serie_id duplicados; 2019 trae
  `nd` en las variaciones anuales (sin historia COICOP), que queda NULL.
- SDMX de BanRep en mantenimiento ("Sitio en Mantenimiento") el 2026-12-02:
  el listado de dataflows de salarios/IPVU sigue pendiente.

**Por qué:** sin series por división no hay inflación de vivienda ni de
hogares de bajos ingresos, que es el núcleo de la pregunta salarios vs. costo
de vida.

- Segunda pasada de `extraer dane_ipc`: 94/94 meses (2019-01 → 2026-10),
  109.118 filas cargadas a Neon (1.121 series). Arriendo efectivo promedia
  6,46 % anual en 2024-26 vs. 5,88 % el IPC total; pobres 5,63 % vs. ingresos
  altos 6,03 %.
- IPVN (`fuentes/dane_ipvn.py`): los anexos de índices de la última publicación
  traen la historia completa (2016-I+, base IV-2020 = 100) y el anexo general
  las variaciones desde 2004-I. Conjuntos `ipvn_total` (variaciones total /
  apartamentos / casas), `ipvn_areas`, `ipvn_destinos`, `ipvn_estratos`
  (bajo / medio / alto por municipio). Trimestre = primer día del trimestre;
  "(-)" → NULL. Publicación III-2026 del 20-nov-2026. Probado con los 4 xlsx
  reales: 4.732 observaciones, sin duplicados.

- IPVN cargado a Neon: 4.732 filas (`extraer dane_ipvn` + `cargar`).
- Salario mínimo (`fuentes/salario_minimo.py`, fuente `mintrabajo`): sin API ni
  archivo oficial (BanRep lo sirve en un visor SAS); la tabla 1984–2026 con el
  decreto de cada año va embebida en el módulo y se actualiza a mano cada
  diciembre. Series `smmlv`, `auxilio_transporte`, `smmlv_con_auxilio`,
  `smmlv.var_anual`. 1985 difiere entre compilaciones (13.558 vs. 13.588):
  se usa 13.558. `probar` avisa si falta el decreto del año en curso.

**Pendiente:** cargar salario mínimo a Neon, catálogo de series en `sql/02`,
artefacto salarios vs. costo de vida, SDMX BanRep (IPVU, índice de salarios).

## 2026-12-02 — Productividad vs. ingresos: módulo PWT (Dataverse)

**Fase:** extracción

- Pregunta nueva: ¿los ingresos del trabajo siguen a la productividad? (gráfica
  EPI para Colombia). Fuente: Penn World Table 11.0. Primer intento vía los
  `.txt` de FRED: desde 2026 redirigen (301) a páginas HTML, descartado.
  Se usa el xlsx oficial en DataverseNL (`datafile/554105`, hoja Data,
  `countrycode`), leído con openpyxl: `rgdpo`, `emp`, `avh`, `labsh`, 1950–2023.
  Cargado a Neon: 518 filas.
- `fuentes/pwt.py` calcula las derivadas por identidad contable:
  `prod_hora = rgdpo/(emp·avh)`, `comp_hora = prod_hora·labsh`; la brecha entre
  ambas es el cambio de la participación laboral. labsh 2023 = 0,478
  (2020: 0,538; 1950: 0,472).
- `a_float` acepta "." (faltante de FRED) y "NA".
- Artefacto de desigualdad y movilidad publicado el 2026-11-24; hallazgos:
  MU050 en escala 0–100; salto WID top 1 % 2022 pendiente de contraste.
- BanRep SDMX y datacatalog siguen inalcanzables desde Claude: la prueba de
  `pwt` y el listado de dataflows de salarios van por la terminal del Mac.

## 2026-11-24 — Exploración con artefacto; fuentes de desigualdad y movilidad

**Fase:** publicación / extracción

**Qué pasó:**
- Tableros (Observable) en pausa por decisión del mantenedor; en su lugar un
  artefacto exploratorio con los datos ya en Neon (claude.ai/artifact/C9cC5fU6FXGR4gpPztjjPm):
  tasas y política monetaria, inflación y cambio, largo plazo 1990–2025, tabla;
  chip de fuente en cada tarjeta y gráfica. Snapshot al 2026-11-23, no en vivo.
- Hallazgos: los TES de BanRep vienen en fracción (0,132 = 13,2 %): corregir
  unidad en `catalogo_series` y escalar. La variación anual de la UVR sirve de
  proxy mensual de inflación (IPC con ~1 mes de rezago). El MCP corta a 1000
  filas con `truncated`: las series diarias largas se agregan por mes antes.
- Cron: la corrida de las 13:17 UTC no cargó nada (secret con comilla; en pausa).
- Nuevo eje de preguntas: movilidad social y a dónde fue el crecimiento. Fuentes
  mapeadas en FUENTES.md; orden acordado: WID (OWID) → GDIM → DANE CNTSI →
  Dávalos & Monroy → ECV. Solo Colombia por ahora.
- Módulos `wid.py` (5 series OWID; `csvType=full` + filtro COL) y `gdim.py`
  (carga manual; columnas por validar). 16 pruebas en verde. La extracción real
  no corre desde Claude (OWID y datacatalog bloqueados por el proxy).

**Pendiente:** probar ambas en el Mac; validar columnas GDIM; salto WID 2022.

## 2026-11-23 — Capa `macro`/`kpi`, tableros con Observable Framework (ADR 0005)

**Fase:** transformación / publicación

**Qué pasó:**
- `sql/02_macro_vistas.sql`: catálogo `macro.catalogo_series` (21 series con
  nombre, unidad, tema), vista `macro.observaciones` (solo publicables y sin
  fechas futuras: UVR y DTF se publican por adelantado), vistas `kpi.ultimo_valor`,
  `kpi.serie_mensual`, `kpi.serie_anual`, `kpi.frescura`. Probado en Postgres local.
- Al inicializar Evidence se encontró que ya no genera sitios estáticos
  (plantilla con `build` deprecado; autoalojamiento = contenedor `serve`;
  Studio de pago). ADR 0005 reemplaza a 0003: Observable Framework.
- `dashboards/`: portada con frescura, **Pulso macro** (5 tarjetas, TPM+IBR,
  TRM 3 años, curva TES, PIB+inflación, TRM histórica) y catálogo de fuentes.
  Componentes propios con método dataviz (paleta validada, claro/oscuro,
  crosshair + tooltip, leyenda + etiqueta directa en multiserie). Build
  verificado con datos sintéticos y capturas en claro y oscuro.
- `tableros.yml`: build con rol `lector` y despliegue a GitHub Pages tras cada
  `extraer`. Dependencias desde `node_modules` (el build con `npm:` descarga del
  CDN y falla en redes restringidas).
- BanRep en Neon: 22 series bien separadas; UVR/DTF con fechas futuras (normal).

**Pendiente:** `aplicar-sql` con `02_macro_vistas.sql` en Neon, secret
`DATABASE_URL_LECTOR`, activar Pages, primer build real; etiquetas directas que
se superponen cuando dos series terminan en el mismo valor.

## 2026-11-23 — Cron diario encendido

**Fase:** infraestructura

- `extraer.yml`: cron 13:17 UTC, `extraer` tolerante a fallas de fuentes
  externas, paso `cargar` con secret `DATABASE_URL` (rol `escritor_cron`),
  Parquet de cada corrida guardado como artifact 14 días. Primera corrida
  manual lanzada a las 14:16.
- Conector MCP local verificado desde terminal: DBHub 1.2.3 levanta con
  `mcp/dbhub.toml` y conecta a Neon como `lector`.

## 2026-11-23 — BanRep recargado; DBeaver y conector MCP local

**Fase:** carga / infraestructura

- `.env` tenía cruzadas `DATABASE_URL` y `DATABASE_URL_OWNER` (la primera carga
  entró como `neondb_owner`). Corregido; `verificar_dueno()` en `aplicar-sql`
  ahora detecta el caso. BanRep borrado con el dueño y recargado con el nuevo
  `serie_id`; consulta de verificación OK desde DBeaver (rol `lector`).
- Conector para Claude: servidor MCP local (`.mcp.json` + `mcp/dbhub.toml`,
  DBHub 1.2.3, solo lectura) en vez de extensión `.mcpb`, porque la cuenta de
  Claude en uso pertenece a la organización Griky, cuyo Allowlist bloquea
  extensiones fuera de su registro.

## 2026-11-23 — Primera carga real a Neon y corrección de `serie_id` BanRep

**Fase:** extracción (parser) / carga

**Resultado de la primera corrida:**
- `extraer todas`: banrep 124,5 s (historia completa: tpm 10.510, trm 21.797,
  ibr 28.280, dtf 15.659, uvr 19.326, colcap 226, agregados 2.570, tes 855);
  datos_gov 8.391; banco_mundial 396 (respondió); gdelt ❌ 429; dane ✅;
  fedesarrollo ❌ (debía ser aviso).
- `cargar`: 108.010 filas → 83.362 nuevas y **24.648 "duplicadas en lote"**.

**Diagnóstico:** las duplicadas no eran repeticiones. BanRep publica varias
series con el mismo `SUBJECT` distinguidas por otras dimensiones; en IBR,
`IRIBRM00` existe con `UNIT_MEASURE=ER` (efectiva) y `NR` (nominal). El
`serie_id` solo usaba `SUBJECT` → el cargador se quedó con una de las dos al
azar. Datos de BanRep en Neon quedaron mezclados.

**Corrección:**
- `serie_id` BanRep = `<conjunto>:<SUBJECT>.<dimensiones ≠ _Z>`, p. ej.
  `ibr:IRIBRM00.ER`, `tpm:IRCBRM01.PA`.
- El cargador ahora **aborta** si un lote trae valores distintos para la misma
  (fuente, serie_id, fecha) (`SerieAmbigua`); solo descarta duplicados idénticos.
- GDELT: sin reintentos ante 429 (insistir prolonga el bloqueo); pausa 10 s.
- Fedesarrollo sin CSV en `extraer` → ⚠️ aviso, no ❌.
- `startPeriod` de BanRep se respeta solo por año (desde 2026-11-01 → desde 2026-01-02).
- Pruebas: 17 (nuevas: series ER/NR, carga que aborta ante `serie_id` ambiguo).

**Pendiente:** borrar filas `banrep` de Neon (rol dueño), re-extraer y recargar.

## 2026-11-23 — Neon creado; `aplicar-sql` y `cargar`

**Fase:** carga / infraestructura

**Qué pasó:**
- Proyecto Neon `datos-colombia` (rama `production`, base `neondb`).
- Hallazgo: los roles creados desde la consola de Neon heredan `neon_superuser`
  (CREATEDB, CREATEROLE, BYPASSRLS). `escritor_cron` y `lector` se crearon por
  SQL; verificado `pg_has_role(..., 'neon_superuser', 'member') = false`.
- Nuevo `python -m datos_colombia aplicar-sql`: aplica `sql/NN_*.sql` en orden,
  una transacción por archivo, con el rol dueño (equivalente a `setup_schema.py`
  de Griky). Los archivos deben ser idempotentes.
- Nuevo `python -m datos_colombia cargar [fuente] [--todo]`: upsert de la última
  partición Parquet por fuente/conjunto en `raw_series.observaciones`; solo
  actualiza si cambió valor/unidad/frecuencia; resuelve duplicados del lote.
  La base acumula la historia (GDELT solo expone una ventana reciente).
- `tests/test_db.py` contra Postgres 16 real: idempotencia de `aplicar-sql`,
  upsert, revisión de un valor, `escritor_cron` sin DDL y `lector` sin escritura.
  Se omiten sin `TEST_DATABASE_URL` (CI no tiene Postgres).
- Corrección del diagnóstico anterior: las 326 obs de TPM no son varias series
  sino ≈ los días desde 2026-01-01; `startPeriod` parece ignorarse.

**Pendiente:** completar `.env`, primera carga real, secret en GitHub y cron.

## 2026-11-23 — CI activo y `main` protegida

**Fase:** infraestructura

- `ci.yml` subido; primer CI en verde (3.10 y 3.12).
- Regla de protección en `main`: PR obligatorio, checks `pruebas (3.10)` y
  `pruebas (3.12)` requeridos, sin aprobaciones (un solo mantenedor).
- Desde aquí todo cambio entra por rama + PR, incluida esta entrada.
- `sql/01_grants.sql`: roles `escritor_cron` (sin DDL, como en Griky) y `lector`.

## 2026-11-23 — Repo público creado

**Fase:** infraestructura

**Qué pasó:**
- Repo `nicolascastillo17/datos-colombia` creado y primer push (`f2d1a9a`).
- Cuenta personal separada de Griky por alias SSH e `includeIf` de git (ver
  INFRAESTRUCTURA). El primer commit salió firmado con el correo de Griky; se
  corrigió con `--amend --reset-author` antes del push.
- `src/datos_colombia.egg-info/` (generado por `pip install -e`) se había
  incluido; se agregó `*.egg-info/` a `.gitignore` y se retiró del índice.
- `ci.yml` y las plantillas de `.github` no entraron en el primer push (el zip
  no se descomprimió); se suben en el segundo commit.

**Pendiente:** proteger `main` tras el primer CI verde.

## 2026-11-23 — Tercera corrida: GDELT 429

**Fase:** extracción

GDELT respondió 429 (límite de tasa por IP) tras tres corridas de `probar` en
10 minutos. No es falla del código: el 429 ahora se reporta como ⚠️ Aviso con
instrucción de esperar, y la sesión no reintenta 429 en caliente (`probar` sin
reintentos; `extraer` con 2). GDELT queda validado por la 1.ª corrida (37 puntos).

## 2026-11-23 — Segunda ejecución de `probar`

**Fase:** extracción

| Fuente | Resultado | Diagnóstico |
|---|---|---|
| banrep | ✅ 7,1 s, 326 obs, TPM 2026-11-23 = 12,25 | Corrección de periodos `AAAAMMDD` confirmada. 326 obs en 15 días → el dataflow trae varias series (`SUBJECT`); mapearlas (BACKLOG) |
| datos_gov | ✅ 2,1 s | — |
| banco_mundial | ❌ 40,6 s, read timeout 20 s × 2 | Servidor intermitente: la misma URL respondió desde otra red a las 11:50. Sin cambio de código; la extracción tiene 4 reintentos |
| gdelt | ❌ 20,3 s, read timeout | Fase extracción: GDELT responde lento (50 s en la 1.ª corrida) aun sano; el timeout corto de `probar` lo mataba. Nuevo `TIMEOUT_LENTO` (90 s) solo para GDELT |
| dane_ipc | ✅ | — |
| fedesarrollo | ⚠️ carga manual pendiente | Comportamiento esperado |

**Pendiente:** tercera corrida para confirmar GDELT; mapa de `SUBJECT` BanRep.

## 2026-11-23 — Primera ejecución de `probar` en el Mac

**Fase:** extracción

**Resultado:**

| Fuente | Resultado | Diagnóstico |
|---|---|---|
| banrep | ❌ 7,2 s `ValueError: Periodo SDMX no reconocido: '20260101'` | Fase extracción/parseo: BanRep entrega `TIME_PERIOD` como `AAAAMMDD`, no ISO. `_fecha()` ahora acepta `AAAAMMDD`, `AAAAMM`, ISO con hora y `AAAA-Mmm` |
| datos_gov | ✅ 0,6 s, TRM 2026-11-21 = 3461,92 | — |
| banco_mundial | ❌ 328,9 s, `ReadTimeoutError` (60 s × 5 intentos) | Fase extracción: la API no respondió; desde la web también falló minutos después → problema del servidor, no de la red local |
| gdelt | ✅ 50,4 s, 37 puntos, tono hoy = 0.0 | El día en curso llega incompleto (0.0). Con `timespan=7d` la resolución puede ser menor a un día |
| dane_ipc | ✅ 0,1 s, anexo oct-2026 (41 KB) | — |
| fedesarrollo | ✅ archivo manual ausente | Era un aviso, no un éxito |

**Cambios:**
- `probar` falla rápido: 1 reintento y 20 s de lectura (`TIMEOUT_PROBAR`); la extracción conserva 4 reintentos y 60 s.
- Banco Mundial: `probar` usa `mrv=5` (consulta liviana).
- GDELT: promedio por día UTC, exclusión del día en curso; `probar` usa `timespan=1m` y reporta la resolución.
- Nuevo estado ⚠️ (`Aviso`) en el CLI para condiciones esperadas (carga manual pendiente).
- 11 pruebas en verde (nuevas: formatos de periodo BanRep, agregación GDELT).

**Pendiente:** re-ejecutar `probar`; alternativa si Banco Mundial sigue intermitente (BACKLOG).

## 2026-11-23 — Stack aceptado y repo colaborativo

**Fase:** infraestructura / docs

**Qué pasó:**
- ADR 0002 (GitHub Actions + Neon Free) y ADR 0003 (Evidence estático) pasan a aceptados.
- ADR 0004: repo público y colaborativo. Se agregan `LICENSE` (MIT),
  `CONTRIBUTING.md`, `ci.yml` (pytest en 3.10 y 3.12 sin secretos), plantillas
  de issues y de PR.
- Primera ejecución de `probar` en el Mac falló antes de correr:
  `zsh: command not found: python`. Causa: macOS solo trae `python3`; el
  comando `python` existe dentro del venv. README y CONTRIBUTING actualizados.

**Por qué:** en repos públicos los runners estándar de Actions no consumen
minutos; el stack queda en US$0/mes.

**Pendiente:** crear repo y proyecto Neon, cargador raw → Postgres (BACKLOG 🔴/🟡).

## 2026-11-23 — Arranque del proyecto

**Fase:** docs / extracción

**Qué pasó:**
- Esqueleto del monorepo creado (docs, ADRs, CLI, módulos por fuente, tests).
- Decisiones iniciales: monorepo (ADR 0001); presupuesto tope ~US$20/mes;
  sentimiento en fase 1 = índices de confianza + tono de noticias GDELT.
- Endpoints verificados el 2026-11-23 vía consulta web:
  - BanRep SDMX (`totoro.banrep.gov.co/nsi-jax-ws/rest`): lista de dataflows
    (TPM, TRM, IBR, DTF, UVR, COLCAP, agregados monetarios, TES) y datos de
    `DF_CBR_DAILY_HIST` (TPM 12,25 % al 2026-11-23).
  - datos.gov.co `32sa-8pi3` (TRM): responde JSON con `valor`, `vigenciadesde`.
  - Banco Mundial API v2: responde para Colombia (`NY.GDP.MKTP.KD.ZG`).
  - GDELT DOC 2.0 `timelinetone`: responde con `timeline[0].data[{date,value}]`;
    un primer intento devolvió error del servidor y el segundo funcionó.
- Las conexiones no se pudieron ejecutar desde el entorno de Claude (red
  restringida): la prueba real es `python -m datos_colombia probar` en el Mac.

**Por qué:** aprovechar el workflow Griky (bitácora, backlog, ADRs, fuentes con
estado) en un proyecto personal de datos abiertos.

**Pendiente:** ver BACKLOG (prueba real de conexiones, decisión de stack, IPC DANE,
Fedesarrollo manual).
