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
