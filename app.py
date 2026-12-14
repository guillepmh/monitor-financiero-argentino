
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px

from pathlib import Path


# 1. Configuracion general

st.set_page_config(
    page_title="Monitor Financiero Argentino",
    page_icon="📊",
    layout="wide"
)

BASE = Path(__file__).resolve().parent

ARCHIVO = (
    BASE / "data" / "processed" / "dataset_mineria.csv"
)


# 2. Estilos del dashboard

st.markdown(
    """
    <style>

    .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
    }

    div[data-testid="stMetric"] {
        background-color: rgba(128,128,128,0.08);
        border: 1px solid rgba(128,128,128,0.20);
        padding: 18px;
        border-radius: 10px;
    }

    </style>
    """,
    unsafe_allow_html=True
)


# 3. Carga de datos

@st.cache_data
def cargar_datos(version):

    df = pd.read_csv(
        ARCHIVO,
        parse_dates=["fecha"]
    )

    return df.sort_values("fecha").reset_index(drop=True)


try:

    df = cargar_datos(ARCHIVO.stat().st_mtime)

except (OSError, ValueError) as error:

    st.error(f"No se pudieron cargar los datos: {error}")

    st.info("Ejecutar primero los scripts 01 a 06.")

    st.stop()


# 4. Titulo principal

st.title("Monitor Financiero Argentino")

st.markdown(
    """
    ### Riesgo país y dinámica cambiaria | 2019–2025

    Proyecto académico de minería de datos web.
    Análisis de tendencias y relaciones entre
    el riesgo país, el dólar oficial y el dólar blue.
    """
)

st.caption(
    "Guillermo Manuel Pérez Maure | "
    "Minería de Datos | Universidad Siglo XXI"
)


# 5. Filtros interactivos

st.sidebar.header("Filtros de análisis")

fecha_minima = df["fecha"].min().date()

fecha_maxima = df["fecha"].max().date()

periodo = st.sidebar.date_input(
    "Período de análisis",
    value=(fecha_minima, fecha_maxima),
    min_value=fecha_minima,
    max_value=fecha_maxima
)

if not isinstance(periodo, (list, tuple)) or len(periodo) != 2:

    st.warning("Seleccioná una fecha inicial y una final.")

    st.stop()


ventana = st.sidebar.selectbox(
    "Ventana de media móvil",
    options=[7, 15, 30],
    index=2,
    format_func=lambda x: f"{x} observaciones"
)


tipo_dolar = st.sidebar.selectbox(
    "Variable cambiaria",
    options=["Dólar blue", "Dólar oficial", "Brecha cambiaria"]
)


modo_relacion = st.sidebar.radio(
    "Análisis de relación",
    options=[
        "Dispersión de variaciones",
        "Correlación móvil"
    ]
)


mostrar_suavizado = st.sidebar.checkbox(
    "Mostrar suavizado exponencial",
    value=True
)


# 6. Aplicacion de filtros

inicio, fin = periodo

df_filt = df.loc[
    df["fecha"].between(
        pd.Timestamp(inicio),
        pd.Timestamp(fin)
    )
].copy()

if df_filt.empty:

    st.warning(
        "No existen observaciones para el período seleccionado."
    )

    st.stop()


st.sidebar.markdown("---")

st.sidebar.metric(
    "Observaciones seleccionadas",
    f"{len(df_filt):,}"
)

st.sidebar.caption(
    "Se incluyen observaciones de lunes a viernes. "
    "Las ventanas se expresan en observaciones, "
    "no en días calendario."
)


# 7. Indicadores principales

ultimo = df_filt.iloc[-1]

primero = df_filt.iloc[0]

cambio_riesgo = (
    ultimo["riesgo_pais"] -
    primero["riesgo_pais"]
)

cambio_brecha = (
    ultimo["brecha_pct"] -
    primero["brecha_pct"]
)

cambio_oficial = (
    ultimo["oficial_venta"] /
    primero["oficial_venta"] - 1
) * 100

cambio_blue = (
    ultimo["blue_venta"] /
    primero["blue_venta"] - 1
) * 100


col1, col2, col3, col4 = st.columns(4)

