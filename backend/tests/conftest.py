from contextlib import contextmanager
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.app import database
from backend.app.main import app
from backend.app.routers import reglas, reglas_acciones, reglas_condiciones, variables


class _EngineEnTransaccion:
    """Reemplaza al engine: todo corre en una sola conexion que se revierte al final."""

    def __init__(self, connection):
        self._connection = connection

    @contextmanager
    def connect(self):
        yield self._connection

    @contextmanager
    def begin(self):
        yield self._connection


@pytest.fixture
def client(monkeypatch):
    # Las pruebas escriben en la BD configurada en backend/.env, pero nunca hacen commit.
    connection = database.engine.connect()
    transaccion = connection.begin()
    # La tabla se crea dentro de la transaccion (se revierte) para no depender del script aplicado.
    script = Path(__file__).resolve().parents[2] / "docs" / "sql" / "001_auditoria.sql"
    connection.exec_driver_sql(script.read_text(encoding="utf-8"))
    falso = _EngineEnTransaccion(connection)
    for modulo in (reglas, reglas_acciones, reglas_condiciones, variables):
        monkeypatch.setattr(modulo, "engine", falso)
    try:
        cliente = TestClient(app)
        cliente.conexion = connection
        yield cliente
    finally:
        transaccion.rollback()
        connection.close()
