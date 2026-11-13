from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import text

from backend.app.auditoria import registrar, usuario_actual
from backend.app.database import engine
from backend.app.schemas.variables import (
    VariableCreate,
    VariableOut,
    VariableUpdate,
)


router = APIRouter(
    prefix="/variables",
    tags=["Variables"]
)


# Estado de dbo.regla que se considera "regla activa".
ESTADO_REGLA_ACTIVA = "ACTIVA"

COLUMNAS = """
    id_variable, sistema, prioridad, nombre_variable,
    unidad, tipo_dato, fuente, valor_maximo, valor_minimo, frecuencia,
    agrupacion, detalle, disponible, disponibilidad, activo
"""


def _fila_a_dict(row):
    d = dict(row._mapping)
    d["activo"] = bool(d["activo"])
    if d["disponible"] is not None:
        d["disponible"] = bool(d["disponible"])
    return d


def _obtener(connection, id_variable, bloquear=False):
    hint = " WITH (UPDLOCK, HOLDLOCK)" if bloquear else ""
    row = connection.execute(
        text(f"SELECT {COLUMNAS} FROM dbo.variable{hint} WHERE id_variable = :id"),
        {"id": id_variable},
    ).first()
    if row is None:
        raise HTTPException(404, f"Variable {id_variable} no encontrada")
    return row


def _validar_nombre_unico(connection, sistema, nombre, excluir_id=None):
    row = connection.execute(
        text("""
            SELECT TOP 1 id_variable
            FROM dbo.variable WITH (UPDLOCK, HOLDLOCK)
            WHERE sistema = :sistema
              AND nombre_variable = :nombre
              AND (:excluir IS NULL OR id_variable <> :excluir)
        """),
        {"sistema": sistema, "nombre": nombre, "excluir": excluir_id},
    ).first()
    if row:
        raise HTTPException(
            409,
            f"Ya existe la variable '{nombre}' en el sistema {sistema} "
            f"({row.id_variable})",
        )


def _siguiente_id(connection):
    # El hint de bloqueo serializa altas concurrentes dentro de la transaccion.
    maximo = connection.execute(
        text("""
            SELECT MAX(CAST(SUBSTRING(id_variable, 2, 10) AS INT))
            FROM dbo.variable WITH (UPDLOCK, HOLDLOCK)
            WHERE id_variable LIKE 'V[0-9]%'
              AND SUBSTRING(id_variable, 2, 10) NOT LIKE '%[^0-9]%'
        """)
    ).scalar()
    return f"V{(maximo or 0) + 1:02d}"


def _reglas_activas_que_usan(connection, id_variable):
    rows = connection.execute(
        text("""
            SELECT DISTINCT r.id_regla
            FROM dbo.condicion_regla c
            JOIN dbo.regla r ON r.id_regla = c.id_regla
            WHERE (c.id_variable = :id OR c.id_variable_setpoint = :id)
              AND c.activo = 1
              AND UPPER(r.estado) = :estado
        """),
        {"id": id_variable, "estado": ESTADO_REGLA_ACTIVA},
    ).all()
    return [r.id_regla for r in rows]


@router.get("", response_model=list[VariableOut])
def listar_variables(incluir_inactivas: bool = Query(False)):
    query = f"SELECT {COLUMNAS} FROM dbo.variable"
    if not incluir_inactivas:
        query += " WHERE activo = 1"
    query += " ORDER BY nombre_variable"

    with engine.connect() as connection:
        return [_fila_a_dict(r) for r in connection.execute(text(query))]


@router.get("/{id_variable}", response_model=VariableOut)
def obtener_variable(id_variable: str):
    with engine.connect() as connection:
        return _fila_a_dict(_obtener(connection, id_variable))


@router.post("", response_model=VariableOut, status_code=status.HTTP_201_CREATED)
def crear_variable(datos: VariableCreate, usuario: str = Depends(usuario_actual)):
    with engine.begin() as connection:
        _validar_nombre_unico(connection, datos.sistema, datos.nombre_variable)
        nuevo_id = _siguiente_id(connection)
        connection.execute(
            text("""
                INSERT INTO dbo.variable
                    (id_variable, sistema, prioridad, nombre_variable,
                     unidad, tipo_dato, fuente, valor_maximo, valor_minimo,
                     frecuencia, agrupacion, detalle, disponible,
                     disponibilidad, activo)
                VALUES
                    (:id, :sistema, :prioridad, :nombre_variable,
                     :unidad, :tipo_dato, :fuente, :valor_maximo,
                     :valor_minimo, :frecuencia, :agrupacion, :detalle,
                     :disponible, :disponibilidad, 1)
            """),
            {"id": nuevo_id, **datos.model_dump()},
        )
        nueva = _obtener(connection, nuevo_id)
        registrar(connection, usuario, "variable", nuevo_id, "crear", despues=nueva)
        return _fila_a_dict(nueva)


@router.put("/{id_variable}", response_model=VariableOut)
def modificar_variable(
    id_variable: str, datos: VariableUpdate, usuario: str = Depends(usuario_actual)
):
    with engine.begin() as connection:
        antes = _obtener(connection, id_variable, bloquear=True)
        _validar_nombre_unico(
            connection, datos.sistema, datos.nombre_variable, id_variable
        )
        connection.execute(
            text("""
                UPDATE dbo.variable
                SET sistema = :sistema,
                    prioridad = :prioridad,
                    nombre_variable = :nombre_variable,
                    unidad = :unidad,
                    tipo_dato = :tipo_dato,
                    fuente = :fuente,
                    valor_maximo = :valor_maximo,
                    valor_minimo = :valor_minimo,
                    frecuencia = :frecuencia,
                    agrupacion = :agrupacion,
                    detalle = :detalle,
                    disponible = :disponible,
                    disponibilidad = :disponibilidad
                WHERE id_variable = :id
            """),
            {"id": id_variable, **datos.model_dump()},
        )
        despues = _obtener(connection, id_variable)
        registrar(connection, usuario, "variable", id_variable, "modificar",
                  antes=antes, despues=despues)
        return _fila_a_dict(despues)


@router.post("/{id_variable}/desactivar", response_model=VariableOut)
def desactivar_variable(id_variable: str, usuario: str = Depends(usuario_actual)):
    with engine.begin() as connection:
        antes = _obtener(connection, id_variable, bloquear=True)
        reglas = _reglas_activas_que_usan(connection, id_variable)
        if reglas:
            raise HTTPException(
                409,
                f"La variable {id_variable} esta usada por reglas activas "
                f"({', '.join(reglas)}). Primero desactive esas reglas.",
            )
        connection.execute(
            text("UPDATE dbo.variable SET activo = 0 WHERE id_variable = :id"),
            {"id": id_variable},
        )
        despues = _obtener(connection, id_variable)
        registrar(connection, usuario, "variable", id_variable, "desactivar",
                  antes=antes, despues=despues)
        return _fila_a_dict(despues)


@router.post("/{id_variable}/reactivar", response_model=VariableOut)
def reactivar_variable(id_variable: str, usuario: str = Depends(usuario_actual)):
    with engine.begin() as connection:
        antes = _obtener(connection, id_variable, bloquear=True)
        connection.execute(
            text("UPDATE dbo.variable SET activo = 1 WHERE id_variable = :id"),
            {"id": id_variable},
        )
        despues = _obtener(connection, id_variable)
        registrar(connection, usuario, "variable", id_variable, "reactivar",
                  antes=antes, despues=despues)
        return _fila_a_dict(despues)
