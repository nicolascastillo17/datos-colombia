"""Utilidad común de los data loaders: consulta Neon con el rol `lector` y
escribe JSON a stdout (contrato de Observable Framework).

Cada loader `X.json.py` hace: `volcar("SELECT ...")`.
Requiere DATABASE_URL_LECTOR en el entorno (en local, `source` del .env;
en GitHub Actions, el secret). psycopg viene del paquete datos_colombia.
"""

from __future__ import annotations

import datetime as dt
import decimal
import json
import os
import sys

import psycopg
from psycopg.rows import dict_row


def _json_default(v):
    if isinstance(v, (dt.date, dt.datetime)):
        return v.isoformat()
    if isinstance(v, decimal.Decimal):
        return float(v)
    raise TypeError(type(v))


def consultar(sql: str, params=None) -> list[dict]:
    url = os.environ.get("DATABASE_URL_LECTOR")
    if not url:
        sys.exit("Falta DATABASE_URL_LECTOR (rol lector) para construir el tablero")
    with psycopg.connect(url, connect_timeout=20, application_name="dashboards-build", row_factory=dict_row) as c:
        return c.execute(sql, params).fetchall()


def volcar(sql: str, params=None) -> None:
    json.dump(consultar(sql, params), sys.stdout, default=_json_default, ensure_ascii=False)