with col1:

    st.metric(
        "Riesgo país",
        f"{ultimo['riesgo_pais']:,.0f} pb",
        f"{cambio_riesgo:+.0f} pb",
        delta_color="inverse"
    )

with col2:

    st.metric(
        "Dólar oficial",
        f"${ultimo['oficial_venta']:,.2f}",
        f"{cambio_oficial:+.2f}%",
        delta_color="off"
    )

with col3:

    st.metric(
        "Dólar blue",
        f"${ultimo['blue_venta']:,.2f}",
        f"{cambio_blue:+.2f}%",
        delta_color="off"
    )

with col4:

    st.metric(
        "Brecha cambiaria",
        f"{ultimo['brecha_pct']:.2f}%",
        f"{cambio_brecha:+.2f} pp",
        delta_color="inverse"
    )


st.caption(
    "Indicadores de la última observación del período. "
    "Las variaciones comparan la primera y la última "
    "observación seleccionadas."
)


# 8. Primera visualizacion:
# Riesgo pais y tendencia temporal

st.markdown("---")

st.subheader("1. Evolución y tendencia del riesgo país")

fig_riesgo = go.Figure()

fig_riesgo.add_trace(
    go.Scatter(
        x=df_filt["fecha"],
        y=df_filt["riesgo_pais"],
        mode="lines",
        name="Riesgo país",
        line=dict(
            color="#64748b",
            width=1.4
        )
    )
)

fig_riesgo.add_trace(
    go.Scatter(
        x=df_filt["fecha"],
        y=df_filt[f"riesgo_pais_mm{ventana}"],
        mode="lines",
        name=f"Media móvil {ventana}",
        line=dict(
            color="#2563eb",
            width=2.5
        )
    )
)

if mostrar_suavizado:

    fig_riesgo.add_trace(
        go.Scatter(
            x=df_filt["fecha"],
            y=df_filt["riesgo_pais_suavizado"],
            mode="lines",
            name="Suavizado exponencial",
            line=dict(
                color="#ea580c",
                width=2,
                dash="dot"
            )
        )
    )

fig_riesgo.update_layout(
    height=450,
    xaxis_title="Fecha",
    yaxis_title="Puntos básicos",
    hovermode="x unified",
    legend=dict(orientation="h"),
    margin=dict(l=20, r=20, t=30, b=20)
)

st.plotly_chart(
    fig_riesgo,
    use_container_width=True
)

st.caption(
    "Las medias móviles y el suavizado exponencial "
    "permiten identificar tendencias reduciendo el "
    "ruido de las variaciones de corto plazo."
)


# 9. Segunda visualizacion:
# Evolucion cambiaria

st.subheader("2. Evolución del tipo de cambio")

fig_dolar = go.Figure()

if tipo_dolar == "Brecha cambiaria":

    fig_dolar.add_trace(
        go.Scatter(
            x=df_filt["fecha"],
            y=df_filt["brecha_pct"],
            mode="lines",
            name="Brecha cambiaria",
            line=dict(color="#059669", width=1.8)
        )
    )

    fig_dolar.add_trace(
        go.Scatter(
            x=df_filt["fecha"],
            y=df_filt[f"brecha_pct_mm{ventana}"],
            mode="lines",
            name=f"Media móvil {ventana}",
            line=dict(color="#ea580c", width=2)
        )
    )

    fig_dolar.add_hline(
        y=0,
        line_dash="dash",
        line_color="gray"
    )

    etiqueta_y = "Brecha cambiaria (%)"

else:

    fig_dolar.add_trace(
        go.Scatter(
            x=df_filt["fecha"],
            y=df_filt["oficial_venta"],
            mode="lines",
            name="Dólar oficial",
            line=dict(color="#2563eb", width=1.8)
        )
    )

    fig_dolar.add_trace(
        go.Scatter(
            x=df_filt["fecha"],
            y=df_filt["blue_venta"],
            mode="lines",
            name="Dólar blue",
            line=dict(color="#ea580c", width=1.8)
        )
    )

    columna = (
        "blue_venta"
        if tipo_dolar == "Dólar blue"
        else "oficial_venta"
    )

    fig_dolar.add_trace(
        go.Scatter(
            x=df_filt["fecha"],
            y=df_filt[f"{columna}_mm{ventana}"],
            mode="lines",
            name=f"Media móvil {ventana}",
            line=dict(
                color="#059669",
                width=2,
                dash="dot"
            )
        )
    )

    etiqueta_y = "Pesos argentinos por USD"


