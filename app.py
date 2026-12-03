"""
Big Data Analytics: mortalidad por siniestros de tránsito en el Perú
SINADEF (MINSA) + Observatorio Nacional de Seguridad Vial (ONSV - MTC), 2021-2025

Niveles de investigación: DESCRIPTIVO y RELACIONAL.
Ejecutar localmente:   streamlit run app.py
"""
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from scipy.stats import spearmanr

# ---------------------------------------------------------------------------
# Configuración
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Mortalidad por siniestros de tránsito - Perú",
    page_icon="🚦",
    layout="wide",
)

DATA = Path(__file__).parent / "data"
AZUL = "#257de0"      # serie 1: SINADEF
NARANJA = "#f47230"   # serie 2: ONSV
COLORES = {"SINADEF (MINSA)": AZUL, "ONSV (MTC)": NARANJA}
MESES = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Set", "Oct", "Nov", "Dic"]
ORDEN_EDAD = ["MENOR DE 1", "1-4", "5-14", "15-29", "30-44", "45-59", "60-79", "80+", "NO REGISTRADO"]


def estilo(fig, alto=380):
    fig.update_layout(
        height=alto, margin=dict(l=10, r=10, t=85, b=10),
        title=dict(y=0.98, yanchor="top", x=0, xanchor="left"),
        legend=dict(orientation="h", yanchor="bottom", y=1.01, xanchor="left", x=0, title=None),
        hovermode="x unified" if fig.data and fig.data[0].type == "scatter" and fig.data[0].mode == "lines" else "closest",
    )
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(gridcolor="rgba(128,128,128,0.15)")
    return fig


@st.cache_data
def cargar():
    sinadef = pd.read_csv(DATA / "transito_sinadef.csv", parse_dates=["Fecha"])
    siniestros = pd.read_csv(DATA / "onsv_siniestros.csv", parse_dates=["FechaSiniestro"])
    personas = pd.read_csv(DATA / "onsv_personas.csv", parse_dates=["Fecha"])
    depto_mes = pd.read_csv(DATA / "transito_depto_mes.csv", parse_dates=["MesInicio"])
    siniestros["Anio"] = siniestros["FechaSiniestro"].dt.year
    personas["Anio"] = personas["Fecha"].dt.year
    return sinadef, siniestros, personas, depto_mes


def resumen_edad(edades: pd.Series) -> dict:
    """Estadística descriptiva de la edad, con IC 95 % de la media."""
    e = pd.to_numeric(edades, errors="coerce").dropna()
    n = len(e)
    if n < 2:
        return {"n": n}
    media, desv = e.mean(), e.std(ddof=1)
    margen = 1.96 * desv / np.sqrt(n)
    return {
        "n": n,
        "Media": round(media, 1),
        "Mediana": round(e.median(), 1),
        "Desv. estándar": round(desv, 1),
        "P25": round(e.quantile(0.25), 1),
        "P75": round(e.quantile(0.75), 1),
        "IC 95 % inferior": round(media - margen, 1),
        "IC 95 % superior": round(media + margen, 1),
    }


def porcentajes(serie: pd.Series, nombre: str) -> pd.DataFrame:
    tabla = serie.fillna("NO REGISTRADO").value_counts().rename_axis(nombre).reset_index(name="Fallecidos")
    tabla["%"] = (100 * tabla["Fallecidos"] / tabla["Fallecidos"].sum()).round(1)
    return tabla


def barras_h(tabla: pd.DataFrame, cat: str, titulo: str, color=AZUL, alto=360):
    tabla = tabla.sort_values("Fallecidos")
    fig = px.bar(tabla, x="Fallecidos", y=cat, orientation="h", text="%",
                 title=titulo, color_discrete_sequence=[color])
    fig.update_traces(texttemplate="%{text} %", textposition="outside", cliponaxis=False,
                      hovertemplate="%{y}: %{x:,} fallecidos (%{text} %)<extra></extra>")
    fig.update_layout(yaxis_title=None, xaxis_title="Fallecidos")
    fig.update_xaxes(range=[0, tabla["Fallecidos"].max() * 1.25 if len(tabla) else 1])
    return estilo(fig, alto)


