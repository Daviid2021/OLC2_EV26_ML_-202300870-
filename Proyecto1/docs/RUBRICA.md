# GhostPredict · Revisión de los 45 puntos

[Manual técnico](MANUAL_TECNICO.md) · [Manual de usuario](MANUAL_USUARIO.md) · [Plan](../PLAN.md)

Los puntos corresponden al máximo del enunciado. La calificación depende de la demostración y la defensa técnica. La columna de comprobación indica qué revisar durante la presentación.

| Criterio | Máximo | Evidencia y comprobación |
|---|---:|---|
| Integración de fuentes | 4 | Carga y estructura (1), claves y cardinalidades (2), trazabilidad (1). Contrastar el [inventario](evidencia/fuentes_limpias.csv) y los [cinco cruces](evidencia/referencias.csv). Explicar por qué 552 936 filas de fantasmas dan 138 234 grupos. |
| Limpieza y validación | 6 | Detección (2), tratamiento (3), antes y después (1). Seguir las correcciones de vidas y píldoras en [variables](evidencia/variables_limpias.csv) y los [nulos restantes](evidencia/faltantes_integrados.csv). Revisar [pruebas de integración](../test_integracion.py). |
| EDA | 4 | Estadísticas y calidad (1), gráficos (2), interpretación (1). En [Exploración](../vista_exploracion.py) comparar mapas, histogramas y correlaciones. Explicar el tamaño de los grupos de [amenazas](evidencia/amenazas_a_4.csv). |
| Selección de características | 4 | Criterio cuantitativo (2), comparación y justificación (2). Mostrar [ANOVA](../entregables/entrenamiento/seleccion.csv) y comparar las etapas 2 y 3 en [validación](../entregables/entrenamiento/validacion.csv). |
| Ingeniería de características | 5 | Manhattan y BFS (2), tres o más características nuevas (2), consistencia (1). Comparar [Pinky en M02](evidencia/distancias_por_mapa.csv). Localizar los dos mínimos, las amenazas y las salidas en [distancias.py](../distancias.py). |
| Entrenamiento | 5 | Tres modelos (3), configuración y reproducibilidad (2). Contrastar [configuraciones](../entregables/entrenamiento/configuraciones.csv), [pliegues](../entregables/entrenamiento/folds.csv) y [verificación](../entregables/entrenamiento/verificacion.json). |
| Evaluación e hiperparámetros | 6 | Métricas y matriz (2), ajuste y validación cruzada (2), cuatro etapas y análisis (2). Abrir [validación](../entregables/entrenamiento/validacion.pdf) y [prueba interna](../entregables/final/prueba.pdf). Explicar las omisiones de M05 con [errores por grupo](../entregables/final/errores_prueba.csv). |
| Generalización y fuga | 4 | Partidas separadas (1), transformaciones por pliegue (1), exclusión del futuro (1), prueba privada sin reajuste (1). Mostrar [particiones](evidencia/resumen.csv), [pruebas del pipeline](../test_preprocesamiento.py) y [controles de entrega](../test_entrega.py). El último punto lo comprueba el auxiliar con datos privados. |
| Interfaz gráfica | 4 | Datos y entrenamiento (1), evaluación (1), laberinto y predicción válida (2). Recorrer las cinco vistas y contrastar los dos escenarios de M01 del [manual de usuario](MANUAL_USUARIO.md). Las [pruebas de navegación](../test_prediccion.py) complementan la demostración visual. |
| Persistencia y documentación | 3 | Modelo reutilizable (1), manuales y README (1), exportación y entrega reproducible (1). Abrir [modelo](../entregables/final/modelo.joblib), [registro](../entregables/final/prueba.json) y [guía de instalación](../README.md). Comprobar las descargas sin reentrenar. |
| **Total posible** | **45** | **Diez criterios** |

## Alcance de la revisión

Los CSV de [evidencia](evidencia/) son resúmenes del paquete v1. Los de limpieza describen las fuentes de desarrollo. Los de EDA describen entrenamiento, excepto el resumen del reparto. Para regenerarlos con los originales locales se ejecutan `integracion.py` y `exploracion.py`. Las salidas quedan en datos/fase2 y datos/fase3 bajo la huella del paquete. No publicar los archivos originales ni las tablas individuales de estados.

El [manual de usuario](MANUAL_USUARIO.md) incluye nueve capturas de las cinco vistas. Las figuras 1 y 9 muestran el editor de M01 y la comparación de validación, respectivamente.

### Comprobaciones pendientes

- [ ] Para ampliar la evidencia visual, capturar Exploración → Distancias, Evaluación → Análisis de errores con la matriz y Predicción después de pulsar Estimar riesgo.
- [ ] Verificar en GitHub el repositorio privado, el acceso del auxiliar y el Release v1.0.0. Comprobar los enlaces de descarga y entregar por UEDI dentro del plazo oficial.
- [ ] Demostrar la aplicación y conservar el modelo sin ajustes ante el conjunto privado del auxiliar.
