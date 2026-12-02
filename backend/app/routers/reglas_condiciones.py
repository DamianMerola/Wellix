from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import text

from backend.app.auditoria import registrar, usuario_actual
from backend.app.database import engine
from backend.app.schemas.condiciones_acciones import (
    CondicionCreate,
    CondicionOut,
    CondicionUpdate,
)


router = APIRouter(
    prefix="/reglas/{id_regla}/condiciones",
    tags=["Condiciones"]
)

COMODIN_VARIABLE = "TODAS"

COLUMNAS = """
    id_cond, id_regla, orden, id_variable, nombre_variable, tipo_condicion,
    direccion, operador, ventana_min, tipo_ventana, operador_logico,
    valor_umbral, pct_cambio, pct_setpoint, pct_tolerancia,
    id_variable_setpoint, ventana_referencia_min, ventana_texto, activo
"""


def _regla_editable(connection, id_regla, para_modificar):
    row = connection.execute(
        text("SELECT estado FROM dbo.regla WITH (UPDLOCK, HOLDLOCK) WHERE id_regla = :id"),
        {"id": id_regla},
    ).first()
    if row is None:
        raise HTTPException(404, f"Regla {id_regla} no encontrada")
    if para_modificar and (row.estado or "").upper() == "ACTIVA":
        raise HTTPException(
            409,
            f"La regla {id_regla} esta ACTIVA: desactivela antes de modificar "
            "sus condiciones.",
        )


def _obtener(connection, id_regla, id_cond):
    row = connection.execute(
        text(f"""
            SELECT {COLUMNAS} FROM dbo.condicion_regla
            WHERE id_regla = :regla AND id_cond = :cond
        """),
        {"regla": id_regla, "cond": id_cond},
    ).first()
    if row is None:
        raise HTTPException(
            404, f"Condicion {id_cond} no encontrada en la regla {id_regla}"
        )
    return row


def _validar_variable(connection, id_variable, campo):
    if id_variable is None or id_variable == COMODIN_VARIABLE:
        return None
    row = connection.execute(
        text("SELECT nombre_variable, activo FROM dbo.variable WHERE id_variable = :id"),
        {"id": id_variable},
    ).first()
    if row is None:
        raise HTTPException(422, f"{campo}: la variable {id_variable} no existe")
    if not row.activo:
        raise HTTPException(
            409, f"{campo}: la variable {id_variable} esta inactiva"
        )
    return row.nombre_variable


def _validar_orden(connection, id_regla, orden, excluir_cond=None):
    row = connection.execute(
        text("""
            SELECT TOP 1 id_cond FROM dbo.condicion_regla WITH (UPDLOCK, HOLDLOCK)
            WHERE id_regla = :regla AND orden = :orden AND activo = 1
              AND (:excluir IS NULL OR id_cond <> :excluir)
        """),
        {"regla": id_regla, "orden": orden, "excluir": excluir_cond},
    ).first()
    if row:
        raise HTTPException(
            409, f"La regla {id_regla} ya tiene la condicion {row.id_cond} en el orden {orden}"
        )


def _siguiente_orden(connection, id_regla):
    return connection.execute(
        text("""
            SELECT ISNULL(MAX(orden), 0) + 1
            FROM dbo.condicion_regla WITH (UPDLOCK, HOLDLOCK)
            WHERE id_regla = :regla AND activo = 1
        """),
        {"regla": id_regla},
    ).scalar()


def _preparar(connection, datos):
    valores = datos.model_dump()
    nombre = _validar_variable(connection, datos.id_variable, "id_variable")
    _validar_variable(connection, datos.id_variable_setpoint, "id_variable_setpoint")
    valores["nombre_variable"] = nombre or (
        "Todas las variables" if datos.id_variable == COMODIN_VARIABLE else None
    )
    return valores


@router.get("", response_model=list[CondicionOut])
def listar_condiciones(id_regla: str, incluir_inactivas: bool = Query(False)):
    with engine.connect() as connection:
        _regla_editable(connection, id_regla, False)
        filtro = "" if incluir_inactivas else "AND activo = 1"
        rows = connection.execute(
            text(f"SELECT {COLUMNAS} FROM dbo.condicion_regla WHERE id_regla = :id {filtro} ORDER BY orden"),
            {"id": id_regla},
        )
        return [dict(r._mapping) for r in rows]


@router.get("/{id_cond}", response_model=CondicionOut)
def obtener_condicion(id_regla: str, id_cond: int):
    with engine.connect() as connection:
        _regla_editable(connection, id_regla, False)
        return dict(_obtener(connection, id_regla, id_cond)._mapping)


