"""Entrega reproducible de entrenamiento, sin incluir observaciones originales."""
import json
from hashlib import sha256
from shutil import copyfile

import pandas as pd
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from carga import CARPETA_LOCAL, empaquetar
from entrenamiento import RUTA
from verificar_entrenamiento import ENTREGA as DESTINO


def informe_pdf(destino, reporte, tabla):
    pdf = canvas.Canvas(str(destino), pagesize=A4, invariant=1)
    pdf.setTitle("GhostPredict | Resultados de validación")
    pdf.setAuthor("GhostPredict")
    azul, tinta, verde = "#173461", "#22364A", "#006A61"

    def texto(x, y, valor, tam=10, color=tinta, negrita=False, derecha=False):
        pdf.setFillColor(HexColor(color))
        pdf.setFont("Helvetica-Bold" if negrita else "Helvetica", tam)
        escribir = pdf.drawRightString if derecha else pdf.drawString
        escribir(x, y, str(valor))

    def franja(y, alto, color):
        pdf.setFillColor(HexColor(color))
        pdf.rect(35, y, 525, alto, fill=True, stroke=False)

    texto(36, 798, "GHOSTPREDICT    /    FASE 4.4", 10, verde, True)
    texto(559, 798, "VALIDACIÓN   |   CLASE POSITIVA", 9, azul, True, True)
    texto(35, 757, "Resultados de entrenamiento", 26, azul, True)
    texto(36, 733, f"{reporte['partidas_entrenamiento']} partidas de entrenamiento   /   "
          f"{reporte['partidas_validacion']} de validación   /   {reporte['estados_validacion']} estados de validación")
    franja(650, 64, "#E4F3F0")
    texto(46, 693, f"Candidato elegido    {reporte['modelo']}   /   {reporte['etapa']}", 12, verde, True)
    m = reporte["validacion"]
    for i, (campo, etiqueta) in enumerate([("f1", "F1"), ("roc_auc", "ROC-AUC"), ("umbral", "Umbral")]):
        texto(46+173*i, 665, f"{etiqueta}   {m[campo]:.4f}", 13, azul, True)
    texto(36, 625, "Comparación por etapa y clasificador", 14, azul, True)
    campos = ["accuracy", "precision", "recall", "f1", "roc_auc"]
    franja(592, 22, azul)
    texto(42, 599, "Etapa", 9, "#FFFFFF", True)
    texto(116, 599, "Clasificador", 9, "#FFFFFF", True)
    for i, nombre in enumerate(["Exactitud", "Precisión", "Recall", "F1", "ROC-AUC"]):
        texto(294+64*i, 599, nombre, 8.5, "#FFFFFF", True, True)
    for j, fila in enumerate(tabla.itertuples()):
        y = 576-20*j
        ganador = (fila.etapa, fila.modelo) == (reporte["etapa"], reporte["modelo"])
        franja(y-5, 20, "#D5EFE9" if ganador else ("#F0F4F9" if j % 2 == 0 else "#FFFFFF"))
        texto(42, y, fila.etapa, 9, tinta, ganador)
        texto(116, y, fila.modelo, 9, tinta, ganador)
        for i, campo in enumerate(campos):
            texto(294+64*i, y, f"{getattr(fila, campo):.4f}", 9, tinta, ganador, True)
    texto(36, 245, "Decisiones y límites", 14, azul, True)
    lineas = [
        f"Semilla {reporte['semilla']}. Tres folds con partidas completas. Se eligió la configuración con mayor ROC-AUC media.",
        "Para cada candidato se eligió el umbral que maximiza F1 en validación. La referencia usa 0,5.",
        "La selección ANOVA se ajustó dentro de los folds. Las dos variantes de la etapa 4 usan los mismos grupos.",
        f"De {m['tp']+m['fn']} estados positivos, el candidato identificó {m['tp']} y omitió {m['fn']}. Hubo {m['fp']} falsas alertas.",
        "Las métricas corresponden al conjunto usado para elegir el candidato. Pueden ser optimistas.",
        "La prueba interna sigue reservada. La comparación no mide el rendimiento en partidas privadas.",
    ]
    for i, linea in enumerate(lineas):
        texto(36, 222-17*i, linea, 9.5)
    franja(88, 1, "#C7D5E4")
    texto(36, 69, "Paquete de desarrollo · SHA-256", 9, verde, True)
    texto(36, 52, reporte["paquete_sha256"], 8)
    texto(558, 52, "1 / 1", 9, azul, True, True)
    pdf.save()


def preparar():
    huella = sha256(empaquetar(CARPETA_LOCAL)).hexdigest()
    origen = RUTA / huella / "completa"
    reporte = json.loads((origen / "verificacion.json").read_text(encoding="utf-8"))
    if not reporte["repeticion_completa"] or reporte["paquete_sha256"] != huella:
        raise ValueError("Ejecuta verificar_entrenamiento.py --repetir antes de preparar la entrega.")
    permitidos = {"candidato.joblib", "validacion.csv", "folds.csv", "configuraciones.csv", "seleccion.csv"}
    if set(reporte["sha256"]) != permitidos:
        raise ValueError("Registro de archivos de entrega inesperado.")
    for nombre, esperado in reporte["sha256"].items():
        if sha256((origen/nombre).read_bytes()).hexdigest() != esperado:
            raise ValueError(f"El archivo {nombre} cambió desde la verificación.")
    DESTINO.mkdir(exist_ok=True, parents=True)
    for nombre in reporte["sha256"]:
        copyfile(origen / nombre, DESTINO / nombre)
    copyfile(origen / "verificacion.json", DESTINO / "verificacion.json")
    informe_pdf(DESTINO / "validacion.pdf", reporte, pd.read_csv(origen / "validacion.csv"))
    print("Entrega preparada en", DESTINO)


if __name__ == "__main__":
    preparar()
