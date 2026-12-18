import math
from datetime import datetime

import numpy as np
import pandas as pd
import pytest

from wellix.config import RAIZ, Settings
from wellix.data.databricks import TIPOS
from wellix.data.sqlserver import CLAVES, RepositorioSqlServer, _py, sentencias_ddl


def test_ddl_cubre_tablas_y_columnas_del_motor():
    texto = (RAIZ / "sql" / "ddl_sqlserver.sql").read_text(encoding="utf-8")
    sts = sentencias_ddl(texto, "dbo")
    assert all("${esquema}" not in s and not s.upper().startswith("GO") for s in sts)
    for tabla, cols in TIPOS.items():
        bloque = next(s for s in sts if f"CREATE TABLE dbo.{tabla} (" in s)
        for c in cols:
            assert f"\n  {c} " in bloque, (tabla, c)
    assert set(CLAVES) == set(TIPOS)


def test_py_convierte_tipos_para_pyodbc():
    assert _py(float("nan")) is None
    assert _py(pd.NaT) is None
    assert _py(np.int64(3)) == 3 and isinstance(_py(np.int64(3)), int)
    assert _py(np.float64("nan")) is None
    assert _py(pd.Timestamp("2026-01-01 10:00", tz="UTC")) == datetime(2026, 1, 1, 10)
    assert _py({"a": "≥"}) == '{"a": "≥"}'
    assert not math.isnan(_py(1.5))


def test_faltan_credenciales_sql():
    with pytest.raises(RuntimeError, match="WELLIX_SQL_PASSWORD"):
        RepositorioSqlServer(Settings(sql_server="x", sql_database="y", sql_user="u"))


def test_cadena_conexion_escapa_password():
    r = RepositorioSqlServer(Settings(sql_server="srv", sql_database="db", sql_user="u", sql_password="a=b;}c"))
    cad = r._cadena()
    assert "PWD={a=b;}}c}" in cad and "DATABASE=db" in cad and "Encrypt=yes" in cad
