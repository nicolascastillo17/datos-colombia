# Fuentes de datos

Estado: ✅ operativa · ⚠️ fallas conocidas, sin API o carga manual · ⏸ pausada / descontinuada · 🔎 por validar

Verificación inicial: 2026-11-23 (consulta web + primera ejecución de `probar` en el Mac).

## Macroeconomía

| Fuente | Conjunto | Acceso | Frecuencia | Módulo | Estado |
|---|---|---|---|---|---|
| Banco de la República | TPM, TRM, IBR, DTF, UVR, COLCAP, agregados monetarios, TES | SDMX REST `https://totoro.banrep.gov.co/nsi-jax-ws/rest/data/ESTAT,<DF>,1.0/all/ALL` | diaria / mensual | `banrep_sdmx` | ✅ historia completa en 125 s (~100 mil obs). Varias series por `SUBJECT` (p. ej. IBR efectiva `ER` y nominal `NR`): `serie_id` = `<conjunto>:<SUBJECT>.<dims ≠ _Z>`. `startPeriod` se respeta solo por año |
| Banco de la República | Series históricas (PIB, sector externo, fiscal, IPC BanRep) | Portal SUAMECA (catálogo, descarga múltiple) | varias | — | 🔎 sin API documentada para estas series; descarga manual |
| datos.gov.co (Socrata) | TRM `32sa-8pi3` y otros conjuntos | SODA `https://www.datos.gov.co/resource/<id>.json` | diaria | `datos_gov` | ✅ 0,6 s sin token |
| DANE | IPC total (índice de empalme y variación mensual 2003+), divisiones/grupos/subclases y niveles de ingreso (2019+, reconstruido mes a mes), agregados (sin alimentos, energéticos, servicios, durables… 2009+) | Anexos xlsx `Variacion`, `Indices` y general `anex-IPC-<mes><año>.xlsx` (patrones por época en `dane_ipc.py`) | mensual | `dane` + `dane_ipc` | 🔎 parser probado 2026-12-02 con anexos reales; el DANE limita por tasa (429): descarga con pausa, varias pasadas |
| DANE | IPVN: variaciones trimestral/año corrido/anual total, apartamentos y casas (2004+); índices por área urbana/metropolitana, por destino y por municipio × estrato (2016+, base IV-2020=100) | Anexos xlsx `files/operaciones/IPVN/anex-IPVN-*-<trim>.xlsx`; la última publicación trae toda la historia | trimestral (~50 días tras el cierre) | `dane_ipvn` | 🔎 parser probado 2026-12-02 con la publicación III-2026 |
| DANE | GEIH (desempleo, informalidad), PIB, ISE | Anexos xlsx por publicación | mensual / trimestral | — | ⚠️ sin API |
| Banco Mundial | WDI: crecimiento PIB, inflación, desempleo, Gini, pobreza | API v2 `https://api.worldbank.org/v2/country/COL/indicator/<id>?format=json` | anual | `banco_mundial` | ⚠️ intermitente (respondió en la extracción de las 13:54): 2 corridas con timeout desde el Mac (11:40 y 11:45) mientras respondía desde otra red a las 11:50; la extracción tolera con 4 reintentos |
| FMI | WEO / IFS | API SDMX | anual / trimestral | — | 🟢 backlog |

## Sentimiento

| Fuente | Conjunto | Acceso | Frecuencia | Módulo | Estado |
|---|---|---|---|---|---|
| Fedesarrollo | Encuesta de Opinión del Consumidor: ICC, IEC, ICE | Boletín mensual (PDF/xlsx en web) | mensual | `fedesarrollo` (CSV manual) | ⚠️ sin API; microdatos 2001–2016 en ANDA |
| GDELT | Tono promedio de noticias de medios colombianos | DOC 2.0 API `mode=timelinetone` | diaria (ventana reciente) | `gdelt` | ✅ validado (37 puntos en la 1.ª corrida). Lento (20-50 s) y con límite de tasa: 429 tras 3 consultas en 10 min; máximo una corrida cada ~15 min. El día en curso se excluye |
| DANE | Encuesta Pulso Social (confianza, bienestar subjetivo) | Microdatos ANDA | — | — | ⏸ cerrada tras 36 rondas (2023); solo histórico |

## Distribución del ingreso y movilidad social