# ---------------------------------------------------------------------------
# Datos y filtros
# ---------------------------------------------------------------------------
try:
    sinadef, siniestros, personas, depto_mes = cargar()
except FileNotFoundError as e:
    st.error(f"Falta un archivo de datos: {e.filename}. Corran etl/03_exportar_datos.py y suban la carpeta data/.")
    st.stop()

st.sidebar.header("Filtros")
anios = sorted(depto_mes["Anio"].unique())
ANIOS_CONSOLIDADOS = [a for a in anios if a <= 2023]   # el ONSV marca 2024 y 2025 como preliminares
sel_anios = st.sidebar.multiselect("Año", anios, default=ANIOS_CONSOLIDADOS or anios,
                                   help="Por defecto 2021-2023: el ONSV publica 2024 y 2025 como datos preliminares.")
deptos = sorted(depto_mes["Departamento"].unique())
sel_deptos = st.sidebar.multiselect("Departamento", deptos, default=[], placeholder="Todos")
if not sel_deptos:
    sel_deptos = deptos
if not sel_anios:
    st.warning("Elijan al menos un año.")
    st.stop()

f_sin = sinadef[sinadef["Anio"].isin(sel_anios) & sinadef["Departamento"].isin(sel_deptos)]
f_sie = siniestros[siniestros["Anio"].isin(sel_anios) & siniestros["Departamento"].isin(sel_deptos)]
f_per = personas[personas["Anio"].isin(sel_anios) & personas["Departamento"].isin(sel_deptos)]
f_dm = depto_mes[depto_mes["Anio"].isin(sel_anios) & depto_mes["Departamento"].isin(sel_deptos)]
fallecidos_onsv = f_per[f_per["Gravedad"].astype(str).str.contains("FALLEC", na=False)]

if any(a >= 2024 for a in sel_anios):
    st.sidebar.warning("Incluye 2024-2025: el ONSV aún es preliminar en esos años y registra menos "
                       "fallecidos que el SINADEF, lo que reduce la correlación.")
st.sidebar.caption(
    "Periodo común de ambas fuentes: enero 2021 a diciembre 2025 (ONSV consolidado hasta 2023). "
    "SINADEF registra el departamento de domicilio; el ONSV, el del siniestro."
)

# ---------------------------------------------------------------------------
# Encabezado
# ---------------------------------------------------------------------------
st.title("Mortalidad por siniestros de tránsito en el Perú, 2021-2025")
st.markdown(
    "**Modelo de Big Data Analytics** que integra dos datos abiertos: las defunciones certificadas en el "
    "**SINADEF (MINSA)** y los siniestros fatales del **Observatorio Nacional de Seguridad Vial (ONSV - MTC)**. "
    "Niveles de investigación: **descriptivo** y **relacional**."
)

k1, k2, k3, k4 = st.columns(4)
k1.metric("Defunciones por tránsito (SINADEF)", f"{len(f_sin):,}")
k2.metric("Fallecidos en siniestros (ONSV)", f"{int(f_sie['CantidadFallecidos'].sum()):,}")
k3.metric("Siniestros fatales (ONSV)", f"{len(f_sie):,}")
edad_med = pd.to_numeric(f_sin["EdadAnios"], errors="coerce").median()
k4.metric("Edad mediana del fallecido (SINADEF)", f"{edad_med:.0f} años" if pd.notna(edad_med) else "-")

tab_desc, tab_rel, tab_datos = st.tabs(["Nivel descriptivo", "Nivel relacional", "Datos y metodología"])

