-- Tabla tipada de telemetría BES, derivada de dbo.telemetria_pampa_bes (que no se modifica).
-- Origen: cada registro viene completo en la columna Pozo como "pozo;variable;valor;inicio;fin".
IF OBJECT_ID('dbo.telemetria_bes') IS NULL
CREATE TABLE dbo.telemetria_bes (
    pozo        varchar(30)  NOT NULL,
    variable    varchar(60)  NOT NULL,
    valor       float        NULL,
    valor_texto varchar(100) NULL,   -- solo si el valor no es numérico
    inicio      datetime2(3) NOT NULL,
    fin         datetime2(3) NULL
) WITH (DATA_COMPRESSION = PAGE);

-- Carga (una sola lectura del origen; inserción en heap con TABLOCK)
INSERT INTO dbo.telemetria_bes WITH (TABLOCK) (pozo, variable, valor, valor_texto, inicio, fin)
SELECT LTRIM(RTRIM(LEFT(r, a - 1))),
       LTRIM(RTRIM(SUBSTRING(r, a + 1, b - a - 1))),
       TRY_CAST(REPLACE(SUBSTRING(r, b + 1, c - b - 1), ',', '.') AS float),
       CASE WHEN TRY_CAST(REPLACE(SUBSTRING(r, b + 1, c - b - 1), ',', '.') AS float) IS NULL
            THEN LEFT(SUBSTRING(r, b + 1, c - b - 1), 100) END,
       TRY_CONVERT(datetime2(3), SUBSTRING(r, c + 1, d - c - 1), 121),
       TRY_CONVERT(datetime2(3), SUBSTRING(r, d + 1, 40), 121)
FROM dbo.telemetria_pampa_bes
CROSS APPLY (SELECT Pozo AS r) x
CROSS APPLY (SELECT CHARINDEX(';', r) AS a) p1
CROSS APPLY (SELECT CHARINDEX(';', r, a + 1) AS b) p2
CROSS APPLY (SELECT CHARINDEX(';', r, b + 1) AS c) p3
CROSS APPLY (SELECT CHARINDEX(';', r, c + 1) AS d) p4
WHERE a > 1 AND b > a AND c > b AND d > c
  AND TRY_CONVERT(datetime2(3), SUBSTRING(r, c + 1, d - c - 1), 121) IS NOT NULL;

-- Índice de acceso del motor
CREATE CLUSTERED INDEX CIX_telemetria_bes ON dbo.telemetria_bes (pozo, variable, inicio)
WITH (DATA_COMPRESSION = PAGE, ONLINE = ON, RESUMABLE = ON, MAXDOP = 2);