| Fuente | Conjunto | Acceso | Frecuencia | Módulo | Estado |
|---|---|---|---|---|---|
| WID.world vía Our World in Data | Participación del top 1 %, top 10 % y 50 % inferior en el ingreso (pre-impuestos); top 1 % y 10 % de la riqueza | CSV `ourworldindata.org/grapher/<slug>.csv?csvType=full` (el filtro por país solo da el último año) | anual | `wid` | 🔎 verificado por web 2026-11-24: COL 17 puntos 2003–2022; salto 2021→2022 (20,9 → 27,0 %) a revisar |
| GDIM (Banco Mundial, 2023) | Movilidad educativa intergeneracional por cohorte 1940s–1980s, pares padre/madre–hijo/hija: CAT, COR, BETA, MU050 | CSV 5,4 MB en datacatalogfiles.worldbank.org; descarga manual a `data/manual/gdim/` (host bloqueado desde Claude) | cohorte decenal | `gdim` | ⚠️ columnas por validar con el archivo real |
| Penn World Table 11.0 (DataverseNL) | PIB real PPA, ocupados, horas por ocupado, participación laboral en el PIB; derivadas: producto por hora y compensación real por hora | xlsx `dataverse.nl/api/access/datafile/554105`, hoja Data (FRED descartado: los .txt redirigen a HTML desde 2026) | anual 1950–2023 | `pwt` | ✅ cargado 2026-12-02 (518 filas) |
| DANE · Productividad (PTF) | Productividad laboral por hora y por ocupado 2005–, PTF, aportes de capital/horas/composición | PDFs `files/operaciones/PTF/Productividad-AAAApr.pdf` (mesa de salario mínimo) | anual | — | 🟢 backlog: contraste de PWT; extracción manual |
| MinTrabajo (decretos) | Salario mínimo mensual y auxilio de transporte 1984–2026, variación anual | Tabla embebida en `fuentes/salario_minimo.py` (BanRep solo lo sirve en visor SAS); actualización manual cada diciembre | anual | `salario_minimo` | ✅ 2026 = 1.750.905 (Decreto 1469/2025) |
| BanRep · Índice de salarios reales | Índice de salarios real y nominal mensual desde 1990; salario mínimo histórico | SDMX (dataflow por confirmar) | mensual | — | 🟡 backlog: confirmar dataflow |
| GDIM ingreso (Banco Mundial, 2025) | Elasticidad intergeneracional del ingreso, 87 países (solo padre–hijo) | `.dta` en el catálogo | — | — | 🟢 backlog |
| DANE · PIB enfoque ingreso (CNTSI) | Participación de remuneración a asalariados, excedente bruto e ingreso mixto en el PIB, 2005– | Anexos xlsx | trimestral / anual | — | 🟡 backlog: siguiente en el orden |
| DANE · ECV módulo movilidad social | Educación y ocupación de los padres (microdatos) | ANDA | — | — | 🟢 backlog |
| Banco Mundial · Dávalos & Monroy (2025) | Índices de movilidad educativa y desigualdad de oportunidades por departamento (paquete de replicación, CC BY 4.0) | Repositorio de reproducibilidad | — | — | 🟡 backlog |

## Condiciones de vida

| Fuente | Conjunto | Acceso | Frecuencia | Módulo | Estado |
|---|---|---|---|---|---|
| DANE | Pobreza monetaria y multidimensional | Anexos xlsx | anual | — | 🟡 backlog |
| DANE | Encuesta de Calidad de Vida (ECV) | Anexos + microdatos ANDA | anual | — | 🟡 backlog |
| Banco Mundial | Gini, pobreza (línea nacional) | API v2 | anual | `banco_mundial` | 🔎 |
| DNP | TerriData (indicadores municipales) | Descarga | anual | — | 🟢 backlog |

## Notas de acceso

- **BanRep SDMX**: lista de dataflows en `.../rest/dataflow/all/all/latest`
  (agencia `ESTAT`, 33 dataflows al 2026-11-23). La serie se identifica por
  dimensiones OECD/STES (`REFERENCE_AREA`, `SUBJECT`, `UNIT_MEASURE`, `FREQ`).
- **datos.gov.co**: sin token se comparte el límite por IP; con token
  (`X-App-Token`) el límite sube. SODA3 exige identificación por token.
- **GDELT**: consultas con `sourcecountry:CO` restringen a medios de Colombia.
  La API cubre una ventana reciente: la serie histórica se construye
  acumulando ejecuciones diarias.
- **Fedesarrollo**: el ICC es el promedio de los balances de cinco preguntas
  de la EOC; publicación mensual. Carga manual en `data/manual/fedesarrollo/`.
