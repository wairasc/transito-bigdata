"""
01_preparar_onsv.py
Convierte los Excel del Observatorio Nacional de Seguridad Vial (ONSV) en CSV
limpios (separados por |, UTF-8) para cargarlos al data mart DMSinadef.

Uso (en Windows, desde la carpeta etl):
    python 01_preparar_onsv.py

Antes de correrlo, descarguen de https://www.onsv.gob.pe/datosabiertos
y guarden en C:\\Datos\\ONSV estos dos archivos (nombres tal como vienen):
    BBDD ONSV - SINIESTROS FATALES 2021-2025 (preliminar).xlsx
    BBDD ONSV - PERSONAS 2021-2025 (preliminar).xlsx

Genera en la misma carpeta:
    siniestros_onsv.csv   (un registro por siniestro fatal)
    personas_onsv.csv     (un registro por persona involucrada)
"""
import re
import sys
import unicodedata
from pathlib import Path

import pandas as pd

CARPETA = Path(r"C:\Datos\ONSV")
ARCHIVOS = {
    "siniestros": "BBDD ONSV - SINIESTROS FATALES 2021-2025 (preliminar).xlsx",
    "personas": "BBDD ONSV - PERSONAS 2021-2025 (preliminar).xlsx",
}

# Columnas que se conservan, en el MISMO orden que las tablas staging del script SQL
COLS_SINIESTROS = [
    "CODIGO_SINIESTRO", "FECHA_SINIESTRO", "HORA_SINIESTRO", "CLASE_SINIESTRO",
    "CANTIDAD_DE_FALLECIDOS", "CANTIDAD_DE_LESIONADOS", "DEPARTAMENTO", "PROVINCIA",
    "DISTRITO", "ZONA", "TIPO_DE_VIA", "RED_VIAL", "COORDENADAS_LATITUD",
    "COORDENADAS_LONGITUD", "CONDICION_CLIMATICA", "CAUSA_FACTOR_PRINCIPAL",
    "CAUSA_ESPECIFICA",
]
COLS_PERSONAS = [
    "CODIGO_SINIESTRO", "CODIGO_PERSONA", "FECHA", "DEPARTAMENTO", "PROVINCIA",
    "DISTRITO", "TIPO_PERSONA", "GRAVEDAD", "EDAD", "SEXO", "VEHICULO",
    "POSEE_LICENCIA", "CLASE_DE_SINIESTRO",
]


def normalizar_columna(col) -> str:
    """'Fecha Siniestro' -> 'FECHA_SINIESTRO'; quita tildes y signos."""
    col = unicodedata.normalize("NFKD", str(col).strip()).encode("ascii", "ignore").decode("ascii")
    col = re.sub(r"[^0-9A-Za-z]+", "_", col)
    return re.sub(r"_+", "_", col).strip("_").upper()


def leer_excel_onsv(ruta: Path) -> pd.DataFrame:
    """Los Excel del ONSV traen filas de título arriba: se busca la fila de encabezados."""
    crudo = pd.read_excel(ruta, header=None, nrows=20, dtype=str)
    fila_encabezado = None
    for i, fila in crudo.iterrows():
        textos = [normalizar_columna(v) for v in fila.dropna().tolist()]
        if "CODIGO_SINIESTRO" in textos:
            fila_encabezado = i
            break
    if fila_encabezado is None:
        sys.exit(f"No encontré la fila de encabezados (CODIGO_SINIESTRO) en {ruta.name}")
    df = pd.read_excel(ruta, header=fila_encabezado, dtype=str)
    df.columns = [normalizar_columna(c) for c in df.columns]
    return df


def limpiar_texto(df: pd.DataFrame) -> pd.DataFrame:
    for col in df.columns:
        s = df[col].astype("string").str.strip().str.upper()
        s = s.str.replace("|", "/", regex=False).str.replace(r"[\r\n]+", " ", regex=True)
        df[col] = s.replace({"": pd.NA, "NAN": pd.NA, "NO INDICA": pd.NA})
    return df


def fecha_iso(serie: pd.Series) -> pd.Series:
    """Acepta 2021-01-01, 01/01/2021 o 2021-01-01 00:00:00 y devuelve yyyy-mm-dd."""
    texto = serie.astype("string").str.slice(0, 10)
    iso = pd.to_datetime(texto, format="%Y-%m-%d", errors="coerce")
    dmy = pd.to_datetime(texto, format="%d/%m/%Y", errors="coerce")
    return iso.fillna(dmy).dt.strftime("%Y-%m-%d")


def numero(serie: pd.Series) -> pd.Series:
    limpio = serie.astype("string").str.replace("°", "", regex=False).str.replace(",", ".", regex=False).str.strip()
    return pd.to_numeric(limpio, errors="coerce")


def verificar_columnas(df: pd.DataFrame, esperadas: list, nombre: str) -> None:
    faltan = [c for c in esperadas if c not in df.columns]
    if faltan:
        print(f"\nEn {nombre} faltan estas columnas: {faltan}")
        print(f"Columnas que trae el archivo: {list(df.columns)}")
        sys.exit("Ajusten la lista COLS_* de este script y vuelvan a correrlo.")


def main() -> None:
    # --- Siniestros fatales -------------------------------------------------
    sin = limpiar_texto(leer_excel_onsv(CARPETA / ARCHIVOS["siniestros"]))
    verificar_columnas(sin, COLS_SINIESTROS, "SINIESTROS")
    sin = sin[COLS_SINIESTROS].copy()
    sin["FECHA_SINIESTRO"] = fecha_iso(sin["FECHA_SINIESTRO"])
    for col in ["CANTIDAD_DE_FALLECIDOS", "CANTIDAD_DE_LESIONADOS"]:
        sin[col] = numero(sin[col]).astype("Int64")
    for col in ["COORDENADAS_LATITUD", "COORDENADAS_LONGITUD"]:
        sin[col] = numero(sin[col]).round(6)
    sin = sin.drop_duplicates(subset=["CODIGO_SINIESTRO"])

    # --- Personas involucradas ----------------------------------------------
    per = limpiar_texto(leer_excel_onsv(CARPETA / ARCHIVOS["personas"]))
    verificar_columnas(per, COLS_PERSONAS, "PERSONAS")
    per = per[COLS_PERSONAS].copy()
    per["FECHA"] = fecha_iso(per["FECHA"])
    per["EDAD"] = numero(per["EDAD"]).astype("Int64")
    per = per.drop_duplicates()

    # --- Guardar --------------------------------------------------------------
    opciones = dict(sep="|", index=False, encoding="utf-8", na_rep="", lineterminator="\r\n")
    sin.to_csv(CARPETA / "siniestros_onsv.csv", **opciones)
    per.to_csv(CARPETA / "personas_onsv.csv", **opciones)

    print(f"siniestros_onsv.csv: {len(sin):,} filas | fechas {sin['FECHA_SINIESTRO'].min()} a {sin['FECHA_SINIESTRO'].max()}")
    print(f"  sin fecha válida: {sin['FECHA_SINIESTRO'].isna().sum()} | sin coordenadas: {sin['COORDENADAS_LATITUD'].isna().sum()}")
    print(f"personas_onsv.csv:  {len(per):,} filas | gravedad: {per['GRAVEDAD'].value_counts(dropna=False).to_dict()}")


if __name__ == "__main__":
    main()
