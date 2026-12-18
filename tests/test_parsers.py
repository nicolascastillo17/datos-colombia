"""Pruebas offline de parsers con fixtures que reproducen la forma de cada respuesta.

Reemplazar cada fixture por un recorte real al validar la fuente desde el Mac.
"""

from datetime import date

import pyarrow.parquet as pq

from datos_colombia.comun.almacen import a_float, guardar_observaciones
from datos_colombia.fuentes import banco_mundial, banrep_sdmx, dane, datos_gov, fedesarrollo, gdelt, gdim, pwt, wid

SDMX_GENERICO = b"""<?xml version="1.0" encoding="UTF-8"?>
<message:GenericData xmlns:message="http://www.sdmx.org/resources/sdmxml/schemas/v2_1/message"
  xmlns:generic="http://www.sdmx.org/resources/sdmxml/schemas/v2_1/data/generic">
 <message:DataSet>
  <generic:Series>
   <generic:SeriesKey>
    <generic:Value id="REFERENCE_AREA" value="CO"/>
    <generic:Value id="SUBJECT" value="IRCBRM01"/>
    <generic:Value id="UNIT_MEASURE" value="PA"/>
    <generic:Value id="FREQ" value="D"/>
   </generic:SeriesKey>
   <generic:Obs><generic:ObsDimension value="2026-11-22"/><generic:ObsValue value="12.25"/></generic:Obs>
   <generic:Obs><generic:ObsDimension value="2026-11-23"/><generic:ObsValue value="12.25"/></generic:Obs>
  </generic:Series>
 </message:DataSet>
</message:GenericData>"""

SDMX_ESPECIFICO = b"""<?xml version="1.0"?>
<message:StructureSpecificData xmlns:message="http://www.sdmx.org/resources/sdmxml/schemas/v2_1/message">
 <message:DataSet>
  <Series REFERENCE_AREA="CO" SUBJECT="CCUSMA02" UNIT_MEASURE="COP" FREQ="M">
   <Obs TIME_PERIOD="2026-10" OBS_VALUE="3850.5"/>
   <Obs TIME_PERIOD="2026-Q3" OBS_VALUE="NaN"/>
  </Series>
 </message:DataSet>
</message:StructureSpecificData>"""


def test_banrep_generico():
    obs = banrep_sdmx.parsear(SDMX_GENERICO, "tpm")
    assert [(o.fecha, o.valor) for o in obs] == [(date(2026, 11, 22), 12.25), (date(2026, 11, 23), 12.25)]
    assert obs[0].serie_id == "tpm:IRCBRM01.PA" and obs[0].frecuencia == "diaria" and obs[0].unidad == "PA"


def test_banrep_series_con_mismo_subject_y_distinta_unidad():
    """Caso real IBR 2026-11-23: IRIBRM00 efectiva (ER) y nominal (NR)."""
    def serie(unidad, valor):
        return f"""<generic:Series><generic:SeriesKey>
          <generic:Value id="REFERENCE_AREA" value="CO"/><generic:Value id="SUBJECT" value="IRIBRM00"/>
          <generic:Value id="EXPENDITURE" value="_Z"/><generic:Value id="ACTIVITY" value="_Z"/>
          <generic:Value id="ADJUSTMENT" value="_Z"/><generic:Value id="UNIT_MEASURE" value="{unidad}"/>
          <generic:Value id="FREQ" value="D"/></generic:SeriesKey>
          <generic:Attributes><generic:Value id="DOMAIN" value="FINMARK"/></generic:Attributes>
          <generic:Obs><generic:ObsDimension value="20261123"/><generic:ObsValue value="{valor}"/></generic:Obs>
        </generic:Series>"""
    xml = f"""<message:GenericData xmlns:message="http://www.sdmx.org/resources/sdmxml/schemas/v2_1/message"
      xmlns:generic="http://www.sdmx.org/resources/sdmxml/schemas/v2_1/data/generic"><message:DataSet>
      {serie("ER", "9.45")}{serie("NR", "9.05")}</message:DataSet></message:GenericData>"""
    obs = banrep_sdmx.parsear(xml.encode(), "ibr")
    assert {o.serie_id: o.valor for o in obs} == {"ibr:IRIBRM00.ER": 9.45, "ibr:IRIBRM00.NR": 9.05}


