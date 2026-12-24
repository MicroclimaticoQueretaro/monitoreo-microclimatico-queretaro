# Monitoreo Microclimático de Querétaro

![Estado](https://img.shields.io/badge/estado-concluido-brightgreen)
![Licencia](https://img.shields.io/badge/licencia-MIT-blue)

Estación meteorológica de bajo costo instalada en el Centro Histórico de Querétaro. Mide el clima de la calle minuto a minuto y lo compara con los datos de la región para estudiar la **isla de calor urbana**.

**[Ver el sitio en línea](https://microclima-dashboard.onrender.com)** (los datos pueden tardar cerca de un minuto en aparecer si el servidor estaba inactivo).

## ¿Por qué lo hicimos?

Cuando consultamos la temperatura de una ciudad, casi siempre vemos el dato de un modelo que promedia varios kilómetros. Ese número no sabe si estamos bajo un árbol o en una calle de piedra a las tres de la tarde.

Quisimos responder una pregunta concreta: **¿cuántos grados más caliente está el centro de Querétaro que su entorno?** Para eso construimos la estación, el servidor que guarda los datos y el sitio donde se pueden consultar.

El proyecto comenzó en la materia de IoT del TecNM, campus Querétaro, y se presentó el 4 de diciembre de 2026 en el cierre de actividades del Programa PILA.

## Cómo funciona

```mermaid
flowchart LR
    A["Estación ESP32<br/>BME280, DHT11, BH1750"] -- "lecturas (HTTPS)" --> B["API<br/>FastAPI"]
    B <--> C[("PostgreSQL")]
    D["Histórico ERA5<br/>2023-2025"] --> C
    E["Modelo regional<br/>Open-Meteo"] --> B
    B --> F["Sitio web<br/>React"]
    B <-- "órdenes y estado (MQTT)" --> A
```

1. El ESP32 toma una muestra cada 5 segundos y envía el promedio de cada minuto. Si se cae el WiFi, guarda hasta una hora de lecturas y las envía al reconectarse.
2. La API verifica el token de la estación, rechaza valores físicamente imposibles y guarda la lectura.
3. El sitio muestra las mediciones junto con dos referencias. Desde un panel de administración también se puede activar o detener la estación a distancia.

Las dos referencias responden preguntas distintas:

| Referencia | Pregunta |
|---|---|
| Modelo de Open-Meteo para la misma hora | ¿La calle está más caliente que la región en este momento? (**brecha térmica**) |
| Promedio ERA5-Land 2023-2025 del mismo mes y hora | ¿Hace más calor de lo normal para esta época? (**anomalía**) |

## Resultados

### Brecha térmica

Para la presentación final analizamos 996 lecturas tomadas en 5 días, unas 16.6 horas de medición no continua:

| Momento del día | Brecha térmica |
|---|---|
| Tarde (14 h a 17 h) | +2 a +5 °C |
| Madrugada (0 h a 6 h) | +8 a +9 °C |

El ciclo, menor por la tarde y mayor de madrugada, es el que se espera de una isla de calor. La magnitud, en cambio, **no se debe leer como el efecto de la ciudad por sí solo**. La estación estaba en una caja cerrada, junto a una ventana de vidrio, y el edificio conserva calor durante la noche. Los propios sensores lo delataron: la humedad se mantuvo entre 40 y 50 % mientras la región llegaba a 79 %.

El sistema funcionó de extremo a extremo; para medir la isla de calor con precisión hace falta una instalación al aire libre.

### ¿Qué tipos de clima tiene Querétaro?

Después de la presentación, Kevin agrupó las 26,304 horas del histórico según su temperatura, humedad, presión y radiación, con K-Means. Aparecieron cuatro perfiles:

| Perfil | Horas | Temperatura media | Humedad media |
|---|---|---|---|
| Noche y madrugada, fresca y húmeda | 45.0 % | 14.4 °C | 84 % |
| Tarde-noche, templada y seca | 22.8 % | 19.7 °C | 45 % |
| Mediodía soleado y templado | 17.2 % | 22.4 °C | 43 % |
| Tarde calurosa y muy seca | 15.0 % | 28.4 °C | 20 % |

Para dibujarlos en un plano usamos PCA, que resume las cuatro variables en dos ejes y conserva el 87.8 % de la variación de los datos.

![Horas del histórico agrupadas en cuatro perfiles climáticos](data_science/Grafica_PCA_KMeans_Queretaro.png)

### La estación frente a lo normal para la época

También comparó las lecturas de la estación, que para entonces ya eran 1,252, con el promedio histórico del mismo mes y hora. Sin contar los momentos de sol directo sobre el sensor, la estación marcó en promedio **3.6 °C más**. La diferencia casi desaparece hacia las 16 h y ronda los 6 °C durante la madrugada.

![Temperatura de la estación y promedio histórico por hora del día](data_science/Grafica_Anomalia_ESP32_vs_Historico.png)

Aquí vale la misma advertencia sobre la instalación. Además, son pocos días de medición y no hay lecturas entre las 6 y las 8 h.

## Tecnologías

| Parte | Herramientas |
|---|---|
| Estación | ESP32, C++ (PlatformIO), BME280, DHT11, BH1750, LCD 16x2 |
| API | Python, FastAPI, Pydantic, pytest |
| Datos | PostgreSQL, pandas, scikit-learn, Matplotlib |
| Sitio web | React, Vite, Recharts |
| Infraestructura | Docker, Render, Neon, EMQX Cloud (MQTT) |

## Ejecutarlo en local

Se necesita Python 3.12 o superior, Docker Desktop y Git.

```bash
git clone https://github.com/marialuisaas/monitoreo-microclimatico-queretaro.git
cd monitoreo-microclimatico-queretaro

# Variables de entorno: editar .env con contraseñas propias
cp .env.example .env

# Base de datos, API y sitio web
docker compose up -d --build
```

- Sitio web: http://localhost:5173
- Documentación de la API: http://localhost:8000/docs

Para cargar también el histórico se necesita el archivo `data/Datos_Climaticos_Completos.csv`, que no está en el repositorio por su tamaño:

```bash
python -m venv .venv
source .venv/Scripts/activate      # Linux o macOS: source .venv/bin/activate
pip install -r requirements.txt

python data_science/etl_satelite.py
python data_science/corregir_humedad_era5.py
python data_science/cargar_bd.py
```

El análisis de perfiles usa los archivos de Excel que ya están en el repositorio, así que no necesita la base de datos:

```bash
cd data_science
python analisis_pca_kmeans.py
```

## Estructura del repositorio

```
├── api/             API REST y pruebas automáticas
├── data_science/    Limpieza, carga, análisis y exportación de datos
├── db/init/         Esquema de la base de datos
├── docs/            Guías de despliegue y de trabajo en equipo
├── iot/firmware/    Programa del ESP32
└── web/             Sitio web
```

Más detalles en la documentación de cada parte: [API](api/README.md), [firmware y conexiones](iot/firmware/README.md), [sitio web](web/README.md) y [despliegue en la nube](docs/despliegue.md).

## Qué mejoraríamos

- Colocar la estación en un abrigo ventilado, al aire libre y a la sombra.
- Usar un sensor de temperatura más preciso, como el SHT45.
- Agregar una estación de referencia en un parque o en la periferia, y después más puntos en el centro.
- Medir durante semanas seguidas.
- Ejecutar las pruebas automáticamente con GitHub Actions.

## Equipo

- **Maria Luisa Alves Silva** ([@marialuisaas](https://github.com/marialuisaas)), Universidad Estatal de Minas Gerais, Brasil
- **Alexa Benítez Rivera**, TecNM campus Querétaro
- **Kevin Ailton Garzón Castro**, TecNM campus Querétaro

## Datos y licencia

El histórico proviene de ERA5 y ERA5-Land (Copernicus / ECMWF), consultado a través de [Open-Meteo](https://open-meteo.com/), que también proporciona el modelo regional.

El código se distribuye bajo la [licencia MIT](LICENSE).
