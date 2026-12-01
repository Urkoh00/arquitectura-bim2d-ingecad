# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: genera el manual Word de R52 desde su texto y las figuras propias de comprobación.
import argparse
import struct
from pathlib import Path

from docx import Document
from docx.shared import Cm, Pt

RAIZ = Path(__file__).resolve().parents[1]


def agregar_figura(documento, ruta, titulo):
    if not ruta.is_file():
        raise ValueError("Falta la figura propia: " + str(ruta))
    with ruta.open("rb") as archivo:
        cabecera = archivo.read(24)
    if cabecera[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("La figura no es un PNG")
    ancho, alto = struct.unpack(">II", cabecera[16:24])
    ancho_cm = min(17, 22 * ancho / alto)
    documento.add_heading(titulo, level=1)
    documento.add_picture(str(ruta), width=Cm(ancho_cm))
    documento.add_paragraph("Figura propia, obtenida de la misma geometría del plugin.")


def main():
    argumentos = argparse.ArgumentParser(description=__doc__)
    argumentos.add_argument("--salida", required=True, type=Path)
    argumentos.add_argument("--evidencias", required=True, type=Path)
    opciones = argumentos.parse_args()
    documento = Document()
    seccion = documento.sections[0]
    seccion.top_margin = Cm(1.7)
    seccion.bottom_margin = Cm(1.7)
    seccion.left_margin = Cm(1.8)
    seccion.right_margin = Cm(1.8)
    documento.styles["Normal"].font.name = "Arial"
    documento.styles["Normal"].font.size = Pt(10)
    en_codigo = False
    for linea in (RAIZ / "docs/r52/MANUAL_R52.md").read_text().splitlines():
        if linea.startswith("```"):
            en_codigo = not en_codigo
        elif linea.startswith("# "):
            documento.add_heading(linea[2:], level=0)
        elif linea.startswith("## "):
            documento.add_heading(linea[3:], level=1)
        elif linea:
            texto = linea.replace("**", "").replace("`", "")
            parrafo = documento.add_paragraph(
                texto[2:] if texto.startswith("- ") else texto
            )
            if en_codigo:
                for fragmento in parrafo.runs:
                    fragmento.font.name = "Consolas"
                    fragmento.font.size = Pt(9)
    documento.add_page_break()
    agregar_figura(
        documento,
        opciones.evidencias / "ventana_bano_final/aseo_completo_ingecad.png",
        "Aseo sintético: inserción en Planos 2D",
    )
    documento.add_page_break()
    agregar_figura(
        documento,
        opciones.evidencias / "ventana_ingetrazo_bano/conjunto_3d.png",
        "Aparatos del aseo en IngeTrazo 0.6.4.2",
    )
    for indice, ruta in enumerate(
        sorted((opciones.evidencias / "atlas_final").glob("*_vistas.png")), 1
    ):
        documento.add_page_break()
        agregar_figura(documento, ruta, "Lámina de vistas " + str(indice))
    opciones.salida.parent.mkdir(parents=True, exist_ok=True)
    documento.save(opciones.salida)
    releido = Document(opciones.salida)
    assert len(releido.inline_shapes) == 9
    assert any("gerontológica" in parrafo.text for parrafo in releido.paragraphs)
    print(str(opciones.salida))


if __name__ == "__main__":
    main()
