import pandas as pd
import pytest

from wellix.api import main as api
from wellix.data.aib import RepositorioAIB
from wellix.data import sepsys_pdf


def test_listar_pozos_consulta_maestro_bme_y_ultima_medicion(monkeypatch):
    repo = object.__new__(RepositorioAIB)
    captured = {}

    def query(sql_txt, params=None):
        captured["sql"] = sql_txt
        return pd.DataFrame([{"id_pozo": 123, "pozo": "AIB-1"}])

    monkeypatch.setattr(repo, "_query_df", query)

    result = repo.listar_pozos()

    assert result.iloc[0]["id_pozo"] == 123
    assert "oro.activo.pozo" in captured["sql"]
    assert "txt_sistema_extracccion_codigo = 'BME'" in captured["sql"]
    assert "ROW_NUMBER() OVER" in captured["sql"]
    assert "ind_valido" not in captured["sql"]


def test_listar_mediciones_usa_parametro_y_limite_validado(monkeypatch):
    repo = object.__new__(RepositorioAIB)
    captured = {}

    def query(sql_txt, params=None):
        captured["sql"] = sql_txt
        captured["params"] = params
        return pd.DataFrame()

    monkeypatch.setattr(repo, "_query_df", query)

    repo.listar_mediciones(456, 25)

    assert captured["params"] == {"cod_pozo": 456}
    assert "LIMIT 25" in captured["sql"]
    with pytest.raises(ValueError):
        repo.listar_mediciones(456, 201)


def test_endpoint_aib_serializa_nulos_y_fechas(monkeypatch):
    class RepositorioFalso:
        def listar_pozos(self):
            return pd.DataFrame([{
                "id_pozo": 123,
                "fecha_medicion": pd.Timestamp("2026-12-01T10:00:00-03:00"),
                "torque_pct": float("nan"),
            }])

    monkeypatch.setattr(api, "aib_repo", RepositorioFalso())
    monkeypatch.setattr(api.cache, "get", lambda _key, fn: fn())

    result = api.listar_pozos_aib()

    assert result == [{
        "id_pozo": 123,
        "fecha_medicion": "2026-12-01T10:00:00-03:00",
        "torque_pct": None,
    }]


def test_lector_pdf_extrae_texto_de_paginas(monkeypatch):
    class Page:
        def __init__(self, value):
            self.value = value

        def extract_text(self):
            return self.value

    class Reader:
        def __init__(self, _file):
            self.pages = [Page("primera"), Page(None), Page("segunda")]

    monkeypatch.setattr(sepsys_pdf, "PdfReader", Reader)

    assert sepsys_pdf.extraer_texto_pdf(b"%PDF") == "primera\n\nsegunda"


def test_lector_pdf_rechaza_contenido_vacio():
    with pytest.raises(ValueError, match="vacío"):
        sepsys_pdf.extraer_texto_pdf(b"")
