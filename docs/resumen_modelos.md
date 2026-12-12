# Resumen: datos, modelos y resultados

La visión completa del proyecto: qué pregunta contestamos, qué tienen de particular los datos, por qué tomamos cada decisión, qué medimos y cómo salió. El detalle del EDA está en `hallazgos_eda.md`.

**En corto:** con características del hogar (del concentrado y de la tabla `poblacion`), el modelo encuentra hogares con gasto catastrófico (GC) unas 3 veces mejor que escoger al azar. En el top 20% de los hogares de México quedan 56% de los GC. Sirve para priorizar, no para decidir hogar por hogar. Agregar afiliación y discapacidad fue lo que más ayudó, sobre todo en las ciudades. Ni el algoritmo ni los hiperparámetros cambian mucho.

De dónde sale cada número:
- sin marca: está en los notebooks `02` a `05` o en `outputs/`
- con ★: sale de `06_sensibilidad.ipynb` (y de `outputs/sensibilidad_cv.csv`), con los mismos 5 folds dentro de train y sin tocar test

---

## 0. El problema

**La pregunta:** con lo que se sabe de un hogar sin preguntarle cuánto gasta ni cuánto gana, ¿qué tan probable es que caiga en gasto catastrófico en salud?

**Para qué:** un programa con presupuesto limitado (un seguro, un apoyo, una visita) tiene que escoger a quién llegar primero. Lo que entregamos es un orden de hogares de más a menos riesgo, y la pregunta práctica es "si cubro al 10, 20 o 30% de los hogares, ¿a cuántos de los que caen en GC alcanzo?".

**Por qué así y no de otra forma**
- **Clasificación y no regresión:** lo que importa es pasar del umbral de 30%, no cuánto se gasta exactamente
- **Ordenar más que clasificar:** con 3.5% de positivos casi ningún hogar va a tener más de 50% de probabilidad, entonces un corte en 0.5 diría "nadie". Lo útil es el orden y el corte lo pone el presupuesto
- **Sin preguntar ingreso ni gasto:** si ya supiéramos el gasto en salud no haría falta el modelo, y el ingreso es justo lo que forma el objetivo. Además en la práctica es lo más difícil y caro de medir
- **Riesgo, no pronóstico:** la ENIGH es un corte de un solo trimestre. El modelo aprende qué hogares se parecen a los que tuvieron GC, no predice el siguiente trimestre

## Pipeline

```mermaid
flowchart TD
    A["INEGI · ENIGH 2024<br/>concentradohogar · poblacion · viviendas"] -->|src/descargar_datos.py| B[("data/raw")]
    B --> C["02_eda<br/>árbol de sumas, ceros, colas, diseño muestral"]
    C --> D["03_limpieza"]
    B --> D
    D --> D1["objetivo<br/>salud / (ingreso monetario − alimentos) >= 30%"]
    D --> D2["variables por hogar<br/>concentrado + personas agregadas + vivienda"]
    D --> D3["catálogo de grupos<br/>seguras · prohibidas · objetivo · diseño"]
    D --> D4["partición agrupada por UPM<br/>60% train · 20% calibración · 20% test"]
    D1 & D2 & D3 & D4 --> E[("hogares_modelo.csv<br/>grupos_variables.json")]
    E --> F["04_modelos · solo train<br/>CV de 5 folds por UPM, grid search por PR-AUC<br/>5 modelos × 3 conjuntos de variables"]
    F --> G[("mejores_params.json")]
    E --> H["05_evaluacion"]
    G --> H
    H --> H1["calibración → cuantiles de conformal"]
    H --> H2["test con factor → PR-AUC, top-k,<br/>calibración, grupos, base vs población"]
    E --> I["06_sensibilidad · solo train<br/>una decisión a la vez contra la referencia"]
    G --> I
    H2 & I --> J["outputs/ y este resumen"]
```

