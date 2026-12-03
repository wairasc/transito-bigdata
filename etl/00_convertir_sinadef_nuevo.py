"""
00_convertir_sinadef_nuevo.py
Convierte el SINADEF nuevo del MINSA (separado por comas, 37 columnas,
2017-2026) al formato del archivo original del data mart
(separado por |, 32 columnas, en el orden de stg.Sinadef), para que el
paquete SSIS 01_Extraccion.dtsx lo cargue SIN cambios.

Fuente: MINSA - REUNIS, defunciones SINADEF
        https://www.minsa.gob.pe/reunis/?op=1&niv=1&tbl=1

Uso (en Windows):
    1. Renombren el archivo antiguo C:\\Datos\\SINADEF\\fallecidos_sinadef.csv
       a fallecidos_sinadef_ANTIGUO.csv (respaldo).
    2. Guarden el archivo nuevo como C:\\Datos\\SINADEF\\sinadef_nuevo.csv
    3. python 00_convertir_sinadef_nuevo.py

Genera en C:\\Datos\\SINADEF:
    fallecidos_sinadef.csv              32 columnas, separador |, UTF-8, CRLF
    sinadef_filas_rechazadas.csv        filas que no tenían 37 columnas (si hay)
    sinadef_lugar_fallecimiento.csv     NroRegistro + lugar de fallecimiento (opcional)
"""
import csv
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

CARPETA = Path(r"C:\Datos\SINADEF")
ENTRADA = CARPETA / "sinadef_nuevo.csv"
SALIDA = CARPETA / "fallecidos_sinadef.csv"
RECHAZADAS = CARPETA / "sinadef_filas_rechazadas.csv"
LUGAR = CARPETA / "sinadef_lugar_fallecimiento.csv"

# Orden EXACTO de stg.Sinadef (sys.columns) -> columna del archivo nuevo
MAPEO = [
    ("NroRegistro", "N"),
    ("TipoSeguro", "TIPO_SEGURO"),
    ("Sexo", "SEXO"),
    ("Edad", "EDAD"),
    ("TiempoEdad", "TIEMPO_EDAD"),
    ("EstadoCivil", "ESTADO_CIVIL"),
    ("NivelInstruccion", "NIVEL_DE_INSTRUCCION"),
    ("Etnia", "ETNIA"),
    ("UbigeoDomicilio", "COD_UBIGEO_DOMICILIO"),
    ("PaisDomicilio", "PAIS_DOMICILIO"),
    ("DepartamentoDomicilio", "DEPARTAMENTO_DOMICILIO"),
    ("ProvinciaDomicilio", "PROVINCIA_DOMICILIO"),
    ("DistritoDomicilio", "DISTRITO_DOMICILIO"),
    ("Fecha", "FECHA"),
    ("Anio", "ANIO"),
    ("Mes", "MES"),
    ("TipoLugar", "TIPO_LUGAR"),
    ("Institucion", "INSTITUCION"),
    ("MuerteViolenta", "MUERTE_VIOLENTA"),
    ("Necropsia", "NECROPSIA"),
    ("DebidoCausaA", "DEBIDO_CAUSA_A"), ("CausaA", "CAUSA_A_CIEX"),
    ("DebidoCausaB", "DEBIDO_CAUSA_B"), ("CausaB", "CAUSA_B_CIEX"),
    ("DebidoCausaC", "DEBIDO_CAUSA_C"), ("CausaC", "CAUSA_C_CIEX"),
    ("DebidoCausaD", "DEBIDO_CAUSA_D"), ("CausaD", "CAUSA_D_CIEX"),
    ("DebidoCausaE", "DEBIDO_CAUSA_E"), ("CausaE", "CAUSA_E_CIEX"),
    ("DebidoCausaF", "DEBIDO_CAUSA_F"), ("CausaF", "CAUSA_F_CIEX"),
]
LUGAR_COLS = ["DEPARTAMENTO_FALLECIMIENTO", "PROVINCIA_FALLECIMIENTO", "DISTRITO_FALLECIMIENTO"]
FECHA_OK = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def norm(nombre: str) -> str:
    """'OCUPACIÓN' -> 'OCUPACION'; 'Nivel de instrucción' -> 'NIVEL_DE_INSTRUCCION'."""
    s = unicodedata.normalize("NFKD", nombre.strip()).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^0-9A-Z]+", "_", s.upper()).strip("_")


