from pathlib import Path

import pytest

from wellix.catalogo import cargar_catalogo_excel, parse_numero, parse_ventana

EXCEL = Path(__file__).resolve().parents[1] / "catalogo" / "Modelo_Datos_Motor_Reglas.xlsx"


@pytest.mark.parametrize("texto,esperado", [
    ("+/-2 %", 0.02),
    ("20%", 0.2),
    ("[X]", None),
    (None, None),
])
def test_parse_numero_porcentaje(texto, esperado):
    assert parse_numero(texto, porcentaje=True) == esperado


@pytest.mark.parametrize("texto,esperado", [
    ("≥ 30 min", 30),
    ("Instantánea", 0),
    (15, 15),
])
def test_parse_ventana(texto, esperado):
    assert parse_ventana(texto) == esperado


@pytest.mark.skipif(not EXCEL.exists(), reason="Excel del catalogo no disponible")
def test_catalogo_excel_completo():
    variables, reglas = cargar_catalogo_excel(EXCEL)
    assert {"V01", "V44"} <= set(variables)
    assert {f"R{i:02d}" for i in range(1, 20)} <= set(reglas)
    assert variables["V02"].unidad == "Nm"
    assert variables["V13"].unidad == "Nm"
    assert variables["V02"].valor_maximo is None
    assert variables["V13"].valor_maximo is None
    for r in reglas.values():
        if r.id_regla == "R20":
            continue
        assert r.condiciones, f"{r.id_regla} sin condiciones"
        assert r.version_hash() == r.version_hash()
        for c in r.condiciones:
            assert c.id_regla == r.id_regla


@pytest.mark.skipif(not EXCEL.exists(), reason="Excel del catalogo no disponible")
def test_regla_de_arranque_cargada_y_deshabilitada():
    from wellix.config import ParametrosReglas
    from wellix.engine.motor import MotorReglas

    variables, reglas = cargar_catalogo_excel(EXCEL)
    regla = reglas["R20"]
    params = ParametrosReglas.cargar(EXCEL.parents[1] / "config" / "parametros_reglas.yaml")

    assert "24 h" in regla.condicion_texto
    assert regla.condiciones == []
    assert params.regla("R20")["activa"] is False
    assert "R20" not in {r.id_regla for r in MotorReglas(variables, reglas, params).reglas}