Dos reglas atraviesan todo el pipeline:
- **Lo que aprende de los datos se ajusta solo con train** (escalar, one-hot, hiperparámetros). Si se ajusta con todo, el modelo ya "vio" test y las métricas salen optimistas
- **Test se usa al final y no se escoge nada con él.** Las decisiones se toman con la CV dentro de train. Si se escoge viendo test, test deja de medir qué pasa con hogares nuevos

## 1. Qué tienen de particular los datos y qué implica

| cómo son los datos | qué problema trae | qué decidimos |
|---|---|---|
| encuesta por muestreo: cada hogar representa a `factor` hogares y se sobremuestreó lo rural y pobre (39% de la muestra, 20% del país) | las métricas en la muestra describen a la muestra, no a México | entrenar sin `factor`, evaluar con él (sección 2) |
| los hogares vienen en conglomerados (UPMs de vecinos, 6 hogares en mediana) | vecinos se parecen; si uno queda en train y otro en test, el modelo "acierta" por haber visto al vecino | partición y folds agrupados por `upm` |
| el objetivo se calcula con columnas de la misma base (`salud`, ingreso, alimentos), y la base es un árbol de sumas exactas | cualquier total o parte de esas ramas le enseña al modelo la fórmula, no el riesgo (fuga) | catálogo de grupos con prohibidas, chequeo de AUC por variable |
| es un solo trimestre, todo se mide al mismo tiempo | variables que son consecuencia del gasto (préstamos, recortar otros gastos, ayudas en especie) parecen predictores | fuera todo lo que pudo pasar por el evento |
| 3.5% de positivos | la accuracy no sirve y la ROC-AUC se ve bien aunque la precisión sea mala | PR-AUC, recall y precisión en el top-k, conformal por clase |
| montos con colas larguísimas y muchos ceros | en la logística un monto así domina el coeficiente | no entran montos en pesos; ingresos solo como binarias (tiene / no tiene) |
| información en tres tablas con distinta unidad (hogar, persona, vivienda) | hay que llevar todo a una fila por hogar sin duplicar | agregar personas por hogar (alguien con, proporción de, el jefe) y comprobar que cuadre con `tot_integ` |
| variables nominales con códigos numéricos (`entidad`, `clase_hog`) | el código 32 no es "más" que el 1 | one-hot |

### 1.1 Qué encontramos

- **Base:** ENIGH 2024. `concentradohogar` tiene 91,414 hogares y 126 columnas, sin nulos ni duplicados. Además usamos `poblacion` (un renglón por persona) y `viviendas`
- **Ceros:** 68 de 103 montos son cero en más de la mitad de los hogares. Quieren decir "no gastó" o "no recibió", no son faltantes
- **Sumas:** los totales cuadran exacto con sus partes, asi que hay mucha redundancia y riesgo de fuga
- **Montos:** colas muy largas, con ingresos de millones casi todos por `rentas`
- **Muestra:** 39% de los hogares es rural, ponderado es 20%
- **GC:** 3.5% de los hogares. Es más común en lo rural, en estratos bajos y con adultos de 65+
- **Población:** con alguien con discapacidad el GC es 6.8% contra 2.7% sin. Con alguien con seguridad social es 2.4% contra 5.4% sin

## 2. Cómo los tratamos y por qué

**Objetivo.** `gasto_catastrofico` = 1 si `salud / (ingreso monetario - ali_dentro) >= 30%`.
- Es la metodología de la OMS (Xu) que usa Vázquez: el gasto en salud contra la *capacidad de pago*, lo que queda después de comer. Un hogar pobre no puede dejar de comer para pagar al doctor
- Ingreso monetario y no `ing_cor` porque la renta imputada y lo recibido en especie no sirven para pagar. Así queda dinero contra dinero
- Los 3,417 hogares con ingreso disponible <= 0 quedan fuera: la división no está definida. La versión `gasto_catastrofico_incl` los cuenta como GC si gastaron algo en salud (1,957), y se usa para ver si cambia el resultado

