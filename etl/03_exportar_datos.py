"""
03_exportar_datos.py
Exporta desde el data mart DMSinadef (SQL Server) los datos que usa la
aplicación web. La app en la nube no puede conectarse a su SQL Server local,
por eso lee estos CSV desde la carpeta data/ del repositorio.

Uso (en Windows, desde la carpeta etl):
    pip install pandas sqlalchemy pyodbc
    python 03_exportar_datos.py

Genera en ../data:
    transito_sinadef.csv     defunciones por tránsito (SINADEF), una por fila
    onsv_siniestros.csv      siniestros fatales (ONSV), uno por fila, con coordenadas
    onsv_personas.csv        personas involucradas (ONSV)
    transito_depto_mes.csv   tabla departamento x mes para el nivel relacional
"""
import urllib
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine

# localhost para SQL Server Developer; r"localhost\SQLEXPRESS" para Express
SERVIDOR = "localhost"
DRIVER = "ODBC Driver 17 for SQL Server"   # o "ODBC Driver 18 for SQL Server"

params = urllib.parse.quote_plus(
    f"DRIVER={{{DRIVER}}};SERVER={SERVIDOR};DATABASE=DMSinadef;"
    "Trusted_Connection=yes;TrustServerCertificate=yes;"
)
engine = create_engine(f"mssql+pyodbc:///?odbc_connect={params}")

SALIDA = Path(__file__).resolve().parent.parent / "data"
SALIDA.mkdir(exist_ok=True)

CONSULTAS = {
    "transito_sinadef.csv": """
        SELECT NroRegistro, Fecha, Anio, Mes, Departamento, Provincia, Distrito,
               Sexo, GrupoEdad, EdadAnios, NivelInstruccion, TipoSeguro,
               TipoLugar, CodigoCIE10, CriterioTransito
        FROM dbo.vwTransitoSinadef
    """,
    "onsv_siniestros.csv": """
        SELECT CodigoSiniestro, FechaSiniestro, Hora, Departamento, Provincia, Distrito,
               ClaseSiniestro, Zona, TipoVia, RedVial, CausaFactorPrincipal,
               Latitud, Longitud, CantidadFallecidos, CantidadLesionados
        FROM dbo.THSiniestrosFatales
        WHERE FechaSiniestro >= '2021-01-01' AND FechaSiniestro < '2026-01-01'
    """,
    "onsv_personas.csv": """
        SELECT CodigoSiniestro, Fecha, Departamento, TipoPersona, Gravedad,
               EdadAnios, GrupoEdad, Sexo, Vehiculo, ClaseSiniestro
        FROM dbo.THPersonasSiniestro
        WHERE Fecha >= '2021-01-01' AND Fecha < '2026-01-01'
    """,
    "transito_depto_mes.csv": """
        SELECT Departamento, MesInicio, Anio, Mes, MuertesSinadef,
               SiniestrosOnsv, FallecidosOnsv, LesionadosOnsv
        FROM dbo.vwTransitoDeptoMes
    """,
}

for archivo, sql in CONSULTAS.items():
    df = pd.read_sql(sql, engine)
    df.to_csv(SALIDA / archivo, index=False, encoding="utf-8")
    print(f"{archivo:26s} {len(df):>7,} filas")

print(f"\nListo. Archivos en: {SALIDA}")
