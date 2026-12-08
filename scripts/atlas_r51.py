# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: compara las siete piezas con la base y dibuja sus vistas y miniaturas reales.
import argparse
import importlib
import json
import os
import sys
import types
from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QImage, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QApplication

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ), os.environ["INGECAD_SRC"]]


def paquete(nombre, raiz):
    modulo = types.ModuleType(nombre)
    modulo.__path__ = [str(raiz / "arquitectura_ingecad")]
    sys.modules[nombre] = modulo
    return {
        clave: importlib.import_module(nombre + "." + clave)
        for clave in (
            "muebles_catalogo",
            "muebles_modelo",
            "muebles_vistas",
            "muebles_miniaturas",
        )
    }


def dibujar(pintor, trazos, rectangulo):
    puntos = [p for trazo in trazos for p in trazo["points"]]
    x0 = min(p[0] for p in puntos)
    x1 = max(p[0] for p in puntos)
    y0 = min(p[1] for p in puntos)
    y1 = max(p[1] for p in puntos)
    escala = min(
        (rectangulo.width() - 24) / max(x1 - x0, 1e-9),
        (rectangulo.height() - 24) / max(y1 - y0, 1e-9),
    )

    def pantalla(punto):
        return QPointF(
            rectangulo.center().x() + (punto[0] - (x0 + x1) / 2) * escala,
            rectangulo.center().y() - (punto[1] - (y0 + y1) / 2) * escala,
        )

    for trazo in trazos:
        camino = QPainterPath(pantalla(trazo["points"][0]))
        for punto in trazo["points"][1:]:
            camino.lineTo(pantalla(punto))
        if trazo["closed"]:
            camino.closeSubpath()
        for hueco in trazo.get("holes", ()):
            camino.moveTo(pantalla(hueco[0]))
            for punto in hueco[1:]:
                camino.lineTo(pantalla(punto))
            camino.closeSubpath()
        pintor.setPen(
            Qt.NoPen if trazo.get("sin_borde") else QPen(QColor("#344747"), 1.1)
        )
        pintor.setBrush(QColor("#e1e9e5") if trazo["closed"] else Qt.NoBrush)
        pintor.drawPath(camino)


def main():
    argumentos = argparse.ArgumentParser(description=__doc__)
    argumentos.add_argument("--base", type=Path, required=True)
    argumentos.add_argument("--salida", type=Path, required=True)
    opciones = argumentos.parse_args()
    app = QApplication.instance() or QApplication([])
    base = paquete("atlas_r51_base", opciones.base)
    actual = paquete("atlas_r51_actual", RAIZ)
    tipos = importlib.import_module("atlas_r51_actual.muebles_detalle3d").TIPOS
    orden = (
        "ducha",
        "panel_ducha",
        "mampara",
        "split",
        "cuadro_electrico",
        "contadores",
        "electrodomestico",
    )
    assert set(orden) == tipos
    opciones.salida.mkdir(parents=True, exist_ok=True)
    imagen = QImage(1560, 1700, QImage.Format_ARGB32)
    imagen.fill(QColor("white"))
    pintor = QPainter(imagen)
    pintor.setRenderHint(QPainter.Antialiasing)
    pintor.setPen(QColor("#243d3c"))
    pintor.setFont(QFont("Sans", 17))
    pintor.drawText(24, 32, "R51 · segunda pasada de siete piezas · base v1.48.51-dev")
    pintor.setFont(QFont("Sans", 10))
    pintor.drawText(
        24,
        57,
        "Las vistas proceden del mismo sólido. Aspa roja: inserción en el suelo. Sin curvas añadidas.",
    )
    titulos = (
        "Base · isométrica",
        "R51 · isométrica",
        "Planta",
        "Alzado",
        "Sección",
        "Miniatura real",
    )
    for columna, titulo in enumerate(titulos):
        pintor.drawText(QRectF(columna * 260, 74, 260, 24), Qt.AlignCenter, titulo)
    inventario = []
    for fila, tipo in enumerate(orden):
        datos = actual["muebles_catalogo"].definicion(tipo)
        y = 110 + fila * 225
        pintor.setPen(QColor("#243d3c"))
        pintor.setFont(QFont("Sans", 10, QFont.Bold))
        pintor.drawText(18, y + 15, datos["name"])
        for columna, vista in enumerate(
            ("Axonométrica", "Axonométrica", "Planta", "Alzado", "Sección")
        ):
            fuente = base if columna == 0 else actual
            trazos = fuente["muebles_vistas"].proyectar(datos, vista)
            dibujar(pintor, trazos, QRectF(columna * 260 + 10, y + 30, 240, 158))
        miniatura = actual["muebles_miniaturas"].icono(datos, 160).pixmap(160, 160)
        pintor.drawPixmap(1350, y + 30, miniatura)
        caras, volumen, _ = actual["muebles_modelo"].solido(
            {**datos, "position": (0, 0)}
        )
        vertices = sum(
            len(t["points"]) for t in actual["muebles_catalogo"].simbolo(datos)
        )
        inventario.append(
            {
                "tipo": tipo,
                "caras_base": 6,
                "caras_r51": len(caras),
                "vertices_simbolo": vertices,
                "volumen_m3": volumen,
                "anclaje": datos["punto_insercion"],
                "base": datos["base"],
            }
        )
        pintor.setPen(QColor("#526361"))
        pintor.setFont(QFont("Sans", 9))
        pintor.drawText(
            18,
            y + 211,
            f"{vertices}/80 vértices en planta · {len(caras)} caras · {volumen:.6f} m³",
        )
    pintor.end()
    assert imagen.save(str(opciones.salida / "ATLAS_R51_ANTES_DESPUES.png"))
    (opciones.salida / "INVENTARIO_SIETE.json").write_text(
        json.dumps(inventario, ensure_ascii=False, indent=2) + "\n"
    )
    print(
        json.dumps(
            {
                "piezas": len(inventario),
                "vertices_maximos": max(p["vertices_simbolo"] for p in inventario),
            }
        )
    )
    app.quit()


if __name__ == "__main__":
    main()
