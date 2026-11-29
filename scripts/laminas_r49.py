# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: láminas del catálogo y de la puerta fusionada obtenidas del dibujo real del plugin.
import json
import os
from pathlib import Path
import sys

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ), os.environ["INGECAD_SRC"]]
from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QFont, QImage, QPainter, QColor
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QApplication
from tests.aceptacion_planos2d import cargar_perfil, modulo

app = QApplication.instance() or QApplication([])
cargar_perfil()
salida = Path(sys.argv[1])
salida.mkdir(parents=True, exist_ok=True)
catalogo = modulo("muebles_catalogo")
columnas = 7
filas = (len(catalogo.tipos()) + columnas - 1) // columnas
imagen = QImage(columnas * 180, filas * 190 + 100, QImage.Format_ARGB32)
imagen.fill(QColor("#ffffff"))
pintor = QPainter(imagen)
pintor.setPen(QColor("#253b3b"))
pintor.setFont(QFont("Sans", 18))
pintor.drawText(20, 32, "Biblioteca paramétrica · 91 piezas · propuesta R49")
pintor.setFont(QFont("Sans", 10))
pintor.drawText(
    20,
    58,
    "Diseños genéricos. Aspa roja: punto de inserción en la miniatura; no se dibuja en el plano.",
)
inventario = []
for indice, tipo in enumerate(catalogo.tipos()):
    datos = catalogo.definicion(tipo)
    x, y = (indice % columnas) * 180, (indice // columnas) * 190 + 80
    miniatura = modulo("muebles_miniaturas").icono(datos, 130).pixmap(130, 130)
    pintor.drawPixmap(x + 25, y, miniatura)
    pintor.setFont(QFont("Sans", 9))
    pintor.drawText(
        QRectF(x + 5, y + 130, 170, 28), Qt.AlignCenter | Qt.TextWordWrap, datos["name"]
    )
    pintor.setFont(QFont("Sans", 8))
    pintor.drawText(
        QRectF(x + 5, y + 158, 170, 20),
        Qt.AlignCenter,
        f"{datos['width']:g} × {datos['depth']:g} m"
        + (" · solo 2D" if datos["solo_2d"] else ""),
    )
    inventario.append(
        {**datos, "vertices": sum(len(t["points"]) for t in catalogo.simbolo(datos))}
    )
pintor.end()
assert imagen.save(str(salida / "atlas_91_piezas.png"))
(salida / "CATALOGO.json").write_text(
    json.dumps(inventario, ensure_ascii=False, indent=2)
)

aberturas = modulo("openings")
referencia = json.loads((RAIZ / "tests/fixtures/r49_puerta_47.json").read_text())[
    "casos"
]["0:1:0"]
muro = modulo("geom.junctions").Wall("m", (0, 0), (4, 0), 0.12)
datos = {
    "type": "door",
    "offset": 1,
    "width": 0.915,
    "height": 2.1,
    "sill": 0,
    "frame_width": 0.045,
    "frame_depth": 0.12,
    "hinge": 0,
    "side": 1,
    "tapajuntas_ancho": 0.07,
    "tapajuntas_caras": "ambas",
}
nueva = aberturas.plan_symbol(muro, datos)
svg = [
    '<svg xmlns="http://www.w3.org/2000/svg" width="1300" height="850" viewBox="0 0 1300 850">',
    '<rect width="1300" height="850" fill="white"/>',
    '<g font-family="sans-serif" fill="#233838">',
    '<text x="40" y="48" font-size="28">Puerta de referencia + tapajuntas y manillas</text>',
    '<text x="40" y="82" font-size="18">Hoja 825 mm · cerco 45 mm · hueco 915 mm · tapajuntas 70 mm por cara</text>',
    '<text x="60" y="145" font-size="23">v1.48.47-dev · base conservada</text>',
    '<text x="700" y="145" font-size="23">Fusión R49 · opción correcta</text>',
    "</g>",
]
for columna, figuras in enumerate((referencia, nueva)):
    izquierda = 40 + columna * 640
    svg.append(
        f'<g transform="translate({izquierda},670) scale(490,-490) translate(-.87,0)" '
        'fill="none" stroke="#253b3b" stroke-width=".0025">'
    )
    svg.append('<path d="M .9,-.06 H 2.03 M .9,.06 H 2.03" stroke="#b9b9b9"/>')
    for figura in figuras:
        if figura[0] == "line":
            _, a, b = figura
            svg.append(f'<path d="M {a[0]},{a[1]} L {b[0]},{b[1]}"/>')
        elif figura[0] == "poly":
            _, puntos, cerrado = figura
            camino = (
                "M "
                + " L ".join(f"{x},{y}" for x, y in puntos)
                + (" Z" if cerrado else "")
            )
            color = "#1d7974" if not cerrado and len(puntos) == 3 else "#253b3b"
            svg.append(f'<path d="{camino}" stroke="{color}"/>')
        else:
            import math

            _, centro, radio, inicio, final = figura
            amplitud = (final - inicio) % 360
            puntos = [
                (
                    centro[0]
                    + radio * math.cos(math.radians(inicio + amplitud * i / 48)),
                    centro[1]
                    + radio * math.sin(math.radians(inicio + amplitud * i / 48)),
                )
                for i in range(49)
            ]
            svg.append(
                '<path d="M ' + " L ".join(f"{x},{y}" for x, y in puntos) + '"/>'
            )
    svg.append("</g>")
svg.extend(
    [
        '<g font-family="sans-serif" fill="#233838" font-size="18">',
        '<text x="40" y="750">Se conserva toda la geometría de la puerta base. Las dos manillas proceden de sus piezas.</text>',
        '<text x="40" y="785">No se adopta la puerta v9.1 ni se reproduce su error de manilla interior.</text>',
        "</g></svg>",
    ]
)
texto = "".join(svg)
(salida / "puerta_fusion_R49.svg").write_text(texto)
render = QSvgRenderer(texto.encode())
lamina = QImage(1300, 850, QImage.Format_ARGB32)
lamina.fill(Qt.white)
pintor = QPainter(lamina)
render.render(pintor)
pintor.end()
assert lamina.save(str(salida / "puerta_fusion_R49.png"))
print(
    json.dumps(
        {
            "piezas": len(inventario),
            "vertices_maximos": max(r["vertices"] for r in inventario),
            "solo_2d": sum(r["solo_2d"] for r in inventario),
        }
    )
)
