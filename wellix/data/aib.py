"""Consultas de inventario y dinamometria AIB en Databricks."""
from __future__ import annotations

import pandas as pd

from ..config import Settings
from .databricks import RepositorioDatabricks


POZOS_AIB_SQL = """
WITH pozos_aib AS (
    SELECT
        cod_pozo,
        txt_pozo_nombre,
        txt_pozo_identificador_unico,
        txt_bateria_nombre,
        txt_zona_nombre,
        txt_localizacion_yacimiento_nombre,
        txt_estado_nombre,
        txt_sistema_extracccion_modelo_bomba
    FROM oro.activo.pozo
    WHERE txt_sistema_extracccion_codigo = 'BME'
),
ultimas_mediciones AS (
    SELECT
        cod_pozo,
        cod_dinamometria,
        fecha,
        txt_modelo_aib,
        num_carrera_in,
        num_velocidad_gpm,
        num_caudal_medido_m3d,
        num_carga_maxima_lbs,
        num_carga_minima_lbs,
        num_porcentaje_torque,
        num_porcentaje_torque_b_um,
        num_carrera_bruta_in
    FROM oro.produccion_oilgas.dinamometro
    QUALIFY ROW_NUMBER() OVER (
        PARTITION BY cod_pozo
        ORDER BY fecha DESC NULLS LAST, cod_dinamometria DESC
    ) = 1
)
SELECT
    p.cod_pozo AS id_pozo,
    p.txt_pozo_nombre AS pozo,
    p.txt_pozo_identificador_unico AS identificador,
    p.txt_bateria_nombre AS bateria,
    p.txt_zona_nombre AS zona,
    p.txt_localizacion_yacimiento_nombre AS yacimiento,
    p.txt_estado_nombre AS estado,
    p.txt_sistema_extracccion_modelo_bomba AS modelo_bomba,
    u.fecha AS fecha_medicion,
    u.txt_modelo_aib AS modelo_aib,
    u.num_carrera_in AS carrera_pulg,
    u.num_velocidad_gpm AS velocidad_gpm,
    u.num_caudal_medido_m3d AS caudal_m3_d,
    u.num_carga_maxima_lbs AS carga_maxima_lbs,
    u.num_carga_minima_lbs AS carga_minima_lbs,
    u.num_porcentaje_torque AS torque_pct,
    u.num_porcentaje_torque_b_um AS torque_b_um_pct,
    u.num_carrera_bruta_in AS carrera_bruta_pulg
FROM pozos_aib p
LEFT JOIN ultimas_mediciones u ON p.cod_pozo = u.cod_pozo
ORDER BY u.fecha DESC NULLS LAST, p.txt_bateria_nombre, p.txt_pozo_nombre
"""

MEDICIONES_AIB_SQL = """
SELECT
    d.cod_dinamometria AS id_medicion,
    d.fecha,
    d.txt_observaciones AS observaciones,
    d.txt_modelo_aib AS modelo_aib,
    d.num_carrera_in AS carrera_pulg,
    d.num_velocidad_gpm AS velocidad_gpm,
    d.num_caudal_medido_m3d AS caudal_m3_d,
    d.num_carga_maxima_lbs AS carga_maxima_lbs,
    d.num_carga_minima_lbs AS carga_minima_lbs,
    d.num_porcentaje_torque AS torque_pct,
    d.num_porcentaje_torque_b_um AS torque_b_um_pct,
    d.num_carrera_bruta_in AS carrera_bruta_pulg
FROM oro.produccion_oilgas.dinamometro d
INNER JOIN oro.activo.pozo p ON p.cod_pozo = d.cod_pozo
WHERE p.txt_sistema_extracccion_codigo = 'BME'
  AND d.cod_pozo = :cod_pozo
ORDER BY d.fecha DESC NULLS LAST, d.cod_dinamometria DESC
LIMIT {limite}
"""


class RepositorioAIB(RepositorioDatabricks):
    def __init__(self, settings: Settings):
        super().__init__(settings)

    def listar_pozos(self) -> pd.DataFrame:
        return self._query_df(POZOS_AIB_SQL)

    def listar_mediciones(self, cod_pozo: int, limite: int = 30) -> pd.DataFrame:
        if not 1 <= int(limite) <= 200:
            raise ValueError("El límite de mediciones debe estar entre 1 y 200.")
        sql_txt = MEDICIONES_AIB_SQL.format(limite=int(limite))
        return self._query_df(sql_txt, {"cod_pozo": int(cod_pozo)})
