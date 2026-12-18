"""Último dato de cada mes por serie (toda la historia) para gráficas largas."""

from _db import volcar

volcar("""
SELECT serie_id, nombre, unidad, tema, mes, valor
FROM kpi.serie_mensual
ORDER BY serie_id, mes
""")
