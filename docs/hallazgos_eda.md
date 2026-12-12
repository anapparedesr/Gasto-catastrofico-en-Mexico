# Hallazgos del EDA (ENIGH 2024, concentradohogar)

Resumen de lo que salió en `notebooks/02_eda.ipynb` y de lo que nos dice para armar la variable objetivo y los modelos. "Ponderado" quiere decir usando `factor`.

Cómo leer las referencias:
- `EDA [n]`: sale de la celda de código con número de ejecución `[n]` en `02_eda.ipynb` (el número que aparece a la izquierda de cada celda). La interpretación está en la celda de texto que sigue
- `(cálculo aparte)`: no está en el EDA, lo calculé aparte con la misma base (91,414 hogares). Sobre todo las prevalencias de GC, el factor de expansión y las UPMs. Si lo queremos en el EDA hay que agregarlo
- `(notebook de Ana)`: sale de `ana_01_exploracion.ipynb`
- `(paper)`: sale de las referencias en `docs/Referencias`

---

<a id="definicion"></a>

## 1. Primero: cómo definimos el gasto catastrófico

> **Decisión del equipo:** usamos `salud / (ingreso monetario - ali_dentro) >= 30%`, donde ingreso monetario = `ing_cor - (estim_alqu + remu_espec + transf_hog + trans_inst)`. Es una variante de A, con el detalle en [lo que decidimos](#propuesta-definicion). Las tres propuestas de abajo se quedan como contexto, y B y C para el análisis de sensibilidad.

Las tres propuestas son las de las referencias que tenemos en `docs/Referencias`. Las tres usan la misma idea (el gasto de bolsillo en salud comparado contra lo que el hogar puede pagar), lo que cambia es contra qué se compara y el umbral.

En las tres el numerador es el mismo: `salud` = `ambul_serv` + `aten_hosp` + `medic_prod` (cuadra al 100% en la base, EDA [13]).

Todos los conteos y prevalencias de esta sección son (cálculo aparte). Las definiciones vienen de los papers.

### Propuesta A. Vázquez 2022 (capacidad de pago, metodología OMS / Xu)

```
CFH = salud / (ing_cor - gasto en alimentos)        GC si CFH >= 30%
```

Es la que ya tenemos en el documento de metodología. El gasto en alimentos que se resta es solo lo "necesario": sin comidas fuera del hogar, sin tabaco y sin bebidas alcohólicas.

En la BD:
- denominador = `ing_cor - ali_dentro`. `ali_dentro` ya excluye `ali_fuera` y `tabaco`
- el problema es que `bebidas` mezcla alcohólicas y no alcohólicas, asi que en el concentrado no se pueden separar. Si queremos ser exactos hay que ir a la tabla de gastos del hogar. Restar o no `bebidas` cambia poco (1,874 vs 1,773 hogares)
- Vázquez saca de la muestra a los hogares con capacidad de pago <= 0 y a los que gastan en salud más que su ingreso. Aquí son 1,139 hogares con `ing_cor - ali_dentro <= 0` (677 de ellos sí gastaron en salud) y 129 con `salud > ing_cor`

Pros:
- Es el estándar de la OMS y lo que usan casi todos los estudios en México, entonces podemos comparar nuestros resultados
- Toma en cuenta que un hogar pobre no puede "usar" el dinero de la comida para pagar el doctor
- Ya está en nuestro documento

Contras:
- Tirar a los hogares con capacidad negativa es tirar justo a los más vulnerables. Para un modelo de focalización eso duele
- Depende del ingreso, que es la variable más ruidosa de la encuesta (ver los hogares con millones en rentas, EDA [25])
- No podemos replicar exacto lo de las bebidas alcohólicas con esta tabla

Resultado: **1,874 hogares, 2.08% de la muestra (1.85% ponderado)**. Si lo calculamos solo entre los que gastaron algo en salud sale 3.34% (2.88% ponderado), que es comparable con el 2.5% que reporta Vázquez para 2018.

### Propuesta B. Díaz 2017 (capacidad de pago, con dos variantes)

```
GC si salud / (ingreso - alimentos) >= 30%
     o si la capacidad de pago es <= 0 y aun asi gastó en salud
```

Lo mismo que A pero con dos diferencias: resta todos los alimentos (`alimentos`, que incluye fuera del hogar y tabaco), y a los hogares con capacidad negativa que gastaron en salud no los tira, los cuenta como catastróficos. Además prueba variantes: con gasto en vez de ingreso, y quitando del ingreso las transferencias del gobierno y las remesas.

En la BD:
- denominador ingreso = `ing_cor - alimentos`
- denominador gasto = `gasto_mon - alimentos` (ojo que `gasto_mon` ya incluye `salud`)
- variante sin ingresos "externos" = `ing_cor - bene_gob - remesas - alimentos`

Pros:
- No pierde hogares, se queda con los 91,414
- Los hogares que no alcanzan ni para la comida y aun asi pagan salud sí están en problemas, tiene sentido contarlos
- La variante con gasto es más estable que el ingreso (Xu lo recomienda por eso)

Contras:
- Restar todos los alimentos (incluyendo comer fuera) castiga más a hogares urbanos y de ingreso medio
- La regla de "negativo = catastrófico" mete casos que pueden ser error de captura o autoconsumo valuado (el mismo Díaz lo menciona)
- La variante con gasto usa `gasto_mon`, que contiene a `salud`, el numerador queda adentro del denominador

Resultado:

| variante | hogares | muestra | ponderado |
|---|---|---|---|
| ingreso - alimentos | 2,935 | 3.21% | 2.90% |
| gasto - alimentos | 3,383 | 3.70% | 3.57% |
| ingreso sin bene_gob ni remesas | 5,442 | 5.95% | 5.09% |

Todos los que son GC con A también lo son con B (B es más amplia). La diferencia son ~1,060 hogares, casi todos los de capacidad negativa.

### Propuesta C. Sáenz 2021 (participación en el presupuesto)

```
GC si salud / ingreso > 10%
```

No resta nada por necesidades, solo compara contra el ingreso. Sáenz lo hace per cápita con escalas de equivalencia de Coneval, pero a nivel hogar el cociente es el mismo porque numerador y denominador se dividen igual.

En la BD: `salud / ing_cor`. Hay 6 hogares con `ing_cor = 0` que no se pueden calcular.

Pros:
- Es la más sencilla y no tiene casos negativos
- Sáenz la elige porque las remesas y transferencias muchas veces se usan para salud, y aquí se quedan en el ingreso

Contras:
- No distingue entre un hogar rico que gasta 10% y uno pobre que gasta 10%. Sáenz mismo dice que un GC así no necesariamente empobrece
- El umbral es bastante arbitrario: con 10% salen 4,443 hogares, con 25% solo 1,245. El resultado depende mucho del número que escojamos
- Captura algo más cercano a "gasto alto en salud" que a "riesgo financiero"

Resultado: **4,443 hogares, 4.86% (4.64% ponderado)** con 10%.

### Cómo se cruzan A y C

|  | C no | C sí |
|---|---|---|
| A no | 86,755 | 2,785 |
| A sí | 216 | 1,658 |

La verdad no son la misma población: C mete a 2,785 hogares que A no considera catastróficos (hogares con más ingreso que gastan >10% pero les sobra capacidad de pago).

<a id="propuesta-definicion"></a>

### Lo que decidimos: ingreso monetario

| concepto | fórmula |
|---|---|
| ingreso monetario (`ing_mon`) | `ing_cor - (estim_alqu + remu_espec + transf_hog + trans_inst)` |
| ingreso disponible (`cap_pago`) | `ing_mon - ali_dentro` (alimentos dentro del hogar, incluye bebidas) |
| GC | `salud / cap_pago >= 0.30` |

**Qué se le quita al ingreso corriente.** `ing_cor` mezcla dinero real con valores en especie o imputados. Las cuatro que se restan son la parte que no es dinero (cálculo aparte):

| variable | qué es | hogares que la tienen |
|---|---|---|
| `estim_alqu` | la renta que "se ahorra" quien vive en casa propia (valor imputado) | 86% |
| `remu_espec` | pagos del trabajo en especie (comida, ropa, etc.) | 18% |
| `transf_hog` | regalos en especie de otros hogares | 31% |
| `trans_inst` | apoyos en especie de instituciones (despensas, etc.) | 20% |

Juntas son ~17% del ingreso del país (ponderado) y ~15% en el hogar típico. Pesan parecido en lo rural y lo urbano.

**Por qué tiene sentido**
- No se paga al doctor con renta imputada ni con una despensa. La capacidad de pago real es el dinero que entra
- Queda todo en las mismas unidades: `salud` y `ali_dentro` cuelgan de `gasto_mon` (EDA [13]), son gasto monetario. Con `ing_cor` comparábamos gasto en dinero contra un ingreso inflado con valores imputados. Ahora es dinero contra dinero

**Cómo cambian los números** (cálculo aparte)

| | A original: `ing_cor - ali_dentro` | decidida: `ing_mon - ali_dentro` |
|---|---|---|
| mediana del ingreso | 55,666 | 45,489 |
| mediana de la capacidad de pago | | 32,594 |
| hogares con capacidad <= 0 | 1,139 | **3,417** (1,957 gastaron en salud) |
| GC, sacando los <= 0 | 1,874 (2.08%, pond. 1.85%) | **3,086 (3.38%, pond. 3.25%)** |
| GC, contando los <= 0 con salud > 0 | | 5,043 (5.52%, pond. 5.15%) |

- El GC casi se duplica: entran 1,625 hogares nuevos. Salen 413 que eran GC con A, porque su capacidad ahora queda negativa y se excluyen
- Por localidad: 2.0% en ciudades grandes, 4.5% en rurales. Por estrato: 4.4% bajo, 2.1% alto
- Va a salir arriba del ~2.5% que reporta la literatura. No está mal, pero hay que decir en el reporte que usamos ingreso monetario
- "Incluye bebidas": Vázquez quita solo las alcohólicas, pero en el concentrado no se pueden separar. Incluirlas resta un poco más de capacidad de pago, el efecto es chico y basta con decirlo

**Cosas raras en los datos** (cálculo aparte)
- 145 hogares con ingreso monetario = 0 (todo su ingreso es en especie). 7 de ellos salen con un número negativo chiquitísimo (−7e-12) por error de punto flotante: lo no monetario es igual a `ing_cor`. Hay que recortarlos a 0
- 314 hogares con `salud` mayor a su ingreso monetario, ya recortado a 0 (con `ing_cor` eran 129)

**Lo que falta decidir**
1. ¿Qué hacemos con los 3,417 hogares con capacidad de pago <= 0? Opciones: tirarlos (Vázquez) o contarlos como GC si gastaron en salud (Díaz). Ahora pesa 3 veces más que con `ing_cor` y está cargado a lo rural (6.2% de los hogares rurales vs 1.5% en ciudades grandes). Si los tiramos, perdemos justo a los más pobres
2. ¿Entrenamos con todos los hogares o solo con los que gastaron en salud? Para la pregunta del proyecto (quién va a caer en GC) tienen que ser **todos**. Filtrar a `salud > 0` es condicionar en algo que ya es parte del resultado
3. ~~B y C se quedan como análisis de sensibilidad~~ Acuerdo del equipo: solo comparamos excluir contra incluir (`gc_30` contra `gc_30_incl`). B y C salieron de `03_limpieza`

---

## 2. Lo que vimos en el EDA

**La base**
- 91,414 hogares, 126 columnas (EDA [2]). Cada fila es un hogar distinto (`folioviv` + `foliohog`), no hay duplicados (EDA [5])
- Una vivienda puede tener hasta 4 hogares: 841 viviendas con 2, 93 con 3, 21 con 4 (notebook de Ana)
- Cero nulos (EDA [9]). Pero muchísimos ceros: 68 de 103 montos son cero en más de la mitad de los hogares y 31 en más del 90% (EDA [11], [12]). Los ceros quieren decir "no gastó / no recibió", no son faltantes
- `smg` es constante (22,403.70), no sirve (EDA [9])

**La base es un árbol de sumas**
- Todos los totales cuadran perfecto con sus partes (EDA [13]). El único detalle es que `refaccion` y `combus` son hijas de `mantenim`, no de `transporte` (EDA [14])
- Lo mismo con personas: `tot_integ` = `hombres + mujeres` = `mayores + menores`, y `mayores` = `p12_64 + p65mas` (EDA [15]). Ojo, `menores` son menores de 12 años, no de 5 (se deduce de [15]: `mayores` empieza en 12 años)
- Pares casi iguales (Spearman > 0.9): `ocupados`/`perc_ocupa`, `trabajo`/`sueldos`, `mantenim`/`combus`, `personales`/`cuida_pers` (EDA [29])

**Distribuciones**
- Los montos tienen colas larguísimas. Media muy arriba de la mediana, sesgo y curtosis enormes (EDA [16]). En log(1+x) se ven como lognormales (EDA [17], [18])
- Hogar típico: ingreso corriente de ~55 mil al trimestre, gasta ~34 mil (EDA [16], medianas)
- Salud: mediana de 190 pesos, media de 1,500 (EDA [16]). 62% de los hogares gastó algo en salud (cálculo aparte)
- Hay hogares con ingresos de millones, casi todos por `rentas` (el máximo, 17 millones, es 56 veces el p99) (EDA [24], [25]). No parecen errores de captura, no se borraron

**Categóricas**
- Educación del jefe (η² = 0.18), estrato (0.17) y tamaño de localidad (0.13) son las que más separan el ingreso (EDA [31], [32]). El sexo del jefe casi nada (η² ≈ 0)
- Entre ellas casi no se repiten. La pareja que más comparte es localidad con estrato (IM = 0.17) (EDA [33], [34])
- Categorías chiquitas: preescolar en `educa_jefe` (27 hogares), compuesto (565) y corresidente (323) en `clase_hog` (EDA [21], [22], comentado en la celda de texto que sigue a [23]). Vázquez de hecho saca a compuestos y corresidentes porque solo tenían 7 GC (paper)

**La muestra no se parece al país**
- 39% de la muestra es rural (< 2,500 hab.), pero ponderado es 20%. Estrato bajo 21% vs 16% (EDA [37])
- La encuesta sobremuestrea hogares rurales y pobres. Los estados salen casi parejos en la muestra, 2 a 5 mil hogares cada uno (EDA [21] entropía 0.99, [23]), aunque en la realidad no lo son

**Un primer vistazo al GC (definición decidida, ingreso monetario)** (todo cálculo aparte, en la muestra)
- Por tamaño de localidad: 2.0% en ciudades grandes, 4.5% en rurales
- Por estrato: 4.4% bajo, 2.1% alto
- Con adultos de 65+: 6.2% vs 2.4% sin ellos
- Por quintil de ingreso corriente: 7.4% en el más pobre, 1.4% en el más rico
- Sexo del jefe: 3.2% con jefe hombre, 3.8% con jefa
- En los hogares con GC, el 51% de su gasto en salud es hospitalización. En la población general la hospitalización es solo 27% y lo que más pesa son medicinas (38%). Como que el GC es más de eventos grandes que de gasto crónico

---

<a id="decisiones-modelos"></a>

## 3. Qué decisiones nos dice esto para los modelos

- **Clases muy desbalanceadas**: ~3.4% de positivos con la definición decidida (cálculo aparte). Nada de accuracy. Usar PR-AUC, recall/precisión en el top 10/20/30% (que es lo que queremos entregar para priorizar), split estratificado y `class_weight` o similar
- **Split**: 60% train / 20% calibración / 20% test, agrupado por `upm` y estratificado. Lo de calibración es por conformal prediction (detalle en [split y conformal](#split-conformal))
- **Factor de expansión**: no es predictor. Decidido: el modelo se hace sin factor y el factor se aplica solo al final (detalle en la sección 4)
- **`upm` y `est_dis`** tampoco son predictores, son del diseño muestral. `upm` sirve para agrupar el split (detalle abajo)
- **Colas largas**: para la logística (baseline) usar log1p en los montos (EDA [16], [17], [18]). A los árboles no les importa
- **Escalas**: van de unidades a millones, hay que escalar para la logística (EDA [26]). El escalador se ajusta solo con train
- **Outliers de rentas**: rentas sí es ingreso monetario, así que esos hogares tienen una capacidad de pago enorme y nunca son GC, asi que no deberían estorbar. Si la logística se pone sensible, log o recortar en p99 (el p99 calculado en train) (EDA [24], [25])
- **Nunca un total con todas sus partes**, y de cada par redundante quedarse con uno (`ocupados` en vez de `perc_ocupa`, por ejemplo) (EDA [13], [14], [29]). Para la logística `tot_integ`, `hombres` y `mujeres` juntas son colineales perfectas (EDA [15])
- **Montos con >90% de ceros**: si se usan, como binaria (tiene / no tiene) (EDA [11], [12]). Ojo que casi ninguno se puede usar por leakage, detalle abajo
- **p-values no sirven** con 91 mil hogares, todo sale significativo (EDA [28], [32] y sus celdas de texto). Fijarnos en tamaños de efecto
- **Categorías chicas**: juntar preescolar con sin instrucción, y compuesto con corresidente (o con ampliado) (EDA [21], [22])

### Montos con muchos ceros: por qué binarios

> **Cómo lo vamos a probar:** nosotras lo probamos como binario. El resto del equipo prueba otras formas (monto en log, binaria + log, etc.) para comparar.
> - Lo agropecuario lo juntamos en una sola binaria: `hogar_agrope` = `agrope > 0`. Como `agrope` = `agricolas + pecuarios + reproducc + pesca` (cuadra en EDA [13]), la binaria es 1 si el hogar tiene cualquiera de las cuatro. Son ~10% de los hogares (`agrope` es cero en 90.1%, EDA [12])
> - Ojo: `agrope` es parte del ingreso monetario (está en el denominador), así que es de la zona gris del leakage. Como binaria se lleva mucho menos de la relación mecánica con el objetivo, pero hay que medir cuánto cambia el modelo con y sin ella

**Primero, cuáles sobreviven.** De los 31 montos con más de 90% en cero (lista en EDA [12]), cruzando con la sección 5:
- Prohibidos: `aten_hosp` (es numerador), `prestamos`, `deudas`, `otras_perc`, `prest_terc`, `otras_erog`, `ero_nm_viv` (formas de pagar el gasto en salud), `adqui_vehi`, `paq_turist`, `tabaco`, `cuota_viv`, `material`, `servicio` (gasto del mismo trimestre)
- Zona gris: casi todo lo demás es del árbol del ingreso: `remesas`, `becas`, `rentas`, `agrope`/`agricolas`/`pecuarios`/`pesca`, `comercio`, `industria`, `horas_extr`, `indemtrab`, etc.

En la práctica esta regla aplica a las fuentes de ingreso que decidamos usar (recibe remesas, recibe becas, es hogar agropecuario, tiene rentas), que es justo lo que se propone en la zona gris.

**Ventajas de hacerlos binarios**
- La forma: con 95% de ceros la variable es un pico en cero más una cola larga. La logística le pone un solo coeficiente que tiene que explicar "tiene o no" y "cuánto" a la vez. El salto de 0 a algo suele ser lo que más informa y en pesos queda revuelto con la cola. Ni log1p lo arregla del todo (pasa de 0 a ~8 sin nada en medio)
- Lo que importa es el hecho: recibir remesas dice que hay un migrante en la familia, tener ingresos agropecuarios dice que es un hogar del campo. Eso describe al hogar mejor que si fueron 3 mil u 8 mil pesos en el trimestre
- El monto es ruidoso: son pagos irregulares reportados en un trimestre (la cosecha se cobró justo ese trimestre o no). Ya vimos los 15 millones en rentas. La binaria no se deja jalar por eso
- Pocos casos: `pesca` es distinta de cero en 0.2% (~180 hogares) (EDA [6], [12]). Estimar el efecto del monto con 180 puntos dominados por unos extremos es muy inestable, una binaria con 180 unos se estima mucho mejor
- No hay que escalarlas, recortar outliers ni escoger un p99
- Se interpreta fácil: "los hogares con remesas tienen X veces más momios de GC"
- Menos leakage mecánico: el monto de ingreso entra directo en la división del objetivo (más ingreso → cociente más chico). Saber solo si "tiene" se lleva mucho menos de esa relación

**Desventajas y matices**
- Se pierde la intensidad. Si el monto sí importa, se pueden usar las dos: binaria + log(monto). La binaria captura el salto y el log el cuánto
- En árboles importa poco, porque el árbol puede cortar en "> 0" solo. La ventaja es sobre todo para la logística (el baseline)
- Si varias dicen casi lo mismo (`agricolas`, `pecuarios`, `pesca`, `reproducc`) se puede usar el total del grupo (`agrope`) o una sola binaria de "hogar agropecuario" (es lo que vamos a hacer nosotras, ver arriba)

<a id="upm"></a>

### Qué son `upm` y `est_dis`

La ENIGH no escoge hogares al azar de una lista de todo el país, los escoge por etapas. Estas dos variables dicen cómo quedó escogido cada hogar (los conteos de estratos y UPMs son cálculo aparte; en el EDA solo se clasifican como diseño muestral en [7]):

- **`est_dis` (estrato de diseño muestral)**: antes de muestrear, el INEGI divide el país en grupos de zonas parecidas (combinando entidad, urbano/rural y nivel socioeconómico). Cada grupo es un estrato y dentro de cada uno se muestrea por separado, para asegurar que haya casos de todos los tipos de zona. En la base hay 681 estratos
- **`upm` (unidad primaria de muestreo)**: dentro de cada estrato primero se escogen pedazos de territorio (un conjunto de manzanas o un área chica de viviendas vecinas). Cada pedazo es una UPM, y luego dentro de cada UPM se seleccionan unas cuantas viviendas. En la base hay 10,569 UPMs, con 6 hogares en mediana (8.6 en promedio, máximo 56)

La jerarquía queda: estrato → UPM → vivienda (`folioviv`) → hogar (`foliohog`). Ninguna vivienda está repartida en dos UPMs.

**Por qué no son predictores**
- Son etiquetas, no características. El número de UPM no quiere decir nada por sí mismo, y con miles de valores el modelo se aprendería de memoria qué zonas tuvieron GC en train. Eso no sirve para un hogar de una zona nueva
- `est_dis` sí lleva información (entidad × urbano/rural × estrato), pero ya la tenemos mejor en `entidad`, `tam_loc` y `est_socio`

**Por qué `upm` sirve para agrupar el split**

Los hogares de una misma UPM son vecinos: comparten precios, la misma clínica (o la falta de ella), el mismo nivel socioeconómico, y a veces hasta la misma vivienda. Se parecen mucho más entre sí que dos hogares cualesquiera.

Si partimos al azar, un hogar puede quedar en train y su vecino casi idéntico en test. El modelo "acierta" porque ya vio algo muy parecido y las métricas salen más optimistas de lo que serían con hogares de otras zonas.

Con `GroupKFold` o `GroupShuffleSplit` usando `groups=upm`, cada UPM queda completa en train o completa en test. Eso simula mejor el uso real, que es evaluar hogares de lugares que el modelo no vio. Y como cada vivienda está dentro de una sola UPM, también resuelve lo de varios hogares en la misma vivienda. Para mantener la proporción de GC en cada fold está `StratifiedGroupKFold`.

Además, `upm` y `est_dis` sirven para calcular bien los errores estándar de las estadísticas descriptivas (lo de los intervalos de confianza de la sección 4). Para el modelo, su único uso es el split.

<a id="split-conformal"></a>

### Split y conformal prediction

Vamos a usar split conformal prediction. Eso pide un conjunto de calibración aparte, que no puede ser el mismo que train ni que test.

```
91 mil hogares (StratifiedGroupKFold con groups=upm en cada corte)
├── 60% train        → entrenar y escoger hiperparámetros (CV de 5 folds aquí adentro)
├── 20% calibración  → solo para calcular los scores y el cuantil, nada más
└── 20% test         → verificar que la cobertura sí se cumple, y las métricas finales
```

**Por qué esos porcentajes.** Lo que importa es cuántos positivos quedan en cada parte, no cuántos hogares. Con ~3,086 GC: ~1,850 en train, ~620 en calibración y ~620 en test. Con 620 positivos el recall en test tiene un margen de unos ±4 puntos (95%), y como ±6 en las métricas ponderadas (aproximación para recall ~60%, no está corrido). Con 10% de test serían ±8 ponderado, muy poco para distinguir modelos. Si queremos más para entrenar, 70/15/15 deja ~460 positivos en calibración, que todavía alcanza. No hace falta un conjunto de validación aparte, la CV dentro de train hace ese papel.

**Cómo queda el esquema en clasificación.** El esquema general termina en un intervalo (regresión). Aquí el resultado es un *conjunto de etiquetas*:
1. Train: el modelo da `p̂(GC)` para cada hogar
2. Calibración ("calcular errores"): el score de no conformidad es `1 − p̂(clase verdadera)`. Si el hogar sí era GC y el modelo le dio 0.15, su score es 0.85
3. Cuantil: el `⌈(n+1)(1−α)⌉/n` de esos scores. Con α = 0.10, garantía de 90% de cobertura
4. Hogar nuevo: se incluye cada etiqueta cuyo score quede bajo el cuantil. Sale `{1}` (seguro GC), `{0}` (seguro no GC) o `{0, 1}` (el modelo no está seguro)

Para focalizar se lee directo: primero los `{1}`, luego los `{0, 1}`.

**Ojo con tres cosas**
- **El desbalance rompe la garantía si no se ajusta.** La cobertura de 90% es en promedio sobre todos los hogares. Con ~97% de no GC, el método la puede cumplir poniéndole `{0}` a casi todos y fallando en todos los GC (eso ya da ~97%). La solución es conformal **por clase (Mondrian)**: un cuantil para GC y otro para no GC, calculados por separado con los positivos y negativos de calibración. Así la garantía de 90% vale también para los hogares con GC, que son los que nos importan. Por eso necesitamos cientos de positivos en calibración
- **Intercambiabilidad.** La garantía supone datos intercambiables (tipo iid). Por los vecinos de la misma UPM, calibración y test también se cortan agrupando por `upm`. Y la garantía vale para la *muestra*, no para México. Como decidimos aplicar el factor solo al final, el cuantil se calcula sin pesos y en test se reporta la cobertura de las dos formas (muestra y ponderada). Si la ponderada queda muy abajo, la opción es conformal ponderado (el cuantil calculado con `factor` como peso)
- **No es lo mismo que calibrar probabilidades.** Conformal garantiza cobertura de los conjuntos, no que `p̂ = 0.08` signifique 8% real. Si además queremos probabilidades calibradas (Platt o isotónica), se hace con CV dentro de train, para no gastar el conjunto de calibración en dos cosas

**Qué reportamos**
- Cobertura empírica en test, total y por clase: ¿de verdad el 90% de los GC queda cubierto?
- Tamaño promedio de los conjuntos: cuántos hogares caen en `{0, 1}`. Si son muchos, el modelo discrimina poco
- Lo mismo por subgrupo (rural/urbano, estrato), para ver si la incertidumbre se concentra en algún lado

**Todo lo que se "aprende" de los datos se ajusta solo con train**: cortes de quintiles, escalador, p99 para recortar, codificación de categorías. Y un `random_state` fijo para que todos tengamos el mismo split.

---

<a id="factor"></a>

## 4. El factor de expansión: ¿dónde lo usamos?

> **Decisión del equipo:** hacemos el modelo sin factor de expansión y lo aplicamos solo al final (opción 2 de abajo). En concreto:
> - **Sin factor:** entrenamiento, CV para escoger hiperparámetros, y el cálculo del cuantil de conformal en el conjunto de calibración
> - **Con factor, al final, en test:** métricas (PR-AUC, recall, precisión), corte del top 10/20/30% por % de hogares de México, cobertura de conformal, y las tasas que reportemos "para México"
> - En test reportamos las métricas de las dos formas (muestra y ponderado) para ver cuánto cambian
> - Si la cobertura ponderada de conformal sale bastante abajo de la que prometemos (por ejemplo 85% cuando α = 0.10), ahí sí habría que pensar en conformal ponderado

### Qué es y por qué importa

En el EDA está el resumen del factor (EDA [35], [36]) y la comparación muestra vs ponderado de ingreso, gasto, jefa mujer, rural y estrato bajo (EDA [37]). Lo demás de esta sección (mediana del factor por localidad, GC ponderado, tamaño efectivo, top 10%) es cálculo aparte.

Cada hogar de la muestra representa a `factor` hogares del país. El INEGI no escogió a todos con la misma probabilidad: sobremuestreó a propósito lo rural y los estratos bajos para tener suficientes casos, y por eso esos hogares tienen factores chicos (mediana de 143 en localidades rurales contra ~385 en ciudades). El factor corrige eso para que la muestra se vea como México.

Para nuestro problema las mezclas son distintas:

| | muestra | ponderado (México) |
|---|---|---|
| prevalencia de GC (def. decidida) | 3.38% | 3.25% |
| % rural entre los hogares con GC | 53% | 35% |

Más de la mitad de los GC de la muestra son rurales, en el país son 35%.

### Por qué no va como predictor

El factor describe el diseño de la muestra, no al hogar. Si lo metemos, el modelo aprende "factor chico → más riesgo", que solo funciona porque factor chico ≈ rural ≈ pobre, y eso ya lo traen `tam_loc` y `est_socio` de forma honesta. Además a un hogar nuevo no le podemos poner un factor.

### Las tres opciones

**1. Sin pesos en nada.** El modelo aprende y se evalúa con la mezcla de la muestra.
- A favor: usamos los 91 mil hogares igual, con más casos rurales y pobres para aprender, que es justo donde hay más GC
- En contra: las métricas describen la muestra, no México. Un recall de 60% sería "el 60% de los GC de la muestra", que está cargada a lo rural

**2. Entrenar sin pesos, evaluar con pesos (la que escogimos).**
- El modelo aprende igual que en la 1, pero las métricas se calculan con `sample_weight=factor` (en sklearn `average_precision_score`, `recall_score`, etc. lo aceptan)
- Así el recall se vuelve "qué % de los hogares con GC de México atrapamos", que es lo que le importa a una política pública
- ¿Por qué no hace falta ponderar al entrenar? El muestreo dependió de variables del diseño (entidad, tamaño de localidad, estrato). Si esas variables entran al modelo, la probabilidad de GC dado X no se distorsiona por el sobremuestreo. El modelo solo vio más ejemplos de ciertos X, lo cual le ayuda a estimar mejor ahí

**3. Con pesos también al entrenar.**
- El modelo le da más importancia a acertar en los hogares que representan a más gente (sobre todo urbanos)
- El costo es fuerte. Los pesos van de 4 a 7,127 (EDA [35]), 1,780 veces de diferencia. Con pesos, los 91,414 hogares "valen" como 40,651 (tamaño efectivo de Kish, 44%) y los 3,086 positivos como ~1,575. Para una clase que ya es rara es perder mucha información, y las estimaciones salen más ruidosas
- En árboles y boosting unos cuantos hogares urbanos con factor gigante pueden dominar una hoja, y `min_samples_leaf` engaña porque cuenta registros, no peso
- Solo vale la pena si el modelo está muy mal especificado y queremos el mejor ajuste "promedio para México". Se puede correr como experimento: si sale parecido a la 2, nos quedamos con la 2

<a id="priorizacion"></a>

### Donde sí cambia todo: la priorización

El entregable es "cubrir al 10%, 20%, 30% más expuesto". Hay que definir 10% de qué:
- 10% de los registros = 9,141 hogares de la muestra
- 10% de los hogares de México = ordenar por riesgo e ir sumando `factor` hasta llegar al 10% de 38.8 millones (EDA [35]). Por ejemplo, ordenando por ingreso eso son 10,774 registros, porque los primeros son rurales con factor chico

Si cortamos por registros decimos "cubrimos al 10%" cuando en realidad es otro porcentaje del país. El corte y el recall en el top-k se calculan con pesos acumulados.

### Detalles

- **Calibración**: sin pesos, la probabilidad promedio del modelo va a rondar la prevalencia de la muestra (3.38%), no la del país (3.25%). Para ordenar hogares no importa, pero si queremos decir "este hogar tiene 8% de probabilidad", hay que revisar la calibración con pesos
- **Con `class_weight`**: los pesos de clase y el factor se multiplican. Si usamos los dos, que sea a propósito
- **Intervalos de confianza**: las tasas descriptivas para México ("3.25% de los hogares") llevan factor. Su intervalo de confianza en rigor necesita el diseño completo (`upm`, `est_dis`). Para el proyecto basta con aclararlo

**Decidido:** entrenar sin pesos con `tam_loc`, `est_socio` y `entidad` como predictores, evaluar y cortar el top-k con pesos al final, y reportar las métricas en las dos versiones para ver cuánto cambian.

---

## 5. Data leakage: qué sale de qué

La variable objetivo se construye con `salud`, el ingreso monetario (`ing_mon`) y `ali_dentro`. Todo lo que esté en esos árboles, o que sea consecuencia del gasto en salud en el mismo trimestre, no puede entrar como predictor.

El árbol sale de la jerarquía que se comprobó en EDA [13] y [14]. Las ramas marcadas con ✗ son las cuatro no monetarias: están en `ing_cor` pero se restan, así que **no entran en la fórmula**.

```
GC (objetivo)
├── numerador: salud
│   ├── ambul_serv
│   ├── aten_hosp
│   └── medic_prod
└── denominador: ing_mon - ali_dentro
    ├── ing_mon = ing_cor - (estim_alqu + remu_espec + transf_hog + trans_inst)
    │   ├── ingtrab ── trabajo (sueldos, horas_extr, comisiones, aguinaldo, indemtrab, otra_rem)
    │   │           │          ✗ remu_espec
    │   │           ├── negocio (noagrop: industria, comercio, servicios / agrope: agricolas, pecuarios, reproducc, pesca)
    │   │           └── otros_trab
    │   ├── rentas (utilidad, arrenda)
    │   ├── transfer (jubilacion, becas, donativos, remesas, bene_gob)
    │   │            ✗ transf_hog, ✗ trans_inst
    │   ├── ✗ estim_alqu
    │   └── otros_ing
    └── ali_dentro (cereales, carnes, pescado, leche, huevo, aceites, tuberculo,
                    verduras, frutas, azucar, cafe, especias, otros_alim, bebidas)
```

**Fuera seguro (fuga directa)**
- `salud`, `ambul_serv`, `aten_hosp`, `medic_prod`: son el numerador
- `gasto_mon`: contiene a `salud`
- `alimentos`, `ali_dentro` y sus 14 partes: son el denominador
- `ing_cor` e `ing_mon` en pesos: son el denominador (o casi). El modelo aprendería la división, no el riesgo

**Fuera porque son consecuencia del gasto en salud (mismo trimestre)**
- `percep_tot` y sus partes: `prestamos`, `retiro_inv`, `ero_nm_hog`, `ero_nm_viv`, `otras_perc`. Un hogar que tuvo una hospitalización pide prestado, saca ahorros o vende cosas
- `erogac_tot` y sus partes: `deudas`, `pago_tarje`, `deposito`, etc. Lo mismo, es cómo se pagó
- Los otros rubros de gasto del trimestre (`vesti_calz`, `vivienda`, `transporte`, `educa_espa`, `personales`, `limpieza`, `transf_gas`): no son parte de la fórmula pero si el hogar gastó mucho en salud, recortó lo demás. Codifican el resultado. Yo los dejaría fuera

<a id="zona-gris"></a>

**Ya no están en la fórmula: candidatas a predictor** (por usar ingreso monetario)
- `estim_alqu`: el mejor candidato. No pagar renta (y cuánto vale la vivienda) es un proxy de riqueza que se define antes del gasto en salud. Como binaria (`no_paga_renta` = `estim_alqu > 0`) o en log. Ojo: no marca solo a los dueños. En `03_limpieza` vimos que es casi exactamente lo contrario de pagar alquiler, o sea incluye a los que viven en casa prestada (86% de los hogares)
- `remu_espec`: está bien, describe el tipo de trabajo (le pagan en especie)
- `transf_hog` y `trans_inst`: fuera. Si alguien se enferma, la familia o una institución puede ayudar en especie ese mismo trimestre, entonces puede ser respuesta al evento (como préstamos y deudas). En `03_limpieza` quedaron en `PROHIBIDAS`

En `03_limpieza`, `no_paga_renta`, `log_estim_alqu` y `recibe_especie_trabajo` quedaron junto con las binarias de la zona gris en un solo grupo, `PROXYS_INGRESO`. Es la prueba acordada: ¿con las demográficas basta o los proxys de ingreso suman algo?

**Zona gris, hay que decidir en equipo**
- Partes del ingreso monetario como `jubilacion`, `trabajo`, `bene_gob`, `remesas`. Son partes del denominador, pero también dicen cosas importantes (tener trabajo subordinado o jubilación es casi lo único que tenemos para aproximar seguridad social). Propuesta: usarlas solo como binarias o proporciones, no en pesos, y medir cuánto cambia el modelo con y sin ellas
- Quintil o decil de ingreso: es lo más clásico en la literatura, pero sigue saliendo del denominador. Propuesta: modelo base sin nada de ingreso, y una segunda versión con el quintil para ver cuánto aporta. Si el quintil se calcula, los cortes salen de train
- `est_socio`: está bien. Lo asigna el INEGI por las características de la vivienda para el muestreo, no por el gasto

**Fuga por el proceso (no por las variables)**
- Todo lo que se "aprende" de los datos (escaladores, p99 para recortar, cortes de quintiles, codificación de categorías, imputación si la hubiera) se ajusta en train y se aplica a test
- Split agrupado por vivienda / UPM (ver arriba)

**Sí entran sin problema**: `tam_loc`, `est_socio`, `entidad` (de `ubica_geo`), `clase_hog`, `sexo_jefe`, `edad_jefe`, `educa_jefe`, `tot_integ`, `hombres`, `mujeres`, `menores`, `p12_64`, `p65mas`, `ocupados`, `percep_ing`

---

## 6. Variables por construir

**Objetivo**

Ninguna de estas entra al modelo como predictor: son el objetivo o los pedazos con los que se calcula.

| variable | fórmula | qué es |
|---|---|---|
| `ing_mon` | `ing_cor - (estim_alqu + remu_espec + transf_hog + trans_inst)`, recortado a 0 | ingreso monetario: solo el dinero que entra |
| `cap_pago` | `ing_mon - ali_dentro` | capacidad de pago (ingreso disponible): el dinero que le queda al hogar después de la comida |
| `cfh` | `salud / cap_pago` | contribución financiera del hogar: qué fracción de la capacidad de pago se fue en salud |
| `gc_30` | 1 si `cfh >= 0.30` | gasto catastrófico, la variable objetivo (definición decidida) |
| `gc_diaz` | 1 si `salud / (ing_cor - alimentos) >= 0.30`, o capacidad <= 0 y `salud > 0` | variante de Díaz 2017 |
| `gc_saenz_10` | 1 si `salud / ing_cor > 0.10` | variante de Sáenz 2021 |

- **`ing_mon`**: `ing_cor` es el ingreso corriente del trimestre (trabajo, rentas, transferencias, etc.), pero incluye cosas que no son dinero: la renta imputada de la casa propia, pagos y regalos en especie. `ing_mon` se queda solo con el dinero. Hay que recortarlo a 0 porque 7 hogares salen con un negativo chiquitísimo por error de punto flotante
- **`cap_pago`**: `ali_dentro` es lo que se gastó en comida para la casa (incluye bebidas, sin comidas fuera ni tabaco). Se resta la comida porque un hogar no puede dejar de comer para pagar al doctor, ese dinero no está "disponible" para salud. Ejemplo: ingreso monetario de 40 mil y 15 mil en comida → `cap_pago` = 25 mil. Puede salir cero o negativa: 3,417 hogares gastan en comida igual o más de lo que entra en dinero
- **`cfh`**: `salud` es el gasto de bolsillo en salud (`ambul_serv + aten_hosp + medic_prod`: consultas, hospitalización y medicinas). El nombre viene de Xu (OMS), que es la metodología que usa Vázquez. Siguiendo el ejemplo, si gastó 10 mil en salud: `cfh` = 10,000 / 25,000 = 0.40, o sea 40% de su capacidad de pago
- **`gc_30`**: es lo que el modelo va a predecir. El hogar del ejemplo tiene `gc_30` = 1. Salen 3,086 hogares: 3.38% de todos los hogares (pond. 3.25%), o 3.51% (pond. 3.35%) de los que quedan al sacar los de `cap_pago <= 0`. Falta decidir qué pasa con esos, donde no se puede dividir: sacarlos de la base (Vázquez) o ponerles 1 si gastaron algo en salud (Díaz), con lo que serían 5,043
- **`gc_diaz`**: igual que `gc_30` pero resta todos los alimentos (`alimentos`, con comidas fuera y tabaco) y cuenta como catastróficos a los de capacidad <= 0 que gastaron en salud. Salen 2,935 hogares (3.21%)
- **`gc_saenz_10`**: no resta la comida, compara el gasto en salud directo contra el ingreso. Salen 4,443 hogares (4.86%)

> **Actualización:** por acuerdo del equipo, `gc_diaz` y `gc_saenz_10` no se construyen en `03_limpieza`. Solo quedan `gc_30` y `gc_30_incl`. Lo de abajo se deja como referencia.

Las variantes no son para el modelo principal, son para el análisis de sensibilidad: entrenar o evaluar con ellas y ver si los hogares que el modelo prioriza cambian mucho según la definición. Si casi no cambian, la conclusión es robusta. Si cambian mucho, hay que decirlo en el reporte.

**Del concentrado (ya las tenemos)**
- `entidad` = primeros 2 dígitos de `ubica_geo` (ya está en el EDA [7])
- `rural` = `tam_loc == 4`
- `hay_65mas` = `p65mas > 0`, y `jefe_65mas` = `edad_jefe >= 65`
- `hay_menores12` = `menores > 0`
- `tasa_dependencia` = (`menores` + `p65mas`) / `p12_64` (cuidado con `p12_64 = 0`, son 9.2% de hogares, EDA [6])
- `prop_ocupados` = `ocupados / tot_integ`, `prop_perceptores` = `percep_ing / tot_integ`
- `jefa` = `sexo_jefe == 2`
- `educa_jefe` agrupada: ninguna / primaria / secundaria / prepa y más (como Vázquez)
- `edad_jefe` en grupos: 15-29 / 30-49 / 50-64 / 65+ (como Vázquez), o dejarla continua para los árboles
- `clase_hog` agrupada (juntar compuesto y corresidente)
- No monetarias que ya no están en la fórmula (ver sección 5): `no_paga_renta` = `estim_alqu > 0` o `log1p(estim_alqu)`, `recibe_especie_trabajo` = `remu_espec > 0`. Van en el grupo `PROXYS_INGRESO`. `transf_hog` y `trans_inst` quedaron fuera
- Zona gris (ver sección 5): `tiene_trabajo_subord` = `trabajo > 0`, `tiene_jubilacion` = `jubilacion > 0`, `recibe_bene_gob`, `recibe_remesas`, `hogar_agrope` = `agrope > 0` (junta agrícolas, pecuarios, recolección y pesca), y sus proporciones del ingreso

<a id="faltantes"></a>

**Que NO están en el concentrado y la literatura dice que importan mucho**
- Afiliación a servicios de salud / seguridad social. En Vázquez protege (momios de 0.77), aunque ahí pesan más los problemas de salud (1.94), la discapacidad (1.60) y los menores de 5 (1.52). Díaz encuentra que baja el gasto en salud pero no parece determinar el GC
- Discapacidad o problemas de salud en el hogar
- Menores de 5 años y mujeres en edad fértil (el concentrado solo tiene menores de 12)
- Situación conyugal y condición laboral del jefe
- Características de la vivienda (piso, techo, agua), que usa Díaz

Todas salen de la tabla `poblacion` (y `vivienda`) de la misma ENIGH. Se pegan por `folioviv` + `foliohog` (y `numren` para personas, agregando a nivel hogar). > **Actualización:** `src/descargar_datos.py` ya baja `poblacion` y `viviendas`, y `03_limpieza` construye afiliación, discapacidad, menores de 5, mujeres en edad fértil, si el jefe vive en pareja y la vivienda. Resultados en `resumen_modelos.md`.

---

## 7. Para llevar a la junta

1. Definición: ya decidida, ingreso monetario. Falta: ¿qué hacemos con los 3,417 hogares con capacidad de pago <= 0? → [lo que decidimos](#propuesta-definicion), [las tres propuestas](#definicion)
2. Población: todos los hogares, no solo los que gastaron en salud → [lo que falta decidir, punto 2](#propuesta-definicion)
3. ¿Usamos algo del ingreso monetario como predictor (binarias, quintil) o nada? ¿Y las no monetarias que ya salieron de la fórmula (`estim_alqu`, etc.)? → [zona gris del leakage](#zona-gris)
4. ¿Bajamos las tablas `poblacion` y `vivienda` para tener afiliación, discapacidad, etc.? → [lo que no está en el concentrado](#faltantes)
5. Factor de expansión: ya decidido, modelo sin factor y factor solo al final (métricas, top-k por % de hogares de México, cobertura) → [el factor de expansión](#factor), [la priorización](#priorizacion)
6. Split 60/20/20 (train / calibración / test) agrupado por `upm` y estratificado. ¿O 70/15/15? → [split y conformal](#split-conformal), [qué son upm y est_dis](#upm)
7. Conformal: ¿qué α (0.10 → 90% de cobertura)? ¿Lo hacemos por clase (Mondrian) para que la garantía valga para los GC? (La cobertura ponderada se reporta en test, por la decisión del factor.) → [split y conformal](#split-conformal)
8. Métricas: PR-AUC, recall en el top 10/20/30%, y cobertura y tamaño de los conjuntos de conformal → [decisiones para los modelos](#decisiones-modelos), [la priorización](#priorizacion), [split y conformal](#split-conformal)
