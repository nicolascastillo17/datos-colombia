"""DANE — anexos publicados del IPC (sin API).

- `anex-IPC-Variacion-{mes}{aaaa}.xlsx`: variación mensual del IPC total, 2003+ (una hoja, Mes × Año).
- `anex-IPC-Indices-{mes}{aaaa}.xlsx`: índice de empalme del IPC total, 2003+ (misma forma).
- `anex-IPC-{mes}{aaaa}.xlsx` (anexo general): divisiones, grupos, subclases, niveles de ingreso
  solo para el mes de proceso → se reconstruye la historia mes a mes en dane_ipc.py.
Patrón de carpeta por mes verificado desde 2025 (respuesta oficial del DANE, dic-2024).
"""

from __future__ import annotations

from datetime import date

from datos_colombia.comun.almacen import guardar_binario, guardar_observaciones
from datos_colombia.comun.http import TIMEOUT, TIMEOUT_PROBAR, sesion
from datos_colombia.fuentes import dane_ipc

FUENTE = "dane"
MESES = dane_ipc.MESES


def url_anexo_ipc(anio: int, mes: int, tipo: str = "Variacion") -> str:
    m = f"{MESES[mes - 1]}{anio}"
    return f"https://www.dane.gov.co/files/operaciones/IPC/{m}/anex-IPC-{tipo}-{m}.xlsx"


def _ultimo_mes_publicado(hoy: date | None = None) -> tuple[int, int]:
    """El IPC de un mes se publica en los primeros días del mes siguiente."""
    hoy = hoy or date.today()
    anio, mes = (hoy.year, hoy.month - 1) if hoy.month > 1 else (hoy.year - 1, 12)
    if hoy.day < 10:  # aún no publicado: retroceder un mes más
        anio, mes = (anio, mes - 1) if mes > 1 else (anio - 1, 12)
    return anio, mes


def _bajar(url: str, conjunto: str):
    r = sesion().get(url, timeout=TIMEOUT)
    r.raise_for_status()
    return guardar_binario(r.content, FUENTE, conjunto, url.rsplit("/", 1)[-1])


def extraer_ipc(anio: int | None = None, mes: int | None = None) -> dict:
    if anio is None or mes is None:
        anio, mes = _ultimo_mes_publicado()
    resumen: dict = {}
    total = []
    for tipo, conjunto, medida in (("Variacion", "ipc_anexo_variacion", "var_mensual"), ("Indices", "ipc_anexo_indices", "indice")):
        ruta = _bajar(url_anexo_ipc(anio, mes, tipo), conjunto)
        total += dane_ipc.parsear_total(ruta, medida)
    guardar_observaciones(total, FUENTE, "ipc_total")
    resumen["ipc_total"] = len(total)
    resumen.update(dane_ipc.extraer((anio, mes)))
    return resumen


def probar() -> str:
    anio, mes = _ultimo_mes_publicado()
    url = url_anexo_ipc(anio, mes)
    r = sesion(reintentos=1).head(url, timeout=TIMEOUT_PROBAR, allow_redirects=True)
    tipo = r.headers.get("Content-Type", "")
    if r.status_code != 200 or "html" in tipo:
        raise RuntimeError(f"{r.status_code} {tipo} en {url}")
    return f"anexo IPC {MESES[mes - 1]}{anio} disponible ({r.headers.get('Content-Length', '?')} bytes)"
