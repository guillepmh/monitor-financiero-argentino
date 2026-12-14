print("Iniciando programa de scraping...")
import requests
import pandas as pd
import time

from bs4 import BeautifulSoup
from pathlib import Path
from urllib.robotparser import RobotFileParser


# 1. Configuracion

URL_BASE = "https://www.rava.com"

URL_HISTORICO = (
    URL_BASE + "/cotizaciones/historico/riesgo-pais/"
)

ANIO_INICIO = 2019
ANIO_FIN = 2025

AGENTE = "ProyectoAcademicoMineriaDatos/1.0"

HEADERS = {"User-Agent": AGENTE}

CARPETA = Path(__file__).resolve().parent / "data" / "raw"

CARPETA.mkdir(parents=True, exist_ok=True)


# 2. Verificacion de robots.txt

def verificar_robots():

    print("Verificando robots.txt...")

    respuesta = requests.get(
        URL_BASE + "/robots.txt",
        headers=HEADERS,
        timeout=30
    )

    print("HTTP robots.txt:", respuesta.status_code)

    if respuesta.status_code == 404:

        print("El sitio no publica robots.txt")
        time.sleep(1.5)
        return None, 1.5

    respuesta.raise_for_status()

    robots = RobotFileParser()

    robots.parse(respuesta.text.splitlines())

    demora = robots.crawl_delay(AGENTE) or 0

    espera = max(1.5, demora)

    time.sleep(espera)

    return robots, espera


# 3. Extraccion de una pagina mensual

def obtener_mes(anio, mes):

    url = f"{URL_HISTORICO}{anio}/{mes:02d}/"

    respuesta = requests.get(
        url,
        headers=HEADERS,
        timeout=30
    )

    respuesta.raise_for_status()

    soup = BeautifulSoup(
        respuesta.content,
        "html.parser"
    )

    registros = []

    # Buscar la tabla de cotizaciones

    for tabla in soup.find_all("table"):

        encabezados = [
            celda.get_text(strip=True).lower()
            for celda in tabla.find_all("th")
        ]

        if "fecha" not in encabezados:
            continue

        if "cierre" not in encabezados:
            continue

        indice_fecha = encabezados.index("fecha")
        indice_cierre = encabezados.index("cierre")

        for fila in tabla.find_all("tr"):

            celdas = fila.find_all("td")

            if len(celdas) <= max(
                indice_fecha,
                indice_cierre
            ):
                continue

            fecha_texto = celdas[
                indice_fecha
            ].get_text(strip=True)

            cierre_texto = celdas[
                indice_cierre
            ].get_text(strip=True)

            fecha = pd.to_datetime(
                fecha_texto,
                format="%d/%m/%Y",
                errors="coerce"
            )

            cierre = pd.to_numeric(
                cierre_texto.replace(".", "").replace(",", "."),
                errors="coerce"
            )

            if pd.isna(fecha) or pd.isna(cierre):
                continue

            if fecha.year != anio or fecha.month != mes:
                continue

            registros.append({
                "fecha": fecha,
                "riesgo_pais": cierre
            })

    return registros


# 4. Programa principal

def main():

    try:

        robots, espera = verificar_robots()

    except requests.RequestException as error:

        print("Error al verificar robots.txt:", error)
        print("Extraccion cancelada.")
        return False

    registros_totales = []
    errores = []

    for anio in range(ANIO_INICIO, ANIO_FIN + 1):

        for mes in range(1, 13):

            url = f"{URL_HISTORICO}{anio}/{mes:02d}/"

            if robots is not None:

                if not robots.can_fetch(AGENTE, url):

                    print("Acceso no permitido:", url)
                    errores.append(url)
                    continue

            try:

                registros = obtener_mes(anio, mes)

                if not registros:

                    print(f"{anio}-{mes:02d}: Sin registros")
                    errores.append(url)

                else:

                    registros_totales.extend(registros)

                    print(
                        f"{anio}-{mes:02d}: "
                        f"{len(registros)} registros"
                    )

            except requests.HTTPError as error:

                print("Error HTTP:", error)
                errores.append(url)

                # Detenerse ante bloqueos o limites de acceso

                estado = error.response.status_code

                if estado in (401, 403, 429):

                    print("Extraccion detenida por restriccion")
                    return False

            except requests.RequestException as error:

                print("Error de conexion:", error)
                errores.append(url)

            finally:

                time.sleep(espera)

    if not registros_totales:

        print("No se obtuvieron datos.")
        return False

    df = pd.DataFrame(registros_totales)

    df = df.sort_values("fecha")

    archivo = CARPETA / "riesgo_pais.csv"

    df.to_csv(
        archivo,
        index=False,
        encoding="utf-8"
    )

    print("\nEXTRACCION FINALIZADA")

    print("Registros obtenidos:", len(df))
    print("Fechas unicas:", df["fecha"].nunique())
    print("Primera fecha:", df["fecha"].min())
    print("Ultima fecha:", df["fecha"].max())
    print("Paginas con errores:", len(errores))

    print("\nPrimeras filas:")
    print(df.head(10))

    print("\nUltimas filas:")
    print(df.tail(10))

    print("\nArchivo generado:", archivo)

    if errores:

        print("\nPaginas pendientes de revision:")

        for url in errores:
            print(url)

    return not errores


if __name__ == "__main__":

    if not main():
        raise SystemExit(1)
