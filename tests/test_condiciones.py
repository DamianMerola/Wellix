import numpy as np
import pandas as pd

from wellix.engine.condiciones import ResultadoCondicion, evaluar_condicion
from wellix.engine.motor import combinar, episodios

from conftest import condicion, contexto, variable

ESTABLE = [100.0] * 12


def test_tasa_cambio_baja_dentro_de(params):
    ctx = contexto({"V01": ESTABLE + [70, 70, 70]})
    r = evaluar_condicion(condicion("TASA_CAMBIO", direccion="BAJA", tipo_ventana="DENTRO_DE"), ctx, params)
    assert not r.mascara.iloc[:12].any()
    assert r.mascara.iloc[12]


def test_tasa_cambio_no_dispara_por_debajo_del_umbral(params):
    ctx = contexto({"V01": ESTABLE + [90, 90, 90]})
    r = evaluar_condicion(condicion("TASA_CAMBIO", direccion="BAJA", tipo_ventana="DENTRO_DE"), ctx, params)
    assert not r.mascara.any()


def test_tasa_cambio_sube_sostenida(params):
    ctx = contexto({"V01": ESTABLE + [130] * 8})
    r = evaluar_condicion(condicion("TASA_CAMBIO", direccion="SUBE"), ctx, params)
    assert r.mascara.any()
    assert not r.mascara.iloc[:12].any()


def test_congelada(params):
    ctx = contexto({"V01": [100, 101, 99, 102] + [50.0] * 8})
    r = evaluar_condicion(condicion("CONGELADA", pct_tolerancia=0.0), ctx, params)
    assert r.mascara.iloc[-1]
    assert not r.mascara.iloc[:4].any()


def test_estabilidad_sostenida_exige_media_estable(params):
    # Escalon: dentro de la ventana es plano, pero la media cambia contra la ventana previa.
    ctx = contexto({"V01": ESTABLE + [150.0] * 4})
    r = evaluar_condicion(condicion("ESTABILIDAD"), ctx, params)
    assert r.mascara.iloc[11]
    assert not r.mascara.iloc[-1]


def test_fluctuacion(params):
    ctx = contexto({"V01": ESTABLE + [100, 140, 80, 140, 80]})
    r = evaluar_condicion(condicion("FLUCTUACION"), ctx, params)
    assert r.mascara.iloc[-1]
    assert not r.mascara.iloc[:12].any()


def test_desviacion_contra_referencia(params):
    ctx = contexto({"V01": [100.0] * 150 + [70.0] * 5})
    cond = condicion("DESVIACION", direccion="BAJA", ventana_referencia_min=1440)
    r = evaluar_condicion(cond, ctx, params)
    assert r.mascara.iloc[-1]
    assert not r.mascara.iloc[:150].any()


def test_pct_setpoint_con_forward_fill(params):
    sp = [100.0] + [np.nan] * 9
    ctx = contexto({"V01": [90, 90, 90, 99, 99, 99, 99, 99, 99, 99], "V13": sp})
    r = evaluar_condicion(condicion("PCT_SETPOINT", id_variable_setpoint="V13"), ctx, params)
    assert r.mascara.iloc[-1]
    assert not r.mascara.iloc[:3].any()


def test_pct_setpoint_sin_setpoint_no_evaluable(params):
    ctx = contexto({"V01": [99.0] * 5})
    r = evaluar_condicion(condicion("PCT_SETPOINT", id_variable_setpoint="V13"), ctx, params)
    assert not r.evaluable


def test_umbral_limites_catalogo(params):
    ctx = contexto({"V01": [50, 50, 50, 250, 250, 250, 250]}, {"V01": variable("V01", 0, 200)})
    r = evaluar_condicion(condicion("UMBRAL", tipo_ventana="INSTANTANEA", ventana_min=None), ctx, params)
    assert list(r.mascara) == [False, False, False, True, True, True, True]


def test_sin_datos(params):
    ctx = contexto({"V01": [1.0] * 4 + [np.nan] * 6 + [1.0]})
    r = evaluar_condicion(condicion("SIN_DATOS", var="TODAS"), ctx, params)
    assert r.mascara.iloc[9]
    assert not r.mascara.iloc[3]
    assert not r.mascara.iloc[-1]


def test_variable_sin_datos_no_evaluable(params):
    ctx = contexto({"V01": [1.0] * 5})
    r = evaluar_condicion(condicion("TASA_CAMBIO", var="V99"), ctx, params)
    assert not r.evaluable


def test_combinar_y_o_con_precedencia():
    # El operador_logico de una condicion la une con la siguiente.
    idx = pd.date_range("2026-01-01", periods=4, freq="10min")
    filas = [([1, 1, 0, 0], "Y"), ([1, 0, 1, 0], "O"), ([0, 0, 0, 1], None)]
    resultados = [
        ResultadoCondicion(condicion("UMBRAL", orden=i + 1, operador_logico=op), "V01", None,
                           mascara=pd.Series([bool(v) for v in vals], index=idx))
        for i, (vals, op) in enumerate(filas)
    ]
    # (1100 Y 1010) O 0001 -> 1001
    assert list(combinar(resultados, idx)) == [True, False, False, True]


def test_episodios():
    idx = pd.date_range("2026-01-01", periods=8, freq="10min")
    m = pd.Series([0, 1, 1, 0, 0, 1, 0, 1], index=idx).astype(bool)
    eps = episodios(m)
    assert len(eps) == 3
    assert eps[0] == (idx[1], idx[2])
    assert eps[-1] == (idx[7], idx[7])
