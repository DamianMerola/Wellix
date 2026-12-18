-- Tablas del motor de reglas Wellix en Azure SQL Server (idempotente).
-- ${esquema} se reemplaza al ejecutar `wellix init-db` (por defecto dbo).
-- Bloques separados por GO. Fechas en hora local de planta (naive), igual que el motor.

IF OBJECT_ID('${esquema}.variable', 'U') IS NULL
CREATE TABLE ${esquema}.variable (
  id_variable      NVARCHAR(50)   NOT NULL CONSTRAINT PK_variable PRIMARY KEY,
  sistema          NVARCHAR(100)  NULL,
  nombre_variable  NVARCHAR(200)  NULL,
  unidad           NVARCHAR(50)   NULL,
  prioridad        INT            NULL,
  valor_maximo     FLOAT          NULL,
  valor_minimo     FLOAT          NULL,
  tipo_dato        NVARCHAR(50)   NULL,
  fuente           NVARCHAR(200)  NULL,
  disponible       BIT            NULL,
  frecuencia       NVARCHAR(100)  NULL,
  agrupacion       NVARCHAR(100)  NULL,
  detalle          NVARCHAR(MAX)  NULL,
  disponibilidad   NVARCHAR(MAX)  NULL   -- JSON {sistema: disponible}
);
GO

IF OBJECT_ID('${esquema}.regla', 'U') IS NULL
CREATE TABLE ${esquema}.regla (
  id_regla           NVARCHAR(50)   NOT NULL CONSTRAINT PK_regla PRIMARY KEY,
  codigo_regla       NVARCHAR(50)   NULL,
  nombre             NVARCHAR(400)  NULL,
  descripcion        NVARCHAR(MAX)  NULL,
  sistema            NVARCHAR(100)  NULL,
  categoria          NVARCHAR(100)  NULL,
  tipo_regla         NVARCHAR(100)  NULL,
  condicion_texto    NVARCHAR(MAX)  NULL,
  ventana_texto      NVARCHAR(400)  NULL,
  accion_recomendada NVARCHAR(MAX)  NULL,
  estado             NVARCHAR(50)   NULL,
  id_version_regla   NVARCHAR(64)   NULL
);
GO

IF OBJECT_ID('${esquema}.condicion_regla', 'U') IS NULL
CREATE TABLE ${esquema}.condicion_regla (
  id_cond                INT            NOT NULL,
  id_regla               NVARCHAR(50)   NOT NULL,
  orden                  INT            NULL,
  id_variable            NVARCHAR(50)   NULL,
  nombre_variable        NVARCHAR(200)  NULL,
  tipo_condicion         NVARCHAR(50)   NULL,
  direccion              NVARCHAR(30)   NULL,
  operador               NVARCHAR(20)   NULL,
  ventana_min            FLOAT          NULL,
  tipo_ventana           NVARCHAR(50)   NULL,
  operador_logico        NVARCHAR(20)   NULL,
  valor_umbral           FLOAT          NULL,
  pct_cambio             FLOAT          NULL,
  pct_setpoint           FLOAT          NULL,
  pct_tolerancia         FLOAT          NULL,
  id_variable_setpoint   NVARCHAR(50)   NULL,
  ventana_referencia_min FLOAT          NULL,
  ventana_texto          NVARCHAR(400)  NULL,
  CONSTRAINT PK_condicion_regla PRIMARY KEY (id_regla, id_cond),
  CONSTRAINT FK_condicion_regla_regla FOREIGN KEY (id_regla) REFERENCES ${esquema}.regla (id_regla)
);
GO

IF OBJECT_ID('${esquema}.accion_regla', 'U') IS NULL
CREATE TABLE ${esquema}.accion_regla (
  id_accion          NVARCHAR(50)   NOT NULL CONSTRAINT PK_accion_regla PRIMARY KEY,
  id_regla           NVARCHAR(50)   NOT NULL,
  tipo_accion        NVARCHAR(100)  NULL,
  severidad          NVARCHAR(50)   NULL,
  canal_notificacion NVARCHAR(100)  NULL,
  destinatario       NVARCHAR(MAX)  NULL,
  CONSTRAINT FK_accion_regla_regla FOREIGN KEY (id_regla) REFERENCES ${esquema}.regla (id_regla)
);
GO

