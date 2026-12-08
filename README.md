# Mortalidad por siniestros de tránsito en el Perú, 2021–2025

Modelo de Big Data Analytics que integra dos datos abiertos:
- **SINADEF (MINSA)**: defunciones certificadas (Data Mart DMSinadef en SQL Server).
- **ONSV (MTC)**: siniestros de tránsito fatales y personas involucradas.

## Dashboard
- **KPI** (cambian con los filtros de año, departamento, clase de siniestro y zona): defunciones por tránsito
  (SINADEF), fallecidos en siniestros (ONSV), siniestros fatales (ONSV), edad mediana del fallecido (SINADEF),
  brecha SINADEF vs ONSV y correlación de Spearman (ρ).
- **Nivel descriptivo** (estadística descriptiva): muertes por año en ambas fuentes con brecha (clic en un año
  para filtrar), mapa y ranking por departamento (clic en el mapa para filtrar), series por mes y hora, perfil
  del siniestro, perfil del fallecido y edad con IC 95 %.
- **Nivel relacional** (correlación de Spearman, H₀: ρ = 0, α = 0.05): dispersión SINADEF vs ONSV, Spearman por
  año y concordancia entre fuentes por departamento en porcentaje.
- **Datos y metodología**: niveles y modelos, fuentes, fórmulas, limitaciones y descargas.

Diseño responsive: en el celular la barra lateral se oculta y las tarjetas se apilan.

## Estructura
```
app.py                          aplicación web (Streamlit)
requirements.txt                librerías para la nube
.streamlit/config.toml          tema y archivos estáticos (enableStaticServing)
static/world_110m.json          mapa base de plotly (no depende de su CDN)
data/peru_departamentos.geojson límites departamentales
data/*.csv                      exportados del Data Mart con etl/03_exportar_datos.py
etl/                            scripts de preparación, carga SQL y exportación
```

## Ejecutar y publicar
```
pip install -r requirements.txt
streamlit run app.py
```
Subir todo a GitHub (incluidas `.streamlit/`, `static/` y `data/`). Streamlit Community Cloud vuelve a
publicar la app automáticamente.
