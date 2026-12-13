<div align="center">

# Gasto catastrófico en salud en México

**Identificación de hogares en riesgo mediante Machine Learning y datos de la ENIGH 2024**

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![uv](https://img.shields.io/badge/uv-6B57A5?style=flat-square&logo=uv&logoColor=white)
![Machine Learning](https://img.shields.io/badge/Machine%20Learning-E68A36?style=flat-square)
![ENIGH 2024](https://img.shields.io/badge/Datos-ENIGH%202024-287D8E?style=flat-square)
![ITAM](https://img.shields.io/badge/ITAM-2026-006341?style=flat-square)

Proyecto final de Aprendizaje de Máquina · ITAM · Diciembre de 2026

[Descripción](#descripción-del-proyecto) · [Resultados](#resultados-principales) · [Ejecución](#cómo-reproducir-el-proyecto) · [Metodología](#metodología) · [Reporte PDF](reporte/reporte.pdf)

</div>

---

## Descripción del proyecto

¿Se puede identificar qué hogares tienen más riesgo de incurrir en un **gasto catastrófico en salud (GC)** sin preguntarles cuánto ganan ni cuánto gastan?

A partir de los microdatos de la ENIGH 2024, entrenamos y evaluamos modelos de aprendizaje de máquina para ordenar a los hogares mexicanos de mayor a menor riesgo de GC. El objetivo es explorar su utilidad para focalizar la atención en los hogares más vulnerables utilizando características del hogar, la vivienda y sus integrantes.

<div align="center">

| Hogares analizados | Cobertura en el top 20% | Frente al azar teórico |
| :---: | :---: | :---: |
| **87,997** | **55.6%** | **2.8×** |

</div>

> [!IMPORTANT]
> Al focalizar la atención en el 20% de los hogares de mayor riesgo, el modelo identifica al 55.6% de los hogares con gasto catastrófico en salud: aproximadamente 2.8 veces la cobertura esperada bajo una selección aleatoria uniforme (20%).

## Resultados principales

Los resultados corresponden al conjunto de prueba y están ponderados con el factor de expansión. La cobertura representa el porcentaje de hogares con GC identificados al seleccionar el 10%, 20% o 30% de mayor riesgo.

| Modelo | PR-AUC | Top 10% | Top 20% | Top 30% |
| :--- | ---: | ---: | ---: | ---: |
| Azar | 0.037 | 9.8% | 22.6% | 30.5% |
| Regla simple | 0.073 | 24.1% | 37.8% | 48.0% |
| Regresión logística (hogar) | 0.094 | 28.7% | 43.8% | 59.3% |
| **Regresión logística (con población)** | **0.111** | **32.9%** | **55.6%** | **65.9%** |

El modelo seleccionado es una regresión logística con regularización Lasso que incorpora información sobre afiliación a servicios de salud, discapacidad y composición de los integrantes del hogar. Igualó o superó a random forest y boosting.

**Hallazgo principal:** incorporar información individual aportó más que utilizar un algoritmo de mayor complejidad.

<div align="center">
  <img src="outputs/figuras/curva_pr_test.png" alt="Curva Precision-Recall en el conjunto de prueba" width="47%">
  <img src="outputs/figuras/calibracion_test.png" alt="Curva de calibración en el conjunto de prueba" width="47%">
</div>

Consulta el [reporte completo](reporte/reporte.pdf) para conocer el análisis y los resultados detallados.

## Cómo reproducir el proyecto

### 1. Requisitos previos

- [Git](https://git-scm.com/).
- [uv](https://docs.astral.sh/uv/getting-started/installation/), para gestionar Python y las dependencias.
- Conexión a internet para descargar las dependencias y los microdatos del INEGI.

### 2. Clonar el repositorio e instalar el entorno

```bash
git clone https://github.com/anapparedesr/Gasto-catastrofico-en-Mexico
cd Gasto-catastrofico-en-Mexico
uv sync
```

### 3. Descargar los datos

Desde la raíz del repositorio, ejecutar:

```bash
uv run python src/descargar_datos.py
```

El script descarga las tres tablas necesarias desde el sitio del INEGI y guarda los archivos CSV en `data/raw/`. La carpeta `data/` se excluye del control de versiones.

### 4. Ejecutar los notebooks

Iniciar JupyterLab desde la raíz del repositorio:

```bash
uv run jupyter lab
```

Si JupyterLab no está incluido entre las dependencias del proyecto, puede iniciarse sin modificar el manifiesto de dependencias mediante:

```bash
uv run --with jupyterlab jupyter lab
```

Abrir la carpeta `notebooks/`, seleccionar el kernel correspondiente al entorno del proyecto y ejecutar todas las celdas de cada notebook. Seguir el orden del pipeline descrito en la sección de metodología: `02_eda`, `03_limpieza`, `04_modelos`, `05_evaluacion` y `06_sensibilidad`. Ejecutar también `ana_04_baseline_particion_pau` para reproducir las comparaciones con los baselines.

> [!NOTE]
> Los notebooks generan la base procesada y las tablas de resultados que utilizan las etapas posteriores. Ejecutar primero la preparación de datos y el entrenamiento antes de la evaluación.

### 5. Generar las figuras del reporte

Una vez generados los CSV de resultados en `outputs/`, ejecutar desde la raíz:

```bash
uv run python reporte/generar_figuras.py
```

Las figuras se guardan en `outputs/figuras/`.

## Datos

Se utilizan tres tablas de los microdatos de la [Encuesta Nacional de Ingresos y Gastos de los Hogares (ENIGH) 2024 del INEGI](https://www.inegi.org.mx/programas/enigh/nc/2024/):

| Tabla | Unidad de observación | Contenido |
| :--- | :--- | :--- |
| `concentradohogar` | Hogar | Ingresos y gastos (para definir el GC) y características del hogar. |
| `poblacion` | Persona | Afiliación a servicios de salud, discapacidad y edades. |
| `viviendas` | Vivienda | Características de la vivienda. |

### Definición de la variable objetivo

Un hogar presenta gasto catastrófico en salud si su gasto trimestral en salud es mayor o igual al 30% de su ingreso disponible:

$$
GC_i = \mathbf{1}\left[\frac{GastoSalud_i}{IngresoMonetario_i-GastoAlimentosHogar_i} \geq 0.30\right]
$$

Se excluyen los hogares cuyo ingreso disponible es menor o igual a cero.

| Muestra | Número de hogares |
| :--- | ---: |
| Total original | 91,414 |
| Excluidos por ingreso disponible no positivo | 3,417 |
| **Muestra final** | **87,997** |

## Metodología

```mermaid
flowchart TD
    A[concentradohogar] --> D[Integración y limpieza]
    B[poblacion] --> D
    C[viviendas] --> D
    D --> E[Definición del objetivo y control de fuga de información]
    E --> F[Partición por UPM]
    F --> G[Entrenamiento 60%]
    F --> H[Validación 20%]
    F --> I[Prueba 20%]
    G --> J[Validación cruzada de 5 folds]
    J --> K[5 modelos × 3 conjuntos de variables]
    K --> L[Selección del modelo]
    L --> M[Evaluación final ponderada]
    I --> M
    M --> N[Resultados y figuras]
```

### Pipeline de ejecución

| Etapa | Notebook o script | Descripción |
| :--- | :--- | :--- |
| 01 · Exploración | `02_eda` | Análisis exploratorio: sumas, ceros, colas y diseño muestral. |
| 02 · Preparación | `03_limpieza` | Integración de tablas, definición del objetivo, clasificación de variables y partición 60/20/20 por UPM. |
| 03 · Entrenamiento | `04_modelos` | Validación cruzada de 5 folds dentro de train: 5 modelos × 3 conjuntos de variables. |
| 04 · Evaluación | `05_evaluacion` | PR-AUC, cobertura top-k, calibración, análisis conformal, evaluación por grupos y bootstrap por UPM. |
| 05 · Sensibilidad | `06_sensibilidad` | Efecto de cambiar variables, objetivo, pesos y partición en validación cruzada. |
| Comparación | `ana_04_baseline_particion_pau` | Azar, regla de tres criterios y regresión logística con variables del hogar. |
| Visualización | `reporte/generar_figuras.py` | Generación de figuras del reporte a partir de los resultados. |

<details>
<summary><b>Archivos generados por cada etapa</b></summary>

| Notebook o script | Salidas |
| :--- | :--- |
| `02_eda` | Análisis exploratorio (sin archivos de salida indicados). |
| `03_limpieza` | `data/processed/hogares_modelo.csv`, `grupos_variables.json` |
| `04_modelos` | `outputs/modelos_cv.csv`, `mejores_params.json` |
| `05_evaluacion` | `outputs/metricas_test.csv`, `top_k_test.csv`, `conformal_test.csv`, `grupos_test.csv`, `base_vs_poblacion_test.csv`, `importancia_permutacion.csv`, `figuras/curva_pr_test.png`, `figuras/calibracion_test.png` |
| `06_sensibilidad` | `outputs/sensibilidad_cv.csv` |
| `ana_04_baseline_particion_pau` | `outputs/baseline_test.csv`, `baseline_cv.csv` |
| `reporte/generar_figuras.py` | `outputs/figuras/*.png` |

</details>

## Estructura del repositorio

```text
Gasto-catastrofico-en-Mexico/
├── data/          # Microdatos y base procesada (fuera de Git)
├── notebooks/     # Pipeline y notebooks exploratorios
├── outputs/       # Tablas de resultados
│   └── figuras/   # Visualizaciones
├── reporte/       # Reporte LaTeX, PDF y script de figuras
├── docs/          # Metodología, catálogo ENIGH y referencias
└── src/           # Descarga de datos y código exploratorio
```

## Reproducibilidad

- Se utiliza la semilla `42` en todos los pasos. Con los mismos datos se replican la partición, los hiperparámetros y la regresión logística; random forest puede variar en el tercer decimal según la máquina.
- Los modelos se entrenan sin el factor de expansión y se evalúan con él. La justificación se encuentra en la sección 2 del [resumen de modelos](docs/resumen_modelos.md).
- El reporte se compila con `pdflatex` sobre `reporte/reporte.tex` (pdfTeX 1.40.29, TeX Live 2026).

## Equipo

Proyecto final de **Aprendizaje de Máquina**, Instituto Tecnológico Autónomo de México (ITAM), diciembre de 2026.

| Integrante | Clave única |
| :--- | :--- |
| Ana Paredes | 225402 |
| Paulina Garza | 188456 |
| Felipe Castro | 181417 |
| Andrea Arredondo | 214803 |

---

<div align="center">

**ITAM · Aprendizaje de Máquina · 2026**

</div>
