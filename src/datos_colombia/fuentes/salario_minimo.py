"""Salario mínimo mensual legal vigente (SMMLV) y auxilio de transporte, 1984–2026.

No hay API ni archivo oficial descargable: BanRep lo publica en un visor SAS y
MinTrabajo en decretos anuales. La tabla vive aquí, con el decreto que fija cada
valor, y se actualiza a mano cada diciembre (transcrita el 2026-12-02 de la
compilación de decretos de consultorcontable.com; contrastada con
salariominimocolombia.net). Desde 1984 el salario es único (urbano y rural,
decreto 3506 de 1983). 1985: dos compilaciones difieren (13.558 vs. 13.588);
se usa 13.558, el valor del decreto citado por la mayoría de fuentes.
2026: decreto 1469 de 2025 y decreto transitorio 0159 de 2026 (mismo valor).

Series (fuente "mintrabajo", conjunto "salario_minimo", anual, COP corrientes):
  salario_minimo:smmlv, salario_minimo:auxilio_transporte,
  salario_minimo:smmlv_con_auxilio, salario_minimo:smmlv.var_anual (%)
"""

from __future__ import annotations

from datetime import date

from datos_colombia.comun.almacen import Observacion, guardar_observaciones

FUENTE = "mintrabajo"
CONJUNTO = "salario_minimo"

# año: (smmlv, auxilio de transporte, norma)
TABLA: dict[int, tuple[int, int | None, str]] = {
    1984: (11_298, None, "Decreto 3506 de 1983"),
    1985: (13_558, None, "Decreto 1 de 1985"),
    1986: (16_811, None, "Decreto 3754 de 1985"),
    1987: (20_510, None, "Decreto 3732 de 1986"),
    1988: (25_637, None, "Decreto 2545 de 1987"),
    1989: (32_560, None, "Decreto 2662 de 1988"),
    1990: (41_025, 3_798, "Decreto 3000 de 1989"),
    1991: (51_716, 4_787, "Decreto 3074 de 1990"),
    1992: (65_190, 6_033, "Decreto 2867 de 1991"),
    1993: (81_510, 7_542, "Decreto 2061 de 1992"),
    1994: (98_700, 8_705, "Decreto 2548 de 1993"),
    1995: (118_934, 10_815, "Decreto 2872 de 1994"),
    1996: (142_125, 13_567, "Decreto 2310 de 1995"),
    1997: (172_005, 17_250, "Decreto 2334 de 1996"),
    1998: (203_826, 20_700, "Decreto 3106 de 1997"),
    1999: (236_460, 24_012, "Decreto 2560 de 1998"),
    2000: (260_100, 26_413, "Decreto 2647 de 1999"),
    2001: (286_000, 30_000, "Decreto 2579 de 2000"),
    2002: (309_000, 34_000, "Decreto 2910 de 2001"),
    2003: (332_000, 37_500, "Decreto 3232 de 2002"),
    2004: (358_000, 41_600, "Decreto 3770 de 2003"),
    2005: (381_500, 44_500, "Decreto 4360 de 2004"),
    2006: (408_000, 47_700, "Decreto 4686 de 2005"),
    2007: (433_700, 50_800, "Decreto 4580 de 2006"),
    2008: (461_500, 55_000, "Decreto 4965 de 2007"),
    2009: (496_900, 59_300, "Decreto 4868 de 2008"),
    2010: (515_000, 61_500, "Decreto 5053 de 2009"),
    2011: (535_600, 63_600, "Decreto 033 de 2011"),
    2012: (566_700, 67_800, "Decreto 4919 de 2011"),
    2013: (589_500, 70_500, "Decreto 2738 de 2012"),
    2014: (616_000, 72_000, "Decreto 3068 de 2013"),
    2015: (644_350, 74_000, "Decreto 2731 de 2014"),
    2016: (689_455, 77_700, "Decreto 2552 de 2015"),
    2017: (737_717, 83_140, "Decreto 2209 de 2016"),
    2018: (781_242, 88_211, "Decreto 2269 de 2017"),
    2019: (828_116, 97_032, "Decreto 2451 de 2018"),
    2020: (877_803, 102_854, "Decreto 2360 de 2019"),
    2021: (908_526, 106_454, "Decreto 1786 de 2020"),
    2022: (1_000_000, 117_172, "Decreto 1724 de 2021"),
    2023: (1_160_000, 140_606, "Decreto 2623 de 2022"),
    2024: (1_300_000, 162_000, "Decreto 2292 de 2023"),
    2025: (1_423_500, 200_000, "Decreto 1572 de 2024"),
    2026: (1_750_905, 249_095, "Decreto 1469 de 2025; Decreto 0159 de 2026"),
}


def observaciones(tabla: dict[int, tuple[int, int | None, str]] = TABLA) -> list[Observacion]:
    obs = []
    anterior = None
    for anio in sorted(tabla):
        smmlv, auxilio, _ = tabla[anio]
        f = date(anio, 1, 1)
        obs.append(Observacion(FUENTE, CONJUNTO, f"{CONJUNTO}:smmlv", f, float(smmlv), "COP corrientes al mes", "anual"))
        obs.append(Observacion(FUENTE, CONJUNTO, f"{CONJUNTO}:auxilio_transporte", f, None if auxilio is None else float(auxilio), "COP corrientes al mes", "anual"))
        obs.append(Observacion(FUENTE, CONJUNTO, f"{CONJUNTO}:smmlv_con_auxilio", f, float(smmlv + (auxilio or 0)), "COP corrientes al mes", "anual"))
        var = None if anterior is None else round((smmlv / anterior - 1) * 100, 2)
        obs.append(Observacion(FUENTE, CONJUNTO, f"{CONJUNTO}:smmlv.var_anual", f, var, "%", "anual"))
        anterior = smmlv
    return obs


def extraer() -> dict[str, int]:
    obs = observaciones()
    guardar_observaciones(obs, FUENTE, CONJUNTO)
    return {CONJUNTO: len(obs), "ultimo_anio": max(TABLA)}


def probar() -> str:
    ultimo = max(TABLA)
    aviso = "" if ultimo >= date.today().year else f" — FALTA el decreto de {date.today().year}"
    valor = f"{TABLA[ultimo][0]:,}".replace(",", ".")
    return f"tabla embebida {min(TABLA)}–{ultimo}; SMMLV {ultimo} = {valor} COP{aviso}"
