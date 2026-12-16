-- DESTRUCTIVO: elimina las tablas Wellix (modelo anterior con claves INT IDENTITY)
-- para recrearlas con sql/ddl_sqlserver.sql. Usar solo sobre bases sin datos a conservar.
-- Orden respetando FKs. ${esquema} = dbo por defecto.
DROP TABLE IF EXISTS ${esquema}.accion_tomada;
DROP TABLE IF EXISTS ${esquema}.alerta_generada;
DROP TABLE IF EXISTS ${esquema}.condicion_regla;
DROP TABLE IF EXISTS ${esquema}.accion_regla;
DROP TABLE IF EXISTS ${esquema}.ejecucion_batch;
DROP TABLE IF EXISTS ${esquema}.regla;
DROP TABLE IF EXISTS ${esquema}.variable;
DROP TABLE IF EXISTS ${esquema}.regla_snapshot;
