# GhostPredict · Manual de usuario

[Inicio](../README.md) · [Manual técnico](MANUAL_TECNICO.md) · [Guía de evaluación](RUBRICA.md)

**¿Se perderá una vida en los próximos diez turnos?** GhostPredict estima ese riesgo para un estado que tú configuras. Si solo quieres consultar el modelo guardado, puedes ir directamente a **Predicción**. Para analizar las partidas o entrenar, comienza en **Datos**.

## Abrir la aplicación

Instala Python 3.12 de 64 bits. Abre PowerShell dentro de la carpeta Proyecto1. La primera vez, crea el entorno e instala las bibliotecas.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Si Windows no reconoce `py` y `python --version` indica 3.12, usa `python -m venv .venv`. Para iniciar la aplicación desde Proyecto1 ejecuta el siguiente comando.

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address localhost
```

Abre la dirección local que aparece en la terminal. Mantén la terminal abierta mientras usas la aplicación. Pulsa Ctrl+C para detenerla. En el equipo con Python portátil puedes usar el [comando alternativo](../README.md#ejecutar-localmente).

## Predicción · Primera consulta

1. Abre **Predicción** desde la barra lateral. Selecciona **M01** y pulsa **Restablecer M01** si ya habías modificado el mapa.
2. Comprueba el estado inicial de tres vidas, cero puntos, 83 comidas, cuatro píldoras y cero turnos de poder.
3. Debajo de las direcciones pulsa **Estimar riesgo**. Aparecen el modelo, el mapa, la clase, la probabilidad de pérdida y el umbral.
4. En **Personaje**, elige a Blinky y pulsa el pasillo situado justo debajo de la ficha amarilla, en (1, 2). Repite con Pinky, Inky y Clyde. Los cuatro pueden compartir esa celda. Verifica sus coordenadas en **Posiciones actuales**.
5. Pulsa **Estimar riesgo** otra vez. Al editar se quita el resultado anterior para evitar confundir dos estados.

![Editor de M01 con el selector de personaje, el tablero y la tabla de posiciones actuales](figuras/prediccion-editor.png)

*Figura 1. Editor de Predicción.* El contorno amarillo señala al personaje seleccionado. Desplázate hacia abajo hasta **Estado actual** para ajustar los valores y consultar el riesgo.

*Referencia del tablero M01.* J representa al jugador. B, P, I y C identifican a los fantasmas. El primer número es la columna y el segundo la fila. El origen (0, 0) está arriba a la izquierda. Las paredes azules bloquean la colocación. Los puntos claros y los círculos dorados indican la distribución inicial de comida y píldoras.

### Cómo interpretar la salida

| Consulta en M01 con Random Forest y BFS | Probabilidad de pérdida | Umbral | Clase |
|---|---:|---:|---|
| Estado inicial | 0,44 % | 41,16 % | 0 · Sin alerta |
| Cuatro fantasmas en (1, 2), demás campos iniciales | 88,22 % | 41,16 % | 1 · Alerta |

Estos resultados corresponden al modelo incluido. El porcentaje siempre expresa el riesgo de perder al menos una vida. La clase 1 aparece si el riesgo alcanza o supera el umbral. Por ejemplo, un 45 % ya activaría una alerta. Una clase 0 todavía admite una pérdida. Una clase 1 puede ser una falsa alarma.

### Personalizar el estado

- **Mapa y posiciones.** Elige M01 a M05. Puedes ocultar coordenadas o puntos. Cada mapa conserva su configuración durante la sesión. **Restablecer** afecta al mapa activo.
- **Estado actual.** Introduce de 1 a 3 vidas, comida de 0 al máximo del mapa y de 0 a 4 píldoras. Mover una ficha no consume recursos. Ajusta los contadores para describir el momento que quieres consultar.
- **Puntuación.** Suma 10 puntos por comida consumida, 50 por píldora y 200 por fantasma comido. La aplicación muestra el subtotal de recursos.
- **Direcciones.** Indica la última dirección de cada personaje mediante N, S, O o E. No necesitas anticipar su siguiente movimiento.
- **Poder.** Indica de 0 a 13 turnos. Al subir de cero, los fantasmas pasan a vulnerables. Al volver a cero recuperan el estado normal.

**Ejercicio de validación.** Restablece M01, reduce las píldoras a tres, indica 50 puntos y cinco turnos de poder. Cambia solo a Inky a normal. El editor explicará la incoherencia y bloqueará la consulta. Devuelve a Inky al estado vulnerable para continuar.

## Datos · Preparar las partidas

1. Abre **Datos**. Selecciona el ZIP original o marca **Usar la carpeta local GhostPredict_Estudiantes** si aparece. Para esta segunda opción, coloca la carpeta descomprimida junto a la carpeta del repositorio.
2. Comprueba el inventario. El paquete contiene cinco CSV, los mapas JSON y dos archivos Markdown. En **Fuente** puedes revisar los faltantes y tipos de cada variable.
3. Pulsa **Integrar y validar**. Con el paquete v1 deben aparecer 1 530 partidas conservadas, 138 234 estados únicos, 124 373 conservados y 13 861 descartados.
4. Despliega los informes para ver causas y descargar CSV. La vista previa muestra hasta 100 filas. Conserva los datos originales y las exportaciones detalladas fuera del repositorio.
5. Cuando la barra lateral indique **Integrado**, puedes cambiar de sección. Para usar otra entrada vuelve a Datos y pulsa **Cambiar paquete**.

![Calidad de games.csv antes de integrar, con el selector de fuente y los faltantes por variable](figuras/datos-calidad.png)

*Figura 2. Calidad antes de integrar.* En **games.csv**, la fila de agresividad muestra 40 valores faltantes (2,54 %). Puedes cambiar de fuente para revisar las otras tablas.

![Confirmación de integración con 124 373 estados conservados y 13 861 descartados](figuras/datos-integracion.png)

*Figura 3. Resultado de la integración.* El aviso verde confirma que ya puedes abrir Exploración y Entrenamiento. Un estado puede tener varias incidencias, por lo que sumar las causas puede dar un total mayor que el de estados descartados.

## Exploración · Comparar estados

Abre **Particiones por partida y control de fuga** para comprobar qué grupos se separaron. Los gráficos de análisis se calculan con las partidas de entrenamiento.

| Opción | Qué puedes comprobar |
|---|---|
| Clases y grupos | Compara la proporción de pérdidas por mapa y estrategia. Distingue la tasa del número de casos. |
| Variables | Elige un campo numérico para consultar su distribución y compara una categoría con la clase. |
| Correlaciones | Busca variables que cambian juntas. Una correlación no demuestra causalidad. |
| Distancias | Selecciona M02 y compara la distancia a Pinky. El camino transitable rodea paredes que Manhattan ignora. |
| Selección | Consulta la asociación de cada variable con la clase. El entrenamiento vuelve a calcularla dentro de sus particiones. |

![Resumen de entrenamiento y distribución de la variable pierde_vida en Clases y grupos](figuras/exploracion-clases.png)

*Figura 4. Distribución del objetivo.* De los 87 562 estados de entrenamiento, 28 161 tienen etiqueta 1 (32,16 %). Las siguientes gráficas muestran cómo varía esa proporción entre grupos.

![Gráfica de la tasa de pérdida de vida y tabla de recuentos para los cinco mapas](figuras/exploracion-mapa.png)

*Figura 5. Comparación por mapa.* M04 tiene la mayor proporción de pérdidas (39,70 %). La tabla expresa la tasa como fracción y la gráfica como porcentaje.

![Tasas y cantidades de estados por estrategia de movimiento](figuras/exploracion-estrategia.png)

*Figura 6. Estrategias.* Recolector registra un 39,01 % de estados positivos y la estrategia híbrida un 26,83 %. Consulta también la columna de estados para saber cuántas observaciones sustentan cada barra.

![Porcentaje de pérdidas según el número de amenazas a cuatro pasos o menos](figuras/exploracion-amenazas.png)

*Figura 7. Amenazas cercanas.* La proporción sube de 16,26 % sin amenazas a 61,94 % con una. Son frecuencias históricas del grupo. Para estimar el riesgo de una posición concreta usa Predicción.

## Entrenamiento · Ejecutar un experimento

1. Mantén seleccionados los tres clasificadores para la comparación completa. Puedes elegir uno para realizar una ejecución parcial.
2. Abre **Configuraciones y criterio de elección** para consultar los parámetros. Pulsa **Iniciar entrenamiento** y sigue la barra de progreso.
3. Cuando termine, abre **Resultados guardados** y elige la serie. Compara F1, ROC-AUC y umbral. Descarga las métricas, configuraciones, selección y particiones desde los apartados desplegables.

Cada ejecución queda asociada al paquete y la serie. Si necesitas conservar una ejecución anterior de la misma serie, descarga sus registros antes de repetirla. La sección Predicción sigue usando el modelo final de la entrega.

![Los tres clasificadores seleccionados y la serie completa con Random Forest como candidato](figuras/entrenamiento-completa.png)

*Figura 8. Resultados guardados.* Al elegir **completa** se muestra el candidato de validación. En esta ejecución ganó Random Forest con BFS, F1 de 0,7152 y umbral de 0,4116.

## Evaluación · Interpretar y exportar

Puedes entrar sin cargar datos. **Comparación** permite cambiar la métrica y la etapa de validación. El ganador permanece fijo al cambiar el gráfico. **Análisis de errores** permite elegir mapa y estrategia. La matriz presenta la clase real en las filas y la predicción en las columnas.

- Un **falso positivo** es una alerta sin pérdida posterior. Un **falso negativo** es una pérdida que pasó sin alerta.
- La **precisión** indica cuántas alertas acertaron. El **recall** indica cuántas pérdidas se detectaron. **F1** combina ambas medidas.
- En **Prueba interna**, consulta el resultado de las 230 partidas reservadas. Usa **Métricas CSV**, **Errores CSV** o **Informe PDF** para guardar el informe correspondiente. El resultado de prueba se consulta desde archivos ya evaluados.

![Comparación de clasificadores con F1 seleccionado y métricas de Random Forest sobre 229 partidas de validación](figuras/evaluacion-validacion.png)

*Figura 9. Comparación en validación.* El F1 de 71,52 % corresponde a los 18 268 estados de validación. Abre **Análisis de errores** para ver la matriz de confusión o **Prueba interna** para consultar las partidas reservadas.

## Solución de problemas

| Síntoma | Qué hacer |
|---|---|
| Windows no reconoce el ejecutable | Verifica la carpeta actual. El entorno virtual está dentro de Proyecto1 y la instalación portátil de desarrollo está en la raíz del repositorio. |
| No aparece la opción de carpeta local | Usa el ZIP en Datos o revisa que la carpeta descomprimida esté al lado del repositorio y contenga directamente los ocho archivos. |
| Exploración o Entrenamiento pide integrar | Regresa a Datos y pulsa Integrar y validar. Una sesión nueva requiere repetir la carga. |
| No se puede mover una ficha | Selecciona el personaje y pulsa un pasillo. Verifica el cambio en la tabla. |
| Estimar riesgo está desactivado | Corrige el mensaje del editor. Si hay poder activo debe faltar al menos una píldora y todos los fantasmas deben estar vulnerables. |
| El porcentaje no cambia | Revisa las coordenadas y vuelve a estimar. El selector del modelo descarta algunas variables y la pantalla redondea el porcentaje. |
| Error de modelo o de huella | Recupera modelo.joblib y prueba.json de la misma entrega de confianza en entregables/final. Reinstala las versiones de requirements.txt. No edites el informe para forzar la carga. |
