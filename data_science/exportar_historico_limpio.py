"""Exporta el histórico ERA5 (2023-2025) limpio y transformado, igual al de la base de datos.

Reutiliza preparar_historico() de cargar_bd.py para que el archivo entregado tenga
exactamente las mismas transformaciones que la tabla historico_era5.

Uso (desde la raíz del repositorio):
    python data_science/exportar_historico_limpio.py
"""

import sys
from pathlib import Path

import pandas as pd

# Permite importar cargar_bd.py desde la misma carpeta
sys.path.insert(0, str(Path(__file__).parent))
from cargar_bd import preparar_historico  # noqa: E402

CARPETA_SALIDA = Path("data_science/entregable")

# Descripción de cada columna para la hoja "Diccionario" del Excel
DICCIONARIO = [
    ("ts", "Fecha y hora local de Querétaro (America/Mexico_City, UTC-06:00)", "fecha-hora"),
    ("latitud", "Latitud del punto de la malla ERA5-Land", "grados"),
    ("longitud", "Longitud del punto de la malla ERA5-Land", "grados"),
    ("temperatura", "Temperatura del aire a 2 m", "°C"),
    ("humedad", "Humedad relativa a 2 m (ERA5 vía Open-Meteo)", "%"),
    ("presion_hpa", "Presión en superficie (convertida de Pa a hPa)", "hPa"),
    ("radiacion_wm2", "Radiación solar de onda corta", "W/m²"),
]


def main() -> None:
    df = preparar_historico()

    # Excel no admite fechas con zona horaria: se guarda la hora local sin el desfase
    df["ts"] = df["ts"].dt.tz_localize(None)

    # Controles de calidad antes de exportar
    assert df["ts"].is_unique, "Hay horas duplicadas"
    assert not df.isna().any().any(), "Hay valores vacíos"

    CARPETA_SALIDA.mkdir(parents=True, exist_ok=True)
    ruta_csv = CARPETA_SALIDA / "historico_era5_queretaro_limpio.csv"
    ruta_xlsx = CARPETA_SALIDA / "historico_era5_queretaro_limpio.xlsx"

    # CSV con punto decimal y separador coma (formato estándar para análisis)
    df.to_csv(ruta_csv, index=False, encoding="utf-8")

    with pd.ExcelWriter(ruta_xlsx) as escritor:
        df.to_excel(escritor, sheet_name="Datos", index=False)
        pd.DataFrame(DICCIONARIO, columns=["columna", "descripcion", "unidad"]).to_excel(
            escritor, sheet_name="Diccionario", index=False
        )

    print(f"{len(df)} registros, de {df['ts'].min()} a {df['ts'].max()}")
    print(f"Guardado en {ruta_csv} y {ruta_xlsx}")


if __name__ == "__main__":
    main()