**Con todos los hogares, no solo los que gastaron en salud.** Gastar algo en salud ya es parte del resultado; filtrar por eso es condicionar en lo que se quiere predecir. Y el programa se aplicaría a todos los hogares.

**Fuga.** Quedaron fuera 78 columnas: las del ingreso en pesos (denominador), el resto del gasto del trimestre (si se gastó mucho en salud se recortó lo demás), préstamos, deudas y ayudas en especie (formas de pagar el evento), y `problema_salud_reciente`. La prueba de que importa: con `salud` como predictor la PR-AUC pasa de 0.12 a 0.57 ★, un modelo que se ve increíble y no sirve para nada.

**Variables.**
- del concentrado: tamaño y composición del hogar, edad, sexo y educación del jefe, entidad, localidad, estrato. Categorías chiquitas juntas con su vecina (preescolar con sin instrucción, compuesto con corresidente) para que no tengan coeficientes con 27 hogares
- proporciones (dependientes, ocupados, perceptores entre integrantes) en vez de conteos: `menores + p12_64 + p65mas` suma exacto `tot_integ`, y en la logística serían colineales
- de `poblacion`, llevadas a nivel hogar quitando trabajadores domésticos y huéspedes:
  - afiliación: alguien o el jefe con seguridad social (IMSS, ISSSTE, PEMEX), proporción con seguridad social, sin afiliación y sin acceso, IMSS-Bienestar, seguro privado. La seguridad social cubre los eventos grandes, que son los que causan GC (51% del gasto de los hogares con GC es hospitalización)
  - discapacidad: alguien con mucha dificultad o que no puede hacer alguna actividad, cuántos, si es el jefe, y dificultad leve. Es necesidad de atención constante
  - composición: menores de 5, mujeres de 15 a 49, jefe en pareja. Son los grupos que más usan servicios (partos, niños chiquitos)
- de `viviendas`: piso de tierra, taza de baño, calentador, cocinar con leña, aire acondicionado, cuartos por persona. Se construyen pero no entran, no sumaron
- no se usan `diabetes` ni `pres_alta`: dicen si a la persona le hicieron la prueba, no si está enferma

**Partición 60/20/20, agrupada por `upm` y estratificada.**
- train para aprender y escoger, calibración solo para conformal, test solo para el final. Calibración no puede ser train (los scores saldrían optimistas) ni test (lo gastaríamos dos veces)
- lo que importa es cuántos GC quedan en cada parte, no cuántos hogares: 617 en test dan un margen de unos ±4 puntos en el recall
- estratificar mantiene 3.5% de GC en cada parte; con tan pocos positivos, sin estratificar un fold podría quedar con muchos menos

**Factor de expansión: entrenar sin él, evaluar con él.**
- el INEGI muestreó según entidad, localidad y estrato, y esas variables entran al modelo. Dado eso, la probabilidad de GC no está distorsionada por el sobremuestreo, solo hay más ejemplos de hogares rurales y pobres, y eso le ayuda a aprender donde hay más GC
- entrenar con pesos de 4 a 7,127 hace que unos cuantos hogares urbanos manden; los 3,086 GC valdrían como ~1,575. En la prueba ★ empeora (0.122 contra 0.127)
- al evaluar sí va, porque queremos "qué % de los GC de México atrapamos", y el top 20% es 20% de los hogares del país, no de los registros

**Preprocesamiento según el modelo.**
- logística: one-hot en las nominales y escalar lo continuo. La regularización castiga el tamaño de los coeficientes, si una variable va en miles y otra en proporciones el castigo no es parejo
- árboles: las ordinales tal cual. Un árbol solo corta en umbrales, no le importa la escala ni las colas

## 3. Modelos y parámetros

**Por qué estos modelos.** Datos tabulares, unos 50 mil hogares para entrenar y variables con significado. Se prueba de lo más sencillo a lo más flexible para ver si la complejidad paga:

