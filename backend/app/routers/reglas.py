from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import text

from backend.app.auditoria import registrar, usuario_actual
from backend.app.database import engine
from backend.app.schemas.reglas import EstadoRegla, ReglaCreate, ReglaOut, ReglaUpdate


router = APIRouter(
    prefix="/reglas",
    tags=["Reglas"]
)


COLUMNAS = """
    id_regla, codigo_regla, nombre, descripcion, sistema, categoria,
    tipo_regla, condicion_texto, ventana_texto, accion_recomendada, estado
"""


def _obtener(connection, id_regla, bloquear=False):
    hint = " WITH (UPDLOCK, HOLDLOCK)" if bloquear else ""
    row = connection.execute(
        text(f"SELECT {COLUMNAS} FROM dbo.regla{hint} WHERE id_regla = :id"),
        {"id": id_regla},
    ).first()
    if row is None:
        raise HTTPException(404, f"Regla {id_regla} no encontrada")
    return row


def _validar_unicos(connection, codigo, nombre, sistema, excluir_id=None):
    if codigo:
        row = connection.execute(
            text("""
                SELECT TOP 1 id_regla FROM dbo.regla WITH (UPDLOCK, HOLDLOCK)
                WHERE codigo_regla = :codigo
                  AND (:excluir IS NULL OR id_regla <> :excluir)
            """),
            {"codigo": codigo, "excluir": excluir_id},
        ).first()
        if row:
            raise HTTPException(
                409, f"Ya existe una regla con codigo '{codigo}' ({row.id_regla})"
            )
    row = connection.execute(
        text("""
            SELECT TOP 1 id_regla FROM dbo.regla WITH (UPDLOCK, HOLDLOCK)
            WHERE nombre = :nombre AND sistema = :sistema
              AND (:excluir IS NULL OR id_regla <> :excluir)
        """),
        {"nombre": nombre, "sistema": sistema, "excluir": excluir_id},
    ).first()
    if row:
        raise HTTPException(
            409,
            f"Ya existe la regla '{nombre}' en el sistema {sistema} ({row.id_regla})",
        )


def _siguiente_id(connection):
    # El hint de bloqueo serializa altas concurrentes dentro de la transaccion.
    maximo = connection.execute(
        text("""
            SELECT MAX(CAST(SUBSTRING(id_regla, 2, 10) AS INT))
            FROM dbo.regla WITH (UPDLOCK, HOLDLOCK)
            WHERE id_regla LIKE 'R[0-9]%'
              AND SUBSTRING(id_regla, 2, 10) NOT LIKE '%[^0-9]%'
        """)
    ).scalar()
    return f"R{(maximo or 0) + 1:02d}"


def _validar_contenido_para_activar(connection, id_regla):
    cantidad_condiciones = connection.execute(
        text("""
            SELECT COUNT(*)
            FROM dbo.condicion_regla
            WHERE id_regla = :id_regla AND activo = 1
        """),
        {"id_regla": id_regla},
    ).scalar()
    cantidad_acciones = connection.execute(
        text("""
            SELECT COUNT(*)
            FROM dbo.accion_regla
            WHERE id_regla = :id_regla AND activo = 1
        """),
        {"id_regla": id_regla},
    ).scalar()
    faltantes = []
    if not cantidad_condiciones:
        faltantes.append("una condición activa")
    if not cantidad_acciones:
        faltantes.append("una acción activa")
    if faltantes:
        raise HTTPException(
            409,
            f"No se puede activar la regla {id_regla}: debe tener "
            + " y ".join(faltantes) + ".",
        )


def _cambiar_estado(id_regla, permitidos, nuevo, accion, usuario):
    with engine.begin() as connection:
        row = _obtener(connection, id_regla, bloquear=True)
        if (row.estado or "").upper() not in permitidos:
            raise HTTPException(
                409,
                f"No se puede {accion} la regla {id_regla} en estado "
                f"{row.estado}. Estados validos: {', '.join(sorted(permitidos))}.",
            )
        if nuevo == "ACTIVA":
            _validar_contenido_para_activar(connection, id_regla)
        connection.execute(
            text("UPDATE dbo.regla SET estado = :estado WHERE id_regla = :id"),
            {"estado": nuevo, "id": id_regla},
        )
        despues = _obtener(connection, id_regla)
        registrar(connection, usuario, "regla", id_regla, accion,
                  antes=row, despues=despues, id_regla=id_regla)
        return dict(despues._mapping)


