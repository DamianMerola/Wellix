import json

from fastapi import Request
from sqlalchemy import text

USUARIO_POR_DEFECTO = "anonimo"


def usuario_actual(request: Request) -> str:
    # Provisorio: se reemplaza por el usuario autenticado cuando se defina el login.
    usuario = (request.headers.get("X-Usuario") or "").strip()
    return usuario[:100] or USUARIO_POR_DEFECTO


def _a_json(fila):
    if fila is None:
        return None
    datos = dict(fila._mapping) if hasattr(fila, "_mapping") else dict(fila)
    return json.dumps(datos, default=str, ensure_ascii=False)


def registrar(connection, usuario, entidad, id_entidad, accion,
              antes=None, despues=None, id_regla=None):
    """Guarda el cambio en la misma transaccion que lo origina."""
    connection.execute(
        text("""
            INSERT INTO dbo.auditoria
                (usuario, entidad, id_entidad, id_regla, accion, antes, despues)
            VALUES
                (:usuario, :entidad, :id_entidad, :id_regla, :accion, :antes, :despues)
        """),
        {
            "usuario": usuario, "entidad": entidad, "id_entidad": str(id_entidad),
            "id_regla": id_regla, "accion": accion,
            "antes": _a_json(antes), "despues": _a_json(despues),
        },
    )