fig_dolar.update_layout(
    height=430,
    xaxis_title="Fecha",
    yaxis_title=etiqueta_y,
    hovermode="x unified",
    legend=dict(orientation="h"),
    margin=dict(l=20, r=20, t=30, b=20)
)

st.plotly_chart(
    fig_dolar,
    use_container_width=True
)


# 10. Tercera visualizacion:
# Relacion entre riesgo pais y tipo de cambio

st.subheader("3. Relación entre las variables")

variables = {
    "Dólar blue": (
        "var_blue_pct",
        "corr_movil_riesgo_blue",
        "Variación del dólar blue (%)"
    ),
    "Dólar oficial": (
        "var_oficial_pct",
        "corr_movil_riesgo_oficial",
        "Variación del dólar oficial (%)"
    ),
    "Brecha cambiaria": (
        "var_brecha_pp",
        "corr_movil_riesgo_brecha",
        "Variación de brecha (pp)"
    )
}

columna_var, columna_corr, etiqueta = variables[tipo_dolar]


if modo_relacion == "Dispersión de variaciones":

    fig_relacion = px.scatter(
        df_filt,
        x="var_riesgo_pct",
        y=columna_var,
        hover_data=["fecha"],
        opacity=0.45,
        labels={
            "var_riesgo_pct": "Variación del riesgo país (%)",
            columna_var: etiqueta
        }
    )

    fig_relacion.add_hline(
        y=0,
        line_dash="dash",
        line_color="gray"
    )

    fig_relacion.add_vline(
        x=0,
        line_dash="dash",
        line_color="gray"
    )

else:

    fig_relacion = go.Figure()

    fig_relacion.add_trace(
        go.Scatter(
            x=df_filt["fecha"],
            y=df_filt[columna_corr],
            mode="lines",
            name="Correlación móvil",
            line=dict(color="#7c3aed", width=2)
        )
    )

    fig_relacion.add_hline(
        y=0,
        line_dash="dash",
        line_color="gray"
    )

    fig_relacion.update_yaxes(
        range=[-1, 1],
        title="Correlación de Pearson"
    )

    fig_relacion.update_xaxes(title="Fecha")


fig_relacion.update_layout(
    height=430,
    margin=dict(l=20, r=20, t=30, b=20)
)

st.plotly_chart(
    fig_relacion,
    use_container_width=True
)


# 11. Calculo de hallazgos dinamicos

st.markdown("---")

st.header("Hallazgos del período seleccionado")

riesgo_promedio = df_filt["riesgo_pais"].mean()

brecha_promedio = df_filt["brecha_pct"].mean()

max_riesgo = df_filt.loc[
    df_filt["riesgo_pais"].idxmax()
]

min_riesgo = df_filt.loc[
    df_filt["riesgo_pais"].idxmin()
]

max_brecha = df_filt.loc[
    df_filt["brecha_pct"].idxmax()
]


if (
    len(df_filt) >= 2
    and df_filt["var_riesgo_pct"].nunique() > 1
    and df_filt[columna_var].nunique() > 1
):

    correlacion = df_filt["var_riesgo_pct"].corr(
        df_filt[columna_var]
    )

else:

    correlacion = float("nan")


a, b, c = st.columns(3)

a.metric(
    "Riesgo país promedio",
    f"{riesgo_promedio:,.0f} pb"
)

b.metric(
    "Brecha promedio",
    f"{brecha_promedio:.2f}%"
)

c.metric(
    "Correlación de variaciones",
    f"{correlacion:.3f}"
    if pd.notna(correlacion)
    else "No calculable"
)


