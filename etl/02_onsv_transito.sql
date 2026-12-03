/* =====================================================================
   02_onsv_transito.sql
   Agrega el open data del Observatorio Nacional de Seguridad Vial (ONSV)
   al data mart DMSinadef y crea las vistas para los niveles
   DESCRIPTIVO y RELACIONAL (siniestros de tránsito).

   Requisitos:
   - DMSinadef cargado (01_crear_DMSinadef.sql + 00_Maestro.dtsx).
   - Haber corrido etl/01_preparar_onsv.py, que deja en C:\Datos\ONSV:
       siniestros_onsv.csv  y  personas_onsv.csv  (separador |, UTF-8)

   Modelo resultante (constelación):
     THDefunciones (SINADEF)  ---+
     THSiniestrosFatales (ONSV) -+-- comparten DimTiempo y DimUbicacion
     THPersonasSiniestro (ONSV) -+

   NO se une por ubigeo (SINADEF usa RENIEC; el ONSV no trae ubigeo):
   se une por NOMBRE de departamento/provincia/distrito, sin tildes.
   ===================================================================== */
USE DMSinadef;
GO

/* ---------------------------------------------------------------------
   1. Staging: copia del CSV preparado por Python (mismo orden de columnas)
   --------------------------------------------------------------------- */
DROP TABLE IF EXISTS stg.OnsvSiniestros;
CREATE TABLE stg.OnsvSiniestros (
    CodigoSiniestro       VARCHAR(30),
    FechaSiniestro        DATE,
    HoraSiniestro         VARCHAR(10),
    ClaseSiniestro        VARCHAR(60),
    CantidadFallecidos    INT,
    CantidadLesionados    INT,
    Departamento          VARCHAR(60),
    Provincia             VARCHAR(80),
    Distrito              VARCHAR(80),
    Zona                  VARCHAR(20),
    TipoVia               VARCHAR(80),
    RedVial               VARCHAR(80),
    Latitud               DECIMAL(10,6),
    Longitud              DECIMAL(10,6),
    CondicionClimatica    VARCHAR(60),
    CausaFactorPrincipal  VARCHAR(80),
    CausaEspecifica       VARCHAR(300)
);

DROP TABLE IF EXISTS stg.OnsvPersonas;
CREATE TABLE stg.OnsvPersonas (
    CodigoSiniestro   VARCHAR(30),
    CodigoPersona     VARCHAR(40),
    Fecha             DATE,
    Departamento      VARCHAR(60),
    Provincia         VARCHAR(80),
    Distrito          VARCHAR(80),
    TipoPersona       VARCHAR(40),
    Gravedad          VARCHAR(40),
    Edad              INT,
    Sexo              VARCHAR(20),
    Vehiculo          VARCHAR(80),
    PoseeLicencia     VARCHAR(20),
    ClaseSiniestro    VARCHAR(60)
);
GO

/* En SSIS, estas dos cargas van como Execute SQL Task (ver la guía). */
BULK INSERT stg.OnsvSiniestros
FROM 'C:\Datos\ONSV\siniestros_onsv.csv'
WITH (FORMAT = 'CSV', FIELDTERMINATOR = '|', FIELDQUOTE = '"',
      CODEPAGE = '65001', FIRSTROW = 2, TABLOCK);

BULK INSERT stg.OnsvPersonas
FROM 'C:\Datos\ONSV\personas_onsv.csv'
WITH (FORMAT = 'CSV', FIELDTERMINATOR = '|', FIELDQUOTE = '"',
      CODEPAGE = '65001', FIRSTROW = 2, TABLOCK);
GO

/* ---------------------------------------------------------------------
   2. Tablas de hechos del ONSV
   --------------------------------------------------------------------- */
DROP TABLE IF EXISTS dbo.THPersonasSiniestro;
DROP TABLE IF EXISTS dbo.THSiniestrosFatales;

