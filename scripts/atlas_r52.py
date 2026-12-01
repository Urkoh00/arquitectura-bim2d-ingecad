# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: láminas de todas las piezas R52 desde sus vistas físicas y miniaturas con inserción.
import json
import os
import sys
from pathlib import Path

from PySide6.QtCore import QRectF
from PySide6.QtGui import QColor, QFont, QImage, QPainter
from PySide6.QtWidgets import QApplication

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ), os.environ["INGECAD_SRC"]]
from atlas_r51 import dibujar, paquete


def main():
    app = QApplication.instance() or QApplication([])
    modulos = paquete("atlas_r52", RAIZ)
    import importlib

    accesibles = importlib.import_module("atlas_r52.muebles_r52_tipos").TIPOS
    juveniles = importlib.import_module("atlas_r52.muebles_juveniles").TIPOS
    catalogo = modulos["muebles_catalogo"]
    familias = {}
    inventario = []
    for tipo in catalogo.tipos():
        datos = catalogo.definicion(tipo)
        if tipo not in accesibles | juveniles or datos["solo_2d"]:
            continue
        familias.setdefault(datos["family"], []).append(tipo)
        geometria = catalogo.geometria(datos)
        caras, volumen, _ = modulos["muebles_modelo"].solido(
            {**datos, "position": (0, 0)}
        )
        inventario.append(
            {
                "tipo": tipo,
                "familia": datos["family"],
                "ifc_class": datos["ifc_class"],
                "predefined_type": datos["ifc_predefined_type"],
                "caras": len(caras),
                "vertices_planta": sum(len(t["points"]) for t in geometria["planta"]),
                "volumen_m3": volumen,
            }
        )
    salida = Path(sys.argv[1])
    salida.mkdir(parents=True, exist_ok=True)
    for indice, (familia, tipos) in enumerate(familias.items(), 1):
        imagen = QImage(1500, 70 + 170 * len(tipos), QImage.Format_ARGB32)
        imagen.fill(QColor("white"))
        pintor = QPainter(imagen)
        pintor.setRenderHint(QPainter.Antialiasing)
        pintor.setPen(QColor("#243d3c"))
        pintor.setFont(QFont("Sans", 14))
        pintor.drawText(15, 25, "R52 · " + familia)
        vistas = ("Planta", "Alzado", "Lateral", "Sección", "Axonométrica")
        for columna, vista in enumerate(vistas):
            pintor.drawText(265 + 245 * columna, 52, vista)
        for fila, tipo in enumerate(tipos):
            datos = catalogo.definicion(tipo)
            y = 70 + 170 * fila
            pintor.setFont(QFont("Sans", 9))
            pintor.setPen(QColor("#243d3c"))
            pintor.drawText(QRectF(10, y + 20, 200, 120), 4096, datos["name"])
            for columna, vista in enumerate(vistas):
                trazos = modulos["muebles_vistas"].proyectar(datos, vista)
                dibujar(pintor, trazos, QRectF(220 + 245 * columna, y, 235, 155))
        pintor.end()
        assert imagen.save(str(salida / f"{indice:02d}_vistas.png"))
    (salida / "INVENTARIO.json").write_text(
        json.dumps(inventario, ensure_ascii=False, indent=2) + "\n"
    )
    print(
        json.dumps(
            {
                "piezas": len(inventario),
                "familias": len(familias),
                "qt": app.platformName(),
            }
        )
    )


if __name__ == "__main__":
    main()
