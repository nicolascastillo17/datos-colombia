"""GDIM — Global Database on Intergenerational Mobility (Banco Mundial, marzo 2023).

Movilidad intergeneracional en educación por cohorte de nacimiento (1940s–1980s),
para pares padre/madre → hijo/hija. Archivo único de 5,4 MB:
  https://datacatalogfiles.worldbank.org/ddh-published/0050771/3/DR0065670/GDIM_2023_03.csv

El host no es alcanzable desde el entorno de Claude: se descarga en el Mac a
`data/manual/gdim/GDIM_2023_03.csv` y este módulo lo lee localmente (carga
manual, como Fedesarrollo). Diccionario: GDIM_Description_2023_03.pdf.

Columnas esperadas (por documentación pública; validar con el archivo real y
ajustar `COLUMNAS` si difieren): wbcode, country, region, incgroup, cohort,
parent (max|avg|mom|dad), child (all|son|daughter), y medidas:
  CAT  = probabilidad de que el hijo supere la educación del padre (mov. absoluta)
  COR  = correlación educación padre–hijo (1 − COR = mov. relativa)
  BETA = coeficiente de regresión años de educación hijo ~ padre
  MU050 = prob. de llegar al top 50 % viniendo del 50 % inferior
  MIX  = índice compuesto. Además: MEANp, MEANc, SDp, SDc, obs.
"""

from __future__ import annotations

import csv
from datetime import date
from pathlib import Path

from datos_colombia.comun.almacen import Observacion, a_float, guardar_observaciones
from datos_colombia.comun.config import DATOS_DIR
from datos_colombia.comun.errores import Aviso

FUENTE = "gdim"
CONJUNTO = "movilidad_educativa"
PAIS = "COL"
URL = "https://datacatalogfiles.worldbank.org/ddh-published/0050771/3/DR0065670/GDIM_2023_03.csv"

COLUMNAS = {"pais": "code", "cohorte": "cohort", "padre": "parent", "hijo": "child"}
# serie → (columna en el CSV, descripción, unidad). Encabezado real verificado 2026-11-24:
# el país está en `code`; MU050/Q4Q4/BHQ4 llevan sufijo _randomtiebreak (central), _lb/_ub (cotas).
MEDIDAS = {
    "CAT": ("CAT", "prob. de superar la educación de los padres", "proporción 0-1"),
    "COR": ("COR", "correlación educativa padres-hijos", "coeficiente"),
    "BETA": ("BETA", "elasticidad años de educación", "coeficiente"),
    "MU050": ("MU050_randomtiebreak", "prob. de subir de la mitad inferior a la superior", "proporción 0-1"),
    "Q4Q4": ("Q4Q4_randomtiebreak", "prob. de permanecer en el cuartil superior", "proporción 0-1"),
    "BHQ4": ("BHQ4_randomtiebreak", "prob. de llegar al cuartil superior desde el inferior", "proporción 0-1"),
    "MEANc": ("MEANc", "años de educación promedio de los hijos", "años"),
    "MEANp": ("MEANp", "años de educación promedio de los padres", "años"),
}


def ruta_manual() -> Path:
    return DATOS_DIR / "manual" / "gdim" / "GDIM_2023_03.csv"


def _cohorte_a_fecha(c: str) -> date:
    """'1980' o '1980s' → 1980-01-01 (año inicial de la década de nacimiento)."""
    return date(int(str(c).strip().rstrip("s")[:4]), 1, 1)


def parsear(lineas, pais: str = PAIS) -> list[Observacion]:
    lector = csv.DictReader(lineas)
    campos = set(lector.fieldnames or [])
    faltan = [v for v in COLUMNAS.values() if v not in campos]
    if faltan:
        raise ValueError(f"GDIM: columnas no encontradas {faltan}; encabezado real: {sorted(campos)[:30]}")
    obs = []
    for f in lector:
        if f[COLUMNAS["pais"]] != pais:
            continue
        fecha = _cohorte_a_fecha(f[COLUMNAS["cohorte"]])
        par = f"{f[COLUMNAS['padre']]}-{f[COLUMNAS['hijo']]}"
        for medida, (col, _, unidad) in MEDIDAS.items():
            v = f.get(col)
            if v not in (None, "", "NA", ".", "NaN"):
                obs.append(Observacion(FUENTE, CONJUNTO, f"{medida}:{par}", fecha, a_float(v), unidad, "cohorte decenal"))
    return obs


def extraer() -> dict[str, int]:
    ruta = ruta_manual()
    if not ruta.exists():
        raise Aviso(f"descargar {URL} a {ruta} (host bloqueado desde Claude; usar la terminal del Mac)")
    with ruta.open(encoding="utf-8-sig") as fh:
        obs = parsear(fh)
    guardar_observaciones(obs, FUENTE, CONJUNTO)
    return {CONJUNTO: len(obs)}


def probar() -> str:
    ruta = ruta_manual()
    if not ruta.exists():
        raise Aviso(f"carga manual pendiente: falta {ruta}")
    with ruta.open(encoding="utf-8-sig") as fh:
        obs = parsear(fh)
    pares = sorted({o.serie_id.split(":")[1] for o in obs})
    cohortes = sorted({o.fecha.year for o in obs})
    return f"{len(obs)} obs; cohortes {cohortes[0]}–{cohortes[-1]}; pares {', '.join(pares)}"