| modelo | qué aporta | qué se le ajusta |
|---|---|---|
| dummy | el piso: a todos les da la prevalencia. Cualquier modelo tiene que ganarle | nada |
| logística | lineal en los momios, se interpreta y sus probabilidades salen calibradas | `C` (cuánto castigo) y lasso o ridge. Lasso manda coeficientes a cero y ayuda con variables parecidas |
| árbol | reglas que se leen fácil, encuentra interacciones solo. Pero cambia mucho con poquitos datos distintos | profundidad y tamaño mínimo de hoja, que controlan cuánto se ajusta al ruido |
| random forest | promedia 300 árboles con bootstrap y variables al azar, baja la varianza del árbol | variables por corte y tamaño de hoja |
| boosting | árboles chiquitos uno tras otro, cada uno corrige al anterior. Suele ser lo mejor en tabulares | tasa de aprendizaje, hojas, regularización |

En todos se probó con y sin pesos de clase. Los pesos balanceados le dan más importancia a los GC, pero para ordenar casi no cambian nada y sí inflan las probabilidades.

Grid search con 5 folds dentro de train (agrupados por `upm`), escogiendo por PR-AUC. Tres conjuntos de variables: `base` (solo el concentrado), `con_poblacion` (base + afiliación, discapacidad y composición) y `con_proxys` (base + proxys de ingreso). El escogido es `con_poblacion`.

Aquí la PR-AUC y la ROC-AUC de test son en la muestra, sin ponderar.

| modelo | mejores parámetros | PR-AUC en CV (base) | PR-AUC en CV | PR-AUC en test | ROC-AUC en test |
|---|---|---|---|---|---|
| dummy (el piso) | - | 0.035 | 0.035 | 0.035 | 0.500 |
| **logística (la elegida)** | lasso, `C=1`, sin pesos de clase | 0.109 | **0.127** | **0.115** | **0.748** |
| árbol | `max_depth=8`, `min_samples_leaf=200`, balanceado | 0.083 | 0.093 | 0.093 | 0.713 |
| random forest | 300 árboles, `sqrt`, `min_samples_leaf=20`, balanceado | 0.107 | 0.113 | 0.108 | 0.732 |
| boosting | `learning_rate=0.1`, 15 hojas, `min_samples_leaf=20`, `l2=0`, balanceado | 0.108 | 0.121 | 0.111 | 0.739 |

Nos quedamos con la logística: es la mejor o empata, es la más sencilla y se interpreta con momios. Que los ensambles no ganen dice que la relación con el riesgo es casi aditiva, y que lo que falta es información, no flexibilidad.

## 4. Qué medimos y por qué

### 4.1 Por qué estas métricas

Cada métrica contesta una pregunta distinta. Se miran juntas porque un modelo puede salir bien en una y mal en otra.

