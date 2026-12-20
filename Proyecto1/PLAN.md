# GhostPredict | Plan de implementación y verificación

Cada fase identifica qué cambia, cómo se comprueba y qué evidencia queda. Una prueba con datos de ejemplo solo valida código. El cumplimiento se verifica con el paquete oficial y la rúbrica. Se revisaron las páginas 4 a 14. Queda cotejar cualquier instrucción adicional de las páginas 1 a 3.

## 1. Preparación y carga · días 1–3
- [x] Crear Proyecto1, control de versiones local y dependencias directas fijadas.
- [x] Verificar ZIP, LEEME.md, DICCIONARIO.md y sección B. Conservar originales por SHA-256. Validar CSV UTF-8, JSON, encabezados, claves y estructura de mapas.
- [x] Comparar inventario con 1 530 partidas, 138 234 estados lógicos y cinco mapas de 15 columnas por 13 filas. Investigar diferencias sin forzar los conteos.

## 2. Integración y limpieza · días 1–6
- [x] En carga.py, limpieza.py e integracion.py revisar games y game_metadata por partida_id, pacman_states por partida_id y turno, ghost_states también por fantasma, game_events por partida_id y evento_id, mapas por mapa_id.
- [x] Normalizar identidades según diccionario, resolver duplicados antes de unir, detener la carga ante conflictos y verificar referencias en ambos sentidos. Convertir cuatro fantasmas en columnas. Agregar eventos conocidos al observar t según su semántica temporal. Prohibir productos cartesianos.
- [x] Auditar nulos, tipos mixtos, categorías, imposibles, extremos válidos, discrepancias y coordenadas transitables. Respetar -1 especial en dist_comida y dist_pildora. Nunca imputar claves, inventar etiquetas ni modificar pierde_vida.
- [x] Generar informe por fuente y variable antes/después, reglas justificadas, estados conservados, descartados y sin correspondencia. Conservar claves para trazabilidad.

**Verificación v1.0.** Se conservaron 124 373 estados de 1 530 partidas. Se excluyeron 13 861 estados por posiciones inválidas o ausentes. El README detalla las reglas, los resultados y cómo reproducir los seis CSV locales.

## 3. Exploración, particiones y características · días 4–6
- [x] Fijar semilla y separar partidas completas 70/15/15. Registrar cantidades reales e intersecciones vacías. Reservar prueba interna hasta el cierre del modelo.
- [x] En Exploración calcular vistas dinámicas sobre entrenamiento. Mostrar dimensiones, tipos, faltantes y duplicados por fuente, distribución del objetivo por mapa y estrategia de movimiento, histogramas y descriptivos numéricos, matriz de correlaciones, categorías y comparaciones por clase. Interpretar patrones, redundancias y sesgos.
- [x] Registrar qué variables se conservan, transforman o descartan y por qué. Excluir semillas e identificadores. Analizar la asociación con ANOVA, estadísticas y criterio del dominio. Exigir entradas reproducibles desde la interfaz sin conocer acciones futuras.
- [x] Documentar el tratamiento de recursos ausentes y grupos de fantasmas vacíos. Verificar coordenadas desde (0,0) arriba a la izquierda, x columna, y fila, movimiento ortogonal sin túneles, # pared y punto transitable.
- [x] Justificar lista de variables disponibles en t. Excluir identificadores como predictores, resultados finales, eventos futuros y derivados de la etiqueta. Separar el análisis descriptivo del ajuste de selección.
- [x] En distancias.py comparar experimentalmente Manhattan y BFS sobre celdas transitables. Crear y justificar al menos tres características nuevas y probar la transformación con una fila sin etiqueta.

**Verificación v1.0.** Se asignaron 1 071, 229 y 230 partidas sin intersecciones. Solo se exploraron los 87 562 estados de entrenamiento. Se compararon los cuatro fantasmas en cada uno de los cinco mapas. Una prueba con datos de ejemplo comprueba que modificar las etiquetas y posiciones reservadas para validación y prueba deja intacto el análisis de entrenamiento. Los hallazgos se documentan en README.md.

