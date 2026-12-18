"""DANE — IPC por divisiones, grupos, subclases y niveles de ingreso (anexos mensuales).

El DANE no publica series históricas por división: cada anexo mensual trae las
tablas solo para su mes de proceso. La historia se reconstruye bajando un
anexo por mes (2019-01 en adelante, canasta COICOP base dic-2018) y parseando
las mismas tres hojas en cada uno. Las hojas no tienen nombre fijo (su número
cambió en 2020), así que se localizan por el encabezado.

Patrones de URL del anexo general (verificados 2026-12-02):
  2025+            https://www.dane.gov.co/files/operaciones/IPC/{mes}{aaaa}/anex-IPC-{mes}{aaaa}.xlsx
  may-2023..2024   https://www.dane.gov.co/files/operaciones/IPC/anex-IPC-{mes}{aaaa}.xlsx
  2019..abr-2023   https://www.dane.gov.co/files/investigaciones/boletines/ipc/anexo_ipc_{mes}{aa}.xlsx
El servidor devuelve 429 tras ~30 descargas seguidas: se baja con pausa y
solo lo que falta; los xlsx se conservan en data/raw/dane/ipc_anexo_general/.

Conjuntos y serie_id (fuente "dane"):
  ipc_grupos:<código 8 dígitos>.<medida>     divisiones (xx000000) y grupos
  ipc_subclases:<código 8 dígitos>.<medida>  ~190 subclases; medida incluye `indice`
  ipc_ingreso:<nivel>.<medida>               pobres, vulnerables, clase_media, ingresos_altos, total
  ipc_agregados:<agregado>.<medida>          sin_alimentos, energeticos, sin_alimentos_energeticos,
                                             servicios, durables, semidurables, no_durables (2009+)
  ipc_total:total.indice / .var_mensual      serie de empalme 2003+ (anexos Indices y Variacion)
  medida ∈ indice, var_mensual, var_corrido, var_anual, contrib_mensual, contrib_corrido, contrib_anual
Los nombres de código → descripción se guardan en data/raw/dane/ipc_nombres/.
"""

from __future__ import annotations

import csv
import re
import time
from datetime import date, datetime, timezone
from pathlib import Path

from datos_colombia.comun.almacen import Observacion, a_float, guardar_observaciones
from datos_colombia.comun.config import DATOS_DIR
from datos_colombia.comun.errores import Aviso
from datos_colombia.comun.http import TIMEOUT, sesion

FUENTE = "dane"
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
MESES_LARGOS = [
    "enero", "febrero", "marzo", "abril", "mayo", "junio",
    "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
]
PRIMER_MES = (2019, 1)
PAUSA_DESCARGA = 4  # segundos entre descargas (el DANE limita por tasa)
DIR_ANEXOS = "ipc_anexo_general"

MEDIDAS_VAR = ["var_mensual", "var_corrido", "var_anual"]
MEDIDAS_CONTRIB = ["contrib_mensual", "contrib_corrido", "contrib_anual"]
UNIDAD = {"indice": "índice dic-2018=100", "var": "%", "contrib": "puntos porcentuales"}

NIVELES = {
    "pobres": "pobres", "vulnerables": "vulnerables", "clase media": "clase_media",
    "ingresos altos": "ingresos_altos", "total": "total",
}
# fragmento del título de la hoja (minúsculas) → agregado; el orden importa
AGREGADOS = [
    ("menos energéticos y alimentos", "sin_alimentos_energeticos"),
    ("sin alimentos", "sin_alimentos"),
    ("energéticos", "energeticos"),
    ("servicios", "servicios"),
    ("semi-durables", "semidurables"),
    ("semidurables", "semidurables"),
    ("no durables", "no_durables"),
    ("durables", "durables"),
]


# ---------- URLs y descarga ----------

def urls_anexo_general(anio: int, mes: int) -> list[str]:
    m, aa = MESES[mes - 1], str(anio)[2:]
    return [
        f"https://www.dane.gov.co/files/operaciones/IPC/{m}{anio}/anex-IPC-{m}{anio}.xlsx",
        f"https://www.dane.gov.co/files/operaciones/IPC/anex-IPC-{m}{anio}.xlsx",
        f"https://www.dane.gov.co/files/investigaciones/boletines/ipc/anexo_ipc_{m}{aa}.xlsx",
    ]


