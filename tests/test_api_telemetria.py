from datetime import datetime

import pandas as pd
import pytest
from fastapi import HTTPException

from wellix.api import main as api
from wellix.config import ParametrosReglas
from wellix.models import Regla
from conftest import condicion


ALERTA = {
    "id_pozo": "P-1",
    "id_regla": "R07",
    "id_variable": "TODAS",
    "fecha_inicio_evento": datetime(2026, 10, 26, 14),
    "fecha_fin_evento": datetime(2026, 10, 26, 15),
    "condiciones_disparadas": {
        "variables_afectadas": ["V02", "V01"],
        "instante_deteccion": datetime(2026, 10, 26, 14),
    },
}


class RepositorioFalso:
    def obtener_alerta(self, _id_alerta):
        return dict(ALERTA)


@pytest.fixture
def captura_series(monkeypatch):
    captura = {}

    def series(*args, **kwargs):
        captura["args"] = args
        captura["kwargs"] = kwargs
        return {"series": []}

    monkeypatch.setattr(api, "repo", RepositorioFalso())
    monkeypatch.setattr(
        api,
        "_enriquecer",
        lambda alerta: {**alerta, "sistema": "PCP", "regla": {"variables": ["V02", "V01"]}},
    )
    monkeypatch.setattr(api, "_series", series)
    return captura


def test_telemetria_actual_usa_ventana_hasta_ahora(monkeypatch, captura_series):
    hasta = datetime(2026, 11, 3, 12)
    monkeypatch.setattr(api.settings, "hasta_por_defecto", lambda: hasta)

    api.telemetria_alerta("A-1", rango="24h")

    args = captura_series["args"]
    assert args[:3] == ("P-1", "PCP", ["V02", "V01"])
    assert args[3] == pd.Timestamp("2026-11-02 12:00")
    assert args[4] == pd.Timestamp(hasta)
    assert captura_series["kwargs"]["ventana"] is None


def test_telemetria_actual_admite_hasta_30_dias(monkeypatch, captura_series):
    hasta = datetime(2026, 11, 3, 12)
    monkeypatch.setattr(api.settings, "hasta_por_defecto", lambda: hasta)

    api.telemetria_alerta("A-1", rango="30d")

    args = captura_series["args"]
    assert args[3] == pd.Timestamp("2026-10-04 12:00")
    assert args[4] == pd.Timestamp(hasta)


def test_telemetria_evento_va_dos_horas_antes_hasta_el_ultimo_dato(monkeypatch, captura_series):
    hasta = datetime(2026, 11, 3, 12)
    monkeypatch.setattr(api.settings, "hasta_por_defecto", lambda: hasta)

    api.telemetria_alerta("A-1", rango="24h", modo="evento")

    args = captura_series["args"]
    assert args[3] == pd.Timestamp("2026-10-26 12:00")
    assert args[4] == pd.Timestamp(hasta)
    assert captura_series["kwargs"]["ventana"] == (
        ALERTA["fecha_inicio_evento"],
        ALERTA["fecha_fin_evento"],
    )


def test_telemetria_rechaza_modo_desconocido():
    with pytest.raises(HTTPException) as exc:
        api.telemetria_alerta("A-1", modo="otro")

    assert exc.value.status_code == 400


def test_listar_alertas_filtra_por_ultimas_horas(monkeypatch):
    class RepositorioAlertas:
        def listar_alertas(self, _filtros, _limite):
            return [
                {**ALERTA, "id_alerta": "RECENTE", "fecha_inicio_evento": datetime(2026, 11, 2, 12)},
                {**ALERTA, "id_alerta": "ANTIGUA", "fecha_inicio_evento": datetime(2026, 11, 2, 11, 59)},
            ]

    monkeypatch.setattr(api, "repo", RepositorioAlertas())
    monkeypatch.setattr(api, "_enriquecer", lambda alerta: alerta)
    monkeypatch.setattr(api, "_sistemas_habilitados", lambda: None)
    monkeypatch.setattr(api.settings, "hasta_por_defecto", lambda: datetime(2026, 11, 4, 12))

    resultado = api.listar_alertas(ultimas_horas=48)

    assert [alerta["id_alerta"] for alerta in resultado] == ["RECENTE"]


def test_listar_alertas_filtra_por_periodo_seleccionado(monkeypatch):
    class RepositorioAlertas:
        filtros_recibidos = None

        def listar_alertas(self, filtros, _limite):
            self.filtros_recibidos = filtros
            return []

    repositorio = RepositorioAlertas()
    monkeypatch.setattr(api, "repo", repositorio)
    monkeypatch.setattr(api, "_sistemas_habilitados", lambda: None)

    api.listar_alertas(
        desde=datetime(2026, 11, 1, 8),
        hasta=datetime(2026, 11, 2, 18, 30),
        ultimas_horas=None,
    )

    assert repositorio.filtros_recibidos["fecha_desde"] == datetime(2026, 11, 1, 8)
    assert repositorio.filtros_recibidos["fecha_hasta"] == datetime(2026, 11, 2, 18, 30)


def test_listar_alertas_rechaza_periodo_invertido():
    with pytest.raises(HTTPException) as exc:
        api.listar_alertas(
            desde=datetime(2026, 11, 2, 18),
            hasta=datetime(2026, 11, 1, 8),
        )

    assert exc.value.status_code == 400


def test_listar_reglas_marca_solo_las_habilitadas_para_sistemas_activos(monkeypatch):
    def regla(id_regla, sistema):
        return Regla(
            id_regla=id_regla,
            codigo_regla=id_regla,
            nombre=id_regla,
            descripcion="",
            sistema=sistema,
            categoria="",
            tipo_regla="",
            condicion_texto="",
            ventana_texto="30 min",
            accion_recomendada="",
            estado="BORRADOR",
            condiciones=[condicion("TASA_CAMBIO")],
        )

    params = ParametrosReglas(
        evaluacion={"incluir_borradores": True, "sistemas_habilitados": ["PCP", "AIB"]},
        reglas={"R05": {"activa": False}, "R20": {"activa": False}},
    )
    arranque = regla("R20", "TODOS")
    arranque.condiciones = []
    reglas = {
        r.id_regla: r
        for r in (regla("R04", "PCP"), regla("R05", "PCP"), regla("R08", "BES"),
                  regla("R01", "TODOS"), arranque)
    }
    monkeypatch.setattr(api, "_catalogo", lambda: ({}, reglas))
    monkeypatch.setattr(api.ParametrosReglas, "cargar", lambda _ruta: params)

    resultado = {r["id_regla"]: r for r in api.listar_reglas()}

    assert resultado["R04"]["activa"] is True
    assert resultado["R04"]["sistemas_activos"] == ["PCP"]
    assert resultado["R05"]["activa"] is False
    assert resultado["R08"]["activa"] is False
    assert resultado["R01"]["activa"] is True
    assert resultado["R01"]["sistemas_activos"] == ["AIB", "PCP"]
    assert resultado["R20"]["activa"] is False
    assert resultado["R20"]["condiciones"] == []
