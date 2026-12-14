
import pandas as pd
import numpy as np
from pathlib import Path


# 1. Configuracion

BASE = Path(__file__).resolve().parent

PROCESSED = BASE / "data" / "processed"

RESULTADOS = BASE / "resultados"

RESULTADOS.mkdir(parents=True, exist_ok=True)

ARCHIVO = PROCESSED / "dataset_integrado.csv"

FECHA_INICIO = "2019-01-01"
FECHA_FIN = "2025-12-31"


# 2. Funcion para detectar outliers

def detectar_outliers(serie):

    q1 = serie.quantile(0.25)
    q3 = serie.quantile(0.75)

    iqr = q3 - q1

    limite_inferior = q1 - 1.5 * iqr
    limite_superior = q3 + 1.5 * iqr

    outliers = (
        (serie < limite_inferior) |
        (serie > limite_superior)
    )

    print("\nVariable:", serie.name)
    print("Q1:", round(q1, 2))
    print("Q3:", round(q3, 2))
    print("IQR:", round(iqr, 2))
    print("Limite inferior:", round(limite_inferior, 2))
    print("Limite superior:", round(limite_superior, 2))
    print("Outliers detectados:", outliers.sum())

    return outliers


# 3. Programa principal

def main():

    df = pd.read_csv(ARCHIVO)

    registros_iniciales = len(df)

    print("REGISTROS INICIALES:", registros_iniciales)


    # 4. Validacion de fechas y datos numericos

    df["fecha"] = pd.to_datetime(
        df["fecha"],
        errors="coerce"
    )

    columnas_numericas = [
        "oficial_compra",
        "oficial_venta",
        "blue_compra",
        "blue_venta",
        "riesgo_pais"
    ]

    for columna in columnas_numericas:

        df[columna] = pd.to_numeric(
            df[columna],
            errors="coerce"
        )

    df = df.replace(
        [np.inf, -np.inf],
        np.nan
    )


    # 5. Tratamiento de valores faltantes

    print("\nVALORES NULOS:")

    print(df.isna().sum())

    antes = len(df)

    df = df.dropna()

    print("Filas eliminadas por nulos:", antes - len(df))


    # 6. Eliminacion de duplicados

    duplicados = df.duplicated().sum()

    df = df.drop_duplicates()

    print("\nDuplicados eliminados:", duplicados)

    if df["fecha"].duplicated().any():

        raise ValueError(
            "Existen registros diferentes para una misma fecha"
        )


    # 7. Validacion de valores positivos

    invalidos = (
        df[columnas_numericas] <= 0
    ).any(axis=1)

    print("\nRegistros no positivos:", invalidos.sum())

    df = df.loc[~invalidos].copy()


    # 8. Validacion del periodo

    df = df[
        df["fecha"].between(
            FECHA_INICIO,
            FECHA_FIN
        )
    ].copy()

    df = df.sort_values("fecha").reset_index(drop=True)


    # 9. Control de fechas faltantes

    calendario = pd.date_range(
        FECHA_INICIO,
        FECHA_FIN,
        freq="D"
    )

    fechas_faltantes = calendario.difference(
        pd.DatetimeIndex(df["fecha"])
    )

    print("\nFECHAS FALTANTES:", len(fechas_faltantes))

    pd.DataFrame({
        "fecha_faltante": fechas_faltantes
    }).to_csv(
        RESULTADOS / "fechas_faltantes.csv",
        index=False
    )


    # 10. Validacion de precios de compra y venta

    df["alerta_compra_venta"] = (
        (df["oficial_compra"] > df["oficial_venta"]) |
        (df["blue_compra"] > df["blue_venta"])
    )

    print(
        "\nInconsistencias compra/venta:",
        df["alerta_compra_venta"].sum()
    )

    df.loc[df["alerta_compra_venta"]].to_csv(
        RESULTADOS / "alertas_compra_venta.csv",
        index=False
    )

    # Detener el proceso si existen inconsistencias

    if df["alerta_compra_venta"].any():

        raise ValueError(
            "Revisar alertas_compra_venta.csv antes de continuar"
        )


    # 11. Identificacion de fines de semana

    df["fin_de_semana"] = (
        df["fecha"].dt.day_of_week >= 5
    )

    print(
        "\nRegistros de fin de semana:",
        df["fin_de_semana"].sum()
    )

    # Guardar la serie calendario validada

    df.to_csv(
        PROCESSED / "dataset_calendario.csv",
        index=False
    )


    # 12. Conservar lunes a viernes

    df = df.loc[~df["fin_de_semana"]].copy()

    df = df.reset_index(drop=True)

    print(
        "Registros de lunes a viernes:",
        len(df)
    )


    # 13. Variables derivadas

    df["brecha_pct"] = (
        df["blue_venta"] / df["oficial_venta"] - 1
    ) * 100

    df["var_oficial_pct"] = (
        df["oficial_venta"].pct_change(fill_method=None) * 100
    )

    df["var_blue_pct"] = (
        df["blue_venta"].pct_change(fill_method=None) * 100
    )

    df["var_riesgo_pct"] = (
        df["riesgo_pais"].pct_change(fill_method=None) * 100
    )

    df["var_riesgo_pb"] = (
        df["riesgo_pais"].diff()
    )

    df["var_brecha_pp"] = (
        df["brecha_pct"].diff()
    )

    df["dias_desde_anterior"] = (
        df["fecha"].diff().dt.days
    )

    df["anio"] = df["fecha"].dt.year

    df["mes"] = df["fecha"].dt.month


    # 14. Eliminar nulos generados por las variaciones

    df = df.replace([np.inf, -np.inf], np.nan)

    antes = len(df)

    df = df.dropna().reset_index(drop=True)

    print(
        "\nFilas eliminadas por calculo de variaciones:",
        antes - len(df)
    )


    # 15. Deteccion de valores atipicos

    print("\nDETECCION DE OUTLIERS MEDIANTE IQR")

    variables_outliers = [
        "riesgo_pais",
        "brecha_pct",
        "var_oficial_pct",
        "var_blue_pct",
        "var_riesgo_pct"
    ]

    for variable in variables_outliers:

        df[f"outlier_{variable}"] = detectar_outliers(
            df[variable]
        )


    # 16. Estadisticas descriptivas

    variables_analisis = [
        "oficial_venta",
        "blue_venta",
        "riesgo_pais",
        "brecha_pct",
        "var_oficial_pct",
        "var_blue_pct",
        "var_riesgo_pct"
    ]

    resumen = df[variables_analisis].describe()

    resumen.to_csv(
        RESULTADOS / "estadisticas_descriptivas.csv"
    )

    print("\nESTADISTICAS DESCRIPTIVAS")

    print(resumen.round(2).to_string())


    # 17. Validacion final

    print("\n" + "=" * 50)

    print("RESULTADO DE LA LIMPIEZA")

    print("=" * 50)

    print("Registros iniciales:", registros_iniciales)

    print("Registros finales:", len(df))

    print("Columnas finales:", len(df.columns))

    print("Total de valores nulos:", df.isna().sum().sum())

    print("Fechas unicas:", df["fecha"].nunique())

    print("Primera fecha:", df["fecha"].min())

    print("Ultima fecha:", df["fecha"].max())

    if len(df) < 800:

        raise ValueError(
            "No se alcanza el minimo de 800 registros"
        )

    print("\nREQUISITO DE 800 REGISTROS: CUMPLIDO")


    # 18. Guardar dataset limpio

    archivo_final = PROCESSED / "dataset_limpio.csv"

    df.to_csv(
        archivo_final,
        index=False,
        encoding="utf-8"
    )

    print("\nArchivo generado:", archivo_final)

    print("\nLIMPIEZA FINALIZADA CORRECTAMENTE")


if __name__ == "__main__":

    try:

        main()

    except (OSError, ValueError) as error:

        print("\nERROR:", error)

        raise SystemExit(1)
