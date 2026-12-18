"""World Inequality Database (WID.world) vía Our World in Data.

OWID republica WID como CSV descargable sin cuenta (más simple que la API de
WID). Verificado 2026-11-24: `csvType=full` trae todos los países y años;
`csvType=filtered&country=COL` solo devuelve el último año, por eso se baja
completo y se filtra COL en el parser.

Columnas: entity, code, year, <indicador>, <indicador>__original_year.
Colombia top 1 % antes de impuestos: 17 puntos 2003-2022; salto 2021→2022
(20,9 → 27,0) a revisar contra WID directo (BACKLOG).
"""

from __future__ import annotations

import csv
import io
from datetime import date

from datos_colombia.comun.almacen import Observacion, a_float, guardar_observaciones
from datos_colombia.comun.http import TIMEOUT, TIMEOUT_PROBAR, sesion

FUENTE = "wid"
CONJUNTO = "desigualdad"
BASE = "https://ourworldindata.org/grapher"
PAIS = "COL"

# nombre de serie → (slug OWID, unidad)
INDICADORES = {
    "top1_ingreso_pretax": ("income-share-top-1-before-tax-wid", "% del ingreso nacional"),
    "top10_ingreso_pretax": ("income-share-top-10-before-tax-wid", "% del ingreso nacional"),
    "top1_riqueza": ("wealth-share-richest-1-percent", "% de la riqueza neta"),
    "top10_riqueza": ("wealth-share-richest-10-percent", "% de la riqueza neta"),
}


def url(slug: str) -> str:
    return f"{BASE}/{slug}.csv?v=1&csvType=full&useColumnShortNames=true"


def parsear(texto: str, serie: str, pais: str = PAIS) -> list[Observacion]:
    """Toma la primera columna de valor (la que no es entity/code/year ni *_original_year)."""
    lector = csv.DictReader(io.StringIO(texto))
    cols = [c for c in lector.fieldnames or [] if c not in ("entity", "code", "year") and not c.endswith("__original_year")]
    if not cols:
        raise ValueError(f"CSV de OWID sin columna de valor: {lector.fieldnames}")
    col = cols[0]
    unidad = INDICADORES[serie][1]
    obs = []
    for f in lector:
        if f.get("code") != pais or not f.get(col):
            continue
        obs.append(Observacion(FUENTE, CONJUNTO, serie, date(int(f["year"]), 1, 1), a_float(f[col]), unidad, "anual"))
    return obs


def descargar(slug: str, rapido: bool = False) -> str:
    s, t = (sesion(reintentos=1), TIMEOUT_PROBAR) if rapido else (sesion(), TIMEOUT)
    r = s.get(url(slug), timeout=t)
    r.raise_for_status()
    return r.text


def extraer() -> dict[str, int]:
    obs: list[Observacion] = []
    for serie, (slug, _) in INDICADORES.items():
        obs.extend(parsear(descargar(slug), serie))
    guardar_observaciones(obs, FUENTE, CONJUNTO)
    return {CONJUNTO: len(obs)}


def probar() -> str:
    slug = INDICADORES["top1_ingreso_pretax"][0]
    obs = parsear(descargar(slug, rapido=True), "top1_ingreso_pretax")
    u = max(obs, key=lambda o: o.fecha)
    return f"{len(obs)} años; top 1 % {u.fecha.year} = {u.valor} %"
