"""R05/R07/R12/R15 con el catalogo real (Excel) y config/parametros_reglas.yaml."""
from datetime import datetime

import numpy as np
import pandas as pd
import pytest

from wellix.catalogo import cargar_catalogo_excel
from wellix.config import RAIZ, ParametrosReglas
from wellix.engine.motor import MotorReglas
from wellix.models import Pozo

EXCEL = RAIZ / "catalogo" / "Modelo_Datos_Motor_Reglas.xlsx"
DESDE, HASTA = datetime(2026, 1, 2, 0), datetime(2026, 1, 2, 23)


@pytest.fixture(scope="module")
def motor():
    if not EXCEL.exists():
        pytest.skip("Excel del catalogo no disponible")
    variables, reglas = cargar_catalogo_excel(EXCEL)
    params = ParametrosReglas.cargar(RAIZ / "config" / "parametros_reglas.yaml")
    params.evaluacion.pop("sistemas_habilitados", None)  # se prueba la logica de todas las reglas
    return MotorReglas(variables, reglas, params)


def _tel(series: dict[str, list], freq: str) -> pd.DataFrame:
    n = len(next(iter(series.values())))
    idx = pd.date_range(pd.Timestamp(HASTA) - pd.Timedelta(freq) * (n - 1), periods=n, freq=freq)
    filas = [(t, v, x) for v, vals in series.items() for t, x in zip(idx, vals) if x is not None]
    return pd.DataFrame(filas, columns=["timestamp", "id_variable", "valor"])


def _evaluar(motor, sistema, tel, regla):
    res = motor.evaluar_pozo(Pozo(id_pozo="P1", sistema=sistema), tel, DESDE, HASTA, "B1")
    return [a for a in res.alertas if a.id_regla == regla], [n for n in res.no_evaluables if n.id_regla == regla]


def test_r05_desactivada(motor):
    assert "R05" not in {r.id_regla for r in motor.reglas}


def test_r07_caida_entre_horas_consecutivas(motor):
    n = 60  # horas (lookback incluido)
    torque = [50.0] * n
    corriente = [80.0] * n
    torque[-3:] = [35.0] * 3     # -30 % de una hora a la siguiente
    corriente[-3:] = [60.0] * 3  # -25 %
    tel = _tel({"V01": [50.0] * n, "MARCHA": [1.0] * n, "V02": torque, "V03": corriente}, "60min")
    alertas, _ = _evaluar(motor, "PCP", tel, "R07")
    assert len(alertas) == 1
    assert alertas[0].condiciones_disparadas["paso_grilla_min"] == 60


def test_r07_no_dispara_por_parada_parcial(motor):
    n = 60
    marcha = [1.0] * n
    marcha[-3] = 0.5  # media hora parada: promedios bajos sin falla real
    torque = [50.0] * n
    corriente = [80.0] * n
    torque[-3], corriente[-3] = 25.0, 40.0
    tel = _tel({"V01": [50.0] * n, "MARCHA": marcha, "V02": torque, "V03": corriente}, "60min")
    alertas, _ = _evaluar(motor, "PCP", tel, "R07")
    assert alertas == []


def test_r14_no_usa_arranque_tras_corte_como_referencia(motor):
    idx = pd.date_range("2026-01-01 00:00", periods=48, freq="60min")
    series = {v: [None] * len(idx) for v in ("V01", "V02", "V03", "V13", "V14", "RPM", "MARCHA")}
    arranque = idx.get_loc(pd.Timestamp("2026-01-02 10:00"))
    datos = [
        {"V01": 0.2, "V02": 0.3, "V03": 0.9, "V13": 85.0, "V14": 112.0,
         "RPM": 1.5, "MARCHA": 0.15},
        {"V01": 23.9, "V02": 35.9, "V03": 63.6, "V13": 85.0, "V14": 112.0,
         "RPM": 171.2, "MARCHA": 1.0},
        {"V01": 35.4, "V02": 64.4, "V03": 83.9, "V13": 85.0, "V14": 112.0,
         "RPM": 254.0, "MARCHA": 1.0},
        {"V01": 35.4, "V02": 64.7, "V03": 83.7, "V13": 85.0, "V14": 112.0,
         "RPM": 254.0, "MARCHA": 1.0},
    ]
    for offset, muestra in enumerate(datos):
        for variable, valor in muestra.items():
            series[variable][arranque + offset] = valor
    for hora in range(arranque + len(datos), len(idx)):
        for variable, valor in {
            "V01": 35.4, "V02": 64.1, "V03": 83.0, "V13": 85.0, "V14": 112.0,
            "RPM": 254.0, "MARCHA": 1.0,
        }.items():
            series[variable][hora] = valor

    tel = pd.DataFrame(
        [(t, variable, valor) for variable, valores in series.items()
         for t, valor in zip(idx, valores) if valor is not None],
        columns=["timestamp", "id_variable", "valor"],
    )
    alertas, _ = _evaluar(motor, "PCP", tel, "R14")
    assert alertas == []


