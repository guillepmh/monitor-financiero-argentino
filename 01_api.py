
# importo librerias

import requests
import pandas as pd
import time
from pathlib import Path


# 1. Configuración del proyecto

# de esta api toma la data de las cotizaciones y pongo fechas de incio y fecha de fin
URL_BASE = "https://api.argentinadatos.com/v1/cotizaciones/dolares"

FECHA_INICIO = "2019-01-01"
FECHA_FIN = "2025-12-31"

CARPETA = Path(__file__).resolve().parent / "data" / "raw"

#creo la carpeta
CARPETA.mkdir(parents=True, exist_ok=True)


# 2. Def. la funcion obtener_dolar
# entre otras cosas con pandas, manipulo la data, la copio y veo si hay datos vacios

def obtener_dolar(tipo):

    url = f"{URL_BASE}/{tipo}"

    print(f"\nConsultando dolar {tipo}...")

    try:

        respuesta = requests.get(url, timeout=30)

        print("Estado HTTP:", respuesta.status_code)

        respuesta.raise_for_status()

        datos = respuesta.json()

        if not isinstance(datos, list) or not datos:
            raise ValueError("Respuesta de API invalida")

        df = pd.DataFrame(datos)

        columnas = ["fecha", "compra", "venta"]

        if not set(columnas).issubset(df.columns):
            raise ValueError("Faltan columnas esperadas")

        df["fecha"] = pd.to_datetime(
            df["fecha"],
            errors="coerce"
        )

        # Selección del período de estudio

        df = df[
            df["fecha"].between(FECHA_INICIO, FECHA_FIN)
        ].copy()

        df = df.sort_values("fecha")

        if df.empty:
            raise ValueError("No hay datos para el periodo")

        # Guardo los datos

        archivo = CARPETA / f"dolar_{tipo}.csv"

        df.to_csv(
            archivo,
            index=False,
            encoding="utf-8"
        )

        print("Registros obtenidos:", len(df))
        print("Primera fecha:", df["fecha"].min())
        print("Ultima fecha:", df["fecha"].max())
        print("Archivo generado:", archivo)

        return df

    except (requests.RequestException, ValueError) as error:

        print(f"Error al obtener dolar {tipo}: {error}")

        return None


# 3. Ejecuto el programa

if __name__ == "__main__":

    oficial = obtener_dolar("oficial")

    time.sleep(1.5)

    blue = obtener_dolar("blue")

    if oficial is not None and blue is not None:

        print("\nEXTRACCION FINALIZADA")

        print("Registros oficial:", len(oficial))
        print("Registros blue:", len(blue))

        print("\nPrimeras filas dolar oficial:")
        print(oficial.head())

        print("\nPrimeras filas dolar blue:")
        print(blue.head())

    else:

        print("\nERROR: Extraccion incompleta")

        raise SystemExit(1)
