"""Exporta TODAS las lecturas de los sensores de la estación QRO-CENTRO-01.

Descarga los datos desde la API pública del proyecto (no necesita contraseñas ni
DATABASE_URL) y genera un CSV y un Excel con una hoja de diccionario de datos.

Uso (desde la raíz del repositorio):
    python data_science/exportar_lecturas_sensores.py
"""

from pathlib import Path

import pandas as pd
import requests

# --- Configuración ---
URL_API = "https://microclima-api.onrender.com/api/v1/estaciones/QRO-CENTRO-01/lecturas"
HORAS_ATRAS = 24 * 31          # máximo que permite la API (31 días)
LIMITE = 10000                 # máximo de registros que permite la API
ZONA_HORARIA = "America/Mexico_City"
TIEMPO_ESPERA_S = 120          # Render (plan gratuito) tarda ~1 min en "despertar"
CARPETA_SALIDA = Path("data_science/entregable")

# Umbral para marcar lecturas con sol directo sobre el sensor de luz (lux)
UMBRAL_SOL_DIRECTO_LUX = 2000

DICCIONARIO = [
    ("fecha_hora_local", "Fecha y hora de la lectura en Querétaro (UTC-06:00)", "fecha-hora"),
    ("temperatura_bme280", "Temperatura del sensor principal BME280 (promedio de 1 min)", "°C"),
    ("temperatura_dht11", "Temperatura del sensor de respaldo DHT11", "°C"),
    ("humedad", "Humedad relativa (BME280)", "%"),
    ("presion_hpa", "Presión atmosférica a la altura de la estación (BME280)", "hPa"),
    ("iluminancia_lux", "Iluminancia (BH1750)", "lux"),
    ("diferencia_sensores", "temperatura_dht11 - temperatura_bme280", "°C"),
    ("sol_directo", f"1 si iluminancia > {UMBRAL_SOL_DIRECTO_LUX} lux (posible sol directo en la caja)", "0/1"),
]


def descargar_lecturas() -> pd.DataFrame:
    """Pide las lecturas a la API y las devuelve como DataFrame."""
    print("Descargando lecturas (puede tardar si el servidor estaba dormido)...")
    respuesta = requests.get(
        URL_API,
        params={"horas": HORAS_ATRAS, "limite": LIMITE},
        timeout=TIEMPO_ESPERA_S,
    )
    respuesta.raise_for_status()  # detiene el script si la API responde con error
    return pd.DataFrame(respuesta.json())


def transformar(df: pd.DataFrame) -> pd.DataFrame:
    """Convierte la hora a Querétaro, renombra columnas y agrega variables derivadas."""
    # La API entrega la hora en UTC; se convierte a hora local y se quita la zona para Excel
    df["fecha_hora_local"] = (
        pd.to_datetime(df["ts"], utc=True).dt.tz_convert(ZONA_HORARIA).dt.tz_localize(None)
    )
    df = df.rename(
        columns={"temperatura_bmp": "temperatura_bme280", "temperatura_dht": "temperatura_dht11"}
    )
    df["diferencia_sensores"] = (df["temperatura_dht11"] - df["temperatura_bme280"]).round(1)
    df["sol_directo"] = (df["iluminancia_lux"] > UMBRAL_SOL_DIRECTO_LUX).astype(int)

    columnas = [c for c, _, _ in DICCIONARIO]
    df = df[columnas].sort_values("fecha_hora_local").reset_index(drop=True)

    # Controles de calidad
    duplicados = df["fecha_hora_local"].duplicated().sum()
    if duplicados:
        print(f"Aviso: se eliminaron {duplicados} lecturas duplicadas")
        df = df.drop_duplicates("fecha_hora_local")
    return df


def resumen_por_dia(df: pd.DataFrame) -> pd.DataFrame:
    """Cuántas lecturas hay por día y sus valores medios (útil para ver huecos)."""
    return (
        df.groupby(df["fecha_hora_local"].dt.date)
        .agg(
            lecturas=("temperatura_bme280", "size"),
            primera=("fecha_hora_local", "min"),
            ultima=("fecha_hora_local", "max"),
            temp_media=("temperatura_bme280", "mean"),
            humedad_media=("humedad", "mean"),
        )
        .round(1)
        .rename_axis("fecha")
        .reset_index()
    )


def main() -> None:
    df = transformar(descargar_lecturas())
    dias = resumen_por_dia(df)

    CARPETA_SALIDA.mkdir(parents=True, exist_ok=True)
    ruta_csv = CARPETA_SALIDA / "lecturas_sensores_qro_centro_01.csv"
    ruta_xlsx = CARPETA_SALIDA / "lecturas_sensores_qro_centro_01.xlsx"

    df.to_csv(ruta_csv, index=False, encoding="utf-8")
    with pd.ExcelWriter(ruta_xlsx) as escritor:
        df.to_excel(escritor, sheet_name="Lecturas", index=False)
        dias.to_excel(escritor, sheet_name="Resumen por dia", index=False)
        pd.DataFrame(DICCIONARIO, columns=["columna", "descripcion", "unidad"]).to_excel(
            escritor, sheet_name="Diccionario", index=False
        )

    print(f"{len(df)} lecturas, de {df['fecha_hora_local'].min()} a {df['fecha_hora_local'].max()}")
    print(dias.to_string(index=False))
    print(f"Guardado en {ruta_csv} y {ruta_xlsx}")


if __name__ == "__main__":
    main()
