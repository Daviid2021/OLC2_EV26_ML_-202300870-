# GhostPredict · Manual técnico

[Inicio](../README.md) · [Manual de usuario](MANUAL_USUARIO.md) · [Rúbrica y evidencias](RUBRICA.md)

**Unidad de predicción.** Una fila representa el par (partida_id, turno) justo antes del siguiente movimiento. La etiqueta suministrada vale 1 si se pierde al menos una vida en las transiciones t+1 a t+10 inclusive. Para t=20, la ventana abarca del 21 al 30. El 0 indica ausencia de muertes en la ventana observable. El proveedor excluyó los negativos censurados por el límite de turnos. Se conserva la etiqueta original.

## 1. Recorrido de los datos

| Paso | Implementación | Salida y razón de diseño |
|---|---|---|
| Ingesta | [carga.py](../carga.py) | Copia del ZIP por SHA-256, inventario y auditoría. Leer campos inicialmente como texto permite identificar formatos mixtos antes de convertir. |
| Normalización | [limpieza.py](../limpieza.py) | Dominios del diccionario y mapas de 15 × 13. Las reglas deterministas se pueden aplicar antes de dividir las partidas. |
| Integración | [integracion.py](../integracion.py) | Una fila por estado, con claves para auditar y columnas separadas por fantasma. |
| Análisis | [exploracion.py](../exploracion.py) | Particiones reproducibles y estadísticas del entrenamiento. |
| Modelado | [preprocesamiento.py](../preprocesamiento.py) y [entrenamiento.py](../entrenamiento.py) | Pipeline y registro de experimentos. Los parámetros estadísticos se aprenden dentro del ajuste de cada grupo de entrenamiento. |
| Evaluación | [evaluacion_final.py](../evaluacion_final.py) | Se conserva el candidato elegido y se registra una única evaluación interna. |
| Consulta | [vista_laberinto.py](../vista_laberinto.py) y [prediccion.py](../prediccion.py) | Estado validado, transformación compartida y probabilidad de clase 1. |

### Fuentes y cardinalidad

El paquete contiene cinco CSV, maze_layouts.json, DICCIONARIO.md y LEEME.md. Se eliminan repeticiones antes de unir. Una clave incompleta, un conflicto entre filas de la misma clave o una etiqueta inválida detienen la carga para evitar una elección arbitraria.

| Fuente | Clave lógica | Filas leídas | Duplicados exactos | Únicas |
|---|---|---:|---:|---:|
| games | partida_id | 1 575 | 45 | 1 530 |
| game_metadata | partida_id | 1 575 | 45 | 1 530 |
| pacman_states | partida_id, turno | 142 381 | 4 147 | 138 234 |
| ghost_states | partida_id, turno, fantasma | 569 524 | 16 588 | 552 936 |
| game_events | partida_id, evento_id | 40 393 | 1 176 | 39 217 |

Una partida aporta varios estados y una configuración de sesión. Cada estado se cruza con un grupo de cuatro fantasmas. Los eventos simultáneos se agrupan antes de acumularlos por partida. Se toma el último acumulado disponible hasta t, incluido el evento que terminó en t. Así se evita multiplicar las filas por el número de eventos o fantasmas. Los cinco cruces auditados registraron cero claves sin correspondencia. Véanse los [conteos por fuente](evidencia/fuentes_limpias.csv) y las [referencias](evidencia/referencias.csv).

### Limpieza y consecuencias

- Se normalizan espacios, categorías y unidades conocidas. Por ejemplo, 2 764 valores de tiempo de poder requirieron normalización. Se conservan extremos válidos como 13 turnos de poder.
- Se reconstruyen vidas desde las tres iniciales menos las muertes, y recursos desde las cantidades iniciales menos los consumos hasta t. Se corrigieron 1 658 valores de vidas, 1 658 de comida y 3 455 de píldoras después de deduplicar. Las 3 547 píldoras faltantes de la auditoría original incluían filas repetidas.
- En distancias a comida o píldoras, −1 representa agotamiento. Una medición ausente con recursos disponibles queda nula. Las posiciones se comprueban sobre el mapa correspondiente. Dos fantasmas pueden compartir celda.
- Tras unir 138 234 estados se excluyeron 13 861 sin posición verificable. Quedaron **124 373 estados de 1 530 partidas**. Imputar coordenadas podría atravesar muros o inventar proximidad. La exclusión puede sesgar la muestra si los defectos se concentran en ciertas situaciones.

El [detalle de cambios](evidencia/variables_limpias.csv) distingue nulos originales, errores de dominio y correcciones. Los [faltantes al terminar](evidencia/faltantes_integrados.csv) se cuentan sobre las filas conservadas.

