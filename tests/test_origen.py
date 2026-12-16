"""Origen AVEVA (plantillas SQL, zona horaria) y supresion por pozo parado."""
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

from wellix.config import ParametrosReglas, Settings
from wellix.data.databricks import RepositorioDatabricks
from wellix.engine.motor import MotorReglas
from wellix.batch import _tiene_valores, filtrar_telemetria_sistema
from wellix.models import Pozo, Variable, normalizar_sistema


def test_alias_sistemas_sgo():
    assert normalizar_sistema("BME") == "AIB"
    assert normalizar_sistema("ECS") == "BES"
    assert normalizar_sistema("pcp") == "PCP"


def test_mascara_parado_con_margen():
    params = ParametrosReglas(evaluacion={"pozo_parado": {"variables": ["V01"], "umbral": 0.5, "margen_min": 20}})
    motor = MotorReglas({}, {}, params)
    idx = pd.date_range("2026-01-01", periods=8, freq="10min")
    crudo = pd.DataFrame({"V01": [50, 50, 0, 0, 50, 50, 50, 50]}, index=idx, dtype=float)
    m, estricto = motor._mascara_parado(crudo, 10)
    # parado en 2-3 y 20 min (2 pasos) de margen despues de arrancar
    assert m.tolist() == [False, False, True, True, True, True, False, False]
    assert estricto.tolist() == [False, False, True, True, False, False, False, False]


def test_mascara_parado_por_marcha_parcial():
    cfg = {"variables": ["V01"], "umbral": 0.5, "variable_marcha": "MARCHA", "marcha_minima": 0.9, "margen_min": 60}
    motor = MotorReglas({}, {}, ParametrosReglas(evaluacion={"pozo_parado": cfg}))
    idx = pd.date_range("2026-01-01", periods=5, freq="60min")
    # hora 2: parada de 30 min (promedio de frecuencia 25 Hz, pero solo 50 % en marcha)
    crudo = pd.DataFrame({"V01": [50, 50, 25, 50, 50], "MARCHA": [1, 1, 0.5, 1, np.nan]}, index=idx, dtype=float)
    m, estricto = motor._mascara_parado(crudo, 60)
    assert estricto.tolist() == [False, False, True, False, False]
    assert m.tolist() == [False, False, True, True, False]


def test_frecuencia_grilla_por_sistema():
    p = ParametrosReglas(evaluacion={"frecuencia_grilla": {"PCP": "60min", "default": "10min"}})
    assert p.frecuencia_grilla("PCP") == "60min"
    assert p.frecuencia_grilla("BES") == "10min"
    assert ParametrosReglas(evaluacion={"frecuencia_grilla": "10min"}).frecuencia_grilla("PCP") == "10min"


def test_mascara_parado_sin_config_no_suprime():
    motor = MotorReglas({}, {}, ParametrosReglas())
    crudo = pd.DataFrame({"V01": [0.0, 0.0]}, index=pd.date_range("2026-01-01", periods=2, freq="10min"))
    assert motor._mascara_parado(crudo, 10) == (None, None)


class _RepoFalso(RepositorioDatabricks):
    def __init__(self, settings, sistema="PCP"):
        super().__init__(settings)
        self.consultas = []
        self.sistema = sistema

    def _query_df(self, sql_txt, params=None):
        self.consultas.append((sql_txt, params or {}))
        if "control_produccion_pozo" in sql_txt:
            return pd.DataFrame({"id_pozo": ["A-106"], "sistema": [self.sistema], "nombre": ["A-106"],
                                 "tag": ["DAHIS02.PZ_A_106"], "lat": [-45.7],
                                 "cateo": ["Diadema"],
                                 "bruta_petroleo": [1.50],
                                 "neta_petroleo": [1.25],
                                 "fecha_control": pd.to_datetime(["2026-01-01 10:00:00"])})
        if "FROM pozos" in sql_txt:
            return pd.DataFrame({"id_pozo": ["A-106"], "sistema": [self.sistema], "nombre": ["A-106"],
                                 "tag": ["DAHIS02.PZ_A_106"], "lat": [-45.7],
                                 "bruta_petroleo": [1.50],
                                 "neta_petroleo": [1.25]})
        ts = pd.Series(pd.to_datetime(["2026-01-01 13:10:00"])).dt.tz_localize("UTC")
        return pd.DataFrame({"tag": ["DAHIS02.PZ_A_106"], "timestamp": ts, "id_variable": ["V01"], "valor": [50.0]})


