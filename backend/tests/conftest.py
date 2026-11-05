from contextlib import contextmanager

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
    falso = _EngineEnTransaccion(connection)
    for modulo in (reglas, reglas_acciones, reglas_condiciones, variables):
        monkeypatch.setattr(modulo, "engine", falso)
    try:
        yield TestClient(app)
    finally:
        transaccion.rollback()
        connection.close()