st.markdown(
    f"""
    **Comportamiento del riesgo país**

    - El máximo observado fue de
      **{max_riesgo['riesgo_pais']:,.0f} puntos básicos**
      el {max_riesgo['fecha'].strftime('%d/%m/%Y')}.

    - El mínimo observado fue de
      **{min_riesgo['riesgo_pais']:,.0f} puntos básicos**
      el {min_riesgo['fecha'].strftime('%d/%m/%Y')}.

    **Comportamiento cambiario**

    - La mayor brecha cambiaria fue de
      **{max_brecha['brecha_pct']:.2f}%**
      el {max_brecha['fecha'].strftime('%d/%m/%Y')}.

    - El dólar oficial registró una variación acumulada
      del **{cambio_oficial:.2f}%** y el dólar blue
      del **{cambio_blue:.2f}%**.
    """
)


# 12. Interpretacion de la correlacion

if pd.notna(correlacion):

    magnitud = abs(correlacion)

    if magnitud < 0.20:
        intensidad = "muy débil"
    elif magnitud < 0.40:
        intensidad = "débil"
    elif magnitud < 0.60:
        intensidad = "moderada"
    elif magnitud < 0.80:
        intensidad = "fuerte"
    else:
        intensidad = "muy fuerte"

    direccion = (
        "positiva"
        if correlacion > 0
        else "negativa"
        if correlacion < 0
        else "nula"
    )

    st.info(
        f"La correlación entre las variaciones del "
        f"riesgo país y la variable seleccionada "
        f"es {direccion} y {intensidad} "
        f"(r = {correlacion:.3f}). "
        f"Este resultado no implica causalidad "
        f"ni capacidad predictiva."
    )

else:

    st.info(
        "No existen suficientes datos variables "
        "para calcular la correlación."
    )


# 13. Visualizacion de los datos

with st.expander("Consultar los datos utilizados"):

    columnas_tabla = [
        "fecha",
        "oficial_venta",
        "blue_venta",
        "riesgo_pais",
        "brecha_pct",
        "var_oficial_pct",
        "var_blue_pct",
        "var_riesgo_pct"
    ]

    tabla = df_filt[columnas_tabla].copy()

    st.dataframe(
        tabla,
        hide_index=True,
        use_container_width=True
    )


# 14. Descarga local
#
# Mantener desactivada la descarga publica hasta
# confirmar las condiciones de reutilizacion de Rava.

PERMITIR_DESCARGA = False

if PERMITIR_DESCARGA:

    st.download_button(
        label="Descargar datos filtrados",
        data=df_filt.to_csv(index=False).encode("utf-8"),
        file_name="datos_filtrados.csv",
        mime="text/csv"
    )


# 15. Metodologia y fuentes

with st.expander("Metodología, fuentes y limitaciones"):

    st.markdown(
        """
        **Fuentes de datos**

        - ArgentinaDatos: API pública de cotizaciones
          históricas del dólar oficial y blue.

        - Rava Bursátil: extracción de tablas HTML
          históricas del riesgo país mediante
          BeautifulSoup.

        **Procesamiento**

        - Integración mediante INNER JOIN por fecha.
        - Validación de valores faltantes y duplicados.
        - Exclusión de sábados y domingos.
        - Conservación de valores atípicos.
        - Cálculo de variables derivadas.

        **Técnicas de minería**

        - Medias móviles de 7, 15 y 30 observaciones.
        - Suavizado exponencial con alfa de 0,2.
        - Correlaciones móviles de 60 observaciones.
        - Correlación de Pearson.

        **Limitaciones**

        - No se interpolaron las fechas faltantes.
        - Los días de lunes a viernes pueden incluir
          feriados y cotizaciones repetidas.
        - Las ventanas se calculan sobre la serie
          histórica completa y luego se filtran.
        - Los resultados son descriptivos y no
          constituyen predicciones financieras.
        - La correlación no demuestra causalidad.
        """
    )

    st.markdown(
        "[ArgentinaDatos](https://argentinadatos.com/docs/)"
    )

    st.markdown(
        "[Rava Bursátil](https://www.rava.com/"
        "cotizaciones/historico/riesgo-pais/)"
    )


st.markdown("---")

st.caption(
    "Proyecto académico de minería de datos web | "
    "Sin fines comerciales | Universidad Siglo XXI"
)