## 2. Separación y análisis exploratorio

Se ordenan los identificadores únicos y se dividen partidas completas con semilla 2026. Separar filas al azar podría situar ventanas casi idénticas en conjuntos diferentes. El redondeo del reparto 70/15/15 deja los siguientes [tamaños](evidencia/resumen.csv).

| Uso | Partidas | Estados | Decisión permitida |
|---|---:|---:|---|
| Entrenamiento | 1 071 | 87 562 | EDA, transformaciones y ajuste en tres pliegues agrupados |
| Validación | 229 | 18 268 | Elegir candidato y umbral |
| Prueba interna | 230 | 18 543 | Medir la solución congelada |

En entrenamiento hubo 28 161 positivos (32,16 %). La mayoría negativa explica por qué la exactitud puede ocultar omisiones. La frecuencia positiva fue 39,70 % en M04 y 29,40 % en M03. La estrategia recolector alcanzó 39,01 % y la híbrida 26,83 %. Las diferencias de composición justifican examinar errores por grupo. [Mapas](evidencia/mapa_id.csv) · [Estrategias](evidencia/estrategia.csv)

Sin amenazas a cuatro pasos, 9 609 de 59 092 estados fueron positivos (16,26 %). Con una amenaza, fueron 11 037 de 17 819 (61,94 %). El grupo con cuatro amenazas solo tiene 229 observaciones. Comida y píldoras restantes presentan correlación aproximada de 0,78, pues ambas disminuyen durante la partida. Se contrastó su utilidad con selección cuantitativa. [Amenazas](evidencia/amenazas_a_4.csv) · [Descriptivos](evidencia/descriptivos.csv) · [Correlaciones](evidencia/correlaciones.csv)

## 3. Variables y prevención de fuga

[distancias.py](../distancias.py) trata x como columna e y como fila, con origen superior izquierdo. Para cada fantasma, Manhattan suma las diferencias absolutas en ambos ejes. BFS visita por niveles los vecinos ortogonales transitables, sin diagonales ni túneles. Cada arista cuesta un movimiento. La memoria de caminos depende solo de las paredes. En M02, la media para Pinky fue 8,97 con Manhattan y 22,03 con BFS. Manhattan subestimó el recorrido en el 93,25 % de los estados. [Comparación por mapa](evidencia/distancias_por_mapa.csv)

| Campos | Tratamiento |
|---|---|
| Coordenadas, últimas direcciones, vulnerabilidad, vidas, puntos, comida, píldoras y poder | Observables en t y editables en la interfaz. Se ofrecen al pipeline antes de la selección. |
| Mínimo a amenaza y mínimo a vulnerable | Separan riesgo de oportunidad. −1 indica ausencia del grupo y 0 indica coincidencia espacial. |
| Amenazas a cuatro pasos y salidas | Miden presión local y opciones de escape. Se cuentan fantasmas normales y vecinos transitables, respectivamente. |
| Mapa y mediciones registradas | El plano sirve para recalcular geometría. Se excluyen su identificador y las mediciones redundantes. Las cantidades restantes no permiten inferir dónde queda la comida. |
| Identificadores, turno, semilla, tema, estrategia, historial y configuración | Se reservan para trazabilidad, reconstrucción o comparación de grupos. |
| Etiqueta, derivados, eventos posteriores y campos finales | Se excluyen de las entradas. El objetivo original se usa para supervisión y evaluación. |

En cada ajuste se imputan numéricas por mediana y categorías por moda. OneHotEncoder evita asignar orden a las direcciones. Solo la regresión logística estandariza las numéricas por la sensibilidad de su regularización a la escala. Los árboles usan cortes ordenados. Se ensayó ponderación en logística y no se remuestrearon validación ni prueba.

La selección conserva el 75 % superior por F de ANOVA dentro de cada ajuste. El bosque final recibe 32 columnas antes de transformar. De 51 columnas codificadas pasan 38. Amenazas a cuatro pasos obtuvo F = 22 438,55. Puntuación, píldoras restantes y salidas quedaron fuera tras el selector. Por eso cambiar solo la puntuación puede dejar intacta la probabilidad. ANOVA mide asociación individual y puede omitir interacciones. [Registro de selección](../entregables/entrenamiento/seleccion.csv)

## 4. Experimentos y elección