def test_banrep_formatos_de_periodo():
    f = banrep_sdmx._fecha
    assert f("20260101") == date(2026, 1, 1)  # formato real observado en BanRep
    assert f("202603") == date(2026, 3, 1)
    assert f("2026-11-21T00:00:00") == date(2026, 11, 21)
    assert f("2026-M11") == date(2026, 11, 1)
    assert f("2026") == date(2026, 1, 1)


def test_banrep_especifico_y_periodos():
    obs = banrep_sdmx.parsear(SDMX_ESPECIFICO, "trm")
    assert obs[0].fecha == date(2026, 10, 1) and obs[0].valor == 3850.5 and obs[0].frecuencia == "mensual"
    assert obs[1].fecha == date(2026, 7, 1) and obs[1].valor is None


def test_datos_gov_trm():
    filas = [{"valor": "3461.92", "unidad": "COP", "vigenciadesde": "2026-11-21T00:00:00.000", "vigenciahasta": "2026-11-23T00:00:00.000"}]
    (o,) = datos_gov.parsear(filas, "trm")
    assert o.fecha == date(2026, 11, 21) and o.valor == 3461.92 and o.unidad == "COP"


def test_banco_mundial():
    resp = [
        {"page": 1, "pages": 1, "total": 2},
        [
            {"indicator": {"id": "NY.GDP.MKTP.KD.ZG", "value": "GDP growth"}, "date": "2025", "value": 2.6},
            {"indicator": {"id": "NY.GDP.MKTP.KD.ZG", "value": "GDP growth"}, "date": "2024", "value": None},
        ],
    ]
    obs = banco_mundial.parsear(resp)
    assert obs[0].fecha == date(2025, 1, 1) and obs[0].valor == 2.6 and obs[1].valor is None
    assert banco_mundial.parsear([{"message": "error"}]) == []


def test_gdelt():
    resp = {
        "query_details": {"title": "colombia sourcecountry:CO", "date_resolution": "day"},
        "timeline": [{"series": "Average Tone", "data": [{"date": "20261025T000000Z", "value": -0.34}, {"date": "20261027T000000Z", "value": 1.6201}]}],
    }
    obs = gdelt.parsear(resp, "general", excluir_desde=date(2026, 11, 23))
    assert obs[0].fecha == date(2026, 10, 25) and obs[1].valor == 1.6201
    assert obs[0].serie_id == "timelinetone:general"
    assert gdelt.parsear({}, "general") == []


def test_gdelt_promedia_subdiario_y_excluye_dia_en_curso():
    resp = {"timeline": [{"data": [
        {"date": "20261122T000000Z", "value": -1.0},
        {"date": "20261122T060000Z", "value": 1.0},
        {"date": "20261122T120000Z", "value": 3.0},
        {"date": "20261123T000000Z", "value": 0.0},
    ]}]}
    obs = gdelt.parsear(resp, "general", excluir_desde=date(2026, 11, 23))
    assert [(o.fecha, o.valor) for o in obs] == [(date(2026, 11, 22), 1.0)]


def test_fedesarrollo_csv():
    obs = fedesarrollo.parsear(["fecha,icc,iec,ice\n", "2026-10,-2.4,5.1,-13.2\n"])
    assert {o.serie_id: o.valor for o in obs} == {"icc": -2.4, "iec": 5.1, "ice": -13.2}
    assert obs[0].fecha == date(2026, 10, 1)


