import numpy as np
import pandas as pd
import pytest

from wellix.data.bes import OrigenCompuesto, a_grilla, cargar_config_bes
from wellix.models import Pozo

CFG = {"variables": {"IRMSA": "V16", "IRMSB": "V16", "Frecuencia": "V17"},
       "variable_marcha": "V17", "umbral_marcha": 0.5}


def _r(pozo, var, valor, ini, fin):
    return {"pozo": pozo, "variable": var, "valor": valor,
            "inicio": pd.Timestamp(ini), "fin": pd.Timestamp(fin) if fin else None}


def _valor(df, var, ts):
    s = df[(df.id_variable == var) & (df.timestamp == pd.Timestamp(ts))].valor
    return s.iloc[0] if len(s) else np.nan


def test_promedio_ponderado_por_tiempo_y_fases():
    reg = pd.DataFrame([
        _r("PC-1", "IRMSA", 10, "2024-01-01 00:00", "2024-01-01 00:04"),
        _r("PC-1", "IRMSA", 20, "2024-01-01 00:04", "2024-01-01 00:30"),
        _r("PC-1", "IRMSB", 30, "2023-12-31 23:00", "2024-01-01 00:30"),  # vigente desde antes
    ])
    df = a_grilla(reg, "2024-01-01 00:00", "2024-01-01 00:20", 600, CFG)
    # (00:00, 00:10]: fase A = 4 min a 10 + 6 min a 20 = 16; fase B = 30 -> promedio 23
    assert _valor(df, "V16", "2024-01-01 00:10") == pytest.approx(23)
    assert _valor(df, "V16", "2024-01-01 00:20") == pytest.approx(25)
    assert set(df.id_pozo) == {"PC-1"}


def test_hueco_queda_sin_dato_y_marcha():
    reg = pd.DataFrame([
        _r("PC-1", "Frecuencia", 50, "2024-01-01 00:00", "2024-01-01 00:05"),
        _r("PC-1", "Frecuencia", 0, "2024-01-01 00:05", "2024-01-01 00:10"),
        # hueco de 00:10 a 00:20 (sin registros)
        _r("PC-1", "Frecuencia", 50, "2024-01-01 00:20", "2024-01-01 00:40"),
    ])
    df = a_grilla(reg, "2024-01-01 00:00", "2024-01-01 00:30", 600, CFG)
    assert _valor(df, "MARCHA", "2024-01-01 00:10") == pytest.approx(0.5)
    assert np.isnan(_valor(df, "V17", "2024-01-01 00:20"))
    assert _valor(df, "V17", "2024-01-01 00:30") == pytest.approx(50)


def test_variables_no_mapeadas_se_ignoran():
    reg = pd.DataFrame([_r("PC-1", "Otra", 1, "2024-01-01 00:00", "2024-01-01 01:00")])
    assert a_grilla(reg, "2024-01-01 00:00", "2024-01-01 00:30", 600, CFG).empty


def test_config_real_mapea_fases():
    cfg = cargar_config_bes()
    assert {cfg["variables"][k] for k in ("IRMSA", "IRMSB", "IRMSC")} == {"V16"}
    assert cfg["variables"]["Frecuencia"] == "V17"


class _Fake:
    def __init__(self, pozos):
        self.pozos, self.pedidos = pozos, []

    def obtener_pozos(self):
        return self.pozos

    def leer_telemetria(self, ids, desde, hasta, variables=None):
        self.pedidos.append(list(ids))
        return pd.DataFrame([{"id_pozo": i, "timestamp": pd.Timestamp(hasta), "id_variable": "V", "valor": 1.0}
                             for i in ids])


def test_origen_compuesto_rutea_por_pozo():
    pcp = _Fake([Pozo("K-4", "PCP", "K-4", {})])
    bes = _Fake([Pozo("PC-1", "BES", "PC-1", {}), Pozo("K-4", "BES", "K-4", {})])
    o = OrigenCompuesto(pcp, bes)
    assert [p.id_pozo for p in o.obtener_pozos()] == ["K-4", "PC-1"]
    df = o.leer_telemetria(["K-4", "PC-1"], "2024-01-01", "2024-01-02")
    assert pcp.pedidos == [["K-4"]] and bes.pedidos == [["PC-1"]]
    assert set(df.id_pozo) == {"K-4", "PC-1"}


def test_pozos_sin_bomba_o_sin_datos_recientes_se_excluyen():
    from wellix.data.bes import OrigenBesSqlServer
    o = OrigenBesSqlServer.__new__(OrigenBesSqlServer)
    o.cfg = {"max_antiguedad_dias": 30}
    df = pd.DataFrame({"pozo": ["A", "B", "C", "D"],
                       "ultimo_dato": [pd.Timestamp("2026-02-11"), None,
                                       pd.Timestamp("2022-01-02"), pd.Timestamp("2026-01-21")]})
    assert o._filtrar_existentes(df)["pozo"].tolist() == ["A", "D"]