def nombre_archivo(anio: int, mes: int) -> str:
    return f"anex-IPC-{anio}-{mes:02d}.xlsx"


def meses_entre(desde: tuple[int, int], hasta: tuple[int, int]):
    a, m = desde
    while (a, m) <= hasta:
        yield a, m
        a, m = (a, m + 1) if m < 12 else (a + 1, 1)


def anexos_locales(base: Path | None = None) -> dict[tuple[int, int], Path]:
    """{(año, mes): ruta} de los anexos ya descargados, en cualquier partición extraido=."""
    raiz = (base or DATOS_DIR) / "raw" / FUENTE / DIR_ANEXOS
    encontrados: dict[tuple[int, int], Path] = {}
    for ruta in sorted(raiz.glob("extraido=*/anex-IPC-????-??.xlsx")):
        a, m = ruta.stem.split("-")[2:4]
        encontrados[(int(a), int(m))] = ruta  # la partición más reciente gana
    return encontrados


def descargar_faltantes(hasta: tuple[int, int], base: Path | None = None, pausa: float = PAUSA_DESCARGA) -> dict:
    """Baja los anexos que no estén en disco. Devuelve {bajados, faltan, bloqueado}."""
    locales = anexos_locales(base)
    hoy = datetime.now(timezone.utc).date().isoformat()
    destino = (base or DATOS_DIR) / "raw" / FUENTE / DIR_ANEXOS / f"extraido={hoy}"
    s = sesion(reintentos=0)
    bajados, faltan, bloqueado = [], [], False
    for anio, mes in meses_entre(PRIMER_MES, hasta):
        if (anio, mes) in locales or bloqueado:
            continue
        ok = False
        for url in urls_anexo_general(anio, mes):
            r = s.get(url, timeout=TIMEOUT)
            if r.status_code == 429:
                bloqueado = True
                break
            if r.status_code == 200 and "html" not in r.headers.get("Content-Type", ""):
                destino.mkdir(parents=True, exist_ok=True)
                (destino / nombre_archivo(anio, mes)).write_bytes(r.content)
                ok = True
                break
        (bajados if ok else faltan).append(f"{anio}-{mes:02d}")
        time.sleep(pausa)
    return {"bajados": bajados, "faltan": faltan, "bloqueado": bloqueado}


# ---------- utilidades de parseo ----------

def _num(v):
    if isinstance(v, str) and v.strip().lower() in {"nd", "n.d.", "n.d", "-"}:
        return None
    return a_float(v)


def _texto(v) -> str:
    return str(v).strip() if v is not None else ""


def _filas(ws) -> list[tuple]:
    return [r for r in ws.iter_rows(values_only=True) if any(c is not None for c in r)]


def _es_codigo(v) -> bool:
    return bool(re.fullmatch(r"\d{8}", _texto(v)))


def _mes_largo(v) -> int | None:
    t = _texto(v).lower()
    return MESES_LARGOS.index(t) + 1 if t in MESES_LARGOS else None


def _buscar_hoja(wb, condicion):
    """Primera hoja en la que alguna de las primeras 8 filas cumple `condicion(fila)`."""
    for ws in wb.worksheets:
        for r in ws.iter_rows(min_row=1, max_row=8, values_only=True):
            if condicion([_texto(c) for c in r]):
                return _filas(ws)
    return None


def _obs(conjunto: str, serie: str, medida: str, fecha: date, valor, frecuencia="mensual") -> Observacion:
    unidad = UNIDAD["indice"] if medida == "indice" else UNIDAD[medida.split("_")[0]]
    return Observacion(FUENTE, conjunto, f"{conjunto}:{serie}.{medida}", fecha, valor, unidad, frecuencia)


# ---------- hojas del anexo mensual ----------

def parsear_grupos(filas: list[tuple], fecha: date) -> tuple[list[Observacion], dict[str, str]]:
    """Hoja 'Divisiones y grupos': Código | nombre | var ×3 | contrib ×3."""
    obs, nombres = [], {}
    for r in filas:
        if not _es_codigo(r[0]):
            continue
        cod = _texto(r[0])
        nombres[cod] = " ".join(_texto(r[1]).split())
        for i, medida in enumerate(MEDIDAS_VAR + MEDIDAS_CONTRIB):
            if 2 + i < len(r):
                obs.append(_obs("ipc_grupos", cod, medida, fecha, _num(r[2 + i])))
    if not obs:
        raise ValueError("hoja de divisiones y grupos sin filas con código")
    return obs, nombres