def test_dane_url_y_mes_publicado():
    assert dane.url_anexo_ipc(2024, 12).endswith("/IPC/dic2024/anex-IPC-Variacion-dic2024.xlsx")
    assert dane.url_anexo_ipc(2026, 10, "Indices").endswith("/IPC/oct2026/anex-IPC-Indices-oct2026.xlsx")
    assert dane._ultimo_mes_publicado(date(2026, 11, 23)) == (2026, 10)
    assert dane._ultimo_mes_publicado(date(2026, 1, 5)) == (2025, 11)


def test_a_float():
    assert a_float("12,25") == 12.25 and a_float("3461.92") == 3461.92
    assert a_float("") is None and a_float(None) is None and a_float("NaN") is None


def test_guardar_parquet(tmp_path):
    obs = banrep_sdmx.parsear(SDMX_GENERICO, "tpm")
    ruta = guardar_observaciones(obs, "banrep", "tpm", base=tmp_path)
    tabla = pq.read_table(ruta)
    assert tabla.num_rows == 2
    assert tabla.column_names == ["fuente", "conjunto", "serie_id", "fecha", "valor", "unidad", "frecuencia", "extraido_en"]


def test_env_sobrescribe_shell_y_quita_comillas(tmp_path, monkeypatch):
    from datos_colombia.comun import config

    env = tmp_path / ".env"
    env.write_text('DATABASE_URL="postgresql://escritor@x/db"\nDATOS_GOV_APP_TOKEN=\n# comentario\n', encoding="utf-8")
    monkeypatch.setenv("DATABASE_URL", "postgresql://otro-proyecto@y/db")
    monkeypatch.setenv("DATOS_GOV_APP_TOKEN", "token-shell")
    config._cargar_env(env)
    import os

    assert os.environ["DATABASE_URL"] == "postgresql://escritor@x/db"
    assert os.environ["DATOS_GOV_APP_TOKEN"] == "token-shell"  # vacío en .env no pisa


def test_wid_filtra_colombia_y_toma_columna_de_valor():
    csv_ = (
        "entity,code,year,share__welfare_type_before_tax__quantile_richest_1pct__extrapolated_no,share__welfare_type_before_tax__quantile_richest_1pct__extrapolated_no__original_year\n"
        "Albania,ALB,2024,9.29,2022\nColombia,COL,2021,20.91,2021\nColombia,COL,2022,26.96,2022\nColombia,COL,2023,,\n"
    )
    obs = wid.parsear(csv_, "top1_ingreso_pretax")
    assert [(o.fecha.year, o.valor) for o in obs] == [(2021, 20.91), (2022, 26.96)]
    assert obs[0].unidad == "% del ingreso nacional" and obs[0].frecuencia == "anual"


def test_gdim_cohortes_y_pares():
    lineas = [
        "country,code,year,cohort,parent,child,obs,MEANp,MEANc,CAT,COR,BETA,MU050_randomtiebreak,MU050_lb,Q4Q4_randomtiebreak,BHQ4_randomtiebreak\n",
        "Colombia,COL,2018,1980,max,all,1200,6.1,9.8,0.61,0.45,0.52,0.33,0.30,0.6,0.1\n",
        "Colombia,COL,2018,1950,dad,son,300,2.9,5.2,0.70,0.55,,0.25,0.2,0.5,0.05\n",
        "Chile,CHL,2017,1980,max,all,900,8,11,0.7,0.4,0.4,0.4,0.3,0.5,0.2\n",
    ]
    obs = gdim.parsear(lineas)
    ids = {o.serie_id for o in obs}
    assert "CAT:max-all" in ids and "MU050:dad-son" in ids and "BETA:dad-son" not in ids
    assert {o.fecha.year for o in obs} == {1980, 1950}
    assert all(o.fuente == "gdim" for o in obs) and len(obs) == 15
    assert {o.serie_id for o in obs} >= {"Q4Q4:max-all", "BHQ4:dad-son"}


def test_gdim_error_claro_si_cambian_columnas():
    import pytest
    with pytest.raises(ValueError, match="columnas no encontradas"):
        gdim.parsear(["wbcode,cohorte,x\n", "COL,1980,1\n"])