# ---------------------------------------------------------------------------
# NIVEL DESCRIPTIVO
# ---------------------------------------------------------------------------
with tab_desc:
    st.subheader("¿Cuántas personas mueren por siniestros de tránsito, dónde, cuándo y quiénes son?")
    st.caption("Modelo: estadística descriptiva (frecuencias, porcentajes, media, mediana, desviación estándar, percentiles e IC 95 %).")

    # Evolución mensual: las dos fuentes
    mensual = (f_dm.groupby("MesInicio", as_index=False)[["MuertesSinadef", "FallecidosOnsv"]].sum()
               .rename(columns={"MuertesSinadef": "SINADEF (MINSA)", "FallecidosOnsv": "ONSV (MTC)"})
               .melt(id_vars="MesInicio", var_name="Fuente", value_name="Fallecidos"))
    fig = px.line(mensual, x="MesInicio", y="Fallecidos", color="Fuente", color_discrete_map=COLORES,
                  title="Fallecidos por mes según fuente", markers=False)
    fig.update_traces(line_width=2, hovertemplate="%{y:,}")
    fig.update_layout(xaxis_title=None, yaxis_title="Fallecidos")
    st.plotly_chart(estilo(fig), width="stretch")

    c1, c2 = st.columns(2)
    with c1:
        por_depto = (f_dm.groupby("Departamento", as_index=False)[["MuertesSinadef", "FallecidosOnsv"]].sum()
                     .sort_values("MuertesSinadef"))
        fig = go.Figure()
        fig.add_bar(y=por_depto["Departamento"], x=por_depto["MuertesSinadef"], orientation="h",
                    name="SINADEF (MINSA)", marker_color=AZUL)
        fig.add_bar(y=por_depto["Departamento"], x=por_depto["FallecidosOnsv"], orientation="h",
                    name="ONSV (MTC)", marker_color=NARANJA)
        fig.update_layout(title="Fallecidos por departamento", barmode="group", bargap=0.25, bargroupgap=0.1,
                          xaxis_title="Fallecidos", yaxis_title=None)
        st.plotly_chart(estilo(fig, 640), width="stretch")
    with c2:
        por_mes = f_sin.groupby("Mes").size().reindex(range(1, 13), fill_value=0).reset_index(name="Fallecidos")
        por_mes["Mes"] = [MESES[m - 1] for m in por_mes["Mes"]]
        fig = px.bar(por_mes, x="Mes", y="Fallecidos", title="Defunciones por mes del año (SINADEF)",
                     color_discrete_sequence=[AZUL])
        fig.update_traces(hovertemplate="%{x}: %{y:,}<extra></extra>")
        fig.update_layout(xaxis_title=None)
        st.plotly_chart(estilo(fig, 300), width="stretch")

        hora = f_sie.groupby("Hora").size().reindex(range(24), fill_value=0).reset_index(name="Siniestros")
        fig = px.bar(hora, x="Hora", y="Siniestros", title="Siniestros fatales por hora del día (ONSV)",
                     color_discrete_sequence=[NARANJA])
        fig.update_traces(hovertemplate="%{x}:00 h: %{y:,}<extra></extra>")
        fig.update_layout(xaxis=dict(dtick=2, title="Hora"))
        st.plotly_chart(estilo(fig, 300), width="stretch")

    st.markdown("#### Perfil del fallecido (SINADEF)")
    c1, c2, c3 = st.columns(3)
    with c1:
        st.plotly_chart(barras_h(porcentajes(f_sin["Sexo"], "Sexo"), "Sexo", "Sexo", alto=260), width="stretch")
    with c2:
        edad = porcentajes(f_sin["GrupoEdad"], "Grupo de edad")
        edad["orden"] = edad["Grupo de edad"].map({g: i for i, g in enumerate(ORDEN_EDAD)})
        fig = px.bar(edad.sort_values("orden"), x="Grupo de edad", y="Fallecidos", text="%",
                     title="Grupo de edad", color_discrete_sequence=[AZUL])
        fig.update_traces(texttemplate="%{text} %", textposition="outside", cliponaxis=False)
        fig.update_layout(xaxis_title=None)
        st.plotly_chart(estilo(fig, 260), width="stretch")
    with c3:
        st.plotly_chart(barras_h(porcentajes(f_sin["TipoLugar"], "Lugar"), "Lugar", "Lugar de fallecimiento", alto=260),
                        width="stretch")

    st.markdown("#### Edad de los fallecidos: medidas de tendencia central, dispersión e IC 95 %")
    tabla_edad = pd.DataFrame([
        {"Fuente": "SINADEF (defunciones por tránsito)", **resumen_edad(f_sin["EdadAnios"])},
        {"Fuente": "ONSV (personas fallecidas)", **resumen_edad(fallecidos_onsv["EdadAnios"])},
    ])
    st.dataframe(tabla_edad, hide_index=True, width="stretch")

    st.markdown("#### Características del siniestro (ONSV)")
    c1, c2 = st.columns(2)
    with c1:
        clase = f_sie["ClaseSiniestro"].fillna("NO REGISTRADO").value_counts().rename_axis("Clase").reset_index(name="Siniestros")
        clase["%"] = (100 * clase["Siniestros"] / clase["Siniestros"].sum()).round(1)
        clase = clase.rename(columns={"Siniestros": "Fallecidos"})  # reutiliza el formato de barras
        fig = barras_h(clase.head(10), "Clase", "Clase de siniestro (% de siniestros fatales)", NARANJA, 360)
        fig.update_layout(xaxis_title="Siniestros fatales")
        st.plotly_chart(fig, width="stretch")
    with c2:
        tipo = porcentajes(fallecidos_onsv["TipoPersona"], "Tipo de persona")
        st.plotly_chart(barras_h(tipo, "Tipo de persona", "Rol de la persona fallecida", NARANJA, 360),
                        width="stretch")

    st.markdown("#### Mapa de siniestros fatales (ONSV)")
    mapa = f_sie.dropna(subset=["Latitud", "Longitud"])
    mapa = mapa[mapa["Latitud"].between(-19, 0.5) & mapa["Longitud"].between(-82, -68)]
    st.map(mapa, latitude="Latitud", longitude="Longitud", color=NARANJA + "99", size=800)
    st.caption(f"{len(mapa):,} siniestros con coordenadas válidas.")

