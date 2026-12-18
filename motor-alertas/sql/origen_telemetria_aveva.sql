-- Telemetria AVEVA Historian (formato largo, 1 muestra/min) agregada a la grilla del motor.
-- Placeholders que completa Wellix:
--   {tags}      lista de parametros con el prefijo de tag de cada pozo (columna tag del maestro)
--   {paso_seg}  paso de la grilla en segundos (evaluacion.frecuencia_grilla)
--   :desde / :hasta  ventana de datos (incluye el lookback)
-- Columnas de salida: tag (o id_pozo), timestamp, id_variable, valor.
--
-- Calidad (estandar OPC, bits 7-6): solo Quality >= 192 (Good) es valida. El resto
-- (24 = Bad/falla de comunicacion, 0, NULL, 64-191 = Uncertain, etc.) queda como
-- valor NULL -> R03 detecta falta de datos validos.
-- El timestamp es el fin del intervalo (t - paso, t], igual que la grilla del motor.
-- PCP: paso = 1 h (las variables del catalogo son promedios horarios).
-- MARCHA (auxiliar): fraccion de muestras validas del intervalo con la bomba girando
-- (Frecuencia > 0.5 Hz). Un promedio horario con una parada parcial mezcla marcha y
-- parada; el motor suprime esas horas (evaluacion.pozo_parado.marcha_minima).
WITH base AS (
SELECT
  substring_index(Name, '.', 2) AS tag,
  timestamp_seconds(CAST(ceil(unix_seconds(Timestamp) / {paso_seg}.0) * {paso_seg} AS BIGINT)) AS timestamp,
  CASE lower(substring_index(Name, '.', -1))
    WHEN 'frecuencia'      THEN 'V01'
    WHEN 'torque'          THEN 'V02'
    WHEN 'corriente'       THEN 'V03'
    WHEN 'torq_lim_actual' THEN 'V13'
    WHEN 'corr_lim_actual' THEN 'V14'
    WHEN 'rpm'             THEN 'RPM'
    ELSE substring_index(Name, '.', -1)
  END AS id_variable,
  CASE WHEN Quality >= 192 THEN Value END AS valor,
  Quality AS calidad
FROM avevahistorian.`ca829cbc-2953-4689-930f-ccbcbad1dff1_afac1626-1225-4f92-b469-ea`.diadema_pozo_productor
WHERE Timestamp > :desde AND Timestamp <= :hasta
  AND substring_index(Name, '.', 2) IN ({tags})
)
SELECT tag, timestamp, id_variable, avg(valor) AS valor
FROM base GROUP BY 1, 2, 3
UNION ALL
SELECT tag, timestamp, 'MARCHA' AS id_variable, avg(CASE WHEN valor > 0.5 THEN 1.0 ELSE 0.0 END) AS valor
FROM base WHERE id_variable = 'V01' AND valor IS NOT NULL GROUP BY 1, 2
UNION ALL
-- CALIDAD (auxiliar): codigo OPC mas frecuente entre las muestras no validas del intervalo
-- (-1 = calidad nula). Lo usa R03 para informar el motivo (p.ej. 24 = falla de comunicacion).
SELECT tag, timestamp, 'CALIDAD' AS id_variable, CAST(mode(coalesce(calidad, -1)) AS DOUBLE) AS valor
FROM base WHERE valor IS NULL GROUP BY 1, 2