def test_r14_no_alerta_hasta_24h_estable_en_el_nuevo_regimen(motor):
    n = 60
    frecuencia = [50.0] * (n - 12) + [60.0] * 12
    torque = [50.0] * (n - 12) + [70.0] * 12
    tel = _tel({
        "V01": frecuencia,
        "V02": torque,
        "V03": [80.0] * n,
        "RPM": [250.0] * n,
        "MARCHA": [1.0] * n,
    }, "60min")

    alertas, _ = _evaluar(motor, "PCP", tel, "R14")

    assert alertas == []


def test_r14_alerta_si_el_desvio_persiste_luego_de_24h_en_regimen_estable(motor):
    n = 60
    frecuencia = [50.0] * (n - 30) + [60.0] * 30
    torque = [50.0] * (n - 10) + [70.0] * 10
    tel = _tel({
        "V01": frecuencia,
        "V02": torque,
        "V03": [80.0] * n,
        "RPM": [250.0] * n,
        "MARCHA": [1.0] * n,
    }, "60min")

    alertas, _ = _evaluar(motor, "PCP", tel, "R14")

    assert len(alertas) == 1


def test_r07_no_alerta_durante_cambio_de_regimen(motor):
    n = 60
    frecuencia = [50.0] * (n - 12) + [60.0] * 12
    torque = [50.0] * (n - 3) + [35.0] * 3
    corriente = [80.0] * (n - 3) + [60.0] * 3
    tel = _tel({
        "V01": frecuencia,
        "V02": torque,
        "V03": corriente,
        "RPM": [250.0] * (n - 12) + [300.0] * 12,
        "MARCHA": [1.0] * n,
    }, "60min")

    alertas, _ = _evaluar(motor, "PCP", tel, "R07")

    assert alertas == []


def test_aib_gpm_cero_suprime_alertas_durante_parada(motor):
    n = 300
    vibracion = [100.0] * n
    vibracion[-4:] = [100.0, 180.0, 100.0, 180.0]
    tel = _tel({"V41": [0.0] * n, "V42": vibracion}, "10min")

    alertas, _ = _evaluar(motor, "AIB", tel, "R19")

    assert alertas == []


def test_r02_se_suprime_en_parada_y_se_mantiene_en_marcha(motor):
    n = 60
    torque = [50.0] * (n - 1) + [-1.0]
    telemetria = {
        "V01": [50.0] * (n - 1) + [0.0],
        "V02": torque,
        "V03": [80.0] * n,
        "RPM": [250.0] * (n - 1) + [0.0],
        "MARCHA": [1.0] * (n - 1) + [0.0],
    }

    alertas_parada, _ = _evaluar(motor, "PCP", _tel(telemetria, "60min"), "R02")
    assert alertas_parada == []

    telemetria["V01"][-1] = 50.0
    telemetria["RPM"][-1] = 250.0
    telemetria["MARCHA"][-1] = 1.0
    alertas_marcha, _ = _evaluar(motor, "PCP", _tel(telemetria, "60min"), "R02")
    assert any(alerta.id_variable == "V02" for alerta in alertas_marcha)


def test_r02_detecta_variable_completamente_fuera_de_escala(motor):
    n = 60
    tel = _tel({
        "V01": [50.0] * n,
        "V02": [-1.0] * n,
        "V03": [80.0] * n,
        "RPM": [250.0] * n,
        "MARCHA": [1.0] * n,
    }, "60min")

    alertas, _ = _evaluar(motor, "PCP", tel, "R02")

    assert any(alerta.id_variable == "V02" for alerta in alertas)


def test_r12_sin_factor_de_potencia_evalua_con_el_resto(motor):
    n = 300  # 10 min
    cte = lambda v: [v] * n
    corriente, presion = cte(100.0), cte(80.0)
    corriente[-3:] = [60.0] * 3
    presion[-3:] = [50.0] * 3
    tel = _tel({"V16": corriente, "V19": presion}, "10min")
    alertas, noev = _evaluar(motor, "BES", tel, "R12")
    assert noev == []
    assert len(alertas) == 1
    omitidas = alertas[0].condiciones_disparadas["condiciones_omitidas"]
    assert [o["id_variable"] for o in omitidas] == ["V22"]


