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

Las pruebas usan un ZIP de ejemplo para comprobar la conservación del original, los conteos de auditoría, el rechazo de una fuente ausente y el inicio de la interfaz. Queda pendiente validar el paquete oficial contra su diccionario antes de integrar o limpiar las fuentes.
