
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

from pathlib import Path


# 1. Configuracion

BASE = Path(__file__).resolve().parent

ARCHIVO = (
    BASE / "data" / "processed" / "dataset_limpio.csv"
)

RESULTADOS = BASE / "resultados"

GRAFICOS = RESULTADOS / "graficos_eda"

GRAFICOS.mkdir(parents=True, exist_ok=True)

sns.set_theme(style="whitegrid")

plt.rcParams["figure.dpi"] = 120


# 2. Cargar dataset

df = pd.read_csv(
    ARCHIVO,
    parse_dates=["fecha"]
)

df = df.sort_values("fecha").reset_index(drop=True)

print("ANALISIS EXPLORATORIO DE DATOS")
print("Registros:", len(df))
print("Columnas:", len(df.columns))
print("Fecha inicial:", df["fecha"].min())
print("Fecha final:", df["fecha"].max())


# 3. Funcion para guardar graficos

def guardar_grafico(nombre):

    plt.tight_layout()

    ruta = GRAFICOS / nombre

    plt.savefig(
        ruta,
        dpi=150,
        bbox_inches="tight"
    )

    plt.close()

    print("Grafico generado:", nombre)


# 4. Evolucion del dolar oficial y blue

plt.figure(figsize=(12, 5))

plt.plot(
    df["fecha"],
    df["oficial_venta"],
    label="Dolar oficial",
    color="steelblue"
)

plt.plot(
    df["fecha"],
    df["blue_venta"],
    label="Dolar blue",
    color="darkorange"
)

plt.title("Evolucion del tipo de cambio argentino")

plt.xlabel("Fecha")

plt.ylabel("Pesos argentinos por USD")

plt.legend()

guardar_grafico("01_evolucion_dolar.png")


# 5. Evolucion del riesgo pais

plt.figure(figsize=(12, 5))

plt.plot(
    df["fecha"],
    df["riesgo_pais"],
    color="firebrick"
)

plt.title("Evolucion del riesgo pais argentino")

plt.xlabel("Fecha")

plt.ylabel("Puntos basicos")

guardar_grafico("02_evolucion_riesgo.png")


# 6. Evolucion de la brecha cambiaria

plt.figure(figsize=(12, 5))

plt.plot(
    df["fecha"],
    df["brecha_pct"],
    color="seagreen"
)

plt.axhline(
    0,
    color="black",
    linestyle="--"
)

plt.title("Evolucion de la brecha cambiaria")

plt.xlabel("Fecha")

plt.ylabel("Brecha porcentual (%)")

guardar_grafico("03_evolucion_brecha.png")


# 7. Histogramas de las variables

variables = [
    "riesgo_pais",
    "brecha_pct",
    "var_oficial_pct",
    "var_blue_pct",
    "var_riesgo_pct"
]

fig, axes = plt.subplots(
    3,
    2,
    figsize=(12, 12)
)

axes = axes.flatten()

for i, variable in enumerate(variables):

    sns.histplot(
        data=df,
        x=variable,
        bins=40,
        ax=axes[i]
    )

    axes[i].set_title(variable)

    axes[i].set_ylabel("Frecuencia")

fig.delaxes(axes[-1])

fig.suptitle(
    "Distribucion de las variables",
    fontsize=16
)

guardar_grafico("04_histogramas.png")


# 8. Diagramas de caja

fig, axes = plt.subplots(
    3,
    2,
    figsize=(12, 10)
)

axes = axes.flatten()

for i, variable in enumerate(variables):

    sns.boxplot(
        data=df,
        x=variable,
        ax=axes[i]
    )

    axes[i].set_title(variable)

fig.delaxes(axes[-1])

fig.suptitle(
    "Deteccion visual de valores atipicos",
    fontsize=16
)

guardar_grafico("05_boxplots.png")


# 9. Matriz de correlacion

variables_correlacion = [
    "oficial_venta",
    "blue_venta",
    "riesgo_pais",
    "brecha_pct",
    "var_oficial_pct",
    "var_blue_pct",
    "var_riesgo_pct"
]

matriz = df[variables_correlacion].corr(
    method="pearson"
)

matriz.to_csv(
    RESULTADOS / "matriz_correlacion.csv"
)

plt.figure(figsize=(11, 8))

sns.heatmap(
    matriz,
    annot=True,
    fmt=".2f",
    cmap="RdBu_r",
    center=0,
    vmin=-1,
    vmax=1,
    square=True
)

plt.title("Matriz de correlacion de Pearson")

guardar_grafico("06_matriz_correlacion.png")

