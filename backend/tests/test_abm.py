import pytest

VARIABLE = {
    "sistema": "PCP",
    "prioridad": 2,
    "nombre_variable": "Variable de prueba automatica",
    "unidad": "bar",
    "tipo_dato": "float",
    "fuente": "test",
    "valor_maximo": 100,
    "valor_minimo": 0,
    "frecuencia": "5 min",
    "agrupacion": "Pruebas",
    "detalle": "Variable de prueba",
    "disponible": True,
    "disponibilidad": "Siempre",
}

REGLA = {
    "nombre": "Regla de prueba automatica",
    "sistema": "PCP",
    "categoria": "Prueba",
    "tipo_regla": "Simple",
}

CONDICION = {
    "orden": 1,
    "id_variable": "TODAS",
    "tipo_condicion": "UMBRAL",
    "direccion": "CUALQUIERA",
    "operador": ">",
    "tipo_ventana": "INSTANTANEA",
    "valor_umbral": 10,
}

ACCION = {
    "tipo_accion": "ALERTA",
    "severidad": "ALTA",
    "canal_notificacion": "mail",
    "destinatario": "",
}


@pytest.fixture
def regla(client):
    r = client.post("/reglas", json=REGLA)
    assert r.status_code == 201, r.text
    return r.json()["id_regla"]


def test_variable_alta_duplicado_y_baja(client):
    r = client.post("/variables", json=VARIABLE)
    assert r.status_code == 201, r.text
    nueva = r.json()
    assert nueva["activo"] is True
    assert nueva["unidad"] == "bar"

    assert client.post("/variables", json=VARIABLE).status_code == 409

    id_variable = nueva["id_variable"]
    assert client.post(f"/variables/{id_variable}/desactivar").json()["activo"] is False
    assert client.post(f"/variables/{id_variable}/reactivar").json()["activo"] is True


def test_variable_validaciones(client):
    assert client.post("/variables", json={**VARIABLE, "prioridad": 4}).status_code == 422
    assert client.post("/variables", json={**VARIABLE, "sistema": "XXX"}).status_code == 422
    assert client.get("/variables/NOEXISTE").status_code == 404


def test_variable_editar(client):
    id_variable = client.post("/variables", json=VARIABLE).json()["id_variable"]
    r = client.put(f"/variables/{id_variable}", json={**VARIABLE, "prioridad": 3})
    assert r.status_code == 200
    assert r.json()["prioridad"] == 3


def test_regla_alta_y_estados(client, regla):
    r = client.get(f"/reglas/{regla}")
    assert r.json()["estado"] == "BORRADOR"

    respuesta = client.post(f"/reglas/{regla}/activar")
    assert respuesta.status_code == 409
    assert "condición activa y una acción activa" in respuesta.json()["detail"]

    client.post(f"/reglas/{regla}/condiciones", json=CONDICION)
    respuesta = client.post(f"/reglas/{regla}/activar")
    assert respuesta.status_code == 409
    assert "acción activa" in respuesta.json()["detail"]

    client.post(f"/reglas/{regla}/acciones", json=ACCION)
    assert client.post(f"/reglas/{regla}/activar").json()["estado"] == "ACTIVA"
    assert client.post(f"/reglas/{regla}/activar").status_code == 409
    assert client.post(f"/reglas/{regla}/desactivar").json()["estado"] == "INACTIVA"
    assert client.post(f"/reglas/{regla}/reactivar").json()["estado"] == "BORRADOR"


def test_regla_id_y_codigo_automaticos(client):
    r = client.post("/reglas", json={**REGLA, "codigo_regla": "CUALQUIERA"})
    assert r.status_code == 201, r.text
    regla = r.json()
    assert regla["codigo_regla"] == regla["id_regla"]

    r = client.put(f"/reglas/{regla['id_regla']}", json={**REGLA, "codigo_regla": "OTRO"})
    assert r.json()["codigo_regla"] == regla["id_regla"]


def test_regla_validaciones(client, regla):
    assert client.post("/reglas", json={**REGLA, "nombre": ""}).status_code == 422
    assert client.post("/reglas", json={**REGLA, "tipo_regla": "X"}).status_code == 422
    assert client.get("/reglas/NOEXISTE").status_code == 404
    assert client.put(f"/reglas/{regla}", json={**REGLA, "nombre": "Otro"}).json()["nombre"] == "Otro"


def test_condicion_alta_orden_y_validaciones(client, regla):
    base = f"/reglas/{regla}/condiciones"
    r = client.post(base, json=CONDICION)
    assert r.status_code == 201, r.text
    assert r.json()["nombre_variable"] == "Todas las variables"
    assert r.json()["orden"] == 1

    segunda = client.post(base, json={**CONDICION, "orden": 99})
    assert segunda.status_code == 201
    assert segunda.json()["orden"] == 2
    assert client.post(base, json={**CONDICION, "orden": 2, "id_variable": "NOEXISTE"}).status_code == 422
    assert client.post(base, json={**CONDICION, "orden": 2, "operador": "!="}).status_code == 422


