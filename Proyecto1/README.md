# GhostPredict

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
