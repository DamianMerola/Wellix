-- Tablas Delta del motor de reglas Wellix.
-- Las variables ${catalogo} y ${esquema} se reemplazan al ejecutar `wellix init-db`.

CREATE SCHEMA IF NOT EXISTS ${catalogo}.${esquema};

CREATE TABLE IF NOT EXISTS ${catalogo}.${esquema}.variable (
  id_variable STRING NOT NULL,
  sistema STRING,
  nombre_variable STRING,
  unidad STRING,
  prioridad INT,
  valor_maximo DOUBLE,
  valor_minimo DOUBLE,
  tipo_dato STRING,
  fuente STRING,
  disponible BOOLEAN,
  frecuencia STRING,
  agrupacion STRING,
  detalle STRING,
  disponibilidad STRING
) USING DELTA;

CREATE TABLE IF NOT EXISTS ${catalogo}.${esquema}.regla (
  id_regla STRING NOT NULL,
  codigo_regla STRING,
  nombre STRING,
  descripcion STRING,
  sistema STRING,
  categoria STRING,
  tipo_regla STRING,
  condicion_texto STRING,
  ventana_texto STRING,
  accion_recomendada STRING,
  estado STRING,
  id_version_regla STRING
) USING DELTA;

CREATE TABLE IF NOT EXISTS ${catalogo}.${esquema}.condicion_regla (
  id_cond INT NOT NULL,
  id_regla STRING NOT NULL,
  orden INT,
  id_variable STRING,
  nombre_variable STRING,
  tipo_condicion STRING,
  direccion STRING,
  operador STRING,
  ventana_min DOUBLE,
  tipo_ventana STRING,
  operador_logico STRING,
  valor_umbral DOUBLE,
  pct_cambio DOUBLE,
  pct_setpoint DOUBLE,
  pct_tolerancia DOUBLE,
  id_variable_setpoint STRING,
  ventana_referencia_min DOUBLE,
  ventana_texto STRING
) USING DELTA;

CREATE TABLE IF NOT EXISTS ${catalogo}.${esquema}.accion_regla (
  id_accion STRING NOT NULL,
  id_regla STRING NOT NULL,
  tipo_accion STRING,
  severidad STRING,
  canal_notificacion STRING,
  destinatario STRING
) USING DELTA;

CREATE TABLE IF NOT EXISTS ${catalogo}.${esquema}.ejecucion_batch (
  id_ejecucion_batch STRING NOT NULL,
  fecha_inicio TIMESTAMP,
  fecha_fin TIMESTAMP,
  estado STRING,
  total_reglas INT,
  total_pozos INT,
  alertas_generadas INT,
  ref_snapshot_reglas STRING,
  ventana_datos_desde TIMESTAMP,
  ventana_datos_hasta TIMESTAMP,
  ejecutado_por STRING,
  log_errores STRING
) USING DELTA;

CREATE TABLE IF NOT EXISTS ${catalogo}.${esquema}.alerta_generada (
  id_alerta STRING NOT NULL,
  id_regla STRING NOT NULL,
  id_version_regla STRING,
  id_ejecucion_batch STRING,
  id_pozo STRING NOT NULL,
  id_variable STRING,
  severidad STRING,
  condiciones_disparadas STRING,
  fecha_generacion TIMESTAMP,
  fecha_inicio_evento TIMESTAMP,
  fecha_fin_evento TIMESTAMP,
  estado STRING,
  reconocida_por STRING,
  fecha_reconocimiento TIMESTAMP,
  fecha_resolucion TIMESTAMP,
  notas_resolucion STRING
) USING DELTA;

-- Snapshot inmutable del catalogo usado en cada batch (ref_snapshot_reglas).
CREATE TABLE IF NOT EXISTS ${catalogo}.${esquema}.regla_snapshot (
  ref_snapshot STRING NOT NULL,
  fecha TIMESTAMP,
  contenido STRING
) USING DELTA;

-- Fuentes externas esperadas (referencia; normalmente ya existen y se configuran
-- en .env con WELLIX_TABLA_TELEMETRIA / WELLIX_TABLA_POZOS y el mapeo de columnas):
--   telemetria (id_pozo STRING, timestamp TIMESTAMP, id_variable STRING, valor DOUBLE)
--   pozo       (id_pozo STRING, sistema STRING, nombre STRING, ...)