def parsear_subclases(filas: list[tuple], fecha: date) -> tuple[list[Observacion], dict[str, str]]:
    """Hoja de subclases. Columnas localizadas por encabezado: 'Subclase' (código en la anterior),
    'Índice' y las tres variaciones siguientes. 2019 trae Año/Mes/Ciudad delante; 2020+ no."""
    cab = next((r for r in filas if "Subclase" in [_texto(c) for c in r]), None)
    if cab is None:
        raise ValueError("hoja de subclases sin encabezado 'Subclase'")
    cols = [_texto(c) for c in cab]
    c_sub = cols.index("Subclase")
    c_ind = cols.index("Índice")
    obs, nombres = [], {}
    for r in filas:
        if c_sub < 1 or not _es_codigo(r[c_sub - 1]):
            continue
        cod = _texto(r[c_sub - 1])
        nombres[cod] = " ".join(_texto(r[c_sub]).split())
        obs.append(_obs("ipc_subclases", cod, "indice", fecha, _num(r[c_ind])))
        for i, medida in enumerate(MEDIDAS_VAR):
            if c_ind + 1 + i < len(r):
                obs.append(_obs("ipc_subclases", cod, medida, fecha, _num(r[c_ind + 1 + i])))
    if not obs:
        raise ValueError("hoja de subclases sin filas con código")
    return obs, nombres


def parsear_ingreso(filas: list[tuple], fecha: date) -> list[Observacion]:
    """Hoja por niveles de ingreso: fila de niveles (Pobres, Vulnerables, …) con tres medidas cada uno."""
    i_niv = next((i for i, r in enumerate(filas) if "pobres" in [_texto(c).lower() for c in r]), None)
    if i_niv is None:
        raise ValueError("hoja de niveles de ingreso sin fila 'Pobres'")
    niveles = filas[i_niv]
    datos = next((r for r in filas[i_niv + 2:] if _texto(r[0]) and _num(r[1]) is not None), None)
    if datos is None:
        raise ValueError("hoja de niveles de ingreso sin fila de datos")
    obs = []
    for c, celda in enumerate(niveles):
        nivel = NIVELES.get(_texto(celda).lower())
        if nivel is None:
            continue
        for i, medida in enumerate(MEDIDAS_VAR):
            if c + i < len(datos):
                obs.append(_obs("ipc_ingreso", nivel, medida, fecha, _num(datos[c + i])))
    return obs


def parsear_anexo_general(ruta: Path, fecha: date) -> tuple[list[Observacion], dict[str, str]]:
    import openpyxl

    wb = openpyxl.load_workbook(ruta, read_only=True, data_only=True)
    grupos = _buscar_hoja(wb, lambda f: "Código" in f and "Divisiones y grupos" in f)
    subclases = _buscar_hoja(wb, lambda f: "Subclase" in f and "Índice" in f)
    ingreso = _buscar_hoja(wb, lambda f: "Pobres" in f)
    if grupos is None or subclases is None or ingreso is None:
        raise ValueError(f"{ruta.name}: no se encontraron las hojas de grupos/subclases/ingreso")
    o1, n1 = parsear_grupos(grupos, fecha)
    o2, n2 = parsear_subclases(subclases, fecha)
    o3 = parsear_ingreso(ingreso, fecha)
    return o1 + o2 + o3, {**n1, **n2}


# ---------- series históricas (solo del anexo más reciente) ----------

