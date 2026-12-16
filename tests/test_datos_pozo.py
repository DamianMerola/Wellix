import pandas as pd
import pytest
from fastapi import HTTPException

from wellix.api import main as api
from wellix.data.well_summary import RepositorioDatosPozo


def test_resumen_pozo_consulta_maestro_controles_y_operaciones(monkeypatch):
    repo = object.__new__(RepositorioDatosPozo)
    queries = []
    frames = [
        pd.DataFrame([{
            "cod_pozo": 42,
            "nombre": "E-118",
            "estado": "Produciendo",
            "motivo_estado": None,
        }]),
        pd.DataFrame([{
            "id_control": 128,
            "fecha_control": pd.Timestamp("2026-12-09"),
            "neta_m3_d": 1.7,
            "bruta_m3_d": 79.0,
        }]),
        pd.DataFrame([{
            "id_operacion": 18613,
            "fecha_inicio": pd.Timestamp("2021-02-27"),
            "tipo": "Pulling Liviano",
        }]),
    ]

    def query(sql_txt, params=None):
        queries.append((sql_txt, params))
        return frames[len(queries) - 1]

    monkeypatch.setattr(repo, "_query_df", query)

    resumen = repo.resumen_pozo("  e-118 ")

    assert resumen["pozo"]["estado"] == "Produciendo"
    assert resumen["controles"][0]["neta_m3_d"] == 1.7
    assert resumen["operaciones_recientes"][0]["tipo"] == "Pulling Liviano"
    assert queries[0][1] == {"nombre": "e-118"}
    assert queries[1][1] == queries[2][1] == {"cod_pozo": 42}
    assert "oro.activo.pozo" in queries[0][0]
    assert "oro.produccion_oilgas.control_produccion_pozo" in queries[1][0]
    assert "produccion_pozo_dia" not in queries[1][0]
    assert "fecha IS NOT NULL" in queries[1][0]
    assert "oro.ingenieria_operacion_pozo.operacion_pozo" in queries[2][0]


def test_resumen_pozo_retorna_none_si_no_esta_en_el_maestro(monkeypatch):
    repo = object.__new__(RepositorioDatosPozo)
    monkeypatch.setattr(repo, "_query_df", lambda *_args, **_kwargs: pd.DataFrame())

    assert repo.resumen_pozo("NO-EXISTE") is None


def test_endpoint_resumen_serializa_datos_y_reporta_pozo_inexistente(monkeypatch):
    class RepositorioFalso:
        def resumen_pozo(self, _nombre):
            return {
                "pozo": {"estado": "Produciendo"},
                "controles": [{"fecha_control": pd.Timestamp("2026-12-09")}],
                "operaciones_recientes": [],
            }

    monkeypatch.setattr(api, "datos_pozo_repo", RepositorioFalso())
    monkeypatch.setattr(api.cache, "get", lambda _key, fn: fn())

    result = api.resumen_pozo("E-118")

    assert result["controles"][0]["fecha_control"] == "2026-12-09T00:00:00"
    assert "produccion_diaria" not in result

    monkeypatch.setattr(api.datos_pozo_repo, "resumen_pozo", lambda _nombre: None)
    with pytest.raises(HTTPException) as error:
        api.resumen_pozo("NO-EXISTE")
    assert error.value.status_code == 404
