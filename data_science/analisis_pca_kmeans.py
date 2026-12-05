import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
from sklearn.cluster import KMeans

# 1. Cargar ambas bases limpias
df_hist = pd.read_excel("Historico_era5_queretaro_limpio.xlsx", sheet_name="Datos")
df_esp = pd.read_excel("lecturas_sensores_qro_centro_01.xlsx", sheet_name="Lecturas")

# 2. PCA + K-Means sobre el histórico (26,304 horas)
features = ['temperatura', 'humedad', 'presion_hpa', 'radiacion_wm2']
X = df_hist[features].copy()

scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)

pca = PCA(n_components=2, random_state=42)
X_pca = pca.fit_transform(X_scaled)

kmeans = KMeans(n_clusters=4, random_state=42, n_init=10)
df_hist['Cluster_ID'] = kmeans.fit_predict(X_scaled)

nombres_clusters = {
    0: "Mediodía Soleado Templado",
    1: "Noche / Madrugada Fresca y Húmeda",
    2: "Tarde-Noche Templada y Seca",
    3: "Tarde Calurosa y Muy Seca (Pico Térmico)"
}
df_hist['Perfil_Microclimatico'] = df_hist['Cluster_ID'].map(nombres_clusters)
df_hist['PC1'] = np.round(X_pca[:, 0], 4)
df_hist['PC2'] = np.round(X_pca[:, 1], 4)

# Columnas auxiliares de tiempo
df_hist['Fecha'] = df_hist['ts'].dt.date
df_hist['Año'] = df_hist['ts'].dt.year
df_hist['Mes'] = df_hist['ts'].dt.month
df_hist['Hora'] = df_hist['ts'].dt.hour

# Preparar hoja 1: Datos_PCA_KMeans
cols_export = [
    'ts', 'Fecha', 'Año', 'Mes', 'Hora',
    'temperatura', 'humedad', 'presion_hpa', 'radiacion_wm2',
    'PC1', 'PC2', 'Cluster_ID', 'Perfil_Microclimatico'
]
df_export = df_hist[cols_export].rename(columns={
    'ts': 'Fecha_Hora_Local',
    'temperatura': 'Temperatura (°C)',
    'humedad': 'Humedad_Relativa (%)',
    'presion_hpa': 'Presión (hPa)',
    'radiacion_wm2': 'Radiación (W/m2)'
})

# Preparar hoja 2: Resumen_Clusters
resumen = df_export.groupby(['Cluster_ID', 'Perfil_Microclimatico']).agg(
    Registros_Horarios=('Temperatura (°C)', 'count'),
    Temp_Promedio_C=('Temperatura (°C)', 'mean'),
    Humedad_Promedio_Pct=('Humedad_Relativa (%)', 'mean'),
    Presion_Promedio_hPa=('Presión (hPa)', 'mean'),
    Radiacion_Promedio_Wm2=('Radiación (W/m2)', 'mean')
).reset_index()
resumen['Porcentaje_Total (%)'] = np.round(resumen['Registros_Horarios'] / len(df_export) * 100, 1)
for c in ['Temp_Promedio_C', 'Humedad_Promedio_Pct', 'Presion_Promedio_hPa', 'Radiacion_Promedio_Wm2']:
    resumen[c] = np.round(resumen[c], 2)

# 3. Cruce ESP32 vs Histórico (mismo Mes y Hora)
baseline = df_hist.groupby(['Mes', 'Hora']).agg(
    Temp_Hist_Media_C=('temperatura', 'mean'),
    Humedad_Hist_Media_Pct=('humedad', 'mean'),
    Presion_Hist_Media_hPa=('presion_hpa', 'mean')
).round(2).reset_index()

df_esp['Fecha'] = df_esp['fecha_hora_local'].dt.date
df_esp['Mes'] = df_esp['fecha_hora_local'].dt.month
df_esp['Hora'] = df_esp['fecha_hora_local'].dt.hour

df_cruce = df_esp.merge(baseline, on=['Mes', 'Hora'], how='left')
df_cruce['Anomalia_Temp_C'] = (df_cruce['temperatura_bme280'] - df_cruce['Temp_Hist_Media_C']).round(2)
df_cruce['Anomalia_Humedad_Pct'] = (df_cruce['humedad'] - df_cruce['Humedad_Hist_Media_Pct']).round(2)
df_cruce['Dif_Presion_hPa'] = (df_cruce['presion_hpa'] - df_cruce['Presion_Hist_Media_hPa']).round(2)

