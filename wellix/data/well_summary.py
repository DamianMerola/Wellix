"""Resumen operativo de un pozo desde las tablas productivas de Databricks."""
from __future__ import annotations

import pandas as pd

from ..config import Settings
from .databricks import RepositorioDatabricks
from .serializacion import serializar


POZO_ACTUAL_SQL = """
SELECT
    CAST(cod_pozo AS BIGINT) AS cod_pozo,
    txt_pozo_nombre AS nombre,
    txt_pozo_identificador_unico AS uwi,
    txt_estado_nombre AS estado,
    txt_motivo_estado_nombre AS motivo_estado,
    txt_sistema_extracccion_codigo AS sistema,
    txt_sistema_extracccion_modelo_bomba AS modelo_bomba,
    txt_area_abreviatura AS area,
    txt_zona_nombre AS zona,
    txt_localizacion_yacimiento_nombre AS yacimiento,
    txt_bateria_nombre AS bateria
FROM oro.activo.pozo
WHERE upper(trim(txt_pozo_nombre)) = upper(trim(:nombre))
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY cod_pozo
    ORDER BY fecha_vigencia_desde DESC NULLS LAST
) = 1
ORDER BY cod_pozo DESC
LIMIT 1
"""

CONTROLES_RECIENTES_SQL = """
SELECT
    cod_control_produccion_pozo AS id_control,
    fecha AS fecha_control,
    CAST(num_control_petroleoagua_neto_m3d AS DOUBLE) AS neta_m3_d,
    CAST(num_control_petroleoagua_bruto_m3d AS DOUBLE) AS bruta_m3_d
FROM oro.produccion_oilgas.control_produccion_pozo
WHERE cod_pozo = :cod_pozo
  AND fecha IS NOT NULL
ORDER BY fecha DESC NULLS LAST, cod_control_produccion_pozo DESC
LIMIT 5
"""

OPERACIONES_RECIENTES_SQL = """
SELECT
    cod_operacion_pozo AS id_operacion,
    fecha_inicio,
    fecha_fin,
    txt_operacion_pozo_tipo_nombre AS tipo,
    txt_operacion_pozo_evento_nombre AS evento,
    txt_objetivo_operacion_nombre AS objetivo,
    txt_motivo_nombre AS motivo,
    cod_estado AS estado,
    txt_observaciones AS observaciones
FROM oro.ingenieria_operacion_pozo.operacion_pozo
WHERE cod_pozo = :cod_pozo
  AND fecha_inicio IS NOT NULL
ORDER BY fecha_inicio DESC NULLS LAST, cod_operacion_pozo DESC
LIMIT 5
"""


class RepositorioDatosPozo(RepositorioDatabricks):
    def __init__(self, settings: Settings):
        super().__init__(settings)

    @staticmethod
    def _filas(frame: pd.DataFrame) -> list[dict]:
        if frame.empty:
            return []
        frame = frame.astype(object).where(pd.notna(frame), None)
        return serializar(frame.to_dict(orient="records"))

    def resumen_pozo(self, nombre_pozo: str) -> dict | None:
        nombre = str(nombre_pozo or "").strip()
        if not nombre:
            raise ValueError("El nombre del pozo es obligatorio.")

        pozos = self._query_df(POZO_ACTUAL_SQL, {"nombre": nombre})
        if pozos.empty:
            return None

        pozo = self._filas(pozos)[0]
        cod_pozo = int(pozo["cod_pozo"])
        parametros = {"cod_pozo": cod_pozo}
        controles = self._filas(self._query_df(CONTROLES_RECIENTES_SQL, parametros))
        operaciones = self._filas(self._query_df(OPERACIONES_RECIENTES_SQL, parametros))
        return {
            "pozo": pozo,
            "controles": controles,
            "operaciones_recientes": operaciones,
        }
