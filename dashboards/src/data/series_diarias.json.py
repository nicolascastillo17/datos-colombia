"""Series diarias de los últimos 3 años para las gráficas de corto plazo."""

from _db import volcar

volcar("""
SELECT serie_id, nombre, unidad, fecha, valor
FROM macro.observaciones
WHERE frecuencia = 'diaria'
  AND fecha >= CURRENT_DATE - INTERVAL '3 years'
ORDER BY serie_id, fecha
""")