CREATE TABLE dbo.THSiniestrosFatales (
    CodigoSiniestro       VARCHAR(30) PRIMARY KEY,
    TiempoKey             INT NOT NULL REFERENCES dbo.DimTiempo(TiempoKey),
    UbicacionKey          INT NOT NULL REFERENCES dbo.DimUbicacion(UbicacionKey),
    FechaSiniestro        DATE,
    HoraSiniestro         VARCHAR(10),
    Hora                  TINYINT,
    Departamento          VARCHAR(60),
    Provincia             VARCHAR(80),
    Distrito              VARCHAR(80),
    ClaseSiniestro        VARCHAR(60),
    Zona                  VARCHAR(20),
    TipoVia               VARCHAR(80),
    RedVial               VARCHAR(80),
    CondicionClimatica    VARCHAR(60),
    CausaFactorPrincipal  VARCHAR(80),
    CausaEspecifica       VARCHAR(300),
    Latitud               DECIMAL(10,6),
    Longitud              DECIMAL(10,6),
    CantidadSiniestros    INT NOT NULL DEFAULT 1,
    CantidadFallecidos    INT,
    CantidadLesionados    INT
);

CREATE TABLE dbo.THPersonasSiniestro (
    IdPersona          INT IDENTITY(1,1) PRIMARY KEY,
    CodigoPersona      VARCHAR(40),
    CodigoSiniestro    VARCHAR(30),
    TiempoKey          INT NOT NULL REFERENCES dbo.DimTiempo(TiempoKey),
    Fecha              DATE,
    Departamento       VARCHAR(60),
    Provincia          VARCHAR(80),
    Distrito           VARCHAR(80),
    TipoPersona        VARCHAR(40),
    Gravedad           VARCHAR(40),
    EdadAnios          INT,
    GrupoEdad          VARCHAR(20),
    Sexo               VARCHAR(20),
    Vehiculo           VARCHAR(80),
    PoseeLicencia      VARCHAR(20),
    ClaseSiniestro     VARCHAR(60),
    CantidadPersonas   INT NOT NULL DEFAULT 1
);
GO

INSERT INTO dbo.THSiniestrosFatales
      (CodigoSiniestro, TiempoKey, UbicacionKey, FechaSiniestro, HoraSiniestro, Hora,
       Departamento, Provincia, Distrito, ClaseSiniestro, Zona, TipoVia, RedVial,
       CondicionClimatica, CausaFactorPrincipal, CausaEspecifica, Latitud, Longitud,
       CantidadSiniestros, CantidadFallecidos, CantidadLesionados)
SELECT s.CodigoSiniestro,
       COALESCE(t.TiempoKey, -1),          -- fechas fuera de DimTiempo quedan en -1
       COALESCE(x.UbicacionKey, -1),
       s.FechaSiniestro, s.HoraSiniestro,
       TRY_CAST(LEFT(s.HoraSiniestro, CHARINDEX(':', s.HoraSiniestro + ':') - 1) AS TINYINT),
       s.Departamento, s.Provincia, s.Distrito, s.ClaseSiniestro, s.Zona, s.TipoVia, s.RedVial,
       s.CondicionClimatica, s.CausaFactorPrincipal, s.CausaEspecifica, s.Latitud, s.Longitud,
       1, s.CantidadFallecidos, s.CantidadLesionados
FROM stg.OnsvSiniestros s
LEFT JOIN dbo.DimTiempo t ON t.Fecha = s.FechaSiniestro
OUTER APPLY (
    SELECT TOP 1 u.UbicacionKey
    FROM dbo.DimUbicacion u
    WHERE u.Departamento = s.Departamento COLLATE Latin1_General_CI_AI
      AND u.Provincia    = s.Provincia    COLLATE Latin1_General_CI_AI
      AND u.Distrito     = s.Distrito     COLLATE Latin1_General_CI_AI
    ORDER BY u.UbicacionKey
) x
WHERE s.CodigoSiniestro IS NOT NULL;

INSERT INTO dbo.THPersonasSiniestro
      (CodigoPersona, CodigoSiniestro, TiempoKey, Fecha, Departamento, Provincia, Distrito,
       TipoPersona, Gravedad, EdadAnios, GrupoEdad, Sexo, Vehiculo, PoseeLicencia, ClaseSiniestro)
