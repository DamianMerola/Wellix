from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import text

from backend.app.auditoria import registrar, usuario_actual
from backend.app.database import engine
from backend.app.schemas.condiciones_acciones import (
    AccionCreate,
    AccionOut,
    AccionUpdate,
)


router = APIRouter(
    prefix="/reglas/{id_regla}/acciones",
    tags=["Acciones"]
)

COLUMNAS = "id_accion, id_regla, tipo_accion, severidad, canal_notificacion, destinatario, activo"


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
            "sus acciones.",
        )


def _obtener(connection, id_regla, id_accion):
    row = connection.execute(
        text(f"""
            SELECT {COLUMNAS} FROM dbo.accion_regla
            WHERE id_regla = :regla AND id_accion = :accion
        """),
        {"regla": id_regla, "accion": id_accion},
    ).first()
    if row is None:
        raise HTTPException(
            404, f"Accion {id_accion} no encontrada en la regla {id_regla}"
        )
    return row


def _siguiente_id(connection):
    # El hint de bloqueo serializa altas concurrentes dentro de la transaccion.
    maximo = connection.execute(
        text("""
            SELECT MAX(CAST(SUBSTRING(id_accion, 2, 10) AS INT))
            FROM dbo.accion_regla WITH (UPDLOCK, HOLDLOCK)
            WHERE id_accion LIKE 'A[0-9]%'
              AND SUBSTRING(id_accion, 2, 10) NOT LIKE '%[^0-9]%'
        """)
    ).scalar()
    return f"A{(maximo or 0) + 1:02d}"


@router.get("", response_model=list[AccionOut])
def listar_acciones(id_regla: str, incluir_inactivas: bool = Query(False)):
    with engine.connect() as connection:
        _regla_editable(connection, id_regla, False)
        filtro = "" if incluir_inactivas else "AND activo = 1"
        rows = connection.execute(
            text(f"SELECT {COLUMNAS} FROM dbo.accion_regla WHERE id_regla = :id {filtro} ORDER BY id_accion"),
            {"id": id_regla},
        )
        return [dict(r._mapping) for r in rows]


@router.get("/{id_accion}", response_model=AccionOut)
def obtener_accion(id_regla: str, id_accion: str):
    with engine.connect() as connection:
        _regla_editable(connection, id_regla, False)
        return dict(_obtener(connection, id_regla, id_accion)._mapping)


@router.post("", response_model=AccionOut, status_code=status.HTTP_201_CREATED)
def crear_accion(
    id_regla: str, datos: AccionCreate, usuario: str = Depends(usuario_actual)
):
    with engine.begin() as connection:
        _regla_editable(connection, id_regla, True)
        nuevo_id = _siguiente_id(connection)
        connection.execute(
            text("""
                INSERT INTO dbo.accion_regla
                    (id_accion, id_regla, tipo_accion, severidad,
                     canal_notificacion, destinatario)
                VALUES
                    (:id_accion, :id_regla, :tipo_accion, :severidad,
                     :canal_notificacion, :destinatario)
            """),
            {"id_accion": nuevo_id, "id_regla": id_regla, **datos.model_dump()},
        )
        nueva = _obtener(connection, id_regla, nuevo_id)
        registrar(connection, usuario, "accion", nuevo_id, "crear",
                  despues=nueva, id_regla=id_regla)
        return dict(nueva._mapping)


def _cambiar_activo(id_regla, id_accion, activo, usuario):
    with engine.begin() as connection:
        _regla_editable(connection, id_regla, True)
        actual = _obtener(connection, id_regla, id_accion)
        if bool(actual.activo) == activo:
            estado = "activa" if activo else "inactiva"
            raise HTTPException(409, f"La accion {id_accion} ya esta {estado}")
        connection.execute(
            text("""
                UPDATE dbo.accion_regla SET activo = :activo
                WHERE id_regla = :id_regla AND id_accion = :id_accion
            """),
            {"activo": 1 if activo else 0, "id_regla": id_regla, "id_accion": id_accion},
        )
        despues = _obtener(connection, id_regla, id_accion)
        registrar(connection, usuario, "accion", id_accion,
                  "reactivar" if activo else "desactivar",
                  antes=actual, despues=despues, id_regla=id_regla)
        return dict(despues._mapping)


@router.post("/{id_accion}/desactivar", response_model=AccionOut)
def desactivar_accion(
    id_regla: str, id_accion: str, usuario: str = Depends(usuario_actual)
):
    return _cambiar_activo(id_regla, id_accion, False, usuario)


@router.post("/{id_accion}/reactivar", response_model=AccionOut)
def reactivar_accion(
    id_regla: str, id_accion: str, usuario: str = Depends(usuario_actual)
):
    return _cambiar_activo(id_regla, id_accion, True, usuario)


@router.put("/{id_accion}", response_model=AccionOut)
def modificar_accion(
    id_regla: str, id_accion: str, datos: AccionUpdate,
    usuario: str = Depends(usuario_actual),
):
    with engine.begin() as connection:
        _regla_editable(connection, id_regla, True)
        antes = _obtener(connection, id_regla, id_accion)
        connection.execute(
            text("""
                UPDATE dbo.accion_regla
                SET tipo_accion = :tipo_accion, severidad = :severidad,
                    canal_notificacion = :canal_notificacion,
                    destinatario = :destinatario
                WHERE id_regla = :id_regla AND id_accion = :id_accion
            """),
            {"id_accion": id_accion, "id_regla": id_regla, **datos.model_dump()},
        )
        despues = _obtener(connection, id_regla, id_accion)
        registrar(connection, usuario, "accion", id_accion, "modificar",
                  antes=antes, despues=despues, id_regla=id_regla)
        return dict(despues._mapping)