## 4. Entrenamiento y ajuste · días 7–9
- [x] 4.1 · Preprocesamiento. Reutilizar las particiones de la fase 3, construir tres folds por partida y ajustar imputación, codificación, escalado y selección dentro de cada fold.
- [x] 4.2 · Experimentos. Comparar la referencia mayoritaria y los tres clasificadores, con limpieza básica y ampliada, con y sin selección y con dos variantes de geometría. Probar tres configuraciones de cada clasificador en cada variante de la etapa 4.
- [x] 4.3 · Interfaz y documentación. Seleccionar clasificadores, consultar configuraciones, iniciar entrenamiento, mostrar progreso y descargar registros de validación.
- [x] 4.4 · Preparar el candidato con sus transformaciones, los CSV de entrenamiento, el PDF de validación y el manifiesto de reproducción. Contrastar el modelo guardado y repetir el experimento sin evaluar la prueba interna.

Se verificaron las 1 071 partidas de los folds y se reprodujo el F1 de validación al recargar el candidato. La prueba interna se reservó hasta congelar el candidato.

## 5. Evaluación y persistencia · días 10–12
- [x] 5.1 · Mostrar en Evaluación las cinco métricas de validación, el mejor candidato, las gráficas y la tabla comparativa de los clasificadores y la referencia.
- [x] 5.2 · Presentar matriz de confusión y distribución de clases de validación. Interpretar falsos positivos y negativos, errores por mapa o estrategia y limitaciones.
- [x] 5.3 · Congelar modelo, transformaciones, orden, metadatos y umbral. Comparar probabilidades antes y después de recargar. Evaluar una sola solución en prueba interna y exportar CSV y PDF. La evaluación privada se ejecuta durante la calificación sin reajuste.

**Prueba interna.** Random Forest con BFS obtuvo F1 de 0,7008 y ROC-AUC de 0,8748 en 18 543 estados de 230 partidas independientes. La vista de evaluación consulta los resultados guardados.

## 6. Interfaz local · días 10–12
- [x] 6.1 · Seleccionar y visualizar los cinco laberintos oficiales con coordenadas, personajes y recursos iniciales en Predicción.
- [x] 6.2.1 · Colocar personajes por clic en pasillos, permitir fantasmas juntos y conservar las posiciones de cada mapa durante la sesión.
- [x] 6.2.2 · Editar direcciones, vulnerabilidad, recursos y demás campos del modelo. Validar rangos y coherencia, explicar errores y permitir restablecer el estado.
- [x] 6.3 · Reutilizar caracteristicas de distancias.py para inferencia. Mostrar modelo, clase, probabilidad positiva, umbral y advertencia de incertidumbre.
- [x] 6.4 · Revisar la presentación y navegación de Datos, Exploración, Entrenamiento, Evaluación y Predicción. Sin simulación ni juego.

## 7. Pruebas y entrega · días 13–14
- [x] 7.1 · Probar carga, validación, controles de fuga, persistencia e inferencia en CPU local. Reproducir desde instalación limpia. Sin API de IA, servicios de pago, modelos preentrenados ni predicciones por reglas. [Resultados y comandos](README.md#fase-71--pruebas-de-entrega).
- [x] 7.2.1 · Reunir decisiones, experimentos y reportes en el [manual técnico](docs/MANUAL_TECNICO.md). Vincular las evidencias de los [diez criterios](docs/RUBRICA.md).
- [x] 7.2.2 · Documentar instalación, flujo de las cinco vistas, ejemplos de predicción y errores frecuentes en el [manual de usuario](docs/MANUAL_USUARIO.md) y actualizar el README.
- [x] 7.2.3 · Incorporar y revisar nueve capturas reales de las cinco vistas en el [manual de usuario](docs/MANUAL_USUARIO.md).
- [ ] 7.3 · Verificar repositorio privado (nombre propuesto OLC2_EV26_ML_<carnet>), acceso del auxiliar, Release v1.0.0 con artefactos y enlace por UEDI antes del cierre oficial. No publicar datos privados. Trabajo individual con historial Git.

## Control de rúbrica

| Criterio | Puntos | Fases |
|---|---:|---|
| Integración | 4 | 1–2 |
| Limpieza y validación | 6 | 2 |
| EDA | 4 | 3 |
| Selección | 4 | 3–4 |
| Ingeniería | 5 | 3, 6 |
| Entrenamiento | 5 | 4 |
| Evaluación e hiperparámetros | 6 | 4–5 |
| Generalización y fuga | 4 | 3–5 |
| Interfaz | 4 | 6 |
| Persistencia y documentación | 3 | 5–7 |
| **Total posible** | **45** | |
