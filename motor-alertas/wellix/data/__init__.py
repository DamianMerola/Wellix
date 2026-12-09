from ..config import Settings
from .base import Repositorio


def crear_repositorio(settings: Settings) -> Repositorio:
    if settings.backend == "local":
        from .local import RepositorioLocal
        return RepositorioLocal(settings)
    if settings.backend == "sqlserver":
        from .sqlserver import RepositorioSqlServer
        return RepositorioSqlServer(settings)
    if settings.backend == "hibrido":
        from .hibrido import RepositorioHibrido
        return RepositorioHibrido(settings)
    from .databricks import RepositorioDatabricks
    return RepositorioDatabricks(settings)


__all__ = ["Repositorio", "crear_repositorio"]