- **Accuracy (no la usamos).** Decir "nadie tiene GC" da 96.5%. Con clases así de desbalanceadas no distingue un modelo útil de uno que no hace nada
- **ROC-AUC.** La probabilidad de que un hogar con GC tenga más riesgo que uno sin GC. El azar da 0.5 sin importar la prevalencia, por eso sirve para comparar con otros estudios. Su problema: usa la tasa de falsos positivos, que se divide entre los ~96% sin GC. Equivocarse con miles de hogares apenas la mueve, entonces sale "bonita" (0.75) aunque de cada 10 priorizados solo 1 tenga GC
- **PR-AUC (la principal).** El promedio de la precisión a lo largo de todos los cortes. Se fija en los positivos: cada falso positivo baja la precisión. El azar da la prevalencia (0.035), no 0.5, por eso un 0.11 que parece bajo es 3 veces el azar
- **Lift = PR-AUC / prevalencia.** Cuántas veces mejor que el azar. Sirve para comparar definiciones del objetivo con prevalencias distintas, donde la PR-AUC sola engaña
- **Recall y precisión en el top 10 / 20 / 30%.** Es el uso real: con presupuesto para cubrir al k% de los hogares, el recall dice a qué parte de los GC llegamos y la precisión cuánto del apoyo cae en hogares que sí lo necesitaban. Se mide en tres cortes porque no sabemos el presupuesto
- **Brier y calibración.** Si alguien va a leer "12% de riesgo", tiene que ser 12% de verdad. El Brier es el error cuadrático de las probabilidades; con eventos raros sale chiquito para todos (el dummy da 0.034), asi que se lee junto con la gráfica de calibración por deciles
- **Conformal prediction.** La probabilidad sola no dice qué tan seguro está el modelo. Conformal da a cada hogar un conjunto (`{1}`, `{0}` o `{0, 1}`) con garantía: al menos 90% de los hogares queda con su etiqueta real dentro, sin suponer nada del modelo, solo que calibración y test son intercambiables. Va por clase (Mondrian) porque con un solo cuantil la garantía se cumple poniéndole `{0}` a todos y fallando en todos los GC. El % de `{0, 1}` mide cuántos hogares el modelo no sabe clasificar
- **Muestra y ponderado.** En la muestra describe a los hogares encuestados; con `factor` describe a México. Reportar las dos dice cuánto cambia por el sobremuestreo
- **Por grupo (rural / urbano, estrato, jefatura).** Un buen promedio puede esconder que a un grupo se le falla siempre. Como el programa decidiría a quién llega el apoyo, esto es un tema de equidad, no solo de precisión
- **Cómo se comparan.** En CV, fold por fold con los mismos folds (comparación pareada): una diferencia cuenta si es mayor que lo que se mueven los folds y sale para el mismo lado en casi todos. En test, con bootstrap remuestreando UPMs completas, porque los hogares vecinos no son independientes y remuestrear hogares sueltos daría intervalos demasiado angostos

### 4.2 Cómo salieron

Resultados de la logística en test, ponderados con `factor` salvo donde se indica.

| métrica | con población | solo concentrado |
|---|---|---|
| PR-AUC | 0.111, 3.25 veces el azar | 0.097, 2.8 veces |
| ROC-AUC | 0.75 | 0.72 |
| recall en el top 10 / 20 / 30% | 33% / 56% / 66% | 31% / 45% / 60% |
| precisión en el top 20% | 9.5%, 1 de cada 10 | 7.7%, 1 de cada 13 |
| calibración | buena, pegada a la diagonal | buena |
| conformal por clase (90%), en la muestra | cubre 89% de los GC, 51% de los hogares sale `{0, 1}` | 87% y 54% |
| recall por grupo, en el top 20% | rural 71%, urbano 47% | rural 69%, urbano 32% |

Lo de la población no es suerte. Con bootstrap por UPMs en test, la mejora en el recall urbano es de 15 puntos con intervalo de 7 a 22, y la del recall total de 10 puntos (5 a 15).

Aun asi, como 64% de los GC del país son urbanos y el modelo detecta la mitad de ellos, todavía se escapa una parte grande. Y que la mitad de los hogares salga `{0, 1}` en conformal es la misma historia que la PR-AUC: con estas variables el modelo ordena mejor que el azar pero distingue poco.

Lo que más pesa en la logística: tamaño del hogar, entidad, proporción sin afiliación, discapacidad y edad del jefe.

## 5. Cómo influye cada decisión

La referencia es la logística con población, 0.127 de PR-AUC en CV. Las pruebas de fuga son con boosting, que parte de 0.121.

**Las tablas nuevas, sobre la base de 0.109** ★

| se agrega | PR-AUC | recall urbano en el top 20% |
|---|---|---|
| nada (base) | 0.109 | 42% |
| afiliación | 0.115 | 41% |
| discapacidad | 0.118 | 45% |
| composición | 0.111 | 44% |
| vivienda | 0.109 | 41% |
| los tres de población | 0.127 | 47% |
| población y vivienda | 0.127 | 46% |