Los tres modelos comparten filas y [pliegues](../entregables/entrenamiento/folds.csv). StratifiedGroupKFold aproxima la proporción de clases manteniendo cada partida junta. GridSearchCV compara tres configuraciones completas por modelo con ROC-AUC media. La etapa básica usa contadores originales validados. La ampliada los reconstruye. La tercera añade selección. En estas tres se mantiene A. La cuarta combina ingeniería y ajuste y se repite con dos distancias.

| Modelo y orden de parámetros | A | B | C |
|---|---|---|---|
| Logística · C, class_weight | 1, None | 0.1, balanced | 10, balanced |
| Árbol · max_depth, min_samples_leaf, max_leaf_nodes | 8, 20, 128 | 12, 10, 512 | 16, 5, 1024 |
| Bosque · n_estimators, max_depth, max_features | 40, 10, sqrt | 60, 14, log2 | 80, 18, 0.4 |

C controla inversamente la regularización. La ponderación modifica el coste de errar por clase. Los límites del árbol reducen particiones poco sustentadas. En el bosque se varían capacidad, diversidad y tiempo de ajuste. [Configuraciones y tiempos](../entregables/entrenamiento/configuraciones.csv)

| F1 de validación | Básica | Ampliada | Selección | 4 · Manhattan | 4 · BFS |
|---|---:|---:|---:|---:|---:|
| Logística | 0,6437 | 0,6446 | 0,6407 | 0,6865 | 0,7008 |
| Árbol | 0,6914 | 0,6904 | 0,6920 | 0,6990 | 0,7075 |
| Bosque | 0,6980 | 0,6962 | 0,6963 | 0,7113 | 0,7152 |

La referencia mayoritaria logró 67,17 % de exactitud, F1 positivo 0 y ROC-AUC 0,5. La selección aislada produjo cambios pequeños y perjudicó a la logística. BFS superó a Manhattan en los tres modelos. El paso de selección a la cuarta etapa también cambia el ajuste, por lo que esa mejora no puede atribuirse exclusivamente a la distancia.

Se eligió Random Forest B con BFS. La ROC-AUC media de los pliegues fue 0,8790. En validación se maximizó F1 para equilibrar precisión y detección. En empate de umbral se prefiere el más cercano a 0,5 y en empate de candidatos la mayor ROC-AUC. El umbral 0,411582 elevó F1 de 0,6927 a 0,7152. [Resultados completos](../entregables/entrenamiento/validacion.csv)

## 5. Generalización y límites

| Conjunto | Exactitud | Precisión | Recall | F1 | ROC-AUC | VN | FP | FN | VP |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Validación | 0,8033 | 0,6816 | 0,7522 | 0,7152 | 0,8807 | 10 164 | 2 107 | 1 486 | 4 511 |
| Prueba interna | 0,7990 | 0,6773 | 0,7260 | 0,7008 | 0,8748 | 10 449 | 2 080 | 1 648 | 4 366 |

En prueba hubo 12 529 negativos y 6 014 positivos. Los 2 080 falsos positivos son alertas innecesarias. Los 1 648 falsos negativos son pérdidas sin aviso. En M05 se omitieron 414 de 1 220 positivos (33,93 %) y en M02 se omitieron 276 de 1 358 (20,32 %). Recolector registró 38,12 % de omisiones y evasivo 14,33 %. Estas diferencias son descriptivas. No se usaron para modificar el candidato. [Métricas](../entregables/final/prueba.csv) · [Errores por grupo](../entregables/final/errores_prueba.csv)

Las ventanas se solapan y una muerte puede producir varios positivos. Las partidas largas aportan más estados. La probabilidad procede de datos sintéticos y no garantiza lo que hará un jugador humano. La evaluación privada queda a cargo del auxiliar con el modelo congelado.

## 6. Persistencia y reproducción

Desde Proyecto1, después de la [instalación](../README.md#ejecutar-localmente), ejecuta en PowerShell los siguientes controles. El segundo requiere la carpeta original junto a la raíz del repositorio.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s . -v
.\.venv\Scripts\python.exe verificar_entrenamiento.py --entrega
```

Añade `--repetir` al segundo comando para reentrenar en memoria y contrastar los experimentos. Se admite una diferencia de hasta 0,000001 en ROC-AUC de validación cruzada. Los tiempos dependen de la CPU. Consulta el [manifiesto](../entregables/entrenamiento/verificacion.json) y el [registro final](../entregables/final/prueba.json).

El modelo final conserva el pipeline, orden de entradas, planos y umbral. La consulta comprueba su huella, geometría y columnas, llama a la misma matriz del entrenamiento y compara la probabilidad de la clase 1 con el umbral completo. Solo se deben abrir artefactos Joblib de confianza. La huella detecta cambios respecto al informe, sin acreditar su procedencia.