IF OBJECT_ID('${esquema}.ejecucion_batch', 'U') IS NULL
CREATE TABLE ${esquema}.ejecucion_batch (
  id_ejecucion_batch  NVARCHAR(50)   NOT NULL CONSTRAINT PK_ejecucion_batch PRIMARY KEY,
  fecha_inicio        DATETIME2(3)   NULL,
  fecha_fin           DATETIME2(3)   NULL,
  estado              NVARCHAR(50)   NULL,
  total_reglas        INT            NULL,
  total_pozos         INT            NULL,
  alertas_generadas   INT            NULL,
  ref_snapshot_reglas NVARCHAR(64)   NULL,
  ventana_datos_desde DATETIME2(3)   NULL,
  ventana_datos_hasta DATETIME2(3)   NULL,
  ejecutado_por       NVARCHAR(150)  NULL,
  log_errores         NVARCHAR(MAX)  NULL
);
GO

IF OBJECT_ID('${esquema}.alerta_generada', 'U') IS NULL
CREATE TABLE ${esquema}.alerta_generada (
  id_alerta              NVARCHAR(32)   NOT NULL CONSTRAINT PK_alerta_generada PRIMARY KEY,
  id_regla               NVARCHAR(50)   NOT NULL,
  id_version_regla       NVARCHAR(64)   NULL,
  id_ejecucion_batch     NVARCHAR(50)   NULL,
  id_pozo                NVARCHAR(100)  NOT NULL,
  id_variable            NVARCHAR(50)   NULL,
  severidad              NVARCHAR(50)   NULL,
  condiciones_disparadas NVARCHAR(MAX)  NULL,   -- JSON
  fecha_generacion       DATETIME2(3)   NULL,
  fecha_inicio_evento    DATETIME2(3)   NULL,
  fecha_fin_evento       DATETIME2(3)   NULL,
  estado                 NVARCHAR(30)   NOT NULL,
  reconocida_por         NVARCHAR(150)  NULL,
  fecha_reconocimiento   DATETIME2(3)   NULL,
  fecha_resolucion       DATETIME2(3)   NULL,
  notas_resolucion       NVARCHAR(MAX)  NULL,
  CONSTRAINT FK_alerta_regla FOREIGN KEY (id_regla) REFERENCES ${esquema}.regla (id_regla),
  CONSTRAINT FK_alerta_ejecucion_batch FOREIGN KEY (id_ejecucion_batch) REFERENCES ${esquema}.ejecucion_batch (id_ejecucion_batch),
  CONSTRAINT CK_alerta_estado CHECK (estado IN ('ACTIVA', 'RECONOCIDA', 'RESUELTA', 'FALSO_POSITIVO'))
);
GO

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = 'IX_alerta_estado_pozo_regla')
CREATE INDEX IX_alerta_estado_pozo_regla ON ${esquema}.alerta_generada (estado, id_pozo, id_regla) INCLUDE (id_variable);
GO

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = 'IX_alerta_inicio_evento')
CREATE INDEX IX_alerta_inicio_evento ON ${esquema}.alerta_generada (fecha_inicio_evento DESC);
GO

-- Snapshot inmutable del catalogo usado en cada batch (ejecucion_batch.ref_snapshot_reglas).
IF OBJECT_ID('${esquema}.regla_snapshot', 'U') IS NULL
CREATE TABLE ${esquema}.regla_snapshot (
  ref_snapshot NVARCHAR(64)  NOT NULL CONSTRAINT PK_regla_snapshot PRIMARY KEY,
  fecha        DATETIME2(3)  NULL,
  contenido    NVARCHAR(MAX) NULL   -- JSON
);
GO

-- Acciones ejecutadas por los operadores sobre una alerta (no la usa el motor).
IF OBJECT_ID('${esquema}.accion_tomada', 'U') IS NULL
CREATE TABLE ${esquema}.accion_tomada (
  id_accion_tomada INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_accion_tomada PRIMARY KEY,
  id_alerta        NVARCHAR(32)   NOT NULL,
  id_accion_regla  NVARCHAR(50)   NULL,
  tipo_accion      NVARCHAR(100)  NOT NULL,
  descripcion      NVARCHAR(MAX)  NULL,
  ejecutada_por    NVARCHAR(150)  NULL,
  fecha_ejecucion  DATETIME2(3)   NULL,
  resultado        NVARCHAR(MAX)  NULL,
  notas            NVARCHAR(MAX)  NULL,
  CONSTRAINT FK_accion_tomada_alerta FOREIGN KEY (id_alerta) REFERENCES ${esquema}.alerta_generada (id_alerta),
  CONSTRAINT FK_accion_tomada_accion_regla FOREIGN KEY (id_accion_regla) REFERENCES ${esquema}.accion_regla (id_accion)
);
GO
