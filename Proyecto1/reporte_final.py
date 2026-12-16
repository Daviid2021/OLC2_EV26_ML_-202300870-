"""Exportaciones derivadas únicamente del resultado ya registrado."""
import pandas as pd
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from errores_validacion import resumir


def exportar(informe, destino):
    m = informe["metricas"]
    resumen = {k: informe[k] for k in ("modelo", "etapa", "semilla", "partidas", "estados", "modelo_sha256")}
    pd.DataFrame([{**resumen, **m, "negativos": m["tn"]+m["fp"], "positivos": m["tp"]+m["fn"]}]).to_csv(
        destino / "prueba.csv", index=False, encoding="utf-8-sig", lineterminator="\n")
    grupos = pd.DataFrame(informe["grupos"])
    grupos.to_csv(destino / "errores_prueba.csv", index=False, encoding="utf-8-sig", lineterminator="\n")
    pdf = canvas.Canvas(str(destino / "prueba.pdf"), pagesize=A4, invariant=1)
    pdf.setTitle("GhostPredict | Prueba interna")
    pdf.setAuthor("GhostPredict")
    azul, verde, tinta = "#173461", "#006A61", "#22364A"

    def texto(x, y, valor, tam=10, color=tinta, negrita=False, derecha=False):
        pdf.setFont("Helvetica-Bold" if negrita else "Helvetica", tam)
        pdf.setFillColor(HexColor(color))
        escribir = pdf.drawRightString if derecha else pdf.drawString
        escribir(x, y, str(valor))

    def franja(y, alto, color):
        pdf.setFillColor(HexColor(color))
        pdf.rect(35, y, 525, alto, fill=True, stroke=False)

    texto(35, 802, "GHOSTPREDICT    /    FASE 5.3", 10, verde, True)
    texto(560, 802, "EVALUACIÓN FINAL   |   PRUEBA INTERNA", 9, azul, True, True)
    texto(35, 760, "Riesgo de perder una vida", 25, azul, True)
    texto(36, 735, f"{informe['modelo']}  /  {informe['etapa']}     ·     {informe['partidas']} partidas     ·     "
          f"{informe['estados']} estados     ·     Umbral fijo {m['umbral']:.6f}")
    franja(657, 58, "#E4F3F0")
    for i, (k, etiqueta) in enumerate([("accuracy", "Exactitud"), ("precision", "Precisión"),
                                        ("recall", "Recall"), ("f1", "F1"), ("roc_auc", "ROC-AUC")]):
        texto(48+i*104, 694, etiqueta, 10, verde, True)
        texto(48+i*104, 671, f"{m[k]:.4f}", 15, azul, True)
    texto(35, 627, "Matriz de confusión", 15, azul, True)
    texto(35, 606, "La clase positiva indica al menos una pérdida en las diez transiciones siguientes.")
    franja(572, 21, azul)
    for x, titulo in [(43, "Resultado real"), (210, "Sin alerta"), (335, "Con alerta"), (480, "Total")]:
        texto(x, 579, titulo, 9, "#FFFFFF", True)
    for i, (nombre, sin, con) in enumerate([("Sin pérdida", m["tn"], m["fp"]), ("Con pérdida", m["fn"], m["tp"])]):
        y = 556 - 21*i
        franja(y-6, 21, "#EDF3F9" if i == 0 else "#F5F8FB")
        for x, valor in [(43, nombre), (210, sin), (335, con), (480, sin+con)]:
            texto(x, y, valor)
    texto(35, 503, f"Se emitieron {m['fp']} falsas alertas y se omitieron {m['fn']} estados positivos.", 11, tinta, True)

    for y, campo, titulo in [(469, "mapa_id", "Mapa"), (305, "estrategia", "Estrategia")]:
        franja(y-6, 22, azul)
        texto(42, y, titulo, 9, "#FFFFFF", True)
        for i, nombre in enumerate(["Partidas", "Estados", "FP", "FN", "Tasa FP", "Tasa FN"]):
            texto(190+72*i, y, nombre, 9, "#FFFFFF", True, True)
        for j, (nombre, fila) in enumerate(resumir(grupos, campo).iterrows()):
            pos = y-22*(j+1)
            if j % 2 == 0:
                franja(pos-6, 22, "#EDF3F9")
            texto(42, pos, nombre)
            valores = [int(fila[k]) for k in ("partidas", "estados", "fp", "fn")]
            valores += [f"{v:.2%}" if pd.notna(v) else "N/D" for v in (fila.tasa_fp, fila.tasa_fn)]
            for i, valor in enumerate(valores):
                texto(190+72*i, pos, valor, derecha=True)

    texto(35, 175, "Cómo interpretar las tasas", 13, azul, True)
    texto(35, 154, "FP divide las falsas alertas entre los estados negativos. FN divide las omisiones entre los positivos.", 9.5)
    texto(35, 136, "Las ventanas se solapan. Varios estados pueden anticipar la misma pérdida de vida.", 9.5)
    texto(35, 118, "El modelo y el umbral se fijaron en validación. La evaluación privada corresponde a la calificación.", 9.5)
    franja(91, 1, "#C7D5E4")
    texto(35, 70, "Modelo congelado · SHA-256", 9, verde, True)
    texto(35, 52, informe["modelo_sha256"], 8)
    texto(558, 52, "1 / 1", 9, azul, True, True)
    pdf.save()
