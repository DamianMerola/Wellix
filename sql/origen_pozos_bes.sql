-- Atributos del maestro (oro.activo.pozo) para los pozos con telemetria BES (Azure SQL).
-- {nombres}: parametros con los nombres de pozo de dbo.telemetria_bes (p. ej. PC-1002).
-- Mismas columnas de atributos que sql/origen_pozos_aveva.sql.
WITH m AS (
  SELECT p.*, row_number() OVER (PARTITION BY upper(p.txt_pozo_nombre)
                                 ORDER BY p.fecha_vigencia_desde DESC NULLS LAST) AS rn
  FROM oro.activo.pozo p
  WHERE upper(p.txt_pozo_nombre) IN ({nombres})
)
SELECT
  upper(txt_pozo_nombre)                                   AS clave,
  txt_pozo_nombre                                          AS nombre,
  txt_sistema_extracccion_codigo                           AS sistema_maestro,
  CAST(cod_pozo AS STRING)                                 AS cod_pozo,
  txt_pozo_identificador_unico                             AS uwi,
  txt_area_abreviatura                                     AS area,
  txt_zona_nombre                                          AS zona,
  txt_localizacion_yacimiento_nombre                       AS yacimiento,
  txt_bateria_nombre                                       AS bateria,
  txt_estado_nombre                                        AS estado,
  CAST(num_coordenadas_geograficas_latitud AS DOUBLE)      AS lat,
  CAST(num_coordenadas_geograficas_longitud AS DOUBLE)     AS lon
FROM m
WHERE rn = 1