def limpio(valor: str) -> str:
    """Quita lo que rompería el archivo de salida: |, comillas y saltos de línea."""
    v = valor.replace("|", "/").replace('"', "").replace("\r", " ").replace("\n", " ")
    return v.strip()


def main() -> None:
    if not ENTRADA.exists():
        sys.exit(f"No encuentro {ENTRADA}. Guarden ahí el archivo nuevo con ese nombre.")
    if SALIDA.exists():
        print(f"Aviso: {SALIDA.name} ya existe y se va a reemplazar (¿hicieron el respaldo?).")

    with open(ENTRADA, encoding="utf-8-sig", newline="") as f_in, \
         open(SALIDA, "w", encoding="utf-8", newline="") as f_out, \
         open(RECHAZADAS, "w", encoding="utf-8", newline="") as f_bad, \
         open(LUGAR, "w", encoding="utf-8", newline="") as f_lug:

        lector = csv.reader(f_in, delimiter=",", quotechar='"')
        encabezado = [norm(c) for c in next(lector)]
        n_cols = len(encabezado)
        faltan = [nuevo for _, nuevo in MAPEO if nuevo not in encabezado]
        if faltan:
            sys.exit(f"El archivo nuevo no trae estas columnas: {faltan}\nTrae: {encabezado}")
        pos = {c: i for i, c in enumerate(encabezado)}
        idx = [pos[nuevo] for _, nuevo in MAPEO]
        idx_lugar = [pos.get(c) for c in LUGAR_COLS]

        escritor = csv.writer(f_out, delimiter="|", quoting=csv.QUOTE_NONE, escapechar="\\", lineterminator="\r\n")
        malas = csv.writer(f_bad, lineterminator="\r\n")
        lugar = csv.writer(f_lug, delimiter="|", quoting=csv.QUOTE_NONE, escapechar="\\", lineterminator="\r\n")

        escritor.writerow([viejo for viejo, _ in MAPEO])
        malas.writerow(["linea", "columnas", "contenido"])
        lugar.writerow(["NroRegistro", "DepartamentoFallecimiento", "ProvinciaFallecimiento", "DistritoFallecimiento"])

        total = buenas = rechazadas = fecha_mala = n_malo = 0
        por_anio = Counter()
        vistos = set()
        duplicados = 0
        fecha_min, fecha_max = "9999-99-99", "0000-00-00"

        for linea, fila in enumerate(lector, start=2):
            total += 1
            if len(fila) != n_cols:
                rechazadas += 1
                malas.writerow([linea, len(fila), ",".join(fila)[:500]])
                continue
            salida = [limpio(fila[i]) for i in idx]
            nro, fecha = salida[0], salida[13]
            if not nro.isdigit():
                n_malo += 1
            elif nro in vistos:
                duplicados += 1
            else:
                vistos.add(nro)
            if FECHA_OK.match(fecha):
                por_anio[fecha[:4]] += 1
                fecha_min, fecha_max = min(fecha_min, fecha), max(fecha_max, fecha)
            else:
                fecha_mala += 1
            escritor.writerow(salida)
            lugar.writerow([nro] + [limpio(fila[i]) if i is not None else "" for i in idx_lugar])
            buenas += 1
            if total % 200_000 == 0:
                print(f"  ... {total:,} filas leídas")

    print(f"\nFilas leídas:            {total:,}")
    print(f"Filas convertidas:       {buenas:,}  -> {SALIDA}")
    print(f"Filas rechazadas:        {rechazadas:,}  (columnas distintas de {n_cols}; ver {RECHAZADAS.name})")
    print(f"N no numérico:           {n_malo:,}")
    print(f"N duplicado:             {duplicados:,}")
    print(f"Fecha inválida:          {fecha_mala:,}")
    print(f"Rango de fechas:         {fecha_min} a {fecha_max}")
    print("Defunciones por año:     " + ", ".join(f"{a}: {n:,}" for a, n in sorted(por_anio.items())))
    if rechazadas or n_malo or duplicados or fecha_mala:
        print("\nATENCIÓN: hay filas con problemas. Revisen los conteos antes de cargar con SSIS.")
    else:
        print("\nTodo correcto: el archivo está listo para 00_Maestro.dtsx.")


if __name__ == "__main__":
    main()