def test_pwt_parsea_filas_y_filtra_pais():
    filas = [
        {"countrycode": "COL", "country": "Colombia", "year": 2023, "rgdpo": 915366.375, "emp": 22.93317, "avh": 2470.61, "labsh": 0.47765},
        {"countrycode": "COL", "country": "Colombia", "year": 1950, "rgdpo": 50000.0, "emp": 3.43, "avh": None, "labsh": 0.472},
        {"countrycode": "CHL", "country": "Chile", "year": 2023, "rgdpo": 1.0, "emp": 1.0, "avh": 1.0, "labsh": 0.5},
    ]
    obs = pwt.parsear(filas)
    assert len(obs) == 8 and {o.fecha.year for o in obs} == {2023, 1950}
    assert next(o for o in obs if o.serie_id == "avh" and o.fecha.year == 1950).valor is None


def test_pwt_derivadas():
    from datetime import date
    from datos_colombia.comun.almacen import Observacion as O
    f = date(2023, 1, 1)
    base = [O("pwt", "productividad", "rgdpo", f, 915366.375, "", "anual"), O("pwt", "productividad", "emp", f, 22.93317, "", "anual"),
            O("pwt", "productividad", "avh", f, 2470.61, "", "anual"), O("pwt", "productividad", "labsh", f, 0.47765, "", "anual"),
            O("pwt", "productividad", "rgdpo", date(2022, 1, 1), 1.0, "", "anual")]  # 2022 incompleto → se omite
    d = {o.serie_id: o.valor for o in pwt.derivar(base)}
    assert abs(d["horas_totales"] - 22.93317 * 2470.61) < 1e-6
    assert abs(d["prod_hora"] - 915366.375 / (22.93317 * 2470.61)) < 1e-9  # ≈ 16.2 USD/hora
    assert abs(d["comp_hora"] - d["prod_hora"] * 0.47765) < 1e-9
    assert len(pwt.derivar(base)) == 3


def test_dane_ipc_urls_y_meses():
    from datos_colombia.fuentes import dane_ipc
    assert dane_ipc.urls_anexo_general(2019, 1)[-1].endswith("/boletines/ipc/anexo_ipc_ene19.xlsx")
    assert dane_ipc.urls_anexo_general(2025, 3)[0].endswith("/IPC/mar2025/anex-IPC-mar2025.xlsx")
    assert list(dane_ipc.meses_entre((2019, 11), (2020, 2))) == [(2019, 11), (2019, 12), (2020, 1), (2020, 2)]
    assert dane_ipc.nombre_archivo(2024, 5) == "anex-IPC-2024-05.xlsx"


