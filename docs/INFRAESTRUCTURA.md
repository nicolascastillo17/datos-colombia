# Infraestructura

Stack aceptado el 2026-11-23 (ADR 0002, 0004, 0005; 0003 reemplazado).

| Componente | Dónde | Estado | Costo/mes | Notas |
|---|---|---|---|---|
| Código | GitHub público [`nicolascastillo17/datos-colombia`](https://github.com/nicolascastillo17/datos-colombia) | creado 2026-11-23 | US$0 | Push por SSH con alias `github-personal`. `main` protegida: PR obligatorio + checks `pruebas (3.10)` y `pruebas (3.12)`; sin aprobaciones requeridas (un mantenedor) |
| CI | GitHub Actions `ci.yml` (pytest, 3.10 y 3.12) | activo, verde | US$0 | Sin secretos; corre en PRs de forks |
| Extracción + carga programada | GitHub Actions `extraer.yml`, cron 13:17 UTC (08:17 Bogotá) | encendido 2026-11-23 | US$0 | `extraer` con `continue-on-error`; `cargar` con secret `DATABASE_URL`; Parquet de cada corrida como artifact 14 días |
| Postgres curado | Neon Free, proyecto `datos-colombia`, rama `production`, base `neondb` | creado 2026-11-23 | US$0 | Límites: 1 GB, 100 CU-h/mes. Roles creados por SQL (no consola: heredaría `neon_superuser`): `escritor_cron` (carga raw, sin DDL), `lector` (SELECT); dueño `neondb_owner` solo para `aplicar-sql` |
| Tableros públicos | Observable Framework (`dashboards/`) → GitHub Pages, workflow `tableros.yml` | listo en repo; Pages por activar | US$0 | Build tras cada `extraer` y en pushes a `dashboards/`/`sql/`; secret `DATABASE_URL_LECTOR` |
| Secretos | GitHub Secrets: `DATABASE_URL` (escritor_cron, creado); `DATOS_GOV_APP_TOKEN` (pendiente). Local `.env`: además `DATABASE_URL_OWNER` y `DATABASE_URL_LECTOR` | parcial | US$0 | Nunca en el repo; la URL del dueño nunca sale del Mac |
| Consulta desde Claude | Servidor MCP local `datos-colombia-postgres` (`.mcp.json` + `mcp/dbhub.toml`, DBHub) con rol `lector`; Claude Code / Cowork lo cargan en esta carpeta | verificado 2026-11-23 (DBHub levanta y conecta con `lector`) | US$0 | No es `.mcpb`: la cuenta de Claude tiene Allowlist de organización. Requiere `DATABASE_URL_LECTOR` exportada (ver `mcp/README.md`) |
| Consulta desde DBeaver | Conexión `datos-colombia · lector (Neon)` | creada 2026-11-23 | US$0 | Keep-Alive desactivado para no gastar CU-h |

## Acceso desde el Mac del mantenedor

La cuenta personal convive con la de Griky sin cambiar de sesión:
- `~/.ssh/config` → `Host github-personal` con `~/.ssh/id_ed25519_personal`.
- `~/.gitconfig` → `includeIf "gitdir:~/Documents/datos-colombia/"` carga
  `~/.gitconfig-personal` (correo `noreply` de GitHub).
- Remoto: `git@github-personal:nicolascastillo17/datos-colombia.git`.
- VS Code sigue con la cuenta `griky-nc`; no interviene en el push por terminal.

Ruta de escalamiento: Neon Launch (pago por uso, misma cadena) o `pg_dump` a
AWS RDS con ADR nuevo.
