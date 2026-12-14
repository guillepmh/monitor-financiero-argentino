
import pandas as pd
from pathlib import Path


# 1. Configuracion de carpetas

BASE = Path(__file__).resolve().parent

RAW = BASE / "data" / "raw"

PROCESSED = BASE / "data" / "processed"

PROCESSED.mkdir(parents=True, exist_ok=True)


# 2. Carga y validacion de archivos

def cargar_archivo(nombre, columnas):

    ruta = RAW / nombre

    df = pd.read_csv(ruta)

    if not set(columnas).issubset(df.columns):

        raise ValueError(
            f"Faltan columnas en {nombre}"
        )

    df = df[columnas].copy()

    df["fecha"] = pd.to_datetime(
        df["fecha"],
        errors="coerce"
    )

    fechas_invalidas = df["fecha"].isna().sum()

    if fechas_invalidas > 0:

        print("Fechas invalidas:", fechas_invalidas)

        df = df.dropna(subset=["fecha"])

    duplicados = df.duplicated().sum()

    df = df.drop_duplicates()

    print(f"\nArchivo: {nombre}")
    print("Registros:", len(df))
    print("Duplicados exactos eliminados:", duplicados)
    print("Fechas unicas:", df["fecha"].nunique())
    print("Primera fecha:", df["fecha"].min())
    print("Ultima fecha:", df["fecha"].max())

    # Evitar multiplicacion de registros al integrar

    if df["fecha"].duplicated().any():

        raise ValueError(
            f"Existen valores distintos para una misma "
            f"fecha en {nombre}. Revisar antes de integrar."
        )

    return df


# 3. Cargar los tres datasets

def main():

    oficial = cargar_archivo(
        "dolar_oficial.csv",
        ["fecha", "compra", "venta"]
    )

    blue = cargar_archivo(
        "dolar_blue.csv",
        ["fecha", "compra", "venta"]
    )

    riesgo = cargar_archivo(
        "riesgo_pais.csv",
        ["fecha", "riesgo_pais"]
    )


    # 4. Renombrar columnas

    oficial = oficial.rename(columns={
        "compra": "oficial_compra",
        "venta": "oficial_venta"
    })

    blue = blue.rename(columns={
        "compra": "blue_compra",
        "venta": "blue_venta"
    })


    # 5. Integracion mediante INNER JOIN

    df = pd.merge(
        oficial,
        blue,
        on="fecha",
        how="inner",
        validate="one_to_one"
    )

    print("\nRegistros despues de unir ambos dolares:")
    print(len(df))

    df = pd.merge(
        df,
        riesgo,
        on="fecha",
        how="inner",
        validate="one_to_one"
    )


    # 6. Ordenamiento cronologico

    df = df.sort_values("fecha")

    df = df.reset_index(drop=True)


    # 7. Diagnostico del dataset integrado

    print("\n" + "=" * 50)

    print("RESULTADO DE LA INTEGRACION")

    print("=" * 50)

    print("Registros finales:", len(df))

    print("Cantidad de columnas:", len(df.columns))

    print("Primera fecha:", df["fecha"].min())

    print("Ultima fecha:", df["fecha"].max())

    print("\nValores faltantes por columna:")

    print(df.isna().sum())

    print("\nRegistros por anio:")

    print(df.groupby(df["fecha"].dt.year).size())

    print("\nPrimeras 10 filas:")

    print(df.head(10).to_string(index=False))

    print("\nUltimas 10 filas:")

    print(df.tail(10).to_string(index=False))


    # 8. Verificacion preliminar de registros

    if len(df) < 800:

        raise ValueError(
            "No se alcanza el minimo de 800 registros."
        )

    print("\nMinimo preliminar de 800 registros alcanzado.")

    print("Se verificara nuevamente despues de la limpieza.")


    # 9. Guardar dataset integrado

    archivo = PROCESSED / "dataset_integrado.csv"

    df.to_csv(
        archivo,
        index=False,
        encoding="utf-8"
    )

    print("\nArchivo generado:", archivo)

    print("\nINTEGRACION FINALIZADA")


if __name__ == "__main__":

    try:

        main()

    except (OSError, ValueError) as error:

        print("\nERROR:", error)

        raise SystemExit(1)
