# Tableros públicos (Observable Framework)

Sitio estático construido con [Observable Framework](https://observablehq.com/framework/)
y publicado en GitHub Pages (ADR 0005). Los *data loaders* en `src/data/*.json.py`
consultan las vistas `kpi.*` y `macro.*` de Neon con el rol `lector` durante el
build; el sitio resultante no toca la base.

## Local

```bash
cd dashboards
npm ci
source ../.venv/bin/activate            # psycopg viene del paquete datos_colombia
export DATABASE_URL_LECTOR="$(grep '^DATABASE_URL_LECTOR=' ../.env | cut -d= -f2-)"
npm run dev                              # http://localhost:3000
npm run build                            # → dist/
```

## Estructura

- `src/index.md` portada y frescura · `src/macro.md` Pulso macro · `src/fuentes.md` catálogo.
- `src/components/viz.js` tarjeta, líneas con crosshair/tooltip, tabla.
- `src/styles.css` tokens por rol (paleta validada, modo claro/oscuro).
- `src/data/_db.py` utilidad común; cada `X.json.py` = una consulta.

## Reglas

- Cada gráfica muestra fuente y fecha de corte.
- Colores por slot fijo (`--series-N`), nunca por posición; sin doble eje.
- Agregar una serie al tablero = agregarla antes a `macro.catalogo_series` (`sql/02_macro_vistas.sql`).
