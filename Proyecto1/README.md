# GhostPredict

[Manual de usuario](docs/MANUAL_USUARIO.md) · [Manual técnico](docs/MANUAL_TECNICO.md) · [Revisión de la rúbrica](docs/RUBRICA.md)

Para probar el modelo guardado, abre **Predicción** y pulsa **Estimar riesgo**. Esta consulta funciona sin el paquete de desarrollo. Para reproducir el análisis y el entrenamiento, inicia en **Datos**.

El objetivo es estimar si se pierde al menos una vida entre t+1 y t+10 inclusive para cada par (partida_id, turno). Se conserva la etiqueta suministrada. Consulta el [plan y la rúbrica](PLAN.md).

## Ejecutar localmente

En PowerShell, desde Proyecto1 con Python 3.12 de 64 bits instalado, crea un entorno aislado.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -v
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address localhost
```

En el equipo de desarrollo también se preparó Python portátil. Desde la raíz del repositorio se puede ejecutar directamente lo siguiente.

```powershell
.\.python\python.exe -m unittest discover -s Proyecto1 -v
.\.python\python.exe -m streamlit run Proyecto1/app.py --server.address localhost
```

Abre la dirección local que muestre Streamlit. En Datos selecciona GhostPredict_Estudiantes.zip sin descomprimir. La aplicación guarda los bytes originales en datos/originales por SHA-256, busca los ocho archivos, revisa la estructura básica y permite descargar dos CSV de diagnóstico. Las claves repetidas se cuentan después de la primera aparición. Los tipos aparentes son indicios para contrastar con el diccionario.

## Fase 1 · Carga e inspección inicial

Las pruebas usan un ZIP de ejemplo para comprobar la conservación del original, los conteos de auditoría, el rechazo de una fuente ausente y el inicio de la interfaz. Se verificaron los ocho archivos del paquete de desarrollo v1 contra el ZIP y su diccionario.

## Fase 2 · Integración y limpieza

En la interfaz selecciona el ZIP o marca **Usar la carpeta local GhostPredict_Estudiantes**. Esta opción aparece si la carpeta está junto a la raíz del repositorio. Pulsa **Integrar y validar**. Cada sección permite descargar su CSV completo. Las primeras 100 filas sirven de vista previa.

Para generar los seis CSV desde la carpeta local, ejecuta desde la raíz del repositorio en este equipo

```powershell
.\.python\python.exe Proyecto1/integracion.py
```

En un entorno virtual activo basta ejecutar `python Proyecto1/integracion.py`. Los resultados se guardan en `Proyecto1/datos/fase2/<sha256>/`, fuera de Git. La copia de la carpeta se empaqueta con fecha fija y sus archivos mantienen los bytes originales. El hash del contenedor puede diferir del ZIP descargado. Las pruebas del paquete oficial se omiten si la carpeta de desarrollo no está presente.

### Resultados reproducidos con la versión 1.0

| Fuente | Filas iniciales | Repeticiones exactas | Filas únicas |
|---|---:|---:|---:|
| Partidas | 1 575 | 45 | 1 530 |
| Metadatos | 1 575 | 45 | 1 530 |
| Estados | 142 381 | 4 147 | 138 234 |
| Fantasmas | 569 524 | 16 588 | 552 936 |
| Eventos | 40 393 | 1 176 | 39 217 |

Las uniones conservaron los 138 234 estados lógicos. No hubo referencias huérfanas en los cinco cruces auditados. Tras verificar las posiciones quedaron **124 373 estados de las 1 530 partidas**. Se excluyeron 13 861 estados sin una posición verificable para alguno de los cinco personajes. Las causas se pueden superponer. Inventar coordenadas cambiaría la geometría y las distancias. Esta exclusión podría sesgar la muestra si los errores de posición se concentran en ciertas situaciones.

### Decisiones de limpieza

- Se eliminan duplicados antes de unir. Una clave incompleta, dos versiones contradictorias de una clave o una etiqueta inválida detienen el proceso. La etiqueta se conserva literalmente.
- Se normalizan espacios, mayúsculas, direcciones, Sí/No y los errores observados `nomral` y `vulnreable`. Solo se retiran sufijos conocidos del campo correspondiente, como bloques, turnos y pts. Se mantienen extremos válidos como 13 turnos de poder y las distancias largas.
- Se comprueba que las posiciones estén en celdas transitables del mapa asignado. Se aceptan fantasmas superpuestos. Cada identidad aporta un grupo de columnas a la misma fila.
- Los eventos se agrupan por partida y turno antes de acumularlos. El evento que acaba en t ya ocurrió. Se usa el último acumulado hasta t, incluso con varios eventos simultáneos. La partida empieza con tres vidas, cuatro píldoras y comida en las celdas libres sin personajes ni píldoras. Restando los consumos y muertes conocidos se recuperan vidas y recursos. Los vecinos transitables determinan los movimientos válidos y el tiempo de poder determina el indicador activo.
- El valor -1 significa recurso agotado. Una distancia desconocida queda nula si aún hay recursos. Las probabilidades o volúmenes fuera del dominio también quedan nulos. No se ajustan imputadores ni otras estadísticas en esta fase.
- Los identificadores se conservan para trazabilidad. Los campos finales y la semilla quedan fuera de la unión. Las columnas de sesión y los historiales permiten auditar los cruces. La tabla integrada contiene la etiqueta y **no debe usarse completa como entrada al modelo**.

Los archivos `fuentes_limpias.csv`, `variables_limpias.csv`, `referencias.csv`, `descartes.csv` y `faltantes_integrados.csv` explican los cambios en `estados.csv`. El informe por variable separa nulos originales, valores fuera del dominio, normalizaciones y correcciones entre fuentes. Los faltantes finales se cuentan después de descartar estados.

## Fase 3 · Exploración, particiones y características

En **Datos**, carga el paquete e intégralo. Abre **Exploración** en la barra lateral. La sección de particiones permite descargar la asignación por partida. Los controles de calidad por fuente en esta vista se calculan sobre los archivos originales filtrados a las partidas de entrenamiento. Las gráficas utilizan los estados conservados de esas partidas.

Desde la raíz del repositorio puedes reproducir las tablas con la carpeta de desarrollo local.

```powershell
.\.python\python.exe Proyecto1/exploracion.py
```

Los CSV quedan en `Proyecto1/datos/fase3/<sha256>/`. Conserva `particiones.csv` para los experimentos. Se ordenan los identificadores únicos y se separan aleatoriamente con semilla 2026, primero el 70 % para entrenar y luego la mitad del resto para validación. El redondeo asigna la partida sobrante a prueba. Cada partida pertenece a un solo conjunto, independientemente del orden de las filas.

| Conjunto | Partidas | Estados |
|---|---:|---:|
| Entrenamiento | 1 071 | 87 562 |
| Validación | 229 | 18 268 |
| Prueba interna | 230 | 18 543 |

### Hallazgos en entrenamiento

De los 87 562 estados, 28 161 presentan una pérdida de vida dentro de la ventana (32,16 %). Una métrica global de aciertos puede ocultar pérdidas sin alerta dada la frecuencia de la clase negativa. En M04 la tasa fue 39,70 % y en M03 fue 29,40 %. La estrategia recolector registró 39,01 % y la híbrida 26,83 %. Las partidas largas pesan más y las ventanas cercanas comparten transiciones. Estas asociaciones requieren comprobar su generalización en partidas independientes.

Con cero amenazas a cuatro pasos o menos, la tasa fue 16,26 %. Con una amenaza fue 61,94 %. El conteo obtuvo el mayor F de ANOVA en la transformación BFS. El grupo con cuatro amenazas reúne solo 229 estados y su tasa tiene menos respaldo. La correlación entre comida y píldoras restantes es aproximadamente 0,78. Ambas disminuyen a medida que se recogen recursos. Se conservarán como candidatas para contrastar su utilidad en la fase 4.

### Distancias y variables

La función `caracteristicas` de `distancias.py` recibe una o varias filas sin necesitar etiqueta. El origen está arriba a la izquierda. Cada paso cambia una sola coordenada y no hay túneles. Manhattan suma las diferencias absolutas. BFS recorre los vecinos transitables por niveles con costo unitario y reutiliza caminos calculados únicamente desde la geometría del mapa.

| Fantasma | Media Manhattan | Media BFS | Estados donde Manhattan subestima |
|---|---:|---:|---:|
| Blinky | 13,14 | 16,55 | 69,09 % |
| Pinky | 8,78 | 14,21 | 67,07 % |
| Inky | 6,69 | 7,91 | 32,66 % |
| Clyde | 7,49 | 9,25 | 43,90 % |

Las paredes afectan especialmente la distancia a Pinky, con 5,43 pasos adicionales en promedio. La distancia mínima registrada difiere del mínimo BFS en 2 224 estados. Se conserva la medición original para auditoría. La comparación de rendimiento predictivo entre los dos métodos corresponde al entrenamiento.

En **Exploración → Distancias**, selecciona un mapa o la opción **Todos**. El gráfico, la tabla y los recuentos se actualizan con el mismo filtro. El archivo `distancias_por_mapa.csv` contiene las 20 combinaciones de mapa y fantasma. La mayor diferencia media se encontró para Pinky en M02. En los 18 517 estados de entrenamiento de ese mapa, Manhattan promedió 8,97 pasos y BFS 22,03. Manhattan subestimó el recorrido en el 93,25 % de los casos. Esta diferencia muestra cuánto influyen los obstáculos en la distancia medida.

| Campos | Decisión y motivo |
|---|---|
| Posiciones, direcciones y vulnerabilidad | Se conservan como entradas observables que se pueden configurar en el editor. |
| Vidas, puntuación, conteos de recursos y tiempo de poder | Describen el estado actual y se pueden ingresar directamente. |
| Mapa | Se consulta para las rutas y salidas. Su identificador se excluye de los predictores. |
| Distancias a los cuatro fantasmas | Se recalculan con el método elegido para mantener la misma transformación en un estado nuevo. |
| Mínimos de amenazas y vulnerables | Separan peligro de oportunidades. Un grupo ausente recibe −1. La distancia cero representa coincidencia de posiciones. |
| Amenazas a cuatro pasos y salidas | Miden presión local y alternativas de movimiento. Se cuentan solo fantasmas normales y vecinos transitables, respectivamente. |
| Distancias a recursos | El −1 indica agotamiento y el nulo indica una medición faltante. Se excluyen del modelo porque los conteos por sí solos no permiten reconstruir las posiciones restantes. |
| Identificadores, turno, semilla, etiqueta y resultados finales | Solo trazabilidad, supervisión o auditoría. Ninguno entra en la matriz predictora. |
| Historial, configuración de partida, estrategia y sesión | Se reservan para auditoría y análisis por grupos. El editor solo necesita el estado actual. |
| Poder activo, movimientos válidos y agregados registrados | Redundantes con el tiempo de poder, los vecinos o las distancias recalculadas. |

El análisis ANOVA compara las medias de cada variable entre clases respecto a la variabilidad interna. Las categorías se expanden en indicadores. El orden obtenido es exploratorio y puede favorecer variables redundantes. La fase 4 deberá ajustar el selector dentro de cada fold y comparar con y sin selección sin reutilizar la clasificación global del EDA.

## Fase 4 · Entrenamiento y ajuste

En **Datos** pulsa **Integrar y validar**. En **Entrenamiento** selecciona los clasificadores, consulta sus configuraciones y pulsa **Iniciar entrenamiento**. Para repetir el experimento completo desde la raíz del repositorio con la carpeta de desarrollo local, ejecuta

```powershell
.\.python\python.exe Proyecto1/entrenamiento.py
```

Los resultados se guardan en `Proyecto1/datos/fase4/<sha256>/completa/`. Cada ejecución sustituye los archivos de su misma combinación de paquete y modelos. Las comparaciones parciales utilizan otras carpetas. Los resultados locales se excluyen de Git. Para obtener el mismo identificador de paquete que en la línea de comandos, elige la carpeta local en la interfaz.

### 4.1 · Preparación de los experimentos

Se reutiliza la separación de la fase 3 con semilla 2026. Se ordenan los estados por partida y turno. Las 1 071 partidas de entrenamiento se reparten en tres folds con StratifiedGroupKFold para mantener juntas las observaciones relacionadas y aproximar la proporción de clases. Las 229 partidas de validación se utilizan para comparar candidatos y elegir el umbral. Las 230 de prueba quedan reservadas.

El pipeline aprende la mediana numérica y la moda categórica en la parte de ajuste de cada fold. Se codifican las categorías con OneHotEncoder porque las direcciones carecen de un orden numérico. Se estandarizan solo los valores numéricos de la regresión para que la escala no domine la regularización. Los árboles particionan según el orden de los valores y no requieren escalado.

1. **Básica.** Se conservan los estados con posiciones verificables de la fase 2. Vidas, comida y píldoras se leen del registro original validado por dominio. Los datos imposibles o ausentes pasan al imputador.
2. **Ampliada.** Se reemplazan esos tres campos por los valores reconstruidos con eventos hasta t. Las filas, variables y configuraciones permanecen iguales.
3. **Selección.** Tras transformar las columnas se conserva el 75 % con mayor F de ANOVA. Este porcentaje fijo permite medir una reducción moderada sin elegirlo sobre prueba. El selector se ajusta en cada fold. No se importa el orden calculado en la exploración.
4. **Ingeniería y ajuste.** Se añaden las distancias y características derivadas del mapa. Se repite la comparación con Manhattan y BFS usando los mismos folds, la misma selección y las mismas tres configuraciones por modelo.

### 4.2 · Configuraciones y selección

Las siguientes ternas se prueban como configuraciones completas. Las etapas 1 a 3 mantienen la primera de cada fila para aislar los cambios de preparación.

| Modelo | Parámetros en orden | A | B | C |
|---|---|---|---|---|
| Logística | C, ponderación | 1, ninguna | 0,1, balanced | 10, balanced |
| Árbol | max_depth, min_samples_leaf, max_leaf_nodes | 8, 20, 128 | 12, 10, 512 | 16, 5, 1024 |
| Random Forest | n_estimators, max_depth, max_features | 40, 10, sqrt | 60, 14, log2 | 80, 18, 0.4 |

C regula la penalización inversamente y la ponderación aumenta la contribución de la clase menos frecuente. La profundidad y el tamaño y número de hojas limitan la complejidad del árbol. En el bosque se varían la cantidad de árboles y el subconjunto de columnas por división para explorar el equilibrio entre diversidad, capacidad y tiempo de CPU.

GridSearchCV elige por ROC-AUC media de los tres folds para comparar la ordenación del riesgo sin establecer todavía un umbral. Reajusta el pipeline elegido con el entrenamiento completo. En validación se maximiza F1 para equilibrar precisión y cobertura de las pérdidas de vida. En empates de umbral se prefiere el más cercano a 0,5. Entre candidatos empatados en F1 se prefiere el mayor ROC-AUC. También se registra F1 a 0,5 para comparar a umbral constante.

### 4.3 · Evidencia de validación del paquete v1

| Modelo · F1 de validación | Básica | Ampliada | Selección | Manhattan | BFS |
|---|---:|---:|---:|---:|---:|
| Regresión logística | 0,6437 | 0,6446 | 0,6407 | 0,6865 | 0,7008 |
| Árbol de decisión | 0,6914 | 0,6904 | 0,6920 | 0,6990 | 0,7075 |
| Random Forest | 0,6980 | 0,6962 | 0,6963 | 0,7113 | 0,7152 |

La referencia mayoritaria siempre predijo clase 0 y obtuvo F1 positivo de 0 y ROC-AUC de 0,5. La selección por sí sola tuvo efectos pequeños y mixtos. BFS superó a Manhattan en los tres modelos. El mejor candidato fue Random Forest con BFS, 60 árboles, profundidad 14 y max_features log2. En validación alcanzó ROC-AUC 0,8807 y F1 0,7152 con umbral 0,411582, frente a F1 0,6927 con 0,5. La elección del umbral y del candidato sobre estas mismas partidas puede favorecer la estimación. La medición independiente corresponde a la fase 5.

En la interfaz puedes descargar `validacion.csv` con métricas, tiempos y umbrales, `configuraciones.csv` con los resultados de cada fold, `seleccion.csv` con las columnas elegidas al reajustar y `folds.csv` con la asignación de partidas. El archivo local `candidato.joblib` guarda el pipeline, el orden de columnas, los planos, los parámetros y el umbral para comprobar la reproducción antes de la evaluación final.

### 4.4 · Entregables de entrenamiento

La [carpeta de entrenamiento](entregables/entrenamiento/) reúne el candidato con su preprocesamiento, los cuatro registros CSV, el [informe de validación](entregables/entrenamiento/validacion.pdf) y el [manifiesto de verificación](entregables/entrenamiento/verificacion.json). No incluye filas de los estados ni archivos originales del auxiliar. El registro de folds contiene únicamente identificadores de partida de entrenamiento y su grupo de validación cruzada.

**Comprobación sin reentrenar.** Instala las dependencias de requirements.txt y coloca los ocho archivos originales sin modificar en la carpeta GhostPredict_Estudiantes junto a la raíz del repositorio. Desde la raíz y con el entorno activado ejecuta

```powershell
python Proyecto1/verificar_entrenamiento.py --entrega
```

La comprobación verifica las huellas SHA-256 y reconstruye las particiones. Comprueba las configuraciones, los folds, las columnas seleccionadas y el orden de las entradas. Carga el candidato y reproduce las métricas sobre las 229 partidas de validación. Carga archivos Joblib únicamente de una fuente de confianza. Las huellas detectan cambios respecto del manifiesto, sin autenticar su procedencia.

**Repetición completa desde la entrega.** Añade `--repetir` al comando anterior. Los modelos se vuelven a entrenar en memoria. Se contrastan los cuatro registros sin sobrescribir la entrega. Los tiempos pueden variar. Se acepta una diferencia absoluta máxima de 0,000001 en las ROC-AUC de validación cruzada por las pequeñas diferencias de cálculo en paralelo. Para el resto de valores flotantes se usan tolerancias absoluta y relativa de 1e-10. Los grupos, decisiones de selección, parámetros y conteos deben coincidir.

**Regeneración desde cero.** En el equipo de desarrollo utiliza estos comandos desde la raíz. El último reemplaza la copia de entrega con la ejecución local verificada. Para conservar una entrega previa, guárdala aparte antes de regenerar.

```powershell
.\.python\python.exe Proyecto1/entrenamiento.py
.\.python\python.exe Proyecto1/verificar_entrenamiento.py --repetir
.\.python\python.exe Proyecto1/entrega_entrenamiento.py
.\.python\python.exe Proyecto1/verificar_entrenamiento.py --entrega
```

La semilla, las versiones de las bibliotecas, la huella del paquete y las diferencias máximas observadas se guardan en el manifiesto. El candidato y el informe corresponden a validación. La prueba interna y la evaluación privada quedan fuera de estos comandos.

## Fase 5.1 · Comparar resultados de validación

Abre **Evaluación** en el menú lateral. La vista usa los resultados de la entrega de entrenamiento y comprueba la huella de `validacion.csv` contra `verificacion.json`. Puedes entrar directamente sin subir el ZIP. Las ejecuciones locales posteriores solo se reflejan aquí cuando se actualiza la entrega verificada.

Las cinco tarjetas corresponden al candidato elegido por F1 y desempate por ROC-AUC. Selecciona una métrica para actualizar las dos gráficas. La primera compara todas las etapas y la segunda muestra los tres clasificadores junto a la referencia mayoritaria en la etapa elegida. La tabla incluye las 16 filas de validación. Al activar el filtro se muestran cuatro filas. Los controles solo cambian la visualización.

## Fase 5.2 · Matriz de confusión y errores de validación

En **Evaluación → Análisis de errores** puedes filtrar por mapa, estrategia o ambos. La matriz y la distribución de clases se actualizan con la selección. Las gráficas comparan los grupos que quedan disponibles. Para volver a ver la comparación completa selecciona **Todos** y **Todas**.

El desglose corresponde al candidato Random Forest con BFS y al umbral guardado de aproximadamente 0,4116. Las filas representan la etiqueta real y las columnas indican si se emitió una alerta. Se incluyeron los 18 268 estados de las 229 partidas de validación.

| Resultado real | Sin alerta | Con alerta | Estados |
|---|---:|---:|---:|
| Sin pérdida (0) | 10 164 | 2 107 | 12 271 (67,17 %) |
| Con pérdida (1) | 1 486 | 4 511 | 5 997 (32,83 %) |

- **Falsos positivos.** El modelo alertó en 2 107 de los 12 271 estados sin pérdida (17,17 %). El mapa M03 tuvo la mayor tasa de falsas alertas (23,10 %) y la estrategia híbrida alcanzó el 19,29 %. Las alertas innecesarias pueden reducir la confianza del usuario.
- **Falsos negativos.** El modelo omitió 1 486 de los 5 997 estados positivos (24,78 %). La tasa de omisiones fue mayor en M05 (34,61 %) y en la estrategia recolector (36,24 %). En esos casos el usuario recibiría una estimación por debajo del umbral antes de una pérdida de vida.

Cada porcentaje usa como denominador los estados de la clase real correspondiente en el grupo. Si la clase está ausente, la tasa queda sin definir. Las ventanas de diez turnos pueden compartir una misma muerte y las partidas largas aportan más estados. Las diferencias entre grupos son descriptivas y no establecen causalidad. El modelo y su umbral se eligieron en validación, así que estas cifras pueden sobreestimar el rendimiento en partidas nuevas.

El archivo `entregables/entrenamiento/errores_validacion.json` conserva solo conteos agregados y referencias a la ejecución. Permite abrir la vista sin cargar el ZIP ni ejecutar el modelo. Si regeneras la entrega de entrenamiento, actualiza también este archivo desde la raíz del repositorio con el paquete original disponible.

```powershell
.\.python\python.exe Proyecto1/errores_validacion.py
```

El comando verifica las huellas del paquete y del candidato, utiliza el umbral almacenado y predice únicamente sobre validación. Comprueba los cuatro totales de la matriz, las partidas y los estados antes de guardar el desglose. No reentrena ni evalúa la prueba interna.

## Fase 5.3 · Modelo congelado y prueba interna

Selecciona **Evaluación → Prueba interna** para consultar las cinco métricas y descargar el [informe PDF](entregables/final/prueba.pdf), las [métricas CSV](entregables/final/prueba.csv) y el [desglose CSV](entregables/final/errores_prueba.csv). Los filtros solo afectan al análisis por grupo. La vista lee el informe guardado y comprueba la huella del modelo, sin cargar el paquete de desarrollo ni volver a predecir.

Se congeló el candidato Random Forest con BFS, 60 árboles, profundidad máxima 14, max_features log2 y umbral 0,4115824431143734. El artefacto `entregables/final/modelo.joblib` conserva el pipeline ajustado, las columnas en orden, los mapas y el umbral. Su SHA-256 coincide con el candidato de la fase 4. Las probabilidades de los 18 268 estados de validación cambiaron como máximo 3,33 × 10⁻¹⁶ al recargarlo y ninguna clasificación cambió.

Las 230 partidas de prueba quedaron fuera del entrenamiento y de la selección. Se evaluó el modelo congelado una vez sobre sus 18 543 estados. No se modificaron las variables, los hiperparámetros ni el umbral a partir de estos resultados.

| Conjunto | Exactitud | Precisión | Recall | F1 | ROC-AUC |
|---|---:|---:|---:|---:|---:|
| Validación | 0,8033 | 0,6816 | 0,7522 | 0,7152 | 0,8807 |
| Prueba interna | 0,7990 | 0,6773 | 0,7260 | 0,7008 | 0,8748 |

El F1 bajó 1,44 puntos porcentuales. El modelo detectó 4 366 de los 6 014 estados positivos y omitió 1 648. Entre 12 529 estados negativos, hubo 10 449 aciertos y 2 080 falsas alertas. La mayor tasa de omisiones por mapa fue la de M05 (33,93 %). Por estrategia, el modelo omitió el 38,12 % de los positivos con recolector frente al 14,33 % con evasivo. Las ventanas comparten turnos y las tasas cuentan estados, por lo que estas diferencias no prueban causalidad ni representan muertes distintas.

Para regenerar los reportes desde el registro guardado, ejecuta desde la raíz del repositorio

```powershell
.\.python\python.exe Proyecto1/evaluacion_final.py
```

El comando reutiliza `entregables/final/prueba.json`. Conserva ese archivo y el modelo juntos. Si no existe el registro, el comando está diseñado para efectuar la primera evaluación con los originales locales. Un archivo `prueba.en_proceso` indica una ejecución activa o interrumpida y bloquea los reintentos automáticos. La evaluación privada del auxiliar sigue pendiente para la calificación.

## Fase 6.1 · Selección del laberinto

Abre **Predicción** y selecciona M01, M02, M03, M04 o M05. El tablero muestra el estado inicial del mapa elegido sin requerir el ZIP de desarrollo. Las coordenadas empiezan en (0, 0) arriba a la izquierda. El eje x indica la columna y el eje y indica la fila.

El círculo amarillo con la letra J identifica al jugador. Los hexágonos B, P, I y C representan a Blinky, Pinky, Inky y Clyde. Las paredes azules delimitan los pasillos. Los puntos blancos indican comida y los círculos dorados marcan las cuatro píldoras. Ocultar las coordenadas o los puntos solo cambia la vista.

El recurso `recursos/laberintos.json` conserva la geometría y las posiciones iniciales de `maze_layouts.json` del paquete v1. Los cinco mapas comparten las posiciones iniciales. Se calcula la comida contando las celdas transitables sin personaje ni píldora.

## Fase 6.2.1 · Posición de personajes

En **Predicción**, elige un **Personaje** y pulsa un pasillo. El contorno indica la ficha activa y la tabla muestra las coordenadas actuales. Las paredes bloquean la colocación. Para comprobar que los fantasmas pueden compartir una celda, selecciona a Blinky y pulsa la posición de Pinky en (13, 1). Verás ambas letras en la misma celda.

Cada mapa conserva sus posiciones durante la sesión. Cambia de mapa y regresa para comprobarlo. La colocación no consume comida ni píldoras. Los puntos y las píldoras del dibujo corresponden al escenario inicial.

## Fase 6.2.2 · Configuración del estado

En **Predicción**, ajusta **Estado actual**. Puedes indicar de 1 a 3 vidas, la puntuación acumulada, la comida restante (de 0 al total inicial del mapa), de 0 a 4 píldoras y de 0 a 13 turnos de poder. Selecciona la última dirección de cada personaje. **Restablecer** recupera posiciones y valores iniciales solo en el mapa seleccionado.

Para probar el editor, restablece M01, baja las píldoras a 3, indica 50 puntos y elige 5 turnos de poder. Los cuatro fantasmas pasan a vulnerables. Cambia uno a normal para comprobar el mensaje de error. Corrígelo para recuperar el aviso de estado válido.

### Criterios de validación

- El diccionario asigna 10 puntos por comida, 50 por píldora y 200 por fantasma comido. El editor muestra la suma de los dos primeros conceptos y valida la diferencia en múltiplos de 200. El poder activo o los puntos por fantasmas requieren al menos una píldora consumida.
- En las partidas de entrenamiento de `folds.csv`, al unir por partida y turno los registros con tiempo de poder y estado del fantasma válidos, se observaron 356 339 registros normales sin poder y 56 508 vulnerables con poder. No se observaron combinaciones opuestas. El editor aplica esta coherencia a los cuatro fantasmas y permite revisar cada selector.
- Los recursos se introducen como cantidades porque el modelo usa conteos. No necesita distancias a comida o píldoras. Se comprueban los campos actuales sin reconstruir la trayectoria de la partida.
- Si hay errores, el editor muestra la causa y no entrega una fila. Si todo es válido, prepara las columnas de `distancias.ENTRADAS` en orden, sin etiquetas ni identificadores de partida.

## Fase 6.3 · Estimación del riesgo

Abre **Predicción**, configura el estado y pulsa **Estimar riesgo** debajo de los controles. Para comparar dos escenarios, restablece M01 y consulta el riesgo inicial. Después coloca a los cuatro fantasmas en (1, 2) y vuelve a consultar. El resultado anterior desaparece al editar. Si el botón está desactivado, corrige el error indicado.

La probabilidad corresponde a perder al menos una vida entre t+1 y t+10. La clase 1 indica que se alcanzó o superó el umbral elegido en validación. La clase 0 indica que el riesgo quedó por debajo. Los porcentajes se redondean para la pantalla y la decisión usa los valores completos. Una alerta puede ser falsa y una clase 0 puede omitir una pérdida.

El módulo `prediccion.py` comprueba la huella SHA-256 del modelo contra `entregables/final/prueba.json`, carga `modelo.joblib` y verifica la geometría del mapa y la configuración. Usa `preprocesamiento.matriz` para calcular las mismas características BFS que en evaluación. El pipeline guardado transforma las columnas y obtiene la probabilidad de la clase positiva con Random Forest. Esta consulta no entrena, modifica archivos ni repite la prueba interna. Si falta un archivo o hay discrepancias, recupera ambos archivos de la misma entrega de confianza.

## Fase 6.4 · Navegación

En **Datos**, elige la carpeta local o el ZIP y pulsa **Integrar y validar**. La barra lateral identifica el paquete integrado por los primeros caracteres de su SHA-256. **Exploración** y **Entrenamiento** reutilizan ese paquete durante la sesión. Para sustituirlo, vuelve a **Datos** y pulsa **Cambiar paquete**. Esto libera la selección en memoria y conserva los originales guardados.

Puedes abrir **Evaluación** y **Predicción** directamente con los archivos incluidos en la entrega. Entrenar un candidato nuevo no reemplaza el modelo final.

## Fase 7.1 · Pruebas de entrega

El 17 de diciembre de 2026 se verificó el proyecto en Windows con Python 3.12.10 y CPU local. Se exportó `Proyecto1` desde el commit `e422ce1` y se incluyeron los controles de esta fase. La copia usó un intérprete portátil aislado y bibliotecas instaladas en un directorio vacío con pip. SciPy quedó fijado en 1.18.1, la versión registrada en el modelo y obtenida en la instalación limpia.

| Entorno | Aprobadas | Omitidas | Fallidas |
|---|---:|---:|---:|
| Copia aislada sin los originales | 48 | 5 | 0 |
| Desarrollo con el paquete v1 | 53 | 0 | 0 |

Las cinco omisiones requieren archivos externos al repositorio. Tres comprueban la integración con datos originales, una compara los mapas y otra recorre las vistas con el paquete integrado. Para repetirlas, coloca la carpeta descomprimida `GhostPredict_Estudiantes` junto a la raíz del repositorio. El editor y la inferencia funcionan en ambos entornos.

Después de seguir **Ejecutar localmente**, desde `Proyecto1` con el entorno virtual ejecuta lo siguiente.

```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m unittest discover -s . -v
```

Para comprobar el modelo con los originales, ejecuta también `.\.venv\Scripts\python.exe verificar_entrenamiento.py --entrega`. La verificación reprodujo en validación el F1 de 0,715180 y ROC-AUC de 0,880707 con umbral 0,411582. Se reutilizó el modelo guardado sin entrenar ni volver a evaluar la prueba interna.

Las pruebas de `test_entrega.py` contrastan las versiones, huellas y selección de validación con la entrega final. También comprueban que la inferencia no llame a `Pipeline.fit` y que agregar una etiqueta, identificadores o datos futuros al formulario no altere el estado ni la predicción. Las pruebas de Streamlit usan AppTest y eventos del componente. La revisión visual en navegador queda para el manual de usuario.