def test_condicion_editar_y_baja(client, regla):
    base = f"/reglas/{regla}/condiciones"
    id_cond = client.post(base, json=CONDICION).json()["id_cond"]

    r = client.put(f"{base}/{id_cond}", json={**CONDICION, "valor_umbral": 99})
    assert r.json()["valor_umbral"] == 99

    assert client.post(f"{base}/{id_cond}/desactivar").json()["activo"] is False
    assert client.get(base).json() == []
    assert len(client.get(base, params={"incluir_inactivas": True}).json()) == 1
    # Una condicion inactiva libera su orden
    assert client.post(base, json=CONDICION).status_code == 201
    assert client.post(f"{base}/{id_cond}/reactivar").status_code == 409


def test_accion_alta_edicion_y_baja(client, regla):
    base = f"/reglas/{regla}/acciones"
    r = client.post(base, json=ACCION)
    assert r.status_code == 201, r.text
    id_accion = r.json()["id_accion"]
    assert r.json()["destinatario"] is None

    assert client.put(f"{base}/{id_accion}", json={**ACCION, "severidad": "BAJA"}).json()["severidad"] == "BAJA"
    assert client.post(f"{base}/{id_accion}/desactivar").json()["activo"] is False
    assert client.get(base).json() == []
    assert client.post(f"{base}/{id_accion}/reactivar").json()["activo"] is True
    assert client.post(base, json={**ACCION, "severidad": "X"}).status_code == 422


def test_regla_activa_bloquea_condiciones_y_acciones(client, regla):
    cond = client.post(f"/reglas/{regla}/condiciones", json=CONDICION).json()["id_cond"]
    client.post(f"/reglas/{regla}/acciones", json=ACCION)
    assert client.post(f"/reglas/{regla}/activar").status_code == 200

    assert client.post(f"/reglas/{regla}/condiciones", json={**CONDICION, "orden": 2}).status_code == 409
    assert client.put(f"/reglas/{regla}/condiciones/{cond}", json=CONDICION).status_code == 409
    assert client.post(f"/reglas/{regla}/condiciones/{cond}/desactivar").status_code == 409
    assert client.post(f"/reglas/{regla}/acciones", json=ACCION).status_code == 409
    # Leer sigue permitido
    assert client.get(f"/reglas/{regla}/condiciones").status_code == 200


def test_regla_inexistente(client):
    assert client.get("/reglas/NOEXISTE/condiciones").status_code == 404
    assert client.post("/reglas/NOEXISTE/acciones", json=ACCION).status_code == 404


def _auditoria(client, entidad, id_entidad):
    return client.conexion.exec_driver_sql(
        "SELECT usuario, accion, antes, despues, id_regla FROM dbo.auditoria "
        "WHERE entidad = ? AND id_entidad = ? ORDER BY id_auditoria",
        (entidad, str(id_entidad)),
    ).all()


def test_auditoria_registra_usuario_y_cambios(client):
    h = {"X-Usuario": "maria"}
    id_regla = client.post("/reglas", json=REGLA, headers=h).json()["id_regla"]
    client.put(f"/reglas/{id_regla}", json={**REGLA, "nombre": "Otro nombre"}, headers=h)
    client.post(f"/reglas/{id_regla}/condiciones", json=CONDICION, headers=h)
    client.post(f"/reglas/{id_regla}/acciones", json=ACCION, headers=h)
    assert client.post(f"/reglas/{id_regla}/activar").status_code == 200
    filas = _auditoria(client, "regla", id_regla)
    assert [f.accion for f in filas] == ["crear", "modificar", "activar"]
    assert [f.usuario for f in filas] == ["maria", "maria", "anonimo"]
    assert filas[0].antes is None and "Regla de prueba" in filas[0].despues
    assert "Otro nombre" in filas[1].despues and "Regla de prueba" in filas[1].antes
    assert all(f.id_regla == id_regla for f in filas)


def test_auditoria_condicion_y_accion(client, regla):
    id_regla = regla
    h = {"X-Usuario": "pedro"}
    id_cond = client.post(f"/reglas/{id_regla}/condiciones", json=CONDICION, headers=h).json()["id_cond"]
    client.post(f"/reglas/{id_regla}/condiciones/{id_cond}/desactivar", headers=h)
    id_acc = client.post(f"/reglas/{id_regla}/acciones", json=ACCION, headers=h).json()["id_accion"]
    assert [f.accion for f in _auditoria(client, "condicion", id_cond)] == ["crear", "desactivar"]
    assert [f.accion for f in _auditoria(client, "accion", id_acc)] == ["crear"]


def test_auditoria_variable(client):
    id_var = client.post("/variables", json=VARIABLE, headers={"X-Usuario": "ana"}).json()["id_variable"]
    client.post(f"/variables/{id_var}/desactivar")
    filas = _auditoria(client, "variable", id_var)
    assert [(f.accion, f.usuario) for f in filas] == [("crear", "ana"), ("desactivar", "anonimo")]
