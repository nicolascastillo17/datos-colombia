from _db import volcar

volcar("""
SELECT f.fuente, f.ultima_fecha, f.ultima_extraccion, f.filas,
       count(c.serie_id) AS series_publicadas
FROM kpi.frescura f
LEFT JOIN macro.catalogo_series c ON c.fuente = f.fuente AND c.publicable
GROUP BY 1, 2, 3, 4
ORDER BY 1
""")
