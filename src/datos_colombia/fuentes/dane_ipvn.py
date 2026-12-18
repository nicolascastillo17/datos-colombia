"""DANE — IPVN, Índice de Precios de la Vivienda Nueva (trimestral, base IV-2020 = 100).

Anexos en https://www.dane.gov.co/files/operaciones/IPVN/ (verificado 2026-12-02;
los hrefs salen de la página del IPVN, cargada con JavaScript). Solo hace falta la
última publicación: los anexos de índices traen la historia completa.

  anex-IPVN-<trim>.xlsx                          hoja "TOTAL Y DESTINOS": variación
                                                 trimestral / año corrido / anual,
                                                 total, apartamentos y casas, 2004-I+
  anex-IPVN-IndicesAreaUrbaMetro-<trim>.xlsx     índice total y por área urbana/metropolitana, 2016-I+
  anex-IPVN-IndicesTotalDesAreaUrbaMetro-<trim>  índice por área × destino (apartamentos / casas)
  anex-IPVN-IndicesSegúnMunEstratos-<trim>.xlsx  índice por municipio × estrato (bajo / medio / alto)
  <trim> = Itrim2026, IItrim2026, IIItrim2026, IVtrim2025

Conjuntos (fuente "dane"):
  ipvn_total:<total|apartamentos|casas>.<var_trim|var_corrido|var_anual>   2004+
  ipvn_areas:<area>.indice                                                 2016+
  ipvn_destinos:<area>.<apartamentos|casas>.indice
  ipvn_estratos:<municipio>.<bajo|medio|alto>.indice  (y <municipio>.total.indice)
Los nombres de área/municipio se normalizan a slug (sin tildes, sin notas al pie).
Fecha = primer día del trimestre. "(-)" = sin dato → NULL.
"""

from __future__ import annotations

import re
import unicodedata
from datetime import date
from pathlib import Path

from datos_colombia.comun.almacen import Observacion, guardar_binario, guardar_observaciones
from datos_colombia.comun.http import TIMEOUT, TIMEOUT_PROBAR, sesion
from datos_colombia.fuentes.dane_ipc import _filas, _num, _texto

FUENTE = "dane"
BASE = "https://www.dane.gov.co/files/operaciones/IPVN"
ARCHIVOS = {
    "ipvn_total": "anex-IPVN-{t}.xlsx",
    "ipvn_areas": "anex-IPVN-IndicesAreaUrbaMetro-{t}.xlsx",
    "ipvn_destinos": "anex-IPVN-IndicesTotalDesAreaUrbaMetro-{t}.xlsx",
    "ipvn_estratos": "anex-IPVN-IndicesSegúnMunEstratos-{t}.xlsx",
}
ROMANOS = {"I": 1, "II": 2, "III": 3, "IV": 4}
UNIDAD_INDICE = "índice IV-2020=100"


def etiqueta_trimestre(anio: int, trim: int) -> str:
    return f"{'I' * trim if trim < 4 else 'IV'}trim{anio}"


def trimestres_candidatos(hoy: date | None = None, n: int = 4) -> list[tuple[int, int]]:
    """Trimestres ya terminados, del más reciente hacia atrás (el IPVN sale ~50 días después del cierre)."""
    hoy = hoy or date.today()
    anio, trim = hoy.year, (hoy.month - 1) // 3  # último trimestre cerrado
    if trim == 0:
        anio, trim = anio - 1, 4
    out = []
    for _ in range(n):
        out.append((anio, trim))
        anio, trim = (anio, trim - 1) if trim > 1 else (anio - 1, 4)
    return out


def url(conjunto: str, anio: int, trim: int) -> str:
    return f"{BASE}/{ARCHIVOS[conjunto].format(t=etiqueta_trimestre(anio, trim))}"


def slug(texto) -> str:
    t = unicodedata.normalize("NFKD", _texto(texto)).encode("ascii", "ignore").decode()
    t = re.sub(r"\d+$", "", t.strip())  # nota al pie: "Bogotá+Soacha1"
    t = re.sub(r"\b(AU|AM)\b", "", t)
    t = re.sub(r"[^A-Za-z0-9]+", "_", t).strip("_").lower()
    return t


def _valor(v):
    return None if _texto(v) in {"(-)", "-", "nd", "n.d."} else _num(v)


def _fecha(anio: int, trim_txt) -> date:
    return date(anio, 3 * (ROMANOS[_texto(trim_txt)] - 1) + 1, 1)


def _filas_trimestrales(filas, col_anio=0, col_trim=1):
    """Itera (fecha, fila) en tablas Año | Trimestre | …; el año solo aparece en la fila del I trimestre."""
    anio = None
    for r in filas:
        a = _texto(r[col_anio]) if len(r) > col_anio else ""
        if re.fullmatch(r"\d{4}", a):
            anio = int(a)
        t = _texto(r[col_trim]) if len(r) > col_trim else ""
        if anio and t in ROMANOS:
            yield _fecha(anio, t), r