# ---------------------------------------------------------------------------
# NIVEL RELACIONAL
# ---------------------------------------------------------------------------
with tab_rel:
    st.subheader("¿Los fallecidos que registra el ONSV (PNP) se asocian con las defunciones por tránsito que certifica el SINADEF?")
    st.caption("Modelo: correlación de Spearman. H0: ρ = 0 (no hay asociación). H1: ρ ≠ 0. Nivel de significancia: 0.05.")

    unidad = st.radio("Unidad de análisis", ["Departamento × mes", "Departamento (total del periodo)"], horizontal=True)
    por_mes = unidad.startswith("Departamento ×")
    if por_mes:
        base = f_dm.copy()
        base["Etiqueta"] = base["Departamento"] + " " + base["MesInicio"].dt.strftime("%m/%Y")
    else:
        base = f_dm.groupby("Departamento", as_index=False)[["MuertesSinadef", "FallecidosOnsv", "SiniestrosOnsv"]].sum()
        base["Etiqueta"] = base["Departamento"]

    x, y = base["FallecidosOnsv"], base["MuertesSinadef"]
    if len(base) < 3 or x.nunique() < 2 or y.nunique() < 2:
        st.info("Con los filtros elegidos no hay suficientes datos para calcular la correlación.")
    else:
        rho, p = spearmanr(x, y)
        fuerza = "muy fuerte" if abs(rho) >= 0.8 else "fuerte" if abs(rho) >= 0.6 else "moderada" if abs(rho) >= 0.4 else "débil" if abs(rho) >= 0.2 else "muy débil o nula"
        sentido = "positiva" if rho > 0 else "negativa"

        m1, m2, m3 = st.columns(3)
        m1.metric("ρ de Spearman", f"{rho:.3f}")
        m2.metric("p-valor", "< 0.001" if p < 0.001 else f"{p:.3f}")
        m3.metric("n (observaciones)", f"{len(base):,}")

        decision = "se **rechaza H0**" if p < 0.05 else "**no se rechaza H0**"
        st.success(
            f"Correlación **{sentido} {fuerza}** (ρ = {rho:.3f}); como p {'<' if p < 0.05 else '≥'} 0.05, {decision}. "
            + ((("Los departamentos y meses" if por_mes else "Los departamentos") +
                " con más fallecidos registrados por el ONSV también tienen más defunciones "
                "por tránsito en el SINADEF.") if p < 0.05 and rho > 0 else
               "No hay evidencia suficiente de asociación con los filtros elegidos.")
        )
        st.caption("Correlación no implica causalidad: indica que ambas fuentes se mueven juntas, no que una cause la otra.")

        fig = px.scatter(base, x="FallecidosOnsv", y="MuertesSinadef", hover_name="Etiqueta",
                         color_discrete_sequence=[AZUL], opacity=0.6,
                         labels={"FallecidosOnsv": "Fallecidos registrados por el ONSV",
                                 "MuertesSinadef": "Defunciones por tránsito en SINADEF"},
                         title="Relación entre ambas fuentes")
        fig.update_traces(marker=dict(size=9, line=dict(width=1, color="white")))
        tope = max(x.max(), y.max())
        fig.add_trace(go.Scatter(x=[0, tope], y=[0, tope], mode="lines", name="Coincidencia exacta (y = x)",
                                 line=dict(color="gray", dash="dot", width=1.5), hoverinfo="skip"))
        st.plotly_chart(estilo(fig, 460), width="stretch")
        st.caption(("Cada punto es un departamento en un mes. " if por_mes else "Cada punto es un departamento (total del periodo). ")
                   + "Por encima de la línea punteada, el SINADEF certificó más muertes que las registradas por el ONSV; "
                   "por debajo, al revés.")

    st.markdown("#### Concordancia entre fuentes por departamento")
    conc = f_dm.groupby("Departamento", as_index=False)[["MuertesSinadef", "FallecidosOnsv"]].sum()
    conc["Diferencia (SINADEF - ONSV)"] = conc["MuertesSinadef"] - conc["FallecidosOnsv"]
    conc["SINADEF / ONSV"] = (conc["MuertesSinadef"] / conc["FallecidosOnsv"].replace(0, np.nan)).round(2)
    conc = conc.rename(columns={"MuertesSinadef": "Defunciones SINADEF", "FallecidosOnsv": "Fallecidos ONSV"})
    st.dataframe(conc.sort_values("Defunciones SINADEF", ascending=False), hide_index=True, width="stretch")
    st.caption("Una razón mayor que 1 indica que el SINADEF certificó más muertes que las que registró el ONSV "
               "(por ejemplo, personas que fallecen días después en un hospital); menor que 1, lo contrario. "
               "Parte de la diferencia se debe a que SINADEF usa el departamento de domicilio.")

