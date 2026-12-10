"""
SINADEF Analytics - Mortalidad por siniestros de tránsito en el Perú, 2021-2025
Modelo de Big Data Analytics: SINADEF (MINSA) + Observatorio Nacional de Seguridad Vial (ONSV - MTC)

Niveles de investigación: DESCRIPTIVO (estadística descriptiva) y
RELACIONAL (correlación de Spearman, con prueba de hipótesis).

Ejecutar localmente:   streamlit run app.py
Datos: carpeta data/ (generada con etl/03_exportar_datos.py)
"""
import json
import unicodedata
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from scipy.stats import pearsonr, spearmanr

st.set_page_config(page_title="SINADEF Analytics", page_icon="📈", layout="wide",
                   initial_sidebar_state="auto")

DATA = Path(__file__).parent / "data"

# ---------------------------------------------------------------------------
# Paleta y constantes
# ---------------------------------------------------------------------------
NAVY = "#0f1d3a"
AZUL = "#2563eb"       # SINADEF
NARANJA = "#f08a24"    # ONSV
ROJO = "#c2410c"
VIOLETA = "#7c3aed"
VERDE = "#0f766e"
GRIS = "#94a3b8"
SECUENCIAL = ["#fff3c4", "#fdd48a", "#f9a25b", "#ef6c3a", "#d33b2c", "#8e0b25"]
CATEGORICA = ["#2563eb", "#f08a24", "#0f766e", "#7c3aed", "#e11d48", "#0891b2",
              "#ca8a04", "#4b5563", "#9333ea", "#65a30d"]
MESES = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Set", "Oct", "Nov", "Dic"]
ORDEN_EDAD = ["MENOR DE 1", "1-4", "5-14", "15-29", "30-44", "45-59", "60-79", "80+", "NO REGISTRADO"]
ABREV = {"AMAZONAS": "AMA", "ANCASH": "ANC", "APURIMAC": "APU", "AREQUIPA": "ARE", "AYACUCHO": "AYA",
         "CAJAMARCA": "CAJ", "CALLAO": "CAL", "CUSCO": "CUS", "HUANCAVELICA": "HUV", "HUANUCO": "HUC",
         "ICA": "ICA", "JUNIN": "JUN", "LA LIBERTAD": "LIB", "LAMBAYEQUE": "LAM", "LIMA": "LIM",
         "LORETO": "LOR", "MADRE DE DIOS": "MDD", "MOQUEGUA": "MOQ", "PASCO": "PAS", "PIURA": "PIU",
         "PUNO": "PUN", "SAN MARTIN": "SAM", "TACNA": "TAC", "TUMBES": "TUM", "UCAYALI": "UCA"}
# El mapa base de plotly se sirve desde static/ (no depende del CDN de plotly)
PLOTLY_CFG = {"displayModeBar": False, "responsive": True}
PLOTLY_CFG_MAPA = {**PLOTLY_CFG, "topojsonURL": "app/static/"}

