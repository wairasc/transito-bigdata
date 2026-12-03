/* =====================================================================
   04_recargar_sinadef.sql
   Recarga del data mart con el SINADEF actualizado (2017-2026).

   Orden completo:
     1. python 00_convertir_sinadef_nuevo.py   (deja fallecidos_sinadef.csv en formato antiguo)
     2. PARTE A de este script                  (vacía solo la tabla de hechos)
     3. Ejecutar 00_Maestro.dtsx en Visual Studio (01_Extraccion, 02_Dimensiones, 03_Hechos)
     4. PARTE B de este script                  (validación)
     5. Volver a ejecutar 02_onsv_transito.sql completo (ONSV + vistas 2021-2025)

   Por qué solo se vacía THDefunciones:
   - Las dimensiones se cargan de forma incremental (Lookup: solo entran
     miembros nuevos) y DimTiempo solo agrega fechas que faltan, así que
     sus llaves actuales siguen siendo válidas.
   - Los hechos se saltan los NroRegistro ya cargados ("LKP Ya cargado").
     En el archivo nuevo la numeración N no coincide con la antigua, por
     eso hay que vaciar la tabla de hechos y cargarla completa.
   ===================================================================== */
USE DMSinadef;
GO

/* ---------------------------------------------------------------------
   PARTE A: antes de ejecutar 00_Maestro.dtsx
   --------------------------------------------------------------------- */
-- Conteo de referencia (anótenlo para el informe)
SELECT COUNT(*) AS FilasAntes, MIN(t.Fecha) AS Desde, MAX(t.Fecha) AS Hasta
FROM dbo.THDefunciones h JOIN dbo.DimTiempo t ON t.TiempoKey = h.TiempoKey;

TRUNCATE TABLE dbo.THDefunciones;
GO

/* ---------------------------------------------------------------------
   PARTE B: después de ejecutar 00_Maestro.dtsx
   --------------------------------------------------------------------- */
-- 1. Las tres capas deben tener el mismo número de filas
--    (= "Filas convertidas" que imprimió 00_convertir_sinadef_nuevo.py)
SELECT (SELECT COUNT(*) FROM stg.Sinadef)       AS Staging,
       (SELECT COUNT(*) FROM stg.SinadefLimpio) AS Limpio,
       (SELECT COUNT(*) FROM dbo.THDefunciones) AS Hechos;

-- 2. El calendario debe llegar hasta la última fecha del archivo nuevo
SELECT MIN(Fecha) AS DimTiempoDesde, MAX(Fecha) AS DimTiempoHasta
FROM dbo.DimTiempo WHERE TiempoKey <> -1;

-- 3. Defunciones por año (compárenlas con "Defunciones por año" del script de Python)
SELECT t.Anio, COUNT(*) AS Defunciones,
       SUM(CASE WHEN ci.MuerteViolenta LIKE '%TR[AÁ]NSITO%' THEN 1 ELSE 0 END) AS AccidenteTransito
FROM dbo.THDefunciones h
JOIN dbo.DimTiempo t ON t.TiempoKey = h.TiempoKey
JOIN dbo.DimCircunstancia ci ON ci.CircunstanciaKey = h.CircunstanciaKey
GROUP BY t.Anio ORDER BY t.Anio;

-- 4. Llaves no encontradas (deberían ser pocas, como en la carga original)
SELECT SUM(CASE WHEN TiempoKey = -1 THEN 1 ELSE 0 END)        AS SinTiempo,
       SUM(CASE WHEN UbicacionKey = -1 THEN 1 ELSE 0 END)     AS SinUbicacion,
       SUM(CASE WHEN PerfilKey = -1 THEN 1 ELSE 0 END)        AS SinPerfil,
       SUM(CASE WHEN CausaKey = -1 THEN 1 ELSE 0 END)         AS SinCausa,
       SUM(CASE WHEN CircunstanciaKey = -1 THEN 1 ELSE 0 END) AS SinCircunstancia
FROM dbo.THDefunciones;
GO