# ---------------------------------------------------------------------------
# DATOS Y METODOLOGÍA
# ---------------------------------------------------------------------------
with tab_datos:
    st.subheader("Fuentes, integración y metodología")
    st.markdown(
        """
| Fuente | Qué aporta | Registros usados |
|---|---|---|
| **SINADEF – MINSA** (Plataforma Nacional de Datos Abiertos) | Defunciones certificadas: edad, sexo, seguro, lugar de fallecimiento, causa CIE-10 | Muerte violenta = accidente de tránsito **o** causa básica CIE-10 V01–V89 |
| **ONSV – MTC** (onsv.gob.pe/datosabiertos) | Siniestros fatales: fecha, hora, clase, vía, causa, coordenadas; personas involucradas | Siniestros y personas de enero 2021 a diciembre 2025 |

**Arquitectura:** archivos abiertos → ETL con SSIS (y Python para los Excel del ONSV) → data mart DMSinadef en SQL Server
(constelación: `THDefunciones`, `THSiniestrosFatales` y `THPersonasSiniestro` comparten `DimTiempo` y `DimUbicacion`) →
vistas analíticas → exportación a CSV → esta aplicación web (Streamlit Community Cloud) y el dashboard de Power BI.

**Integración:** las fuentes se unen por **nombre de departamento y mes**, no por ubigeo (SINADEF usa el código de RENIEC).

**Limitaciones:** SINADEF registra el departamento de **domicilio** del fallecido y el ONSV el lugar del **siniestro**; los datos
del ONSV de 2024 y 2025 son preliminares (por eso el análisis principal usa 2021–2023); el SINADEF se completa con
registros tardíos; quien fallece días después del siniestro puede no figurar en el registro policial.
        """
    )
    st.markdown("#### Descargar los datos de la aplicación")
    for nombre, df in {"transito_depto_mes.csv": depto_mes, "transito_sinadef.csv": sinadef,
                       "onsv_siniestros.csv": siniestros}.items():
        st.download_button(f"Descargar {nombre}", df.to_csv(index=False).encode("utf-8"), file_name=nombre, mime="text/csv")