def test_dane_ipc_grupos_subclases_ingreso():
    from datos_colombia.fuentes import dane_ipc
    f = date(2019, 1, 1)
    grupos = [
        ("IPC. Variación y contribución", None, None, None, None, None, None, None),
        ("Código", "Divisiones y grupos", "Variación", None, None, "Contribución", None, None),
        (None, None, "Mensual", "Año corrido", "Anual**", "Mensual", "Año corrido", "Anual*"),
        ("01000000", "Alimentos Y Bebidas No Alcohólicas", "1.4", "1.4", "nd", "0.21", "0.21", "nd"),
        ("01100000", "    Alimentos", 1.42, 1.42, 2.0, 0.2, 0.2, 0.3),
        ("Fuente: DANE.", None, None, None, None, None, None, None),
    ]
    obs, nombres = dane_ipc.parsear_grupos(grupos, f)
    d = {o.serie_id: o.valor for o in obs}
    assert d["ipc_grupos:01000000.var_mensual"] == 1.4 and d["ipc_grupos:01000000.var_anual"] is None
    assert d["ipc_grupos:01100000.contrib_anual"] == 0.3 and nombres["01100000"] == "Alimentos"
    assert obs[0].unidad == "%" and obs[3].unidad == "puntos porcentuales"

    sub2019 = [
        ("Año", "Mes", "Ciudad", "Cód. artículo", "Subclase", "Índice", "Variaciones", None, None),
        (None, None, None, None, None, None, "Mensual", "Año corrido", "Anual**"),
        ("2019", "1", "NACIONAL", "01110100", "Arroz", "100.55", "0.55", "0.55", "2.17"),
    ]
    sub2025 = [
        ("Código", "Subclase", "Índice", "Variaciones", None, None, "Contribuciones", None, None),
        (None, None, None, "Mensual", "Año corrido", "Anual", "Mensual", "Año corrido", "Anual"),
        ("01110100", "Arroz", "164.93", "-0.24", "-0.24", "-0.47", "0", "0", "-0.01"),
    ]
    a = {o.serie_id: o.valor for o in dane_ipc.parsear_subclases(sub2019, f)[0]}
    b = {o.serie_id: o.valor for o in dane_ipc.parsear_subclases(sub2025, f)[0]}
    assert a["ipc_subclases:01110100.indice"] == 100.55 and a["ipc_subclases:01110100.var_anual"] == 2.17
    assert b["ipc_subclases:01110100.indice"] == 164.93 and b["ipc_subclases:01110100.var_anual"] == -0.47
    assert set(a) == set(b) and len(a) == 4

    ingreso = [
        ("IPC. Variación mensual, año corrido y anual", None, None, None, None, None, None, None, None, None, None, None, None, None, None, None),
        (None, "Pobres", None, None, "Vulnerables", None, None, "Clase media", None, None, "Ingresos altos", None, None, "Total", None, None),
        (None, "Mensual", "Año corrido", "Anual", "Mensual", "Año corrido", "Anual", "Mensual", "Año corrido", "Anual", "Mensual", "Año corrido", "Anual", "Mensual", "Año corrido", "Anual"),
        ("IPC Total   ", "0.99", "0.99", "5.19", "1.05", "1.05", "5.09", "0.98", "0.98", "5.2", "0.76", "0.76", "5.37", "0.94", "0.94", "5.22"),
        ("Fuente: DANE.", None, None, None, None, None, None, None, None, None, None, None, None, None, None, None),
    ]
    c = {o.serie_id: o.valor for o in dane_ipc.parsear_ingreso(ingreso, f)}
    assert c["ipc_ingreso:pobres.var_anual"] == 5.19 and c["ipc_ingreso:ingresos_altos.var_mensual"] == 0.76
    assert c["ipc_ingreso:total.var_anual"] == 5.22 and len(c) == 15


def test_dane_ipc_matriz_mes_anio():
    from datos_colombia.fuentes import dane_ipc
    filas = [
        ("Total, Índice de Precios al Consumidor", None, None),
        ("Mes", "2003", 2004),
        ("Enero", "50.42", "53.54"),
        ("Diciembre", "53.07", None),
        ("Fuente: DANE.", None, None),
    ]
    d = {(o.fecha, o.valor) for o in dane_ipc.parsear_matriz_mes_anio(filas, "indice")}
    assert d == {(date(2003, 1, 1), 50.42), (date(2004, 1, 1), 53.54), (date(2003, 12, 1), 53.07)}


