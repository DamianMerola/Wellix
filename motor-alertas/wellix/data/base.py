"""Interfaz de acceso a datos del motor."""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Iterable, Optional

import pandas as pd

from ..models import AlertaGenerada, EjecucionBatch, Pozo, Regla, Variable

COLUMNAS_TELEMETRIA = ["id_pozo", "timestamp", "id_variable", "valor"]
ESTADOS_ALERTA = {"ACTIVA", "RECONOCIDA", "RESUELTA", "FALSO_POSITIVO"}


class Repositorio(ABC):
    # --- origen
    @abstractmethod
    def obtener_pozos(self) -> list[Pozo]: ...

    @abstractmethod
    def leer_telemetria(
        self, ids_pozos: Iterable[str], desde: datetime, hasta: datetime, variables: Optional[Iterable[str]] = None
    ) -> pd.DataFrame:
        """Devuelve formato largo con COLUMNAS_TELEMETRIA."""

    # --- catalogo
    @abstractmethod
    def guardar_catalogo(self, variables: dict[str, Variable], reglas: dict[str, Regla]) -> None: ...

    @abstractmethod
    def cargar_catalogo(self) -> tuple[dict[str, Variable], dict[str, Regla]]: ...

    # --- resultados
    @abstractmethod
    def guardar_batch(self, batch: EjecucionBatch) -> None: ...

    @abstractmethod
    def guardar_alertas(self, alertas: list[AlertaGenerada]) -> int:
        """Upsert por id_alerta: nuevas se insertan; existentes solo actualizan fecha_fin_evento."""

    @abstractmethod
    def claves_alertas_activas(self) -> dict[tuple[str, str, str], set[str]]:
        """(id_pozo, id_regla, id_variable or '') -> ids de alertas en estado ACTIVA/RECONOCIDA."""

    @abstractmethod
    def listar_alertas(self, filtros: dict[str, Any], limite: int = 500) -> list[dict[str, Any]]: ...

    @abstractmethod
    def obtener_alerta(self, id_alerta: str) -> Optional[dict[str, Any]]: ...

    @abstractmethod
    def actualizar_estado_alerta(
        self, id_alerta: str, estado: str, usuario: Optional[str], notas: Optional[str]
    ) -> bool: ...

    @abstractmethod
    def listar_batches(self, limite: int = 50) -> list[dict[str, Any]]: ...

    def inicializar(self) -> None:
        """Crea estructuras (tablas) si corresponde."""

    def guardar_snapshot(self, ref: str, contenido: dict) -> None:
        """Persiste el catalogo efectivo usado por un batch (trazabilidad)."""


def normalizar_telemetria(df: pd.DataFrame) -> pd.DataFrame:
    if df is None or df.empty:
        return pd.DataFrame(columns=COLUMNAS_TELEMETRIA)
    df = df[COLUMNAS_TELEMETRIA].copy()
    df["id_pozo"] = df["id_pozo"].astype(str)
    df["id_variable"] = df["id_variable"].astype(str)
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    df["valor"] = pd.to_numeric(df["valor"], errors="coerce")
    return df