def parsear_total(filas) -> list[Observacion]:
    """Hoja TOTAL Y DESTINOS: tres bloques (trimestral | año corrido | anual) de Total, Apartamentos, Casas."""
    cab = next((i for i, r in enumerate(filas) if _texto(r[0]) == "Año" and _texto(r[1]) == "Trimestre"), None)
    if cab is None:
        raise ValueError("IPVN total: sin encabezado Año | Trimestre")
    bloques = [(2, "var_trim"), (6, "var_corrido"), (10, "var_anual")]
    destinos = ["total", "apartamentos", "casas"]
    obs = []
    for fecha, r in _filas_trimestrales(filas[cab + 1:]):
        for c0, medida in bloques:
            for i, destino in enumerate(destinos):
                if c0 + i < len(r):
                    obs.append(Observacion(FUENTE, "ipvn_total", f"ipvn_total:{destino}.{medida}", fecha, _valor(r[c0 + i]), "%", "trimestral"))
    if not obs:
        raise ValueError("IPVN total: sin filas")
    return obs


def parsear_indices(filas, conjunto: str) -> list[Observacion]:
    """Tablas de índices: encabezado Año | Trimestre | serie…; `ipvn_destinos` trae una segunda fila
    de encabezado con el destino y el área solo en la primera columna de cada par."""
    i_cab = next((i for i, r in enumerate(filas) if _texto(r[0]) == "Año" and _texto(r[1]) == "Trimestre"), None)
    if i_cab is None:
        raise ValueError(f"{conjunto}: sin encabezado Año | Trimestre")
    cab = filas[i_cab]
    sub = filas[i_cab + 1] if conjunto == "ipvn_destinos" else None
    nombres: dict[int, str] = {}
    actual = ""
    for c in range(2, len(cab)):
        arriba = _texto(cab[c])
        if sub is not None:
            if arriba:
                actual = slug(arriba)
            destino = slug(sub[c]) if c < len(sub) else ""
            if arriba.lower().startswith("total"):      # Total | Total Apartamentos | Total Casas
                nombre = "total." + (slug(arriba[5:]) or "total")
            elif actual and destino:
                nombre = f"{actual}.{destino}"
            else:
                nombre = ""
        elif conjunto == "ipvn_estratos":
            partes = arriba.split("/")
            nombre = f"{slug(partes[1])}.{slug(partes[0])}" if len(partes) == 2 else (f"{slug(arriba)}.total" if arriba else "")
        else:
            nombre = slug(arriba)
        if nombre:
            nombres[c] = nombre
    inicio = i_cab + (2 if sub is not None else 1)
    obs = []
    for fecha, r in _filas_trimestrales(filas[inicio:]):
        for c, nombre in nombres.items():
            if c < len(r):
                obs.append(Observacion(FUENTE, conjunto, f"{conjunto}:{nombre}.indice", fecha, _valor(r[c]), UNIDAD_INDICE, "trimestral"))
    if not obs:
        raise ValueError(f"{conjunto}: sin filas")
    return obs


def parsear_archivo(ruta: Path, conjunto: str) -> list[Observacion]:
    import openpyxl

    wb = openpyxl.load_workbook(ruta, read_only=True, data_only=True)
    if conjunto == "ipvn_total":
        hoja = next((ws for ws in wb.worksheets if "TOTAL Y DESTINOS" in ws.title.upper()), None)
        if hoja is None:
            raise ValueError(f"{ruta.name}: sin hoja TOTAL Y DESTINOS")
        return parsear_total(_filas(hoja))
    return parsear_indices(_filas(wb.worksheets[0]), conjunto)


def _ultimo_publicado(s) -> tuple[int, int]:
    for anio, trim in trimestres_candidatos():
        r = s.head(url("ipvn_areas", anio, trim), timeout=TIMEOUT_PROBAR, allow_redirects=True)
        if r.status_code == 200 and "html" not in r.headers.get("Content-Type", ""):
            return anio, trim
    raise RuntimeError("IPVN: ningún anexo de los últimos 4 trimestres responde 200")


def extraer() -> dict[str, int]:
    s = sesion()
    anio, trim = _ultimo_publicado(s)
    resumen = {"trimestre": etiqueta_trimestre(anio, trim)}
    for conjunto in ARCHIVOS:
        u = url(conjunto, anio, trim)
        r = s.get(u, timeout=TIMEOUT)
        r.raise_for_status()
        ruta = guardar_binario(r.content, FUENTE, "ipvn_anexo", u.rsplit("/", 1)[-1])
        obs = parsear_archivo(ruta, conjunto)
        guardar_observaciones(obs, FUENTE, conjunto)
        resumen[conjunto] = len(obs)
    return resumen


def probar() -> str:
    anio, trim = _ultimo_publicado(sesion(reintentos=1))
    return f"IPVN {etiqueta_trimestre(anio, trim)} disponible"
