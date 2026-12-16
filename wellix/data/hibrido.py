"""Backend hibrido: origen (pozos + telemetria) en Databricks, resultados en local."""
from __future__ import annotations

from ..config import Settings
from .databricks import RepositorioDatabricks
from .local import RepositorioLocal


class RepositorioHibrido(RepositorioLocal):
    def __init__(self, settings: Settings):
        super().__init__(settings)
        self.origen = RepositorioDatabricks(settings)

    def obtener_pozos(self):
        return self.origen.obtener_pozos()

    def leer_telemetria(self, ids_pozos, desde, hasta, variables=None):
        return self.origen.leer_telemetria(ids_pozos, desde, hasta, variables)
