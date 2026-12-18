"""Penn World Table 11.0 (Groningen / UC Davis) — productividad vs. ingresos.

Fuente oficial: archivo Excel de PWT 11.0 en DataverseNL (CC BY 4.0), todos
los países, hoja "Data", una fila por país-año. FRED republica las series pero
desde 2026 redirige los .txt a páginas HTML (verificado 2026-12-02), por eso
no se usa.
  https://dataverse.nl/api/access/datafile/554105   (pwt110.xlsx, ~15 MB)
  https://dataverse.nl/api/access/datafile/554025   (user guide)

Series base (columnas PWT), Colombia 1950–2023:
  rgdpo  PIB real lado producto, PPA encadenada, millones USD 2021
  emp    personas ocupadas, millones
  avh    horas anuales promedio por persona ocupada
  labsh  participación de la compensación laboral en el PIB (0-1)

Derivadas (identidad contable, calculadas aquí):
  prod_hora = rgdpo / (emp · avh)   USD 2021 PPA por hora trabajada
  comp_hora = prod_hora · labsh     compensación laboral real por hora
  La brecha entre ambas es el cambio de labsh: es la gráfica "productividad vs.
  compensación" de EPI, para Colombia.

Requiere openpyxl (se instala con el paquete). El xlsx se descarga a
data/raw/pwt/ y se conserva tal cual.
"""

from __future__ import annotations

from datetime import date

from datos_colombia.comun.almacen import Observacion, a_float, guardar_binario, guardar_observaciones
from datos_colombia.comun.http import sesion

FUENTE = "pwt"
CONJUNTO = "productividad"
URL_XLSX = "https://dataverse.nl/api/access/datafile/554105"
PAIS = "COL"

# columna PWT → unidad
SERIES = {
    "rgdpo": ("rgdpo", "millones USD 2021 PPA"),
    "emp": ("emp", "millones de personas"),
    "avh": ("avh", "horas por persona ocupada al año"),
    "labsh": ("labsh", "proporción 0-1"),
}
DERIVADAS = {
    "prod_hora": "USD 2021 PPA por hora",
    "comp_hora": "USD 2021 PPA por hora",
    "horas_totales": "millones de horas al año",
}


def parsear(filas, pais: str = PAIS) -> list[Observacion]:
    """filas: iterable de dicts (una por país-año) con countrycode, year y las columnas de SERIES."""
    obs = []
    for f in filas:
        if f.get("countrycode") != pais:
            continue
        anio = int(f["year"])
        for serie, (col, unidad) in SERIES.items():
            obs.append(Observacion(FUENTE, CONJUNTO, serie, date(anio, 1, 1), a_float(f.get(col)), unidad, "anual"))
    if not obs:
        raise ValueError(f"PWT: no hay filas para {pais}")
    return obs


def leer_xlsx(ruta) -> list[dict]:
    """Hoja 'Data' del xlsx de PWT → lista de dicts. Solo lectura por streaming."""
    import openpyxl

    wb = openpyxl.load_workbook(ruta, read_only=True, data_only=True)
    hoja = wb["Data"] if "Data" in wb.sheetnames else wb[wb.sheetnames[-1]]
    filas = hoja.iter_rows(values_only=True)
    cab = [str(c).strip() if c is not None else "" for c in next(filas)]
    return [dict(zip(cab, r)) for r in filas if r and r[0] is not None]


def derivar(obs: list[Observacion]) -> list[Observacion]:
    por = {}
    for o in obs:
        por.setdefault(o.fecha, {})[o.serie_id] = o.valor
    out = []
    for f, v in sorted(por.items()):
        if any(v.get(k) is None for k in ("rgdpo", "emp", "avh", "labsh")):
            continue
        horas = v["emp"] * v["avh"]  # millones de horas
        prod = v["rgdpo"] / horas  # millones USD / millones horas = USD/hora
        out += [
            Observacion(FUENTE, CONJUNTO, "horas_totales", f, horas, DERIVADAS["horas_totales"], "anual"),
            Observacion(FUENTE, CONJUNTO, "prod_hora", f, prod, DERIVADAS["prod_hora"], "anual"),
            Observacion(FUENTE, CONJUNTO, "comp_hora", f, prod * v["labsh"], DERIVADAS["comp_hora"], "anual"),
        ]
    return out


def descargar(rapido: bool = False):
    """Descarga el xlsx (≈15 MB) a data/raw/pwt/ y devuelve la ruta."""
    s, t = (sesion(reintentos=1), (10, 120)) if rapido else (sesion(), (10, 300))
    r = s.get(URL_XLSX, timeout=t, stream=True)
    r.raise_for_status()
    tipo = r.headers.get("Content-Type", "")
    if "html" in tipo:
        raise ValueError(f"PWT: Dataverse respondió HTML ({tipo}); revisar URL_XLSX")
    return guardar_binario(r.content, FUENTE, "pwt110_xlsx", "pwt110.xlsx")


def extraer() -> dict[str, int]:
    ruta = descargar()
    obs = parsear(leer_xlsx(ruta))
    obs.extend(derivar(obs))
    guardar_observaciones(obs, FUENTE, CONJUNTO)
    return {CONJUNTO: len(obs), "xlsx": str(ruta)}


def probar() -> str:
    ruta = descargar(rapido=True)
    obs = [o for o in parsear(leer_xlsx(ruta)) if o.serie_id == "labsh" and o.valor is not None]
    u = max(obs, key=lambda o: o.fecha)
    return f"{len(obs)} años; participación laboral {u.fecha.year} = {u.valor:.3f}"
