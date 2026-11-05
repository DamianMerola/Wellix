-- Agrega la baja logica a dbo.variable (idempotente).
IF COL_LENGTH('dbo.variable', 'activo') IS NULL
    ALTER TABLE dbo.variable
        ADD activo BIT NOT NULL
        CONSTRAINT DF_variable_activo DEFAULT 1;
