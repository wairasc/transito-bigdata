# Mortalidad por siniestros de tránsito en el Perú, 2021-2025

Modelo de Big Data Analytics que integra dos datos abiertos:
- **SINADEF (MINSA)**: defunciones certificadas (data mart DMSinadef en SQL Server).
- **ONSV (MTC)**: siniestros de tránsito fatales y personas involucradas (https://www.onsv.gob.pe/datosabiertos).

Niveles de investigación: **descriptivo** (estadística descriptiva) y **relacional** (correlación de Spearman).

## Estructura
```
app.py                      aplicación web (Streamlit)
requirements.txt            librerías para la nube
data/                       CSV exportados del data mart (los lee la app)
etl/01_preparar_onsv.py     Excel del ONSV -> CSV limpios (C:\Datos\ONSV)
etl/02_onsv_transito.sql    staging, tablas de hechos ONSV y vistas analíticas en DMSinadef
etl/03_exportar_datos.py    vistas de SQL Server -> data/*.csv
```

## Ejecutar en local
```
pip install -r requirements.txt
streamlit run app.py
```

## Publicar en la nube
Subir este repositorio a GitHub y desplegarlo en Streamlit Community Cloud (share.streamlit.io) con `app.py` como archivo principal.