def test_dane_ipvn():
    from datos_colombia.fuentes import dane_ipvn as d
    assert d.etiqueta_trimestre(2026, 3) == "IIItrim2026" and d.etiqueta_trimestre(2025, 4) == "IVtrim2025"
    assert d.trimestres_candidatos(date(2026, 12, 2), 2) == [(2026, 3), (2026, 2)]
    assert d.trimestres_candidatos(date(2026, 2, 1), 2) == [(2025, 4), (2025, 3)]
    assert d.url("ipvn_areas", 2026, 3).endswith("/IPVN/anex-IPVN-IndicesAreaUrbaMetro-IIItrim2026.xlsx")
    assert d.slug("Bogotá+Soacha1") == "bogota_soacha" and d.slug("Cali AU") == "cali" and d.slug("Total \nCasas") == "total_casas"

    total = [
        ("A1. Variación Trimestral", None, None, None, None, "A1. Año corrido", None, None, None, "A1. Anual", None, None, None),
        ("Año", "Trimestre", "Total", "Total", None, "Trimestre", "Total", "Total", None, "Trimestre", "Total", "Total", None),
        (None, None, None, "Apartamentos", "Casas", None, None, "Apartamentos", "Casas", None, None, "Apartamentos", "Casas"),
        ("2004", "I ", "3.78", "4.28", "1.6", "I ", "3.78", "4.28", "1.6", "I ", "(-)", "(-)", "(-)"),
        (None, "II", "3.25", "3.55", "1.72", "II", "7.15", "7.98", "3.34", "II", "(-)", "(-)", "(-)"),
        ("Fuente: DANE – IPVN", None, None, None, None, None, None, None, None, None, None, None, None),
    ]
    s = {(o.serie_id, o.fecha): o.valor for o in d.parsear_total(total)}
    assert s[("ipvn_total:total.var_trim", date(2004, 4, 1))] == 3.25
    assert s[("ipvn_total:casas.var_corrido", date(2004, 4, 1))] == 3.34
    assert s[("ipvn_total:total.var_anual", date(2004, 1, 1))] is None and len(s) == 18

    areas = [("Año", "Trimestre", "Total", "Bogotá + Soacha1", "Cali AU", ""), ("2016", "I", "75.61", "75.46", "65.8", None), (None, "IV", "80", "81", "(-)", None)]
    a = {(o.serie_id, o.fecha): o.valor for o in d.parsear_indices(areas, "ipvn_areas")}
    assert a[("ipvn_areas:bogota_soacha.indice", date(2016, 1, 1))] == 75.46 and a[("ipvn_areas:cali.indice", date(2016, 10, 1))] is None and len(a) == 6

    destinos = [("Año", "Trimestre", "Total", "Total Apartamentos", "Total \nCasas", "Armenia AU", "", ""), (None, None, None, None, None, "Apartamentos", "Casas", ""), ("2016", "I", "75.61", "75.79", "71.71", "74.24", "75.15", None)]
    b = {o.serie_id: o.valor for o in d.parsear_indices(destinos, "ipvn_destinos")}
    assert b == {"ipvn_destinos:total.total.indice": 75.61, "ipvn_destinos:total.apartamentos.indice": 75.79, "ipvn_destinos:total.casas.indice": 71.71,
                 "ipvn_destinos:armenia.apartamentos.indice": 74.24, "ipvn_destinos:armenia.casas.indice": 75.15}

    estratos = [("Año", "Trimestre", "Medellín", "Bajo/Medellín", "Bogotá2", "Bajo/Bogotá", ""), ("2016", "I", "68.61", "62.77", "75.76", "54.28", None)]
    c = {o.serie_id: o.valor for o in d.parsear_indices(estratos, "ipvn_estratos")}
    assert c == {"ipvn_estratos:medellin.total.indice": 68.61, "ipvn_estratos:medellin.bajo.indice": 62.77, "ipvn_estratos:bogota.total.indice": 75.76, "ipvn_estratos:bogota.bajo.indice": 54.28}


def test_salario_minimo():
    from datos_colombia.fuentes import salario_minimo as sm
    obs = sm.observaciones({2024: (1_300_000, 162_000, "x"), 2025: (1_423_500, 200_000, "y")})
    d = {(o.serie_id, o.fecha.year): o.valor for o in obs}
    assert d[("salario_minimo:smmlv", 2025)] == 1_423_500 and d[("salario_minimo:smmlv_con_auxilio", 2025)] == 1_623_500
    assert d[("salario_minimo:smmlv.var_anual", 2024)] is None and d[("salario_minimo:smmlv.var_anual", 2025)] == 9.5
    assert len(sm.TABLA) == 43 and all(sm.TABLA[a][0] > sm.TABLA[a - 1][0] for a in range(1985, 2027))
    assert sm.TABLA[2026][0] == 1_750_905