@router.post("", response_model=CondicionOut, status_code=status.HTTP_201_CREATED)
def crear_condicion(
    id_regla: str, datos: CondicionCreate, usuario: str = Depends(usuario_actual)
):
    with engine.begin() as connection:
        _regla_editable(connection, id_regla, True)
        valores = _preparar(connection, datos)
        nuevo_orden = _siguiente_orden(connection, id_regla)
        nuevo_id = connection.execute(
            text("SELECT ISNULL(MAX(id_cond), 0) + 1 FROM dbo.condicion_regla WITH (UPDLOCK, HOLDLOCK)")
        ).scalar()
        connection.execute(
            text("""
                INSERT INTO dbo.condicion_regla
                    (id_cond, id_regla, orden, id_variable, nombre_variable,
                     tipo_condicion, direccion, operador, ventana_min,
                     tipo_ventana, operador_logico, valor_umbral, pct_cambio,
                     pct_setpoint, pct_tolerancia, id_variable_setpoint,
                     ventana_referencia_min, ventana_texto)
                VALUES
                    (:id_cond, :id_regla, :orden, :id_variable, :nombre_variable,
                     :tipo_condicion, :direccion, :operador, :ventana_min,
                     :tipo_ventana, :operador_logico, :valor_umbral, :pct_cambio,
                     :pct_setpoint, :pct_tolerancia, :id_variable_setpoint,
                     :ventana_referencia_min, :ventana_texto)
            """),
            {
                "id_cond": nuevo_id,
                "id_regla": id_regla,
                "orden": nuevo_orden,
                **valores,
            },
        )
        nueva = _obtener(connection, id_regla, nuevo_id)
        registrar(connection, usuario, "condicion", nuevo_id, "crear",
                  despues=nueva, id_regla=id_regla)
        return dict(nueva._mapping)


def _cambiar_activo(id_regla, id_cond, activo, usuario):
    with engine.begin() as connection:
        _regla_editable(connection, id_regla, True)
        actual = _obtener(connection, id_regla, id_cond)
        if bool(actual.activo) == activo:
            estado = "activa" if activo else "inactiva"
            raise HTTPException(409, f"La condicion {id_cond} ya esta {estado}")
        if activo:
            # Al reactivar se revalidan variables y orden, que pudieron cambiar.
            _validar_variable(connection, actual.id_variable, "id_variable")
            _validar_variable(connection, actual.id_variable_setpoint, "id_variable_setpoint")
            _validar_orden(connection, id_regla, actual.orden, id_cond)
        connection.execute(
            text("""
                UPDATE dbo.condicion_regla SET activo = :activo
                WHERE id_regla = :id_regla AND id_cond = :id_cond
            """),
            {"activo": 1 if activo else 0, "id_regla": id_regla, "id_cond": id_cond},
        )
        despues = _obtener(connection, id_regla, id_cond)
        registrar(connection, usuario, "condicion", id_cond,
                  "reactivar" if activo else "desactivar",
                  antes=actual, despues=despues, id_regla=id_regla)
        return dict(despues._mapping)


@router.post("/{id_cond}/desactivar", response_model=CondicionOut)
def desactivar_condicion(
    id_regla: str, id_cond: int, usuario: str = Depends(usuario_actual)
):
    return _cambiar_activo(id_regla, id_cond, False, usuario)


@router.post("/{id_cond}/reactivar", response_model=CondicionOut)
def reactivar_condicion(
    id_regla: str, id_cond: int, usuario: str = Depends(usuario_actual)
):
    return _cambiar_activo(id_regla, id_cond, True, usuario)


@router.put("/{id_cond}", response_model=CondicionOut)
def modificar_condicion(
    id_regla: str, id_cond: int, datos: CondicionUpdate,
    usuario: str = Depends(usuario_actual),
):
    with engine.begin() as connection:
        _regla_editable(connection, id_regla, True)
        antes = _obtener(connection, id_regla, id_cond)
        valores = _preparar(connection, datos)
        connection.execute(
            text("""
                UPDATE dbo.condicion_regla
                SET id_variable = :id_variable,
                    nombre_variable = :nombre_variable,
                    tipo_condicion = :tipo_condicion, direccion = :direccion,
                    operador = :operador, ventana_min = :ventana_min,
                    tipo_ventana = :tipo_ventana,
                    operador_logico = :operador_logico,
                    valor_umbral = :valor_umbral, pct_cambio = :pct_cambio,
                    pct_setpoint = :pct_setpoint,
                    pct_tolerancia = :pct_tolerancia,
                    id_variable_setpoint = :id_variable_setpoint,
                    ventana_referencia_min = :ventana_referencia_min,
                    ventana_texto = :ventana_texto
                WHERE id_regla = :id_regla AND id_cond = :id_cond
            """),
            {"id_cond": id_cond, "id_regla": id_regla, **valores},
        )
        despues = _obtener(connection, id_regla, id_cond)
        registrar(connection, usuario, "condicion", id_cond, "modificar",
                  antes=antes, despues=despues, id_regla=id_regla)
        return dict(despues._mapping)
