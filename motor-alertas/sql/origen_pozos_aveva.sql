-- Maestro de pozos para el motor: pozos con tags en AVEVA Historian (ultimos 2 dias)
-- enriquecidos con oro.activo.pozo.
-- Columnas requeridas: id_pozo, sistema, nombre. Opcional: tag (prefijo del tag
-- AVEVA, p.ej. DAHIS02.PZ_A_106) usado para filtrar la telemetria.
-- El resto de las columnas se guardan como atributos del pozo (lat/lon -> mapa).
--
-- sistema: se toma del registro vigente del maestro SGO (oro.activo.pozo).
-- BM/BME se normalizan a AIB en el motor. No se usa el historial de sistemas:
-- la clasificacion actual se aplica a toda la ventana evaluada.
WITH tags AS (
  SELECT DISTINCT substring_index(Name, '.', 2) AS tag
  FROM avevahistorian.`ca829cbc-2953-4689-930f-ccbcbad1dff1_afac1626-1225-4f92-b469-ea`.diadema_pozo_productor
  WHERE Timestamp >= current_timestamp() - INTERVAL 2 DAYS
),
t AS (
  SELECT tag,
         upper(regexp_extract(tag, '(?i)\\.PZ_(.+)_([0-9]+[A-Z]?)$', 1)) AS pre,
         upper(regexp_extract(tag, '(?i)\\.PZ_(.+)_([0-9]+[A-Z]?)$', 2)) AS num
  FROM tags
),
m AS (
  SELECT t.tag, t.pre, t.num, p.*,
         row_number() OVER (PARTITION BY t.tag ORDER BY p.fecha_vigencia_desde DESC NULLS LAST) AS rn
  FROM t
  LEFT JOIN oro.activo.pozo p
    ON upper(p.txt_pozo_nombre) IN (concat(t.pre, '-', t.num),
                                    concat(t.pre, '-', regexp_replace(t.num, '^0+', '')))
  WHERE t.pre <> ''
),
-- Control marcado como ultimo por pozo; los netos faltantes se conservan como NULL.
controles AS (
  SELECT c.cod_pozo,
         CAST(c.num_control_petroleoagua_bruto_m3d AS DOUBLE) AS bruta_petroleo,
         CAST(c.num_control_petroleoagua_neto_m3d AS DOUBLE) AS neta_petroleo,
         c.fecha AS fecha_control,
         row_number() OVER (
           PARTITION BY c.cod_pozo
           ORDER BY c.fecha DESC, c.cod_control_produccion_pozo DESC
         ) AS rn
  FROM oro.produccion_oilgas.control_produccion_pozo c
  INNER JOIN (
    SELECT DISTINCT cod_pozo
    FROM m
    WHERE cod_pozo IS NOT NULL
  ) pozos ON pozos.cod_pozo = c.cod_pozo
  WHERE c.ind_ultimo_control = true
)
SELECT
  coalesce(m.txt_pozo_nombre, concat(m.pre, '-', m.num))  AS id_pozo,
  coalesce(nullif(upper(trim(m.txt_sistema_extracccion_codigo)), ''), 'SIN_CLASIFICAR') AS sistema,
  coalesce(m.txt_pozo_nombre, concat(m.pre, '-', m.num))  AS nombre,
  m.tag,
  m.txt_sistema_extracccion_codigo                        AS sistema_maestro,
  CAST(m.cod_pozo AS STRING)                              AS cod_pozo,
  m.txt_pozo_identificador_unico                          AS uwi,
  m.txt_area_abreviatura                                  AS area,
  m.txt_zona_nombre                                       AS zona,
  m.txt_localizacion_yacimiento_nombre                   AS yacimiento,
  m.txt_localizacion_cateo_nombre                        AS cateo,
  m.txt_bateria_nombre                                    AS bateria,
  m.txt_estado_nombre                                     AS estado,
  CAST(m.num_coordenadas_geograficas_latitud AS DOUBLE)  AS lat,
  CAST(m.num_coordenadas_geograficas_longitud AS DOUBLE) AS lon,
  controles.bruta_petroleo                             AS bruta_petroleo,
  controles.neta_petroleo                                  AS neta_petroleo,
  controles.fecha_control                                  AS fecha_control
FROM m
LEFT JOIN controles
  ON controles.cod_pozo = m.cod_pozo AND controles.rn = 1
WHERE m.rn = 1
