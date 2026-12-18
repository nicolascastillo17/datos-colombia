from _db import volcar

volcar("""
SELECT serie_id, nombre, unidad, frecuencia, tema, fecha, valor,
       valor_anterior, fecha_anterior, variacion, variacion_pct
FROM kpi.ultimo_valor
ORDER BY tema, nombre
""")
