-- Baja logica para condiciones y acciones de regla (idempotente).
IF COL_LENGTH('dbo.condicion_regla', 'activo') IS NULL
    ALTER TABLE dbo.condicion_regla
        ADD activo BIT NOT NULL
        CONSTRAINT DF_condicion_regla_activo DEFAULT 1;

IF COL_LENGTH('dbo.accion_regla', 'activo') IS NULL
    ALTER TABLE dbo.accion_regla
        ADD activo BIT NOT NULL
        CONSTRAINT DF_accion_regla_activo DEFAULT 1;
