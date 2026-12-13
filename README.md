# Gasto catastrófico en México

¿Se puede identificar qué hogares tienen más riesgo de caer en un **gasto catastrófico en salud** (GC) sin preguntarles cuánto ganan ni cuánto gastan? Con la ENIGH 2024 entrenamos un modelo que ordena a los hogares de más a menos riesgo. Si se atiende al 20% de mayor riesgo, se alcanza al **56% de los hogares con GC**, 2.8 veces más que eligiendo al azar.

Proyecto final de Aprendizaje de máquina, ITAM (diciembre de 2026).
**Equipo:** 
- Ana Paredes - clave única: 225402
- Paulina Garza - clave única: 188456
- Felipe Castro - clave única: 181417
- Andrea Arredondo - clave única: 214803

## Datos

Usamos tres tablas de los microdatos de la [ENIGH 2024 del INEGI](https://www.inegi.org.mx/programas/enigh/nc/2024/):

| Tabla | Nivel de los datos | Contenido |
|---|---|---|
| `concentradohogar` | Hogar | Ingresos y gastos (para definir el GC) y características del hogar. |
| `poblacion` | Persona | Afiliación a servicios de salud, discapacidad y edades. |
| `viviendas` | Vivienda | Características de la vivienda. |

**Definición.** Un hogar tiene GC si su gasto trimestral en salud es mayor o igual al 30% de su ingreso disponible: el ingreso monetario menos el gasto en alimentos dentro del hogar. Los 3,417 hogares con ingreso disponible ≤ 0 quedan fuera, y se modelan 87,997 de los 91,414 hogares.

## Cómo reproducir

**Requisitos:** Para administrar la versión de python y de las librerías utilizamos [uv](https://docs.astral.sh/uv/).

### 1. Clonar e instalar el entorno

```bash
git clone https://github.com/anapparedesr/Gasto-catastrofico-en-Mexico
cd Gasto-catastrofico-en-Mexico
uv sync
```

### 2. Descargar los datos

```bash
uv run python src/descargar_datos.py
```

Baja las tres tablas del sitio del INEGI y deja los CSV en `data/raw/`. La carpeta `data/` se omite del control del versiones.

## Pipeline

| Notebook | Descripción | Salida |
|---|---|---|
| `02_eda` | Análisis exploratorio del concentrado: sumas, ceros, colas, diseño muestral. | (solo análisis) |
| `03_limpieza` | Define el objetivo, arma una fila por hogar con las tres tablas, clasifica las variables (seguras, prohibidas por fuga, diseño) y hace la partición 60/20/20 por UPM. | `data/processed/hogares_modelo.csv`, `grupos_variables.json` |
| `04_modelos` | Validación cruzada (CV) de 5 folds dentro de train: 5 modelos × 3 conjuntos de variables. | `outputs/modelos_cv.csv`, `mejores_params.json` |
| `05_evaluacion` | Evaluación final en prueba, ponderada con el factor de expansión: PR-AUC, cobertura en el top k%, calibración, conformal, grupos, bootstrap por UPM. | `outputs/metricas_test.csv`, `top_k_test.csv`, `conformal_test.csv`, `grupos_test.csv`, `base_vs_poblacion_test.csv`, `importancia_permutacion.csv`, `figuras/curva_pr_test.png` y `figuras/calibracion_test.png` |
| `06_sensibilidad` | Cambia una decisión a la vez (variables, objetivo, pesos, partición) y mide el efecto en la validación cruzada. | `outputs/sensibilidad_cv.csv` |
| `ana_04_baseline_particion_pau` | Baseline: azar, una regla de tres criterios y una logística con sólo variables del hogar. | `outputs/baseline_test.csv`, `baseline_cv.csv` |
| `reporte/generar_figuras.py` | Figuras del reporte a partir de los CSV de `outputs/`. | `outputs/figuras/*.png` |

## Resultados principales

Se muestran resultados sobre el conjunto de prueba, y ponderados con el factor de expansión. La cobertura es el porcentaje de hogares con GC que se alcanzan al atender al 10, 20 o 30% de mayor riesgo.

| modelo | PR-AUC | cobertura 10% | cobertura 20% | cobertura 30% |
|---|---|---|---|---|
| azar | 0.037 | 9.8% | 22.6% | 30.5% |
| regla simple | 0.073 | 24.1% | 37.8% | 48.0% |
| logística (hogar) | 0.094 | 28.7% | 43.8% | 59.3% |
| **logística con población (elegido)** | **0.111** | **32.9%** | **55.6%** | **65.9%** |

El modelo elegido es una logística con lasso que suma afiliación, discapacidad y composición de los integrantes. Igualó o superó a random forest y boosting. Lo que más ayudó fue agregar la información de las personas, no un algoritmo más complejo.

## Estructura del repositorio

```
data/         # microdatos y base procesada (fuera de git: se genera en los pasos 2 y 3)
notebooks/    # el pipeline (02 a 06 y ana_04) y notebooks exploratorios
outputs/      # tablas de resultados y figuras/
reporte/      # reporte.tex, reporte.pdf y el script de figuras
docs/         # resúmenes, catálogo de la ENIGH, seguimiento de metodología y referencias
src/          # descarga de datos y código exploratorio
```

## Notas de reproducibilidad

- La semilla es 42 en todos los pasos. Con los mismos datos, la partición, los hiperparámetros y la logística se replican exactamente; el random forest puede variar en el tercer decimal según la máquina.
- El modelo se entrena sin el factor de expansión y se evalúa con él. La justificación se puede encontrar en la sección 2 de [`docs/resumen_modelos.md`](docs/resumen_modelos.md).
- El PDF se compila con `pdflatex` (pdfTeX 1.40.29, TeX Live 2026) sobre `reporte/reporte.tex`.