# ---------------------------------------------------------------------------
# Estilo (diseño tipo tablero, responsive)
# ---------------------------------------------------------------------------
st.markdown(f"""
<style>
.stApp {{background:#f4f6fb;}}
.block-container {{padding-top:3rem; padding-bottom:2rem; max-width:1500px;}}
[data-testid="stSidebar"] {{background:{NAVY};}}
[data-testid="stSidebar"] [data-testid="stButtonGroup"] button[aria-checked="false"],
[data-testid="stSidebar"] [data-testid="stButtonGroup"] button[aria-pressed="false"] {{background:#16284d; color:#e6ecf7;}}
[data-testid="stSidebar"] hr {{border-color:#2b3f6b;}}
.marca {{display:flex; align-items:center; gap:10px; font-weight:800; font-size:1.15rem; color:#fff; margin:-8px 0 6px;}}
.marca .ico {{background:{AZUL}; border-radius:9px; width:34px; height:34px; display:flex; align-items:center;
             justify-content:center; font-size:18px;}}
.migas {{color:#64748b; font-size:.82rem; margin-bottom:2px;}}
.titulo {{font-size:1.9rem !important; font-weight:800; color:{NAVY}; line-height:1.15; margin:0;}}
.subtitulo {{color:#475569; font-size:.92rem; margin:2px 0 10px;}}
.chips {{display:flex; flex-wrap:wrap; gap:6px; margin-bottom:6px;}}
.chip {{background:#fff; border:1px solid #dbe2ef; border-radius:999px; padding:2px 10px; font-size:.78rem; color:#334155;}}
.chip.ok {{background:#dcfce7; border-color:#bbf7d0; color:#166534; font-weight:700;}}
.chip.desc {{background:#e0ecff; border-color:#c7dafe; color:#1e40af; font-weight:700;}}
.chip.rel {{background:#f3e8ff; border-color:#e9d5ff; color:#6b21a8; font-weight:700;}}
.kpis {{display:grid; grid-template-columns:repeat(auto-fit,minmax(150px,1fr)); gap:12px; margin:10px 0 14px;}}
.kpi {{background:#fff; border:1px solid #e3e8f2; border-radius:14px; padding:12px 14px; min-width:0;}}
.kpi .cab {{display:flex; align-items:center; gap:8px; color:#334155; font-size:.82rem;}}
.kpi .dot {{width:22px; height:22px; border-radius:7px; display:flex; align-items:center; justify-content:center;}}
.kpi .dot i {{width:9px; height:9px; border-radius:3px; display:block;}}
.kpi .fila {{display:flex; align-items:flex-end; justify-content:space-between; gap:6px; margin-top:6px;}}
.kpi .val {{font-size:1.65rem; font-weight:800; color:{NAVY}; line-height:1.1; white-space:nowrap;}}
.kpi .sub {{color:#64748b; font-size:.74rem; margin-top:4px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;}}
.kpi svg {{flex-shrink:1; min-width:0; max-width:45%; height:auto;}}
.nivel {{display:flex; flex-wrap:wrap; align-items:center; gap:8px; margin:4px 0 2px;}}
.nivel .tag {{border-radius:6px; padding:2px 9px; font-size:.75rem; font-weight:800; letter-spacing:.3px; text-transform:uppercase;}}
.nivel .tag.desc {{background:#e0ecff; color:#1e40af;}}
.nivel .tag.rel {{background:#f3e8ff; color:#6b21a8;}}
.nivel .modelo {{color:#475569; font-size:.82rem;}}
.pregunta {{font-size:1.05rem; font-weight:700; color:{NAVY}; margin:2px 0 8px;}}
.rank {{display:flex; flex-direction:column; gap:9px; max-height:520px; overflow-y:auto; padding-right:6px;}}
.rank .it {{display:grid; grid-template-columns:22px 1fr auto; align-items:center; column-gap:8px;}}
.rank .n {{color:#64748b; font-size:.8rem;}}
.rank .nom {{font-size:.86rem; color:#1e293b;}}
.rank .v {{font-size:.86rem; color:#1e293b; font-weight:600; text-align:right;}}
.rank .bar {{grid-column:2 / 3; height:6px; background:#eef1f6; border-radius:4px; margin-top:3px;}}
.rank .bar i {{display:block; height:6px; border-radius:4px;}}
.rank .titrank {{font-size:.72rem; font-weight:800; letter-spacing:.6px; color:#475569; text-transform:uppercase;}}
.tarjeta-osc {{background:{NAVY}; color:#e6ecf7; border-radius:14px; padding:16px 18px;}}
.tarjeta-osc .et {{font-size:.72rem; letter-spacing:.6px; text-transform:uppercase; color:#93c5fd; font-weight:700;}}
.tarjeta-osc .big {{font-size:2.2rem; font-weight:800; color:#fff; margin:2px 0 6px;}}
.tarjeta-osc .txt {{font-size:.86rem; line-height:1.4;}}
.tarjeta-osc .grid {{display:grid; grid-template-columns:1fr 1fr; gap:10px 14px; margin-top:12px;}}
.tarjeta-osc .grid b {{display:block; color:#fff; font-size:1.1rem;}}
.tarjeta-osc .grid span {{font-size:.7rem; letter-spacing:.5px; text-transform:uppercase; color:#cbd5e1;}}
.lectura {{background:#f1f5fb; border:1px solid #e2e8f0; border-radius:12px; padding:12px 14px; font-size:.88rem; color:#334155;}}
.lectura b.big {{display:block; font-size:1.7rem; color:{VIOLETA};}}
div[data-testid="stVerticalBlockBorderWrapper"] {{background:#fff; border-radius:14px;}}
.stTabs [data-baseweb="tab-list"] {{gap:4px; background:#eef1f7; padding:4px; border-radius:10px; flex-wrap:wrap;}}
.stTabs [data-baseweb="tab"] {{border-radius:8px; padding:6px 12px; height:auto; background:transparent;}}
.stTabs [aria-selected="true"] {{background:#fff; box-shadow:0 1px 2px rgba(15,29,58,.12);}}
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] {{display:none;}}
@media (max-width: 640px) {{
  .titulo {{font-size:1.4rem;}}
  .kpis {{grid-template-columns:1fr 1fr; gap:8px;}}
  .kpi .val {{font-size:1.25rem;}}
  .kpi svg {{display:none;}}
  .tarjeta-osc .big {{font-size:1.7rem;}}
  .block-container {{padding-left:.8rem; padding-right:.8rem;}}
}}
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------
def norm(texto) -> str:
    """Mayúsculas y sin tildes: une nombres de SINADEF, ONSV y el mapa."""
    if pd.isna(texto):
        return "SIN REGISTRO"
    t = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode()
    return " ".join(t.upper().split())


def miles(v) -> str:
    return f"{v:,.0f}" if pd.notna(v) else "–"


def pct(v, dec=1, signo=False) -> str:
    if pd.isna(v) or np.isinf(v):
        return "–"
    return f"{v:+.{dec}f} %" if signo else f"{v:.{dec}f} %"


def spark(valores, color) -> str:
    v = [float(x) for x in valores if pd.notna(x)]
    if len(v) < 2:
        return ""
    lo, hi = min(v), max(v)
    rango = (hi - lo) or 1
    pts = " ".join(f"{i * 70 / (len(v) - 1):.1f},{26 - (x - lo) / rango * 22:.1f}" for i, x in enumerate(v))
    return (f'<svg width="72" height="30" viewBox="0 0 72 30"><polyline points="{pts}" fill="none" '
            f'stroke="{color}" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round"/></svg>')


def kpis(items):
    """items: lista de (etiqueta, valor, subtítulo, color, serie_sparkline)."""
    html = ['<div class="kpis">']
    for et, val, sub, color, serie in items:
        html.append(
            f'<div class="kpi"><div class="cab"><span class="dot" style="background:{color}22"><i style="background:{color}"></i></span>{et}</div>'
            f'<div class="fila"><div class="val">{val}</div>{spark(serie, color) if serie is not None else ""}</div>'
            f'<div class="sub" title="{sub}">{sub}</div></div>')
    html.append("</div>")
    st.markdown("".join(html), unsafe_allow_html=True)


def encabezado(migas, titulo, subtitulo, chips):
    chips_html = "".join(f'<span class="chip {c}">{t}</span>' for t, c in chips)
    st.markdown(f'<div class="migas">{migas}</div><div class="titulo">{titulo}</div>'
                f'<div class="subtitulo">{subtitulo}</div><div class="chips">{chips_html}</div>',
                unsafe_allow_html=True)


def nivel(tipo, modelo, pregunta):
    clase, texto = ("desc", "Nivel descriptivo") if tipo == "desc" else ("rel", "Nivel relacional")
    st.markdown(f'<div class="nivel"><span class="tag {clase}">{texto}</span>'
                f'<span class="modelo">Modelo cuantitativo: {modelo}</span></div>'
                f'<div class="pregunta">{pregunta}</div>', unsafe_allow_html=True)


def ranking(df, col_nombre, col_valor, titulo, fmt=miles, colores=None, n=None):
    d = df.sort_values(col_valor, ascending=False)
    if n:
        d = d.head(n)
    tope = d[col_valor].abs().max() or 1
    pal = colores or ["#8e0b25", "#d33b2c", "#ef6c3a", "#f9a25b", "#fdd48a"]
    filas = [f'<div class="titrank">{titulo}</div>']
    for i, (_, r) in enumerate(d.iterrows(), start=1):
        ancho = max(2, abs(r[col_valor]) / tope * 100)
        color = pal[min(len(pal) - 1, int((i - 1) / max(1, len(d)) * len(pal)))]
        filas.append(f'<div class="it"><span class="n">{i}</span><span class="nom">{str(r[col_nombre]).title()}</span>'
                     f'<span class="v">{fmt(r[col_valor])}</span><span></span>'
                     f'<span class="bar"><i style="width:{ancho:.1f}%;background:{color}"></i></span></div>')
    st.markdown('<div class="rank">' + "".join(filas) + "</div>", unsafe_allow_html=True)


def estilo(fig, alto=360, leyenda=True):
    fig.update_layout(
        height=alto, margin=dict(l=8, r=8, b=8, t=(72 if leyenda else 46) if fig.layout.title.text else (36 if leyenda else 14)),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, Segoe UI, Arial, sans-serif", size=12, color="#334155"),
        title=dict(x=0, xanchor="left", font=dict(size=15, color=NAVY)),
        legend=dict(orientation="h", yanchor="bottom", y=1.01, xanchor="left", x=0, title=None) if leyenda else None,
        showlegend=leyenda, hoverlabel=dict(bgcolor="white"),
    )
    fig.update_xaxes(showgrid=False, linecolor="#cbd5e1")
    fig.update_yaxes(gridcolor="rgba(148,163,184,0.25)", zerolinecolor="#cbd5e1")
    return fig


def grafico(fig, key=None, **kw):
    return st.plotly_chart(fig, width="stretch", config=PLOTLY_CFG, key=key, **kw)


@st.cache_data
def geo_peru():
    ruta = DATA / "peru_departamentos.geojson"
    if not ruta.exists():
        return None, None
    g = json.loads(ruta.read_text(encoding="utf-8"))
    for f in g["features"]:                 # plotly (d3-geo) dibuja bien solo anillos en sentido horario
        geom = f["geometry"]
        polis = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
        for poli in polis:
            for k, anillo in enumerate(poli):
                area = sum(x1 * y2 - x2 * y1 for (x1, y1, *_), (x2, y2, *_) in zip(anillo, anillo[1:] + anillo[:1]))
                horario = area < 0
                if (k == 0 and not horario) or (k > 0 and horario):
                    anillo.reverse()
    centros = {}
    for f in g["features"]:
        geom = f["geometry"]
        polis = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
        anillo = max((p[0] for p in polis), key=len)
        xs, ys = zip(*[(c[0], c[1]) for c in anillo])
        centros[f["properties"]["NOMBDEP"]] = (float(np.mean(xs)), float(np.mean(ys)))
    centros["LIMA"] = (-76.6, -11.9)      # separa las etiquetas de Lima y Callao
    centros["CALLAO"] = (-77.45, -12.0)
    return g, centros


def mapa(df, valor, titulo_color, escala=SECUENCIAL, rango=None, seleccion=None, key=None, fmt=",.0f", alto=520, log=None):
    """Mapa coroplético por departamento. df: columnas Departamento y valor."""
    geo, centros = geo_peru()
    if geo is None:
        st.info("Falta data/peru_departamentos.geojson para dibujar el mapa.")
        return None
    d = df[df["Departamento"].isin(ABREV)].copy()
    v = d[valor].astype(float)
    # Lima concentra muchas más muertes: en conteos se colorea en escala logarítmica para ver al resto
    if log is None:
        log = rango is None and v.min() >= 0 and v.max() > 20 * max(v.median(), 1)
    z = np.log10(v.clip(lower=0) + 1) if log else v
    barra = dict(title=dict(text=titulo_color, side="right"), thickness=10, len=0.6, x=0.98)
    if log:
        marcas = [m for m in [1, 10, 100, 1_000, 10_000, 100_000, 1_000_000] if m <= v.max() * 1.01]
        barra.update(tickvals=np.log10(np.array(marcas) + 1), ticktext=[f"{m:,}" for m in marcas])
    fig = go.Figure(go.Choropleth(
        geojson=geo, featureidkey="properties.NOMBDEP", locations=d["Departamento"], z=z,
        colorscale=[[i / (len(escala) - 1), c] for i, c in enumerate(escala)],
        zmin=rango[0] if rango else None, zmax=rango[1] if rango else None,
        marker_line_color="white", marker_line_width=0.8, customdata=np.stack([d["Departamento"], v], axis=1),
        colorbar=barra,
        hovertemplate="<b>%{customdata[0]}</b><br>" + titulo_color + ": %{customdata[1]:" + fmt + "}<extra></extra>",
    ))
    if seleccion and seleccion in ABREV:
        sel = d[d["Departamento"] == seleccion]
        fig.add_trace(go.Choropleth(geojson=geo, featureidkey="properties.NOMBDEP", locations=sel["Departamento"],
                                    z=[0] * len(sel), colorscale=[[0, "rgba(0,0,0,0)"], [1, "rgba(0,0,0,0)"]],
                                    showscale=False, marker_line_color=NAVY, marker_line_width=3, hoverinfo="skip"))
    lon, lat, txt = zip(*[(centros[dep][0], centros[dep][1], ab) for dep, ab in ABREV.items() if dep in centros])
    fig.add_trace(go.Scattergeo(lon=lon, lat=lat, text=txt, mode="text", hoverinfo="skip",
                                textfont=dict(size=9, color="#1e293b")))
    fig.update_geos(visible=False, bgcolor="rgba(0,0,0,0)", projection_type="mercator",
                    lonaxis_range=[-81.6, -68.4], lataxis_range=[-18.6, 0.2])
    fig.update_layout(height=alto, margin=dict(l=0, r=0, t=0, b=0), paper_bgcolor="rgba(0,0,0,0)",
                      showlegend=False, dragmode=False)
    return st.plotly_chart(fig, width="stretch", config=PLOTLY_CFG_MAPA, key=key,
                           on_select="rerun", selection_mode="points")


def clic_mapa(evento, clave_filtro, opciones):
    """Clic en un departamento del mapa -> aplica el filtro de departamento."""
    try:
        puntos = evento.selection.points if evento else []
    except AttributeError:
        puntos = []
    if not puntos:
        return
    p = puntos[0]
    dep = p.get("location") or (p.get("customdata") or [None])[0]
    firma = f"{clave_filtro}:{dep}"
    if dep in opciones and st.session_state.get("_ultimo_clic") != firma:
        st.session_state["_ultimo_clic"] = firma
        st.session_state["_pendiente_" + clave_filtro] = dep
        st.rerun()


def correlacion(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    if len(x) < 3 or np.unique(x).size < 2 or np.unique(y).size < 2:
        return None
    r, p = pearsonr(x, y)
    rho, p_s = spearmanr(x, y)
    pendiente, intercepto = np.polyfit(x, y, 1)
    return dict(r=r, p=p, rho=rho, p_s=p_s, r2=r ** 2, pendiente=pendiente, intercepto=intercepto, n=len(x))


def fuerza(r):
    a = abs(r)
    return ("muy fuerte" if a >= .8 else "fuerte" if a >= .6 else "moderada" if a >= .4
            else "débil" if a >= .2 else "muy débil o nula")


def tarjeta_correlacion(c, texto, extra):
    p_txt = "< 0.001" if c["p"] < 0.001 else f"{c['p']:.3f}"
    decision = "Se rechaza H₀" if c["p"] < 0.05 else "No se rechaza H₀"
    celdas = "".join(f"<div><span>{k}</span><b>{v}</b></div>" for k, v in
                     [("R²", f"{c['r2']:.2f}"), ("Pendiente", f"{c['pendiente']:.2f}"),
                      ("p-valor", p_txt), ("Spearman (rho)", f"{c['rho']:.2f}")] + extra)
    st.markdown(
        f'<div class="tarjeta-osc"><div class="et">Correlación de Pearson</div>'
        f'<div class="big">r = {c["r"]:.2f}</div><div class="txt">{texto}<br><br>'
        f'<b>H₀:</b> ρ = 0 (no hay relación) · α = 0.05 → <b>{decision}</b>.</div>'
        f'<div class="grid">{celdas}</div></div>', unsafe_allow_html=True)


def dispersion(df, xcol, ycol, etiqueta, xt, yt, color=AZUL, alto=440):
    c = correlacion(df[xcol], df[ycol])
    fig = go.Figure()
    fig.add_scatter(x=df[xcol], y=df[ycol], mode="markers", text=df[etiqueta], name="Observaciones",
                    marker=dict(size=8, color=color, opacity=0.55, line=dict(width=1, color="white")),
                    hovertemplate="<b>%{text}</b><br>" + xt + ": %{x:,}<br>" + yt + ": %{y:,}<extra></extra>")
    if c:
        xs = np.linspace(df[xcol].min(), df[xcol].max(), 50)
        fig.add_scatter(x=xs, y=c["intercepto"] + c["pendiente"] * xs, mode="lines", name="Recta de regresión",
                        line=dict(color=ROJO, width=2), hoverinfo="skip")
    fig.update_layout(xaxis_title=xt, yaxis_title=yt)
    return estilo(fig, alto), c


def selector_anios(clave, anios, etiqueta="Año", donde=st.sidebar):
    """Fichas de año con opción 'Todos' (excluyente)."""
    opciones = ["Todos"] + [str(a) for a in anios]
    previo = clave + "_previo"
    if clave not in st.session_state:
        st.session_state[clave] = ["Todos"]
        st.session_state[previo] = ["Todos"]

    def al_cambiar():
        sel = st.session_state.get(clave) or []
        nuevos = [s for s in sel if s not in st.session_state.get(previo, [])]
        if not sel or "Todos" in nuevos:
            sel = ["Todos"]
        elif "Todos" in sel and len(sel) > 1:
            sel = [s for s in sel if s != "Todos"]
        st.session_state[clave] = sel
        st.session_state[previo] = sel

    donde.pills(etiqueta, opciones, selection_mode="multi", key=clave, on_change=al_cambiar)
    sel = st.session_state.get(clave) or ["Todos"]
    return list(anios) if "Todos" in sel else sorted(int(s) for s in sel)


def aplicar_pendiente(clave):
    pend = st.session_state.pop("_pendiente_" + clave, None)
    if pend is not None:
        st.session_state[clave] = pend


def limpiar(claves):
    for k in claves:
        st.session_state.pop(k, None)
        st.session_state.pop(k + "_previo", None)
    st.session_state.pop("_ultimo_clic", None)




@st.cache_data(show_spinner="Cargando datos de tránsito…")
def cargar_transito():
    archivos = ["transito_sinadef.csv", "onsv_siniestros.csv", "onsv_personas.csv"]
    faltan = [a for a in archivos if not (DATA / a).exists()]
    if faltan:
        return None, faltan
    sin = pd.read_csv(DATA / "transito_sinadef.csv", parse_dates=["Fecha"])
    sie = pd.read_csv(DATA / "onsv_siniestros.csv", parse_dates=["FechaSiniestro"])
    per = pd.read_csv(DATA / "onsv_personas.csv", parse_dates=["Fecha"])
    for df in (sin, sie, per):
        df["Departamento"] = df["Departamento"].map(norm)
    sie["Anio"], sie["Mes"] = sie["FechaSiniestro"].dt.year, sie["FechaSiniestro"].dt.month
    per["Anio"] = per["Fecha"].dt.year
    sie["Zona"] = sie.get("Zona", pd.Series(index=sie.index, dtype=str)).fillna("NO REGISTRADO").astype(str).str.upper()
    sie["ClaseSiniestro"] = sie["ClaseSiniestro"].fillna("NO REGISTRADO").astype(str).str.upper()
    per["Fallecido"] = per["Gravedad"].astype(str).str.upper().str.contains("FALLEC", na=False)
    return {"sinadef": sin, "siniestros": sie, "personas": per}, []


def orden_edad(valores):
    v = list(dict.fromkeys(valores))
    return sorted(v, key=lambda g: ORDEN_EDAD.index(g) if g in ORDEN_EDAD else len(ORDEN_EDAD))



def depto_mes(sin, sie, anios, deptos):
    """Tabla departamento × mes con ceros, como la vista vwTransitoDeptoMes."""
    meses = pd.date_range(f"{min(anios)}-01-01", f"{max(anios)}-12-01", freq="MS")
    meses = meses[meses.year.isin(anios)]
    grid = pd.MultiIndex.from_product([deptos, meses], names=["Departamento", "MesInicio"]).to_frame(index=False)
    s = sin.assign(MesInicio=pd.to_datetime(dict(year=sin["Anio"], month=sin["Mes"], day=1))) \
           .groupby(["Departamento", "MesInicio"]).size().rename("MuertesSinadef")
    o = sie.assign(MesInicio=pd.to_datetime(dict(year=sie["Anio"], month=sie["Mes"], day=1))) \
           .groupby(["Departamento", "MesInicio"])["CantidadFallecidos"].sum().rename("FallecidosOnsv")
    grid = grid.join(s, on=["Departamento", "MesInicio"]).join(o, on=["Departamento", "MesInicio"]).fillna(0)
    return grid



def resumen_edad(edades):
    e = pd.to_numeric(edades, errors="coerce").dropna()
    n = len(e)
    if n < 2:
        return {"n": f"{n:,}"}
    media, desv = e.mean(), e.std(ddof=1)
    margen = 1.96 * desv / np.sqrt(n)
    return {"n": f"{n:,}", "Media": round(media, 1), "Mediana": round(e.median(), 1), "Desv. estándar": round(desv, 1),
            "P25": round(e.quantile(.25), 1), "P75": round(e.quantile(.75), 1),
            "IC 95 % inferior": round(media - margen, 1), "IC 95 % superior": round(media + margen, 1)}




def barras_html(serie, titulo, subtitulo="", color=NARANJA, n=8, con_conteo=True):
    """Lista de barras horizontales con 'conteo · %', como en el tablero web."""
    t = serie.fillna("NO REGISTRADO").astype(str).str.strip().str.upper().value_counts()
    total = t.sum()
    if total == 0:
        st.info("Sin datos con los filtros elegidos.")
        return
    t = t.head(n)
    tope = t.max()
    filas = [f'<div style="font-weight:700;color:{NAVY};font-size:1rem">{titulo}</div>'
             f'<div style="color:#64748b;font-size:.75rem;margin-bottom:8px">{subtitulo}</div>']
    for nombre, v in t.items():
        p = 100 * v / total
        valor = f"{v:,} · {p:.0f} %" if con_conteo else f"{p:.0f} %"
        filas.append(
            f'<div style="display:flex;justify-content:space-between;font-size:.84rem;color:#1e293b;margin-top:7px">'
            f'<span>{nombre.capitalize()}</span><span>{valor}</span></div>'
            f'<div style="height:6px;background:#eef1f6;border-radius:4px;margin-top:3px">'
            f'<div style="width:{max(1.5, 100 * v / tope):.1f}%;height:6px;border-radius:4px;background:{color}"></div></div>')
    st.markdown("".join(filas), unsafe_allow_html=True)


def tarjeta_spearman(c, texto, extra):
    p_txt = "< 0.001" if c["p_s"] < 0.001 else f"{c['p_s']:.3f}"
    decision = "Se rechaza H₀" if c["p_s"] < 0.05 else "No se rechaza H₀"
    celdas = "".join(f"<div><span>{k}</span><b>{v}</b></div>" for k, v in
                     [("p-valor", p_txt), ("Puntos (n)", miles(c["n"]))] + extra +
                     [("Pearson r (contraste)", f"{c['r']:.2f}")])
    st.markdown(
        f'<div class="tarjeta-osc"><div class="et">Correlación de Spearman</div>'
        f'<div class="big">ρ = {c["rho"]:.2f}</div><div class="txt">{texto}<br><br>'
        f'<b>H₀:</b> ρ = 0 (no hay relación) · <b>H₁:</b> ρ ≠ 0 · α = 0.05 → <b>{decision}</b>.</div>'
        f'<div class="grid">{celdas}</div></div>', unsafe_allow_html=True)


def fuerza_rho(c):
    return fuerza(c["rho"]) if c else "–"


# ===========================================================================
# DATOS Y FILTROS
# ===========================================================================
datos, faltan = cargar_transito()
if datos is None:
    st.error("Faltan los archivos " + ", ".join(faltan) + " en la carpeta data/. "
             "Ejecuten `python etl/03_exportar_datos.py` y suban la carpeta data/ a GitHub.")
    st.stop()
sin, sie, per = datos["sinadef"], datos["siniestros"], datos["personas"]
# Solo departamentos comparables con el ONSV: se excluyen las defunciones con domicilio en el
# extranjero o sin departamento registrado (no tienen equivalente en el ONSV). Igual que vwTransitoDeptoMes.
sin = sin[sin["Departamento"].isin(set(sie["Departamento"]))]
ANIOS = sorted(int(a) for a in sie["Anio"].dropna().unique())
DEPTOS = sorted(sie["Departamento"].unique())
ZONAS = [z for z in ["URBANA", "RURAL"] if z in set(sie["Zona"])]
CLASES = sie["ClaseSiniestro"].value_counts().index.tolist()

# clics pendientes en el mapa o en las barras de año (se aplican antes de dibujar los filtros)
aplicar_pendiente("t_depto")
anio_clic = st.session_state.pop("_pendiente_anio", None)
if anio_clic is not None:
    st.session_state["t_anios"] = [str(anio_clic)]
    st.session_state["t_anios_previo"] = [str(anio_clic)]

sb = st.sidebar
sb.markdown('<div class="marca"><span class="ico">📈</span>SINADEF Analytics</div>', unsafe_allow_html=True)
sb.caption("Seguridad vial · SINADEF frente al ONSV")
sb.divider()
sb.markdown("**Filtros**")
sel_anios = selector_anios("t_anios", ANIOS)
sel_depto = sb.selectbox("Departamento", ["Todo el Perú"] + DEPTOS, key="t_depto",
                         format_func=lambda d: d if d == "Todo el Perú" else d.title(),
                         help="También pueden hacer clic en un departamento del mapa.")
sel_clase = sb.pills("Clase de siniestro (ONSV)", [c.capitalize() for c in CLASES[:7]], selection_mode="multi",
                     key="t_clase")
sel_zona = sb.segmented_control("Zona (ONSV)", ["Todas"] + [z.title() for z in ZONAS], default="Todas",
                                key="t_zona") or "Todas"
sb.button("Limpiar filtros", width="stretch", on_click=limpiar,
          args=(["t_anios", "t_zona", "t_depto", "t_clase"],))
if any(a >= 2024 for a in sel_anios):
    sb.caption("⚠️ El ONSV publica 2024–2025 como datos preliminares: la brecha de esos años refleja "
               "registros aún no consolidados.")
sb.caption("Clase de siniestro y zona solo filtran los datos del ONSV (el SINADEF no registra esos campos).")
sb.caption("Fuentes: MINSA – SINADEF · Observatorio Nacional de Seguridad Vial (ONSV – MTC). Data Mart DMSinadef.")


def filtra_onsv(df, depto=True, anios=True):
    m = pd.Series(True, index=df.index)
    if anios:
        m &= df["Anio"].isin(sel_anios)
    if sel_zona != "Todas":
        m &= df["Zona"] == sel_zona.upper()
    if sel_clase:
        m &= df["ClaseSiniestro"].isin([c.upper() for c in sel_clase])
    if depto and sel_depto != "Todo el Perú":
        m &= df["Departamento"] == sel_depto
    return df[m]


def filtra_sin(df, depto=True, anios=True):
    m = pd.Series(True, index=df.index)
    if anios:
        m &= df["Anio"].isin(sel_anios)
    if depto and sel_depto != "Todo el Perú":
        m &= df["Departamento"] == sel_depto
    return df[m]


f_sie, f_sin = filtra_onsv(sie), filtra_sin(sin)
f_per = per[per["CodigoSiniestro"].isin(f_sie["CodigoSiniestro"])]
victimas = f_per[f_per["Fallecido"]]
dm = depto_mes(filtra_sin(sin, depto=False), filtra_onsv(sie, depto=False), sel_anios, DEPTOS)
dm_sel = dm if sel_depto == "Todo el Perú" else dm[dm["Departamento"] == sel_depto]
corr = correlacion(dm_sel["FallecidosOnsv"], dm_sel["MuertesSinadef"])

ambito = "Todo el Perú" if sel_depto == "Todo el Perú" else sel_depto.title()
periodo = f"{min(sel_anios)}–{max(sel_anios)}" if len(sel_anios) > 1 else str(sel_anios[0])
muertes_sin = len(f_sin)
fallecidos = int(f_sie["CantidadFallecidos"].sum())
brecha = 100 * (muertes_sin - fallecidos) / fallecidos if fallecidos else np.nan
edades_sin = pd.to_numeric(f_sin["EdadAnios"], errors="coerce").dropna()

# ===========================================================================
# ENCABEZADO Y KPI
# ===========================================================================
chips = [(periodo, ""), (ambito, "")]
if sel_clase:
    chips.append(("Clase: " + ", ".join(sel_clase), ""))
if sel_zona != "Todas":
    chips.append(("Zona " + sel_zona.lower(), ""))
chips += [("Nivel descriptivo", "desc"), ("Nivel relacional", "rel"), ("Datos reales · DMSinadef", "ok")]
encabezado("Dashboard / Seguridad vial", f"Mortalidad por siniestros de tránsito en el Perú, {periodo}",
           "<b>Modelo de Big Data Analytics</b> que integra dos datos abiertos: las defunciones certificadas en el "
           "<b>SINADEF (MINSA)</b> y los siniestros fatales del <b>Observatorio Nacional de Seguridad Vial (ONSV – MTC)</b>. "
           "Niveles de investigación: <b>descriptivo</b> y <b>relacional</b>.", chips)

an_sin = f_sin.groupby("Anio").size().reindex(sel_anios, fill_value=0)
an_sie = f_sie.groupby("Anio").agg(Siniestros=("CodigoSiniestro", "size"),
                                   Fallecidos=("CantidadFallecidos", "sum")).reindex(sel_anios, fill_value=0)
an_brecha = 100 * (an_sin - an_sie["Fallecidos"]) / an_sie["Fallecidos"].replace(0, np.nan)
an_edad = f_sin.assign(E=pd.to_numeric(f_sin["EdadAnios"], errors="coerce")).groupby("Anio")["E"].median()
diferencia = muertes_sin - fallecidos
p_txt = ("p < 0.001" if corr["p_s"] < 0.001 else f"p = {corr['p_s']:.3f}") if corr else ""
kpis([
    ("Defunciones por tránsito (SINADEF)", miles(muertes_sin), "MuerteViolenta = tránsito o CIE-10 V01–V89",
     AZUL, an_sin.values),
    ("Fallecidos en siniestros (ONSV)", miles(fallecidos), "suma de CantidadFallecidos", NARANJA,
     an_sie["Fallecidos"].values),
    ("Siniestros fatales (ONSV)", miles(len(f_sie)), f"{periodo} · {ambito}", "#ea580c", an_sie["Siniestros"].values),
    ("Edad mediana del fallecido (SINADEF)", f"{edades_sin.median():.0f} años" if len(edades_sin) else "–",
     f"media {edades_sin.mean():.1f} años · n = {len(edades_sin):,}" if len(edades_sin) else "sin datos", VERDE,
     an_edad.values),
    ("Brecha SINADEF vs ONSV", pct(brecha, signo=True),
     f"{miles(abs(diferencia))} {'más' if diferencia >= 0 else 'menos'} en SINADEF que en ONSV", VIOLETA,
     an_brecha.values),
    ("Correlación de Spearman", f"ρ = {corr['rho']:.2f}" if corr else "–",
     f"{fuerza_rho(corr)} · {p_txt} · n = {corr['n']:,} depto-mes" if corr else "datos insuficientes", NAVY, None),
])

tab_desc, tab_rel, tab_met = st.tabs(["Nivel descriptivo", "Nivel relacional", "Datos y metodología"])

# ===========================================================================
# NIVEL DESCRIPTIVO
# ===========================================================================
with tab_desc:
    nivel("desc", "estadística descriptiva: frecuencias, porcentajes, brecha, media, mediana, desviación "
                  "estándar, percentiles e IC 95 %",
          "¿Cuántas personas mueren por siniestros de tránsito, dónde, cuándo y quiénes son?")

    # ---- Muertes por año en ambas fuentes (clic en un año para filtrar)
    with st.container(border=True):
        c1, c2 = st.columns([2.3, 1])
        todos = pd.DataFrame({
            "SINADEF": filtra_sin(sin, anios=False).groupby("Anio").size(),
            "ONSV": filtra_onsv(sie, anios=False).groupby("Anio")["CantidadFallecidos"].sum(),
        }).reindex(ANIOS).fillna(0)
        with c1:
            st.markdown("**Muertes por año en ambas fuentes**")
            st.caption("Clic en un año para filtrar · etiqueta naranja = brecha SINADEF vs ONSV · * ONSV preliminar")
            etiquetas = [f"{a}*" if a >= 2024 else str(a) for a in todos.index]
            claro = {AZUL: "#c7d7fb", NARANJA: "#fbd9b4"}   # años no seleccionados (opacidad por barra impide el clic)
            fig = go.Figure()
            for col, color in [("SINADEF", AZUL), ("ONSV", NARANJA)]:
                fig.add_bar(x=etiquetas, y=todos[col], name=col, marker_color=[color if a in sel_anios else claro[color] for a in todos.index],
                            text=todos[col], texttemplate="%{text:,}", textposition="outside",
                            customdata=list(todos.index),   # sin cliponaxis=False: impide el clic
                            hovertemplate="%{x} · " + col + ": %{y:,}<extra>clic para filtrar</extra>")
            tope = todos.values.max() if todos.values.size else 1
            for i, (a, r) in enumerate(todos.iterrows()):   # x numérico: en ejes de categoría "2021" se leería como número
                if r["ONSV"]:
                    b = 100 * (r["SINADEF"] - r["ONSV"]) / r["ONSV"]
                    fig.add_annotation(x=i, y=tope * 1.16, text=f"<b>{b:+.0f} %</b>", showarrow=False,
                                       font=dict(color="#ea580c", size=12))
            fig.update_xaxes(type="category")
            fig.update_layout(barmode="group", bargap=0.22, yaxis=dict(range=[0, tope * 1.25], showticklabels=False,
                                                                       showgrid=False))
            fig = estilo(fig, 400)
            fig.update_layout(legend=dict(x=1, xanchor="right", y=1.08))
            ev = st.plotly_chart(fig, width="stretch", config=PLOTLY_CFG, key="barras_anio",
                                 on_select="rerun", selection_mode="points")
            try:
                pts = ev.selection.points if ev else []
            except AttributeError:
                pts = []
            if pts:
                cd = pts[0].get("customdata")
                anio = int(cd[0] if isinstance(cd, (list, tuple)) else cd) if cd is not None else None
                firma = f"anio:{anio}"
                if anio in ANIOS and st.session_state.get("_ultimo_clic_anio") != firma:
                    st.session_state["_ultimo_clic_anio"] = firma
                    st.session_state["_pendiente_anio"] = anio
                    st.rerun()
        with c2:
            st.markdown(
                f'<div class="lectura"><b>Lectura</b><br>En 2021–2023 ambas fuentes registran cifras cercanas. '
                f'La base ONSV 2024–2025 es preliminar: la brecha de esos años refleja registros aún no '
                f'consolidados, no necesariamente subregistro.<br><br>'
                f'<span style="font-size:.72rem;letter-spacing:.5px">BRECHA DEL PERIODO SELECCIONADO</span>'
                f'<b class="big">{pct(brecha, signo=True)}</b>{miles(abs(diferencia))} muertes '
                f'{"más" if diferencia >= 0 else "menos"} en SINADEF que en ONSV<br><br>'
                f'<span style="font-size:.78rem">Brecha = (SINADEF − ONSV) / ONSV × 100</span></div>',
                unsafe_allow_html=True)

    # ---- Mapa departamental + ranking
    with st.container(border=True):
        dep = dm.groupby("Departamento")[["FallecidosOnsv", "MuertesSinadef"]].sum().reset_index()
        dep["Brecha %"] = 100 * (dep["MuertesSinadef"] - dep["FallecidosOnsv"]) / dep["FallecidosOnsv"].replace(0, np.nan)
        c1, c2 = st.columns([1.35, 1])
        with c1:
            st.markdown("**Mapa por departamento**")
            medida = st.segmented_control("Medida", ["Fallecidos ONSV", "Defunciones SINADEF", "Brecha %"],
                                          default="Fallecidos ONSV", key="t_medida",
                                          label_visibility="collapsed") or "Fallecidos ONSV"
            st.caption("Clic en un departamento para filtrar todo el tablero")
            if medida == "Brecha %":
                vals = dep["Brecha %"].abs().dropna()
                lim = float(np.nanpercentile(vals, 90)) if len(vals) else 100
                ev = mapa(dep, "Brecha %", "Brecha %", escala=["#2563eb", "#bfdbfe", "#f8fafc", "#fed7aa", "#c2410c"],
                          rango=(-lim, lim), seleccion=sel_depto, key="mapa_t", fmt="+.1f")
            else:
                col = "FallecidosOnsv" if medida == "Fallecidos ONSV" else "MuertesSinadef"
                ev = mapa(dep, col, medida, seleccion=sel_depto, key="mapa_t")
            clic_mapa(ev, "t_depto", DEPTOS)
        with c2:
            col = {"Fallecidos ONSV": "FallecidosOnsv", "Defunciones SINADEF": "MuertesSinadef",
                   "Brecha %": "Brecha %"}[medida]
            ranking(dep.dropna(subset=[col]), "Departamento", col, "Ranking · " + medida.lower(),
                    fmt=(lambda v: pct(v, signo=True)) if col == "Brecha %" else miles)

    # ---- Cuándo: mes y hora
    c1, c2 = st.columns(2)
    with c1, st.container(border=True):
        mm = dm_sel.groupby("MesInicio")[["MuertesSinadef", "FallecidosOnsv"]].sum().reset_index()
        fig = go.Figure()
        fig.add_scatter(x=mm["MesInicio"], y=mm["MuertesSinadef"], name="SINADEF", line=dict(color=AZUL, width=2))
        fig.add_scatter(x=mm["MesInicio"], y=mm["FallecidosOnsv"], name="ONSV", line=dict(color=NARANJA, width=2))
        fig.update_layout(title="Fallecidos por mes", hovermode="x unified")
        grafico(estilo(fig, 330))
    with c2, st.container(border=True):
        hora = f_sie.groupby("Hora").size().reindex(range(24), fill_value=0).reset_index(name="Siniestros")
        fig = px.bar(hora, x="Hora", y="Siniestros", title="Siniestros fatales por hora del día (ONSV)",
                     color_discrete_sequence=[NARANJA])
        fig.update_traces(hovertemplate="%{x}:00 h · %{y:,}<extra></extra>")
        fig.update_layout(xaxis=dict(dtick=2))
        grafico(estilo(fig, 330, leyenda=False))

    # ---- Perfil del siniestro (ONSV)
    with st.container(border=True):
        st.markdown("##### Perfil del siniestro (ONSV)")
        c1, c2, c3 = st.columns(3)
        with c1:
            barras_html(f_sie["ClaseSiniestro"], "Clase de siniestro", "ClaseSiniestro · ONSV", "#ea580c")
        with c2:
            barras_html(f_sie.get("CausaFactorPrincipal", f_sie["ClaseSiniestro"]), "Causa o factor principal",
                        "CausaFactorPrincipal · ONSV", "#475569", con_conteo=False)
        with c3:
            barras_html(victimas["TipoPersona"], "Víctimas fatales",
                        f"THPersonasSiniestro · Gravedad = FALLECIDO · {miles(len(victimas))} personas", AZUL,
                        con_conteo=False)
            sx = victimas["Sexo"].map(norm).value_counts(normalize=True) * 100
            m_, f_ = sx.get("MASCULINO", 0), sx.get("FEMENINO", 0)
            if m_ + f_:
                st.markdown(
                    f'<div style="display:flex;height:22px;border-radius:6px;overflow:hidden;font-size:.75rem;'
                    f'font-weight:700;color:#fff;margin-top:12px"><div style="width:{m_:.1f}%;background:{AZUL};'
                    f'padding:3px 6px;white-space:nowrap">Masc. {m_:.0f} %</div><div style="width:{f_:.1f}%;'
                    f'background:{NARANJA};padding:3px 6px;text-align:right;white-space:nowrap">Fem. {f_:.0f} %</div></div>',
                    unsafe_allow_html=True)

    # ---- Perfil del fallecido (SINADEF)
    with st.container(border=True):
        st.markdown("##### Perfil del fallecido (SINADEF)")
        c1, c2, c3 = st.columns(3)
        with c1:
            barras_html(f_sin["Sexo"], "Sexo", "DimPerfil · SINADEF", AZUL)
        with c2:
            ge = f_sin["GrupoEdad"].fillna("NO REGISTRADO").astype(str).str.upper().value_counts()
            ge = ge.reindex(orden_edad(ge.index))
            gp = (100 * ge / ge.sum()).reset_index()
            gp.columns = ["Grupo", "%"]
            fig = px.bar(gp, x="Grupo", y="%", text=gp["%"].map(lambda v: f"{v:.0f} %"), title="Grupo de edad",
                         color_discrete_sequence=[AZUL])
            fig.update_traces(textposition="outside", cliponaxis=False,
                              hovertemplate="%{x}: %{y:.1f} %<extra></extra>")
            fig.update_layout(xaxis_title=None, yaxis=dict(visible=False))
            grafico(estilo(fig, 280, leyenda=False))
        with c3:
            barras_html(f_sin["TipoLugar"], "Lugar de fallecimiento", "DimCircunstancia · SINADEF", VERDE)
        st.markdown("**Edad de los fallecidos: tendencia central, dispersión e intervalo de confianza al 95 %**")
        st.dataframe(pd.DataFrame([
            {"Fuente": "SINADEF (defunciones por tránsito)", **resumen_edad(f_sin["EdadAnios"])},
            {"Fuente": "ONSV (víctimas fatales)", **resumen_edad(victimas["EdadAnios"])},
        ]), hide_index=True, width="stretch")

# ===========================================================================
# NIVEL RELACIONAL
# ===========================================================================
with tab_rel:
    nivel("rel", "correlación de Spearman (ρ) con prueba de hipótesis H₀: ρ = 0 · α = 0.05 "
                 "(Pearson se muestra solo como contraste)",
          "¿Los fallecidos que registra el ONSV se asocian con las defunciones por tránsito del SINADEF, "
          "y qué tanto concuerdan por departamento?")
    unidad = st.radio("Unidad de análisis", ["Departamento × mes", "Departamento (total del periodo)"],
                      horizontal=True, key="t_unidad")
    if unidad == "Departamento × mes":
        base = dm_sel.copy()
        base["Etiqueta"] = base["Departamento"].str.title() + " " + base["MesInicio"].dt.strftime("%m/%Y")
    else:
        base = dm.groupby("Departamento")[["MuertesSinadef", "FallecidosOnsv"]].sum().reset_index()
        base["Etiqueta"] = base["Departamento"].str.title()
    c = correlacion(base["FallecidosOnsv"], base["MuertesSinadef"])
    c1, c2 = st.columns([1.6, 1])
    with c1, st.container(border=True):
        fig = go.Figure()
        fig.add_scatter(x=base["FallecidosOnsv"], y=base["MuertesSinadef"], mode="markers", text=base["Etiqueta"],
                        name="Observaciones", marker=dict(size=8, color=AZUL, opacity=0.45,
                                                          line=dict(width=1, color="white")),
                        hovertemplate="<b>%{text}</b><br>ONSV: %{x:,}<br>SINADEF: %{y:,}<extra></extra>")
        if len(base):
            tope = max(base["FallecidosOnsv"].max(), base["MuertesSinadef"].max(), 1)
            fig.add_scatter(x=[0, tope], y=[0, tope], mode="lines", name="y = x (misma cifra en ambas fuentes)",
                            line=dict(color=GRIS, dash="dash", width=1.5), hoverinfo="skip")
        if c:
            xs = np.linspace(base["FallecidosOnsv"].min(), base["FallecidosOnsv"].max(), 50)
            fig.add_scatter(x=xs, y=c["intercepto"] + c["pendiente"] * xs, mode="lines", name="Tendencia lineal",
                            line=dict(color=ROJO, width=2), hoverinfo="skip")
        if sel_depto != "Todo el Perú" and unidad != "Departamento × mes":
            s_ = base[base["Departamento"] == sel_depto]
            fig.add_scatter(x=s_["FallecidosOnsv"], y=s_["MuertesSinadef"], mode="markers+text",
                            text=s_["Etiqueta"], textposition="top center", name="Departamento seleccionado",
                            marker=dict(size=13, color="#ea580c", line=dict(width=2, color="white")))
        fig.update_layout(title="Relación SINADEF vs ONSV · cada punto es " +
                          ("un departamento-mes" if unidad == "Departamento × mes" else "un departamento"),
                          xaxis_title="Fallecidos ONSV", yaxis_title="Defunciones SINADEF")
        fig = estilo(fig, 480)
        fig.update_layout(legend=dict(y=-0.18, yanchor="top"))
        grafico(fig)
        st.caption("Por encima de la línea punteada, el SINADEF certificó más muertes que las registradas por el "
                   "ONSV; por debajo, al revés.")
    with c2:
        if c is None:
            st.info("Con los filtros elegidos no hay suficientes datos para calcular la correlación.")
        else:
            ceros = int(((base["FallecidosOnsv"] == 0) & (base["MuertesSinadef"] == 0)).sum())
            texto = (f"Correlación <b>{fuerza(c['rho'])} y {'positiva' if c['rho'] > 0 else 'negativa'}</b>: "
                     + ("los " + ("departamentos-mes" if unidad == "Departamento × mes" else "departamentos")
                        + " con más fallecidos en el ONSV también tienden a tener más defunciones por tránsito en "
                          "el SINADEF." if c["rho"] > 0 else "las dos fuentes se mueven en sentido contrario."))
            if any(a >= 2024 for a in sel_anios):
                texto += " Incluye 2024–2025, con datos ONSV preliminares."
            tarjeta_spearman(c, texto, [("Meses o deptos en cero", miles(ceros))])
            st.caption("Spearman compara rangos (posiciones), por eso no lo distorsionan los valores extremos "
                       "como Lima ni los meses en cero. Correlación no implica causalidad.")

    with c2, st.container(border=True):
        st.markdown("**Spearman por año** (departamento × mes)")
        filas = []
        for a in sel_anios:
            d_ = dm_sel[dm_sel["MesInicio"].dt.year == a]
            ca = correlacion(d_["FallecidosOnsv"], d_["MuertesSinadef"])
            if ca:
                filas.append({"Año": f"{a}*" if a >= 2024 else str(a), "ρ": ca["rho"],
                              "p-valor": "< 0.001" if ca["p_s"] < 0.001 else f"{ca['p_s']:.3f}",
                              "n": ca["n"], "Fuerza": fuerza(ca["rho"])})
        if filas:
            st.dataframe(pd.DataFrame(filas).style.format({"ρ": "{:.2f}"}), hide_index=True, width="stretch")
            st.caption("\\* ONSV preliminar.")
        else:
            st.info("Sin datos suficientes por año.")
    with st.container(border=True):
        st.markdown("**Concordancia entre fuentes por departamento**")
        conc = dm.groupby("Departamento")[["MuertesSinadef", "FallecidosOnsv"]].sum()
        conc = conc[(conc["MuertesSinadef"] > 0) | (conc["FallecidosOnsv"] > 0)]
        conc["Diferencia"] = conc["MuertesSinadef"] - conc["FallecidosOnsv"]
        conc["Brecha %"] = 100 * conc["Diferencia"] / conc["FallecidosOnsv"].replace(0, np.nan)
        conc["SINADEF / ONSV %"] = 100 * conc["MuertesSinadef"] / conc["FallecidosOnsv"].replace(0, np.nan)
        conc["Concordancia %"] = 100 * conc[["MuertesSinadef", "FallecidosOnsv"]].min(axis=1) / \
            conc[["MuertesSinadef", "FallecidosOnsv"]].max(axis=1).replace(0, np.nan)
        conc["% del total SINADEF"] = 100 * conc["MuertesSinadef"] / conc["MuertesSinadef"].sum()
        conc["% del total ONSV"] = 100 * conc["FallecidosOnsv"] / conc["FallecidosOnsv"].sum()
        conc = conc.sort_values("MuertesSinadef", ascending=False).reset_index()
        conc["Departamento"] = conc["Departamento"].str.title()
        conc = conc.rename(columns={"MuertesSinadef": "Defunciones SINADEF", "FallecidosOnsv": "Fallecidos ONSV"})

        def resaltar(fila):
            es = fila["Departamento"].upper() == sel_depto
            return ["background-color:#fff7ed; font-weight:700" if es else "" for _ in fila]

        st.dataframe(conc.style.apply(resaltar, axis=1).format({
            "Defunciones SINADEF": "{:,.0f}", "Fallecidos ONSV": "{:,.0f}", "Diferencia": "{:+,.0f}",
            "Brecha %": "{:+.1f} %", "SINADEF / ONSV %": "{:.1f} %", "Concordancia %": "{:.1f} %",
            "% del total SINADEF": "{:.1f} %", "% del total ONSV": "{:.1f} %"}, na_rep="–"),
            hide_index=True, width="stretch", height=380)
        st.caption("Brecha % = (SINADEF − ONSV) / ONSV. SINADEF / ONSV % mayor que 100 % indica que el SINADEF "
                   "certificó más muertes que las que registró el ONSV (por ejemplo, personas que fallecen días "
                   "después en un hospital). Concordancia % = cifra menor / cifra mayor: 100 % es coincidencia "
                   "total. Parte de la diferencia se debe a que el SINADEF usa el departamento de domicilio.")
        st.download_button("Descargar concordancia (CSV)", conc.round(2).to_csv(index=False).encode("utf-8"),
                           "concordancia_sinadef_onsv.csv", "text/csv")

# ===========================================================================
# DATOS Y METODOLOGÍA
# ===========================================================================
with tab_met:
    with st.container(border=True):
        st.markdown("#### Niveles de investigación y modelos cuantitativos")
        st.markdown("""
| Consulta analítica | Nivel | Modelo cuantitativo |
|---|---|---|
| a. ¿Cuántas personas mueren por siniestros de tránsito por año y departamento? | Descriptivo | Frecuencias absolutas y relativas, brecha % entre fuentes |
| b. ¿Quiénes son los fallecidos (edad, sexo) y dónde fallecen? | Descriptivo | Porcentajes, media, mediana, desviación estándar, percentiles, IC 95 % |
| c. ¿Cuándo ocurren (mes, hora) y qué clase de siniestros son? | Descriptivo | Series de tiempo, distribución por hora y clase |
| d. ¿Los fallecidos del ONSV se asocian con las defunciones por tránsito del SINADEF? | **Relacional** | Correlación de Spearman, H₀: ρ = 0, α = 0.05 |
| e. ¿Qué tanto concuerdan ambas fuentes por departamento? | **Relacional** | Spearman por departamento, razón y concordancia % |
""")
    c1, c2 = st.columns(2)
    with c1, st.container(border=True):
        st.markdown("""
#### Fuentes de datos abiertos
- **SINADEF – MINSA (REUNIS):** certificados de defunción. Muerte por tránsito = `MuerteViolenta` de
  accidente de tránsito **o** causa CIE-10 V01–V89 (vista `vwTransitoSinadef`).
- **ONSV – MTC:** siniestros fatales (fecha, hora, clase, zona, causa, coordenadas) y personas involucradas.

#### Integración en el Data Mart DMSinadef (modelo constelación)
`THDefunciones`, `THSiniestrosFatales` y `THPersonasSiniestro` comparten las dimensiones conformadas
`DimTiempo` y `DimUbicacion`. Las fuentes no tienen un identificador de persona común: se unen por **mes** y
**departamento** (nombre sin tildes), con la vista `vwTransitoDeptoMes`.
""")
    with c2, st.container(border=True):
        st.markdown(r"""
#### Fórmulas
- **Brecha %** = (SINADEF − ONSV) / ONSV × 100
- **Concordancia %** = mín(SINADEF, ONSV) / máx(SINADEF, ONSV) × 100
- **Spearman:** ρ = 1 − 6 Σ dᵢ² / (n (n² − 1)), donde dᵢ es la diferencia de rangos de cada observación.
  Interpretación de |ρ|: < 0.2 muy débil · 0.2–0.4 débil · 0.4–0.6 moderada · 0.6–0.8 fuerte · ≥ 0.8 muy fuerte.

#### Limitaciones
- El SINADEF usa el departamento de **domicilio**; el ONSV, el del **siniestro**.
- El ONSV 2024–2025 es **preliminar**.
- Clase de siniestro y zona existen solo en el ONSV.
- Correlación no implica causalidad.
""")
    with st.container(border=True):
        st.markdown("#### Descargar datos de la aplicación")
        archivos = [p for p in sorted(DATA.glob("*.csv"))]
        cols = st.columns(3)
        for i, p in enumerate(archivos):
            cols[i % 3].download_button(p.name, p.read_bytes(), file_name=p.name, width="stretch")