SELECT p.CodigoPersona, p.CodigoSiniestro, COALESCE(t.TiempoKey, -1), p.Fecha,
       p.Departamento, p.Provincia, p.Distrito, p.TipoPersona, p.Gravedad, p.Edad,
       CASE WHEN p.Edad IS NULL THEN 'NO REGISTRADO'
            WHEN p.Edad < 1   THEN 'MENOR DE 1'
            WHEN p.Edad <= 4  THEN '1-4'
            WHEN p.Edad <= 14 THEN '5-14'
            WHEN p.Edad <= 29 THEN '15-29'
            WHEN p.Edad <= 44 THEN '30-44'
            WHEN p.Edad <= 59 THEN '45-59'
            WHEN p.Edad <= 79 THEN '60-79'
            ELSE '80+' END,
       p.Sexo, p.Vehiculo, p.PoseeLicencia, p.ClaseSiniestro
FROM stg.OnsvPersonas p
LEFT JOIN dbo.DimTiempo t ON t.Fecha = p.Fecha;

CREATE INDEX IX_THSiniestrosFatales_Tiempo ON dbo.THSiniestrosFatales(TiempoKey);
CREATE INDEX IX_THPersonasSiniestro_Tiempo ON dbo.THPersonasSiniestro(TiempoKey);
GO

/* ---------------------------------------------------------------------
   3. Validación de la carga
   --------------------------------------------------------------------- */
SELECT (SELECT COUNT(*) FROM stg.OnsvSiniestros)        AS StagingSiniestros,
       (SELECT COUNT(*) FROM dbo.THSiniestrosFatales)   AS HechosSiniestros,
       (SELECT COUNT(*) FROM stg.OnsvPersonas)          AS StagingPersonas,
       (SELECT COUNT(*) FROM dbo.THPersonasSiniestro)   AS HechosPersonas;

-- Fechas: con el SINADEF actualizado (hasta 2026) todas deben tener TiempoKey (SinTiempoKey = 0)
SELECT YEAR(FechaSiniestro) AS Anio, COUNT(*) AS Siniestros,
       SUM(CASE WHEN TiempoKey = -1 THEN 1 ELSE 0 END) AS SinTiempoKey,
       SUM(CASE WHEN UbicacionKey = -1 THEN 1 ELSE 0 END) AS SinDistrito
FROM dbo.THSiniestrosFatales GROUP BY YEAR(FechaSiniestro) ORDER BY Anio;

-- Departamentos del ONSV que no existen con ese nombre en SINADEF (debería salir vacío)
SELECT DISTINCT s.Departamento
FROM dbo.THSiniestrosFatales s
WHERE NOT EXISTS (SELECT 1 FROM dbo.DimUbicacion u
                  WHERE u.Departamento = s.Departamento COLLATE Latin1_General_CI_AI);

-- Valores de muerte violenta en SINADEF: confirmen cómo se escribe "accidente de tránsito"
SELECT MuerteViolenta, COUNT(*) AS Registros
FROM dbo.DimCircunstancia c JOIN dbo.THDefunciones h ON h.CircunstanciaKey = c.CircunstanciaKey
GROUP BY MuerteViolenta ORDER BY Registros DESC;
GO

/* ---------------------------------------------------------------------
   4. Vista SINADEF: una fila por defunción por siniestro de tránsito
   Criterio: MuerteViolenta = accidente de tránsito  O  causa básica CIE-10 V01-V89
   Periodo común con el ONSV: ene-2021 a dic-2025
   --------------------------------------------------------------------- */
CREATE OR ALTER VIEW dbo.vwTransitoSinadef AS
SELECT h.NroRegistro,
       t.Fecha,
       t.Anio,
       t.Mes,
       DATEFROMPARTS(t.Anio, t.Mes, 1)          AS MesInicio,
       u.Departamento, u.Provincia, u.Distrito,
       p.Sexo, p.GrupoEdad, h.EdadAnios,
       p.EstadoCivil, p.NivelInstruccion, p.TipoSeguro,
       ci.TipoLugar, ci.Institucion, ci.MuerteViolenta, ci.Necropsia,
       c.CodigoCIE10, c.Descripcion AS CausaBasica,
       CASE WHEN ci.MuerteViolenta LIKE '%TR[AÁ]NSITO%' THEN 'MUERTE VIOLENTA'
            ELSE 'CIE-10 V01-V89' END            AS CriterioTransito