# Preparar hoja 3: Cruce_ESP32_vs_Historico
cols_cruce = [
    'fecha_hora_local', 'Fecha', 'Mes', 'Hora',
    'temperatura_bme280', 'Temp_Hist_Media_C', 'Anomalia_Temp_C',
    'humedad', 'Humedad_Hist_Media_Pct', 'Anomalia_Humedad_Pct',
    'presion_hpa', 'Presion_Hist_Media_hPa', 'Dif_Presion_hPa',
    'iluminancia_lux', 'sol_directo'
]
df_cruce_export = df_cruce[cols_cruce].rename(columns={
    'fecha_hora_local': 'Fecha_Hora_Local',
    'temperatura_bme280': 'Temp_ESP32_C',
    'humedad': 'Humedad_ESP32_Pct',
    'presion_hpa': 'Presion_ESP32_hPa',
    'iluminancia_lux': 'Iluminancia_Lux',
    'sol_directo': 'Sol_Directo'
})

# 4. Exportar Excel completo (3 hojas) para Copilot
output_excel = "Dataset_Microclima_Qro_PCA_KMeans.xlsx"
with pd.ExcelWriter(output_excel, engine="openpyxl") as writer:
    df_export.to_excel(writer, sheet_name="Datos_PCA_KMeans", index=False)
    resumen.to_excel(writer, sheet_name="Resumen_Clusters", index=False)
    df_cruce_export.to_excel(writer, sheet_name="Cruce_ESP32_vs_Historico", index=False)

print("Excel exportado con 3 hojas:", output_excel)
print("Filas en Cruce_ESP32_vs_Historico:", len(df_cruce_export))

# 5. Gráfica comparativa por hora del día (sin sol directo)
df_sin_sol = df_cruce[df_cruce['sol_directo'] == 0]
por_hora = df_sin_sol.groupby('Hora').agg(
    Temp_ESP32=('temperatura_bme280', 'mean'),
    Temp_Hist=('Temp_Hist_Media_C', 'mean'),
    Anomalia=('Anomalia_Temp_C', 'mean')
).reset_index()

plt.style.use('seaborn-v0_8-whitegrid')
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.8), dpi=150)

# Panel 1: Temperatura promedio por hora
ax1.plot(por_hora['Hora'], por_hora['Temp_ESP32'], marker='o', color='#DC2626', linewidth=2.2, label='Prototipo ESP32 (Centro Qro)')
ax1.plot(por_hora['Hora'], por_hora['Temp_Hist'], marker='s', color='#2F6B9A', linewidth=2.2, linestyle='--', label='Histórico ERA5-Land (Nov-Dic)')
ax1.fill_between(por_hora['Hora'], por_hora['Temp_Hist'], por_hora['Temp_ESP32'], color='#DC2626', alpha=0.12)
ax1.set_title('Temperatura por Hora: ESP32 vs. Histórico', fontsize=11.5, fontweight='bold', color='#1E293B')
ax1.set_xlabel('Hora del día (0–23 h)', fontsize=10)
ax1.set_ylabel('Temperatura (°C)', fontsize=10)
ax1.legend(fontsize=8.8)

# Panel 2: Anomalía térmica (Diferencia)
bar_colors = ['#DC2626' if val >= 0 else '#2F6B9A' for val in por_hora['Anomalia']]
ax2.bar(por_hora['Hora'], por_hora['Anomalia'], color=bar_colors, alpha=0.85)
ax2.axhline(0, color='#1E293B', linewidth=1)
ax2.axhline(df_sin_sol['Anomalia_Temp_C'].mean(), color='#D97706', linestyle='--', linewidth=1.8,
            label=f"Promedio: +{df_sin_sol['Anomalia_Temp_C'].mean():.2f} °C")
ax2.set_title('Anomalía Térmica Urbana (ESP32 - Histórico)', fontsize=11.5, fontweight='bold', color='#1E293B')
ax2.set_xlabel('Hora del día (0–23 h)', fontsize=10)
ax2.set_ylabel('Diferencia (°C)', fontsize=10)
ax2.legend(fontsize=9)

plt.tight_layout()
plt.savefig("Grafica_Anomalia_ESP32_vs_Historico.png", dpi=150, bbox_inches='tight')
plt.show()