print("\nMATRIZ DE CORRELACION")

print(matriz.round(3).to_string())


# 10. Dispersion de las variaciones

plt.figure(figsize=(9, 6))

sns.scatterplot(
    data=df,
    x="var_riesgo_pct",
    y="var_blue_pct",
    alpha=0.35
)

plt.axhline(
    0,
    color="gray",
    linestyle="--"
)

plt.axvline(
    0,
    color="gray",
    linestyle="--"
)

plt.title(
    "Relacion entre variaciones "
    "del riesgo pais y dolar blue"
)

plt.xlabel("Variacion del riesgo pais (%)")

plt.ylabel("Variacion del dolar blue (%)")

guardar_grafico("07_dispersion.png")


# 11. Estadisticas por anio

resumen_anual = df.groupby("anio").agg(

    registros=("fecha", "count"),

    oficial_promedio=("oficial_venta", "mean"),

    blue_promedio=("blue_venta", "mean"),

    riesgo_promedio=("riesgo_pais", "mean"),

    riesgo_maximo=("riesgo_pais", "max"),

    riesgo_minimo=("riesgo_pais", "min"),

    brecha_promedio=("brecha_pct", "mean"),

    brecha_maxima=("brecha_pct", "max"),

    volatilidad_blue=("var_blue_pct", "std"),

    volatilidad_riesgo=("var_riesgo_pct", "std")

)

resumen_anual.to_csv(
    RESULTADOS / "resumen_anual.csv"
)

print("\nRESUMEN POR ANIO")

print(resumen_anual.round(2).to_string())


# 12. Identificar observaciones extremas

columnas_eventos = [
    "fecha",
    "oficial_venta",
    "blue_venta",
    "riesgo_pais",
    "brecha_pct",
    "var_oficial_pct",
    "var_blue_pct",
    "var_riesgo_pct",
    "dias_desde_anterior"
]

eventos = []

for variable in [
    "var_oficial_pct",
    "var_blue_pct",
    "var_riesgo_pct"
]:

    mayores = (
        df.nlargest(5, variable)[columnas_eventos]
        .copy()
    )

    mayores["variable_analizada"] = variable

    mayores["tipo_evento"] = "Mayor suba"

    menores = (
        df.nsmallest(5, variable)[columnas_eventos]
        .copy()
    )

    menores["variable_analizada"] = variable

    menores["tipo_evento"] = "Mayor caida"

    eventos.append(mayores)

    eventos.append(menores)

eventos_extremos = pd.concat(
    eventos,
    ignore_index=True
)

eventos_extremos.to_csv(
    RESULTADOS / "eventos_extremos.csv",
    index=False
)

print("\nMAYORES VARIACIONES DEL DOLAR OFICIAL")

print(
    df.nlargest(5, "var_oficial_pct")[
        ["fecha", "oficial_venta", "var_oficial_pct"]
    ].round(2).to_string(index=False, float_format=lambda x: f"{x:.2f}")
)

print("\nMAYORES VARIACIONES DEL RIESGO PAIS")

print(
    df.nlargest(5, "var_riesgo_pct")[
        ["fecha", "riesgo_pais", "var_riesgo_pct"]
    ].round(2).to_string(index=False, float_format=lambda x: f"{x:.2f}")
)

print("\nMAYORES CAIDAS DEL RIESGO PAIS")

print(
    df.nsmallest(5, "var_riesgo_pct")[
        ["fecha", "riesgo_pais", "var_riesgo_pct"]
    ].round(2).to_string(index=False, float_format=lambda x: f"{x:.2f}")
)


# 13. Correlaciones especificas

print("\nCORRELACIONES ENTRE VARIACIONES")

print(
    "Riesgo pais - Dolar blue:",
    round(
        df["var_riesgo_pct"].corr(
            df["var_blue_pct"]
        ),
        4
    )
)

print(
    "Riesgo pais - Dolar oficial:",
    round(
        df["var_riesgo_pct"].corr(
            df["var_oficial_pct"]
        ),
        4
    )
)

print(
    "Dolar blue - Dolar oficial:",
    round(
        df["var_blue_pct"].corr(
            df["var_oficial_pct"]
        ),
        4
    )
)

print(
    "Riesgo pais - Variacion de brecha:",
    round(
        df["var_riesgo_pct"].corr(
            df["var_brecha_pp"]
        ),
        4
    )
)


print("\nANALISIS EXPLORATORIO FINALIZADO")

print("Graficos guardados en:", GRAFICOS)

print("Resultados guardados en:", RESULTADOS)