def test_r15_carga_maxima_baja_y_minima_sube(motor):
    n = 300  # 10 min (grilla AIB por defecto)
    cmax, cmin = [20000.0] * n, [5000.0] * n
    cmax[-12:] = [14000.0] * 12   # -30 %
    cmin[-12:] = [7000.0] * 12    # +40 %
    series = {"V39": cmax, "V38": cmin, "V42": [100.0] * n, "V40": [144.0] * n, "V41": [6.0] * n}
    alertas, _ = _evaluar(motor, "AIB", _tel(series, "10min"), "R15")
    assert len(alertas) >= 1

    series["V38"] = [5000.0] * (n - 12) + [3000.0] * 12  # ambas bajan: no es el patron de R15
    alertas, _ = _evaluar(motor, "AIB", _tel(series, "10min"), "R15")
    assert alertas == []


def test_r01_una_alerta_por_pozo_con_variables_afectadas(motor):
    n = 60
    rng = np.random.default_rng(1)
    torque = list(50 + rng.normal(0, 2, n))
    corriente = list(80 + rng.normal(0, 2, n))
    torque[-6:] = [41.2] * 6
    corriente[-6:] = [66.6] * 6
    tel = _tel({"V01": [50.0] * n, "MARCHA": [1.0] * n, "V02": torque, "V03": corriente}, "60min")
    alertas, _ = _evaluar(motor, "PCP", tel, "R01")
    assert len(alertas) == 1
    a = alertas[0]
    assert a.id_variable == "TODAS"
    assert sorted(a.condiciones_disparadas["variables_afectadas"]) == ["V02", "V03"]
    assert a.condiciones_disparadas["todas_las_variables"] is True


def test_r03_informa_falla_de_comunicacion(motor):
    n = 60
    tel = _tel({"V01": [50.0] * (n - 6) + [None] * 6, "CALIDAD": [None] * (n - 6) + [24.0] * 6}, "60min")
    alertas, _ = _evaluar(motor, "PCP", tel, "R03")
    assert len(alertas) == 1
    ev = alertas[0].condiciones_disparadas["condiciones"][0]
    assert ev["calidad_opc"] == 24 and ev["diagnostico"].startswith("Falla de comunicación")


def test_r03_sin_datos_aunque_solo_llegue_calidad(motor):
    tel = _tel({"CALIDAD": [0.0] * 60}, "60min")
    alertas, _ = _evaluar(motor, "PCP", tel, "R03")
    assert len(alertas) == 1


def test_describir_calidad_opc():
    from wellix.engine.condiciones import describir_calidad_opc
    assert describir_calidad_opc(24).startswith("Falla de comunicación")
    assert describir_calidad_opc(25).startswith("Falla de comunicación")
    assert describir_calidad_opc(0).startswith("Dato inválido")
    assert describir_calidad_opc(-1) == "Sin valor ni calidad informada"
    assert describir_calidad_opc(100).startswith("Calidad incierta")


def test_r01_una_sola_senal_constante_no_alerta(motor):
    # Banda muerta de AVEVA: corriente fija mientras el torque sigue variando
    n = 60
    rng = np.random.default_rng(2)
    torque = list(50 + rng.normal(0, 2, n))
    tel = _tel({"V01": [50.0] * n, "MARCHA": [1.0] * n, "V02": torque, "V03": [52.4] * n}, "60min")
    alertas, _ = _evaluar(motor, "PCP", tel, "R01")
    assert alertas == []


def test_r03_corte_resuelto_no_se_informa(motor):
    # Corte de comunicacion que ya se normalizo al correr el proceso: no alerta
    n = 60
    v01 = [50.0] * n
    v01[-8:-3] = [None] * 5
    tel = _tel({"V01": v01, "MARCHA": [1.0] * n}, "60min")
    alertas, _ = _evaluar(motor, "PCP", tel, "R03")
    assert alertas == []


def test_r01_congelamiento_resuelto_no_se_informa(motor):
    n = 60
    rng = np.random.default_rng(3)
    torque = list(50 + rng.normal(0, 2, n))
    corriente = list(80 + rng.normal(0, 2, n))
    torque[-10:-4] = [41.2] * 6
    corriente[-10:-4] = [66.6] * 6
    tel = _tel({"V01": [50.0] * n, "MARCHA": [1.0] * n, "V02": torque, "V03": corriente}, "60min")
    alertas, _ = _evaluar(motor, "PCP", tel, "R01")
    assert alertas == []


def test_pcp_y_aib_habilitados_bes_deshabilitado_en_config():
    if not EXCEL.exists():
        pytest.skip("Excel del catalogo no disponible")
    variables, reglas = cargar_catalogo_excel(EXCEL)
    m = MotorReglas(variables, reglas, ParametrosReglas.cargar(RAIZ / "config" / "parametros_reglas.yaml"))
    assert m.reglas_para("PCP") and m.reglas_para("BME") and not m.reglas_para("BES")
    assert "R15" in {r.id_regla for r in m.reglas_para("AIB")}
    assert "R07" not in {r.id_regla for r in m.reglas_para("AIB")}
