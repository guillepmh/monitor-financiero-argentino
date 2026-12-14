
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

from pathlib import Path


# 1. Configuracion

BASE = Path(__file__).resolve().parent

PROCESSED = BASE / "data" / "processed"

RESULTADOS = BASE / "resultados"

GRAFICOS = RESULTADOS / "graficos_mineria"

GRAFICOS.mkdir(parents=True, exist_ok=True)

ARCHIVO = PROCESSED / "dataset_limpio.csv"

sns.set_theme(style="whitegrid")

ALFA = 0.2

VENTANAS = [7, 15, 30]

VENTANA_CORRELACION = 60

VENTANA_VOLATILIDAD = 30


# 2. Cargar datos

df = pd.read_csv(
    ARCHIVO,
    parse_dates=["fecha"]
)

df = df.sort_values("fecha").reset_index(drop=True)

print("MINERIA DE SERIES TEMPORALES")

print("Registros:", len(df))

print("Fecha inicial:", df["fecha"].min())

print("Fecha final:", df["fecha"].max())


# 3. Funcion para guardar graficos

def guardar_grafico(nombre):

    plt.tight_layout()

    plt.savefig(
        GRAFICOS / nombre,
        dpi=150,
        bbox_inches="tight"
    )

    plt.close()

    print("Grafico generado:", nombre)


# 4. Calculo de medias moviles

variables = [
    "riesgo_pais",
    "oficial_venta",
    "blue_venta",
    "brecha_pct"
]

for variable in variables:

    for ventana in VENTANAS:

        nombre = f"{variable}_mm{ventana}"

        df[nombre] = (
            df[variable]
            .rolling(
                window=ventana,
                min_periods=ventana
            )
            .mean()
        )

print("\nMedias moviles calculadas correctamente")


# 5. Suavizado exponencial

for variable in variables:

    df[f"{variable}_suavizado"] = (
        df[variable]
        .ewm(
            alpha=ALFA,
            adjust=False
        )
        .mean()
    )

print("Suavizado exponencial calculado")

print("Alfa utilizado:", ALFA)


# 6. Grafico del riesgo pais y medias moviles

plt.figure(figsize=(13, 6))

plt.plot(
    df["fecha"],
    df["riesgo_pais"],
    color="gray",
    alpha=0.45,
    label="Riesgo pais original"
)

for ventana in VENTANAS:

    plt.plot(
        df["fecha"],
        df[f"riesgo_pais_mm{ventana}"],
        label=f"Media movil {ventana}"
    )

plt.title("Riesgo pais: analisis de tendencias")

plt.xlabel("Fecha")

plt.ylabel("Puntos basicos")

plt.legend()

guardar_grafico("01_medias_moviles.png")


# 7. Grafico del suavizado exponencial

plt.figure(figsize=(13, 6))

plt.plot(
    df["fecha"],
    df["riesgo_pais"],
    label="Serie original",
    alpha=0.4
)

plt.plot(
    df["fecha"],
    df["riesgo_pais_suavizado"],
    label=f"Suavizado exponencial alfa={ALFA}",
    linewidth=2
)

plt.title("Suavizado exponencial del riesgo pais")

plt.xlabel("Fecha")

plt.ylabel("Puntos basicos")

plt.legend()

guardar_grafico("02_suavizado_exponencial.png")


# 8. Correlacion movil

df["corr_movil_riesgo_blue"] = (
    df["var_riesgo_pct"]
    .rolling(
        VENTANA_CORRELACION,
        min_periods=VENTANA_CORRELACION
    )
    .corr(df["var_blue_pct"])
)

df["corr_movil_riesgo_oficial"] = (
    df["var_riesgo_pct"]
    .rolling(
        VENTANA_CORRELACION,
        min_periods=VENTANA_CORRELACION
    )
    .corr(df["var_oficial_pct"])
)