FROM dbo.THDefunciones h
JOIN dbo.DimTiempo        t  ON t.TiempoKey        = h.TiempoKey
JOIN dbo.DimUbicacion     u  ON u.UbicacionKey     = h.UbicacionKey
JOIN dbo.DimPerfil        p  ON p.PerfilKey        = h.PerfilKey
JOIN dbo.DimCausa         c  ON c.CausaKey         = h.CausaKey
JOIN dbo.DimCircunstancia ci ON ci.CircunstanciaKey = h.CircunstanciaKey
WHERE t.Fecha >= '2021-01-01' AND t.Fecha < '2026-01-01'
  AND u.Pais <> 'EXTRANJERO'
  AND (   ci.MuerteViolenta LIKE '%TR[AÁ]NSITO%'
       OR LEFT(c.CodigoCIE10, 3) BETWEEN 'V01' AND 'V89');
GO

/* ---------------------------------------------------------------------
   5. Vista para el nivel RELACIONAL: una fila por DEPARTAMENTO x MES
   Incluye los meses sin muertes (valor 0) para no sesgar la correlación.
   --------------------------------------------------------------------- */
CREATE OR ALTER VIEW dbo.vwTransitoDeptoMes AS
WITH meses AS (
    SELECT CAST('2021-01-01' AS DATE) AS MesInicio
    UNION ALL
    SELECT DATEADD(MONTH, 1, MesInicio) FROM meses WHERE MesInicio < '2025-12-01'
),
deptos AS (
    SELECT DISTINCT Departamento COLLATE Latin1_General_CI_AI AS Departamento
    FROM dbo.THSiniestrosFatales
    WHERE Departamento IS NOT NULL
),
sinadef AS (
    SELECT Departamento COLLATE Latin1_General_CI_AI AS Departamento, MesInicio,
           COUNT(*) AS MuertesSinadef
    FROM dbo.vwTransitoSinadef
    GROUP BY Departamento COLLATE Latin1_General_CI_AI, MesInicio
),
onsv AS (
    SELECT Departamento COLLATE Latin1_General_CI_AI AS Departamento,
           DATEFROMPARTS(YEAR(FechaSiniestro), MONTH(FechaSiniestro), 1) AS MesInicio,
           SUM(CantidadSiniestros) AS SiniestrosOnsv,
           SUM(CantidadFallecidos) AS FallecidosOnsv,
           SUM(CantidadLesionados) AS LesionadosOnsv
    FROM dbo.THSiniestrosFatales
    WHERE FechaSiniestro >= '2021-01-01' AND FechaSiniestro < '2026-01-01'
    GROUP BY Departamento COLLATE Latin1_General_CI_AI,
             DATEFROMPARTS(YEAR(FechaSiniestro), MONTH(FechaSiniestro), 1)
)
SELECT d.Departamento,
       m.MesInicio,
       YEAR(m.MesInicio)  AS Anio,
       MONTH(m.MesInicio) AS Mes,
       COALESCE(s.MuertesSinadef, 0) AS MuertesSinadef,
       COALESCE(o.SiniestrosOnsv, 0) AS SiniestrosOnsv,
       COALESCE(o.FallecidosOnsv, 0) AS FallecidosOnsv,
       COALESCE(o.LesionadosOnsv, 0) AS LesionadosOnsv
FROM deptos d
CROSS JOIN meses m
LEFT JOIN sinadef s ON s.Departamento = d.Departamento AND s.MesInicio = m.MesInicio
LEFT JOIN onsv    o ON o.Departamento = d.Departamento AND o.MesInicio = m.MesInicio;
GO

/* ---------------------------------------------------------------------
   6. Comprobaciones antes de exportar a la app web
   --------------------------------------------------------------------- */
-- Totales por año en ambas fuentes (la diferencia es un hallazgo: subregistro)
SELECT Anio, SUM(MuertesSinadef) AS MuertesSinadef, SUM(FallecidosOnsv) AS FallecidosOnsv,
       SUM(SiniestrosOnsv) AS SiniestrosOnsv
FROM dbo.vwTransitoDeptoMes GROUP BY Anio ORDER BY Anio;

-- Criterio con el que se identificó cada muerte de SINADEF
SELECT CriterioTransito, COUNT(*) AS Defunciones
FROM dbo.vwTransitoSinadef GROUP BY CriterioTransito;

-- Debe dar 25 departamentos x 60 meses = 1,500 filas
SELECT COUNT(*) AS Filas, COUNT(DISTINCT Departamento) AS Departamentos
FROM dbo.vwTransitoDeptoMes;
GO
