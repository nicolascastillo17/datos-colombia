from _db import volcar

volcar("""
SELECT serie_id, nombre, unidad, tema, anio, valor
FROM kpi.serie_anual
ORDER BY serie_id, anio
""")