df["corr_movil_riesgo_brecha"] = (
    df["var_riesgo_pct"]
    .rolling(
        VENTANA_CORRELACION,
        min_periods=VENTANA_CORRELACION
    )
    .corr(df["var_brecha_pp"])
)


# 9. Grafico de correlacion movil

plt.figure(figsize=(13, 6))

plt.plot(
    df["fecha"],
    df["corr_movil_riesgo_blue"],
    label="Riesgo pais - Blue"
)

plt.plot(
    df["fecha"],
    df["corr_movil_riesgo_oficial"],
    label="Riesgo pais - Oficial",
    alpha=0.7
)

plt.axhline(
    0,
    color="black",
    linestyle="--"
)

plt.ylim(-1, 1)

plt.title("Correlacion movil de 60 observaciones")

plt.xlabel("Fecha")

plt.ylabel("Correlacion de Pearson")

plt.legend()

guardar_grafico("03_correlacion_movil.png")


# 10. Correlaciones con desfases temporales
#
# Desfase positivo:
# riesgo pais anterior frente al dolar actual.
#
# Desfase negativo:
# dolar anterior frente al riesgo pais actual.
#
# No implica causalidad ni capacidad predictiva.


registros_desfases = []

for desfase in range(-10, 11):

    riesgo_desfasado = (
        df["var_riesgo_pct"].shift(desfase)
    )

    for variable in [
        "var_blue_pct",
        "var_oficial_pct",
        "var_brecha_pp"
    ]:

        pares = pd.concat(
            [riesgo_desfasado, df[variable]],
            axis=1
        ).dropna()

        correlacion = pares.iloc[:, 0].corr(
            pares.iloc[:, 1]
        )

        registros_desfases.append({
            "desfase": desfase,
            "variable": variable,
            "correlacion": correlacion,
            "observaciones": len(pares)
        })

desfases = pd.DataFrame(registros_desfases)

desfases.to_csv(
    RESULTADOS / "correlaciones_desfases.csv",
    index=False
)


# 11. Grafico de correlaciones con desfases

plt.figure(figsize=(12, 6))

sns.lineplot(
    data=desfases,
    x="desfase",
    y="correlacion",
    hue="variable",
    marker="o"
)

plt.axhline(
    0,
    color="black",
    linestyle="--"
)

plt.axvline(
    0,
    color="gray",
    linestyle="--"
)

plt.xticks(range(-10, 11))

plt.title("Correlaciones con desfases temporales")

plt.xlabel("Desfase en observaciones")

plt.ylabel("Correlacion de Pearson")

guardar_grafico("04_correlaciones_desfases.png")


# 12. Correlaciones por anio

registros_anuales = []

for anio, grupo in df.groupby("anio"):

    registros_anuales.append({

        "anio": anio,

        "registros": len(grupo),

        "riesgo_brecha_niveles":
            grupo["riesgo_pais"].corr(
                grupo["brecha_pct"]
            ),

        "riesgo_blue_variaciones":
            grupo["var_riesgo_pct"].corr(
                grupo["var_blue_pct"]
            ),

        "riesgo_oficial_variaciones":
            grupo["var_riesgo_pct"].corr(
                grupo["var_oficial_pct"]
            ),

        "riesgo_brecha_variaciones":
            grupo["var_riesgo_pct"].corr(
                grupo["var_brecha_pp"]
            )

    })

correlaciones_anuales = pd.DataFrame(
    registros_anuales
)

correlaciones_anuales.to_csv(
    RESULTADOS / "correlaciones_anuales.csv",
    index=False
)

print("\nCORRELACIONES POR ANIO")

print(
    correlaciones_anuales.round(4)
    .to_string(index=False)
)


# 13. Grafico de correlaciones anuales

tabla_anual = (
    correlaciones_anuales
    .set_index("anio")
    .drop(columns="registros")
)

plt.figure(figsize=(11, 6))

sns.heatmap(
    tabla_anual,
    annot=True,
    fmt=".2f",
    cmap="RdBu_r",
    center=0,
    vmin=-1,
    vmax=1
)