La vivienda no suma: lo que dice ya lo traen la localidad, el estrato y la entidad. Se queda en la base pero no entra al modelo.

**Las que sí mueven el resultado**

| decisión | PR-AUC en CV |
|---|---|
| meter `salud` como predictor ★ | 0.565, pura fuga |
| meter el ingreso monetario en pesos ★ | 0.141, también fuga |
| meter `problema_salud_reciente` ★ | 0.128, no se puede saber si es fuga, queda fuera |
| quitar `entidad` ★ | 0.112, sigue siendo la que más aporta |
| quitar discapacidad ★ | 0.117 |
| quitar afiliación ★ | 0.121 |
| quitar las proporciones ★ | 0.121 |
| regularizar de más (lasso con `C=0.01`) ★ | 0.106 |

**La definición del objetivo.** Cambia la prevalencia, entonces se compara con el lift (PR-AUC / prevalencia) ★:

| objetivo | prevalencia | lift |
|---|---|---|
| el actual: 30%, ingreso monetario | 3.5% | 3.6 |
| con `ing_cor` en el denominador | 2.0% | 3.3 |
| umbral de 20% | 5.4% | 3.0 |
| umbral de 40% | 2.6% | 4.0 |
| incluir a los de ingreso disponible <= 0 | 5.5% | 3.3 |

Que un umbral dé mejor lift no es razón para cambiarlo, la definición se escoge por lo que significa.

**Las que casi no mueven nada** ★
- proxys de ingreso encima de la población: 0.133 con los diez, 0.132 con trabajo subordinado y jubilación. Sobre la base sumaban el doble; parte de lo que aportaban era seguridad social, que ahora trae la afiliación
- `tam_loc`: quitarla ya casi no cuesta (0.126)
- `C` entre 0.1 y 10, con lasso o ridge: 0.125 a 0.127
- pesos de clase: 0.125, y descomponen las probabilidades (promedian 40% cuando el GC real es 3.5%)
- parámetros del boosting: de 0.117 a 0.121, salvo `learning_rate=0.02` (0.109)
- entrenar con `factor` o solo con los que gastaron en salud: 0.122
- partir al azar en vez de por `upm`: 0.127. Agrupar sigue siendo lo correcto, pero aqui no había optimismo que corregir

## 6. Qué podemos hacer para mejorar

1. **Atender lo urbano.** Es donde más falla. Probar interacciones o un modelo por localidad, y conformal con un cuantil por localidad
2. **Decidir los proxys en equipo.** Encima de la población suman poco (+0.006 ★). Si entran, bastan `tiene_trabajo_subord` y `tiene_jubilacion`, y hay que decir que salen del denominador
3. **Sumar otros años de la ENIGH.** Con la mitad de train la logística da 0.123 y con todo 0.127 ★, el boosting sube más. Hay que revisar que las preguntas de afiliación y discapacidad sean iguales entre años
4. **Información que la ENIGH no tiene.** Enfermedades crónicas diagnosticadas y uso de servicios antes del trimestre. La ENIGH solo pregunta si le hicieron la prueba de diabetes o presión

No vale la pena meterle más tiempo a buscar hiperparámetros ni a balancear clases.

Test ya se vio dos veces (con la base y con población). Las variables nuevas se escogieron con la CV de train, pero cualquier cambio de aquí en adelante también se escoge con la CV.

## 7. Limitaciones

- afiliación y discapacidad se preguntan en la misma entrevista que el gasto. Una enfermedad reciente puede salir como "dificultad" para caminar o hacer actividades, asi que parte de lo que suman puede ser el mismo evento que causó el gasto. Sobre todo `hay_dificultad_leve`
- es un trimestre de una sola encuesta, no es el riesgo de todo el año
- la garantía de conformal es para la muestra y en promedio, no por grupo
- importancia de variables no es causa: ser de Guerrero no causa GC, resume cosas que no tenemos
- usamos ingreso monetario, por eso la prevalencia sale arriba del ~2.5% que reporta la literatura
