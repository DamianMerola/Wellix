-- Auditoria de cambios del ABM. Ejecutar una vez en la base (Wellix_dv y luego en cada ambiente).
IF OBJECT_ID('dbo.auditoria', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.auditoria (
        id_auditoria BIGINT IDENTITY(1,1) NOT NULL CONSTRAINT PK_auditoria PRIMARY KEY,
        fecha        DATETIME2(0)  NOT NULL CONSTRAINT DF_auditoria_fecha DEFAULT SYSDATETIME(),
        usuario      NVARCHAR(100) NOT NULL,
        entidad      NVARCHAR(30)  NOT NULL, -- variable, regla, condicion, accion
        id_entidad   NVARCHAR(50)  NOT NULL,
        id_regla     NVARCHAR(20)  NULL,     -- regla a la que pertenece (regla/condicion/accion)
        accion       NVARCHAR(30)  NOT NULL, -- crear, modificar, activar, desactivar, reactivar
        antes        NVARCHAR(MAX) NULL,     -- JSON del registro antes del cambio
        despues      NVARCHAR(MAX) NULL      -- JSON del registro despues del cambio
    );
    CREATE INDEX IX_auditoria_entidad ON dbo.auditoria (entidad, id_entidad, fecha);
    CREATE INDEX IX_auditoria_regla ON dbo.auditoria (id_regla, fecha);
END
