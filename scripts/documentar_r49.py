# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: convierte los documentos de R49 a Word y añade las capturas sintéticas revisadas.
import argparse
from pathlib import Path
import re

from docx import Document
from docx.shared import Cm, Pt


def convertir(origen, destino, imagenes=()):
    documento = Document()
    documento.core_properties.author = "Urkoh00"
    documento.core_properties.last_modified_by = "Urkoh00"
    for seccion in documento.sections:
        seccion.top_margin = seccion.bottom_margin = Cm(1.8)
        seccion.left_margin = seccion.right_margin = Cm(2)
    documento.styles["Normal"].font.name = "Calibri"
    documento.styles["Normal"].font.size = Pt(10)
    lineas = origen.read_text(encoding="utf-8").splitlines()
    codigo = False
    indice = 0
    while indice < len(lineas):
        linea = lineas[indice]
        if linea.startswith("```"):
            codigo = not codigo
        elif linea.startswith("|"):
            filas = []
            while indice < len(lineas) and lineas[indice].startswith("|"):
                if not re.fullmatch(r"[| :\-]+", lineas[indice]):
                    filas.append(
                        [c.strip() for c in lineas[indice].strip("|").split("|")]
                    )
                indice += 1
            tabla = documento.add_table(rows=0, cols=len(filas[0]))
            tabla.style = "Light Shading Accent 1"
            for fila in filas:
                for celda, texto in zip(tabla.add_row().cells, fila):
                    celda.text = texto.replace("`", "")
            continue
        elif linea.startswith("#"):
            nivel = len(linea) - len(linea.lstrip("#"))
            documento.add_heading(linea[nivel:].strip(), min(nivel, 3))
        elif linea:
            parrafo = documento.add_paragraph(linea.replace("**", "").replace("`", ""))
            if codigo:
                for tramo in parrafo.runs:
                    tramo.font.name = "Consolas"
                    tramo.font.size = Pt(9)
        indice += 1
    for imagen, descripcion in imagenes:
        documento.add_page_break()
        documento.add_heading(descripcion, 1)
        documento.add_picture(str(imagen), width=Cm(16.5))
        documento.add_paragraph(
            "Datos sintéticos. Imagen generada por el código de esta propuesta."
        )
    documento.save(destino)


if __name__ == "__main__":
    argumentos = argparse.ArgumentParser()
    argumentos.add_argument("evidencias", type=Path)
    argumentos.add_argument("salida", type=Path)
    opciones = argumentos.parse_args()
    opciones.salida.mkdir(parents=True, exist_ok=True)
    documentos = Path(__file__).resolve().parents[1] / "docs" / "r49"
    convertir(
        documentos / "MANUAL_R49.md",
        opciones.salida / "Manual_R49.docx",
        (
            (
                opciones.evidencias / "ventana_entrega" / "vista_axonométrica.png",
                "Galería, planta y punto de inserción en el suelo",
            ),
            (
                opciones.evidencias / "laminas_entrega" / "puerta_fusion_R49.png",
                "Puerta original conservada y manilla exterior reflejada",
            ),
        ),
    )
    convertir(documentos / "INFORME_R49.md", opciones.salida / "Informe_R49.docx")