@router.get("", response_model=list[ReglaOut])
def listar_reglas(
    estado: Optional[EstadoRegla] = Query(None),
    incluir_inactivas: bool = Query(False),
):
    query = f"SELECT {COLUMNAS} FROM dbo.regla WHERE 1 = 1"
    params = {}
    if estado:
        query += " AND estado = :estado"
        params["estado"] = estado
    elif not incluir_inactivas:
        query += " AND (estado IS NULL OR estado <> 'INACTIVA')"
    query += " ORDER BY id_regla"

    with engine.connect() as connection:
        return [dict(r._mapping) for r in connection.execute(text(query), params)]


@router.get("/{id_regla}", response_model=ReglaOut)
def obtener_regla(id_regla: str):
    with engine.connect() as connection:
        return dict(_obtener(connection, id_regla)._mapping)


@router.post("", response_model=ReglaOut, status_code=status.HTTP_201_CREATED)
def crear_regla(datos: ReglaCreate, usuario: str = Depends(usuario_actual)):
    with engine.begin() as connection:
        nuevo_id = _siguiente_id(connection)
        valores = datos.model_dump()
        valores["codigo_regla"] = nuevo_id
        _validar_unicos(
            connection, valores["codigo_regla"], datos.nombre, datos.sistema
        )
        connection.execute(
            text("""
                INSERT INTO dbo.regla
                    (id_regla, codigo_regla, nombre, descripcion, sistema,
                     categoria, tipo_regla, condicion_texto, ventana_texto,
                     accion_recomendada, estado)
                VALUES
                    (:id, :codigo_regla, :nombre, :descripcion, :sistema,
                     :categoria, :tipo_regla, :condicion_texto, :ventana_texto,
                     :accion_recomendada, 'BORRADOR')
            """),
            {"id": nuevo_id, **valores},
        )
        nueva = _obtener(connection, nuevo_id)
        registrar(connection, usuario, "regla", nuevo_id, "crear",
                  despues=nueva, id_regla=nuevo_id)
        return dict(nueva._mapping)


@router.put("/{id_regla}", response_model=ReglaOut)
def modificar_regla(
    id_regla: str, datos: ReglaUpdate, usuario: str = Depends(usuario_actual)
):
    with engine.begin() as connection:
        actual = _obtener(connection, id_regla, bloquear=True)
        valores = datos.model_dump()
        valores["codigo_regla"] = actual.codigo_regla
        _validar_unicos(
            connection, valores["codigo_regla"], datos.nombre, datos.sistema,
            id_regla,
        )
        connection.execute(
            text("""
                UPDATE dbo.regla
                SET codigo_regla = :codigo_regla,
                    nombre = :nombre,
                    descripcion = :descripcion,
                    sistema = :sistema,
                    categoria = :categoria,
                    tipo_regla = :tipo_regla,
                    condicion_texto = :condicion_texto,
                    ventana_texto = :ventana_texto,
                    accion_recomendada = :accion_recomendada
                WHERE id_regla = :id
            """),
            {"id": id_regla, **valores},
        )
        despues = _obtener(connection, id_regla)
        registrar(connection, usuario, "regla", id_regla, "modificar",
                  antes=actual, despues=despues, id_regla=id_regla)
        return dict(despues._mapping)


@router.post("/{id_regla}/activar", response_model=ReglaOut)
def activar_regla(id_regla: str, usuario: str = Depends(usuario_actual)):
    return _cambiar_estado(id_regla, {"BORRADOR"}, "ACTIVA", "activar", usuario)


@router.post("/{id_regla}/desactivar", response_model=ReglaOut)
def desactivar_regla(id_regla: str, usuario: str = Depends(usuario_actual)):
    return _cambiar_estado(
        id_regla, {"BORRADOR", "ACTIVA"}, "INACTIVA", "desactivar", usuario
    )


@router.post("/{id_regla}/reactivar", response_model=ReglaOut)
def reactivar_regla(id_regla: str, usuario: str = Depends(usuario_actual)):
    return _cambiar_estado(id_regla, {"INACTIVA"}, "BORRADOR", "reactivar", usuario)