def test_plantilla_aveva(tmp_path):
    (tmp_path / "p.sql").write_text("SELECT * FROM pozos", encoding="utf-8")
    (tmp_path / "t.sql").write_text("SELECT x FROM t WHERE tag IN ({tags}) AND paso = {paso_seg}", encoding="utf-8")
    par = tmp_path / "par.yaml"
    par.write_text("evaluacion:\n  frecuencia_grilla: {PCP: 60min, default: 10min}\n", encoding="utf-8")
    s = Settings(databricks_host="h", databricks_http_path="p", databricks_token="t",
                 pozos_sql=tmp_path / "p.sql", telemetria_sql=tmp_path / "t.sql", ruta_parametros=par)
    repo = _RepoFalso(s)
    tel = repo.leer_telemetria(["A-106"], datetime(2026, 1, 1, 9), datetime(2026, 1, 1, 11))
    sql_txt, params = repo.consultas[-1]
    assert "IN (:tg0)" in sql_txt and "paso = 3600" in sql_txt  # pozo PCP -> promedio horario
    assert params["tg0"] == "DAHIS02.PZ_A_106"
    assert str(params["desde"].tzinfo) == "America/Argentina/Buenos_Aires"
    # 13:10 UTC -> 10:10 hora local, sin zona
    assert tel["id_pozo"].tolist() == ["A-106"]
    assert tel["timestamp"].iloc[0] == pd.Timestamp("2026-01-01 10:10:00")


def test_maestro_incluye_produccion_bruta_y_neta_del_ultimo_control(tmp_path):
    p = Path(__file__).resolve().parents[1] / "sql" / "origen_pozos_aveva.sql"
    s = Settings(databricks_host="h", databricks_http_path="p", databricks_token="t", pozos_sql=p)
    repo = _RepoFalso(s)

    pozo = repo.obtener_pozos()[0]

    consulta = repo.consultas[0][0]
    assert "control_produccion_pozo" in consulta
    assert "ind_ultimo_control = true" in consulta
    assert pozo.atributos["bruta_petroleo"] == 1.50
    assert pozo.atributos["neta_petroleo"] == 1.25
    assert pozo.atributos["cateo"] == "Diadema"
    assert pozo.atributos["fecha_control"] == pd.Timestamp("2026-01-01 10:00:00")


def test_sistema_actual_del_maestro_define_el_ruteo(tmp_path):
    p = Path(__file__).resolve().parents[1] / "sql" / "origen_pozos_aveva.sql"
    s = Settings(databricks_host="h", databricks_http_path="p", databricks_token="t", pozos_sql=p)
    repo = _RepoFalso(s, sistema="BME")

    pozo = repo.obtener_pozos()[0]
    consulta = repo.consultas[0][0]

    assert "nullif(upper(trim(m.txt_sistema_extracccion_codigo)), '')" in consulta
    assert "'SIN_CLASIFICAR') AS sistema" in consulta
    assert "'PCP'                                                    AS sistema" not in consulta
    assert pozo.sistema == "BME"
    assert normalizar_sistema(pozo.sistema) == "AIB"


def test_telemetria_del_sistema_anterior_no_cuenta_como_dato():
    variables = {
        "V02": Variable("V02", "PCP", "Torque", fuente="Telemetria"),
        "V38": Variable("V38", "AIB", "Carga minima", fuente="Telemetria"),
    }
    tel = pd.DataFrame({"id_variable": ["V02"], "valor": [50.0]})

    assert not _tiene_valores(tel, "BME", variables)
    tel.loc[len(tel)] = ["V38", 12.0]
    assert _tiene_valores(tel, "BME", variables)


def test_senales_y_auxiliares_del_sistema_anterior_se_filtran():
    variables = {
        "V02": Variable("V02", "PCP", "Torque", fuente="Telemetria"),
        "V38": Variable("V38", "AIB", "Carga minima", fuente="Telemetria"),
    }
    tel = pd.DataFrame({
        "id_variable": ["V02", "V38", "MARCHA", "CALIDAD", "RPM"],
        "valor": [50.0, 12.0, 1.0, 192, 1800.0],
    })

    filtrada = filtrar_telemetria_sistema(tel, "BME", variables)

    assert filtrada["id_variable"].tolist() == ["V38", "CALIDAD"]