plt.title("Correlaciones por anio")

guardar_grafico("05_correlaciones_anuales.png")


# 14. Volatilidad movil

df["volatilidad_blue_30"] = (
    df["var_blue_pct"]
    .rolling(VENTANA_VOLATILIDAD)
    .std()
)

df["volatilidad_oficial_30"] = (
    df["var_oficial_pct"]
    .rolling(VENTANA_VOLATILIDAD)
    .std()
)

df["volatilidad_riesgo_30"] = (
    df["var_riesgo_pct"]
    .rolling(VENTANA_VOLATILIDAD)
    .std()
)


# 15. Grafico de volatilidad

plt.figure(figsize=(13, 6))

plt.plot(
    df["fecha"],
    df["volatilidad_blue_30"],
    label="Dolar blue"
)

plt.plot(
    df["fecha"],
    df["volatilidad_riesgo_30"],
    label="Riesgo pais"
)

plt.plot(
    df["fecha"],
    df["volatilidad_oficial_30"],
    label="Dolar oficial",
    alpha=0.6
)

plt.title("Volatilidad movil de 30 observaciones")

plt.xlabel("Fecha")

plt.ylabel("Desvio estandar de variaciones (%)")

plt.legend()

guardar_grafico("06_volatilidad_movil.png")


# 16. Evaluar los mejores desfases
#
# Se informa la mayor correlacion absoluta.
# Es un resultado exploratorio, no predictivo.

print("\nMAYORES CORRELACIONES POR DESFASE")

for variable, grupo in desfases.groupby("variable"):

    grupo = grupo.dropna(subset=["correlacion"])

    if grupo.empty:
        continue

    indice = grupo["correlacion"].abs().idxmax()

    mejor = grupo.loc[indice]

    print("\nVariable:", variable)

    print("Desfase:", int(mejor["desfase"]))

    print(
        "Correlacion:",
        round(mejor["correlacion"], 4)
    )

    print(
        "Observaciones:",
        int(mejor["observaciones"])
    )


# 17. Extremos de la correlacion movil

print("\nCORRELACION MOVIL RIESGO - BLUE")

serie_corr = df["corr_movil_riesgo_blue"].dropna()

if not serie_corr.empty:

    indice_maximo = serie_corr.idxmax()

    indice_minimo = serie_corr.idxmin()

    print(
        "Correlacion maxima:",
        round(serie_corr.max(), 4)
    )

    print(
        "Fecha:",
        df.loc[indice_maximo, "fecha"]
    )

    print(
        "Correlacion minima:",
        round(serie_corr.min(), 4)
    )

    print(
        "Fecha:",
        df.loc[indice_minimo, "fecha"]
    )

    print(
        "Correlacion promedio:",
        round(serie_corr.mean(), 4)
    )


# 18. Identificacion de periodos volatiles

print("\nPERIODOS DE MAYOR VOLATILIDAD")

for variable in [
    "volatilidad_blue_30",
    "volatilidad_oficial_30",
    "volatilidad_riesgo_30"
]:

    serie = df[variable].dropna()

    if not serie.empty:

        indice = serie.idxmax()

        print("\nVariable:", variable)

        print("Fecha:", df.loc[indice, "fecha"])

        print("Valor maximo:", round(serie.max(), 4))


# 19. Validacion final

print("\nVALIDACION DEL DATASET")

print("Registros:", len(df))

print("Columnas:", len(df.columns))

print("Fechas unicas:", df["fecha"].nunique())

assert len(df) >= 800

assert df["fecha"].is_unique


# 20. Guardado del dataset final

archivo_final = (
    PROCESSED / "dataset_mineria.csv"
)

df.to_csv(
    archivo_final,
    index=False,
    encoding="utf-8"
)

print("\nArchivo generado:", archivo_final)

print("Graficos guardados en:", GRAFICOS)

print("\nMINERIA DE DATOS FINALIZADA")