def parsear_agregados(ruta: Path) -> list[Observacion]:
    """Hojas 'Índice y variación mensual, año corrido y anual del IPC de …' (2009+): Año | Mes | Índice | var ×3.
    Solo el primer bloque de columnas (la hoja 'sin alimentos' trae dos bloques lado a lado)."""
    import openpyxl

    wb = openpyxl.load_workbook(ruta, read_only=True, data_only=True)
    obs = []
    for ws in wb.worksheets:
        filas = _filas(ws)
        if not filas:
            continue
        titulo = _texto(filas[0][0]).lower()
        if "índice y variación" not in titulo:
            continue
        agregado = next((a for frag, a in AGREGADOS if frag in titulo), None)
        if agregado is None:
            continue
        for r in filas:
            mes = _mes_largo(r[1]) if len(r) > 1 else None
            anio = _num(r[0]) if mes else None
            if not mes or anio is None:
                continue
            fecha = date(int(anio), mes, 1)
            obs.append(_obs("ipc_agregados", agregado, "indice", fecha, _num(r[2])))
            for i, medida in enumerate(MEDIDAS_VAR):
                if 3 + i < len(r):
                    obs.append(_obs("ipc_agregados", agregado, medida, fecha, _num(r[3 + i])))
    if not obs:
        raise ValueError(f"{ruta.name}: sin hojas de agregados")
    return obs


def parsear_matriz_mes_anio(filas: list[tuple], medida: str) -> list[Observacion]:
    """Tabla Mes × Año (anexos Indices y Variacion del IPC total, 2003+)."""
    cab = next((r for r in filas if _texto(r[0]) == "Mes"), None)
    if cab is None:
        raise ValueError("sin fila de encabezado 'Mes'")
    anios = [(c, int(_num(v))) for c, v in enumerate(cab) if c > 0 and _num(v) is not None]
    obs = []
    for r in filas:
        mes = _mes_largo(r[0])
        if not mes:
            continue
        for c, anio in anios:
            if c < len(r) and r[c] is not None:
                obs.append(_obs("ipc_total", "total", medida, date(anio, mes, 1), _num(r[c])))
    if not obs:
        raise ValueError("matriz mes × año vacía")
    return obs


def parsear_total(ruta: Path, medida: str) -> list[Observacion]:
    import openpyxl

    wb = openpyxl.load_workbook(ruta, read_only=True, data_only=True)
    return parsear_matriz_mes_anio(_filas(wb.worksheets[0]), medida)


# ---------- orquestación ----------

def guardar_nombres(nombres: dict[str, str], base: Path | None = None) -> Path:
    hoy = datetime.now(timezone.utc).date().isoformat()
    destino = (base or DATOS_DIR) / "raw" / FUENTE / "ipc_nombres" / f"extraido={hoy}"
    destino.mkdir(parents=True, exist_ok=True)
    ruta = destino / "nombres.csv"
    with ruta.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["codigo", "nombre", "nivel"])
        for cod in sorted(nombres):
            nivel = "division" if cod.endswith("000000") else ("grupo" if cod.endswith("00000") else "subclase")
            w.writerow([cod, nombres[cod], nivel])
    return ruta


def extraer(hasta: tuple[int, int], base: Path | None = None, descargar: bool = True) -> dict[str, int | str]:
    """Descarga lo que falte hasta (año, mes), parsea todos los anexos locales y escribe un parquet por conjunto."""
    resumen: dict[str, int | str] = {}
    if descargar:
        d = descargar_faltantes(hasta, base)
        resumen["bajados"] = len(d["bajados"])
        if d["faltan"]:
            resumen["faltan"] = ",".join(d["faltan"][:6]) + ("…" if len(d["faltan"]) > 6 else "")
    locales = anexos_locales(base)
    if not locales:
        raise Aviso("sin anexos del IPC en disco; reintentar la descarga más tarde (el DANE limita por tasa)")
    por_conjunto: dict[str, list[Observacion]] = {}
    nombres: dict[str, str] = {}
    for (anio, mes), ruta in sorted(locales.items()):
        obs, n = parsear_anexo_general(ruta, date(anio, mes, 1))
        nombres.update(n)
        for o in obs:
            por_conjunto.setdefault(o.conjunto, []).append(o)
    ultimo = locales[max(locales)]
    por_conjunto["ipc_agregados"] = parsear_agregados(ultimo)
    for conjunto, obs in por_conjunto.items():
        guardar_observaciones(obs, FUENTE, conjunto, base)
        resumen[conjunto] = len(obs)
    guardar_nombres(nombres, base)
    resumen["meses"] = len(locales)
    if descargar and d["bloqueado"]:
        resumen["aviso"] = "429 del DANE: quedaron meses sin bajar, repetir más tarde"
    return resumen
