# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: láminas de dibujos para elegir con un clic la apertura de una carpintería y su protección exterior.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Botones con dibujo en la ficha de carpinterías.

Cada dibujo sale de las mismas piezas y del mismo símbolo que la carpintería
real (``openings`` y ``protecciones``): si cambia el modelo, cambia el botón.
Elegir un dibujo solo escribe los datos de ``valores``; las listas de la ficha
siguen siendo la autoridad y la lámina señala la opción que coincide con ellas.
"""
from . import openings as OP
from . import protecciones as PT

ANCHO, ALTO = 78, 58              # px de cada dibujo

APERTURAS = {
    "door": (
        ("Abatible", {"operation": "SWINGING", "leaves": 1}),
        ("Dos hojas", {"operation": "SWINGING", "leaves": 2}),
        ("Corredera", {"operation": "SLIDING", "leaves": 1}),
        ("Corredera doble", {"operation": "SLIDING", "leaves": 2}),
    ),
    "window": (
        ("Fija", {"operation": "FIXED", "leaves": 1}),
        ("Abatible", {"operation": "SIDEHUNG", "leaves": 1}),
        ("Dos hojas", {"operation": "SIDEHUNG", "leaves": 2}),
        ("Tres hojas", {"operation": "SIDEHUNG", "leaves": 3}),
        ("Oscilobatiente", {"operation": "TILTANDTURN", "leaves": 1}),
        ("Oscilob. doble", {"operation": "TILTANDTURN", "leaves": 2}),
        ("Corredera", {"operation": "SLIDING", "leaves": 2}),
        ("Corredera triple", {"operation": "SLIDING", "leaves": 3}),
    ),
    "gap": (),
}
PROTECCIONES = (
    ("Ninguna", {"proteccion": "ninguna"}),
    ("Contraventana", {"proteccion": "contraventana", "proteccion_apertura": "abatible"}),
    ("Contrav. corredera", {"proteccion": "contraventana", "proteccion_apertura": "corredera"}),
    ("Mallorquina", {"proteccion": "mallorquina", "proteccion_apertura": "abatible"}),
    ("Mallorq. corredera", {"proteccion": "mallorquina", "proteccion_apertura": "corredera"}),
    ("Persiana", {"proteccion": "persiana"}),
)


def muestra(tipo, valores):
    """(muro, registro) de ejemplo con el que se dibuja una opción."""
    from .geom import junctions as J

    puerta = tipo == "door"
    ancho = 0.9 if puerta and valores.get("leaves") == 1 else 1.4
    registro = {"type": tipo, "offset": 1.0, "width": ancho, "sill": 0.0, "height": 2.0 if puerta else 1.1,
                "angle": 90.0 if puerta else 0.0, **valores}
    if not puerta:
        registro["sill_kind"] = "ventanal"
    if valores.get("proteccion") == "persiana":
        registro["proteccion_cierre"] = 0.45
    muro = J.Wall("muestra", (0.0, 0.0), (ancho + 2.0, 0.0), 0.25, "eje")
    return muro, OP.normalise(registro)


def trazos(tipo, valores):
    """[(puntos, cerrado, papel)] del alzado exterior de una opción, en metros."""
    muro, registro = muestra(tipo, valores)
    salida = []
    for pieza in [*OP.carpentry_parts(muro, registro, 0.0), *PT.piezas(muro, registro, 0.0)]:
        pieza = pieza.get("unrolled", pieza)
        if pieza["role"] == "handle":
            continue
        if "prism" in pieza:
            contorno, huecos, _p, _q = pieza["prism"]
            salida.append((contorno, True, pieza["role"]))
            salida += [(hueco, True, pieza["role"]) for hueco in huecos]
            continue
        a, b, _p, _q, z0, z1 = pieza["box"]
        salida.append(([(a, z0), (b, z0), (b, z1), (a, z1)], True, pieza["role"]))
        salida += [([(a, z), (b, z)], False, pieza["role"]) for z in pieza.get("rayado", ())[::3]]
    salida += [(trazo, False, "operation") for trazo in OP.simbolos_apertura_alzado(registro)]
    return salida


def icono(tipo, valores, escala=2.0):
    """QIcon de una opción, nítido también en pantallas de alta densidad."""
    from PySide6.QtCore import QPointF, Qt
    from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap, QPolygonF

    imagen = QPixmap(int(ANCHO * escala), int(ALTO * escala))
    imagen.setDevicePixelRatio(escala)
    imagen.fill(QColor(250, 250, 248))
    lista = trazos(tipo, valores)
    puntos = [p for trazo, _cerrado, _papel in lista for p in trazo]
    x0, x1 = min(p[0] for p in puntos), max(p[0] for p in puntos)
    y0, y1 = min(p[1] for p in puntos), max(p[1] for p in puntos)
    k = min((ANCHO - 8) / (x1 - x0), (ALTO - 8) / (y1 - y0))
    ox, oy = (ANCHO - (x1 - x0) * k) / 2 - x0 * k, (ALTO + (y1 - y0) * k) / 2 + y0 * k
    pintor = QPainter(imagen)
    pintor.setRenderHint(QPainter.Antialiasing)
    for trazo, cerrado, papel in lista:
        poligono = QPolygonF([QPointF(ox + p[0] * k, oy - p[1] * k) for p in trazo])
        pintor.setPen(QPen(QColor(90, 90, 90), 0.9, Qt.DashLine) if papel == "operation" else QPen(QColor(60, 55, 50), 0.8))
        pintor.setBrush({"glass": QColor(196, 220, 240), "shutter": QColor(214, 190, 160), "slat": QColor(232, 216, 194),
                         "box": QColor(205, 205, 205)}.get(papel, Qt.NoBrush) if cerrado else Qt.NoBrush)
        if cerrado:
            pintor.drawPolygon(poligono)
        else:
            pintor.drawPolyline(poligono)
    pintor.end()
    return QIcon(imagen)


def lamina(elegir):
    """(widget, mostrar) de una fila de botones con dibujo.

    ``elegir(valores)`` se llama al pulsar uno. ``mostrar(tipo, opciones, actual)``
    pone las opciones y señala la que coincide con ``actual``; los botones solo
    se rehacen si cambian las opciones."""
    from PySide6.QtCore import QSize, Qt
    from PySide6.QtWidgets import QButtonGroup, QHBoxLayout, QToolButton, QWidget

    fila = QWidget()
    fila.setMinimumHeight(ALTO + 28)
    disposicion = QHBoxLayout(fila)
    disposicion.setContentsMargins(0, 0, 0, 0)
    disposicion.setSpacing(4)
    disposicion.addStretch()
    grupo = QButtonGroup(fila)
    estado = {"opciones": None, "botones": []}

    def mostrar(tipo, opciones, actual):
        if estado["opciones"] != (tipo, opciones):
            for boton in estado["botones"]:
                grupo.removeButton(boton)
                disposicion.removeWidget(boton)
                boton.hide()
                boton.deleteLater()
            estado.update(opciones=(tipo, opciones), botones=[])
            for indice, (titulo, valores) in enumerate(opciones):
                boton = QToolButton(fila)
                boton.setText(titulo)
                boton.setIcon(icono(tipo, valores))
                boton.setIconSize(QSize(ANCHO, ALTO))
                boton.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
                boton.setCheckable(True)
                boton.setAccessibleName(titulo)
                fuente = boton.font()
                fuente.setPointSizeF(max(7.0, fuente.pointSizeF() * 0.85))
                boton.setFont(fuente)
                boton.clicked.connect(lambda _=False, v=valores: elegir(dict(v)))
                grupo.addButton(boton)
                disposicion.insertWidget(indice, boton)
                estado["botones"].append(boton)
        grupo.setExclusive(False)
        for boton, (_titulo, valores) in zip(estado["botones"], opciones):
            boton.setChecked(all(actual.get(clave) == valor for clave, valor in valores.items()))
        grupo.setExclusive(True)

    fila.botones = lambda: list(estado["botones"])
    return fila, mostrar
