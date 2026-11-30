# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: miniaturas ligeras del mismo símbolo y un aspa de inserción que nunca pasa al dibujo.


def icono(datos, lado=112):
    from PySide6.QtCore import Qt, QPointF
    from PySide6.QtGui import QIcon, QPainter, QPainterPath, QPen, QPixmap, QColor
    from .muebles_vistas import proyectar

    trazos = proyectar(datos, "Planta" if datos["solo_2d"] else "Axonométrica")
    puntos = [p for trazo in trazos for p in trazo["points"]]
    izquierda = min(min(x for x, _ in puntos), 0)
    abajo = min(min(y for _, y in puntos), 0)
    derecha = max(max(x for x, _ in puntos), 0)
    arriba = max(max(y for _, y in puntos), 0)
    escala = (lado - 24) / max(derecha - izquierda, arriba - abajo)
    margen_x = (lado - (derecha - izquierda) * escala) / 2
    margen_y = (lado - (arriba - abajo) * escala) / 2

    def punto(x, y):
        return QPointF(
            margen_x + (x - izquierda) * escala, lado - margen_y - (y - abajo) * escala
        )

    imagen = QPixmap(lado, lado)
    imagen.fill(QColor("#faf9f6"))
    pintor = QPainter(imagen)
    pintor.setRenderHint(QPainter.Antialiasing)
    pintor.setPen(QPen(QColor("#354747"), 1.4))
    tono = "#e4ddcd"
    if datos["ifc_class"] == "IfcSanitaryTerminal":
        tono = "#eef2ef"
    elif datos["ifc_class"] in (
        "IfcElectricAppliance",
        "IfcBoiler",
        "IfcUnitaryEquipment",
        "IfcElectricDistributionBoard",
        "IfcSpaceHeater",
    ):
        tono = "#dce3e5"
    for trazo in trazos:
        pintor.setPen(
            Qt.NoPen if trazo.get("sin_borde") else QPen(QColor("#354747"), 1.4)
        )
        camino = QPainterPath(punto(*trazo["points"][0]))
        for x, y in trazo["points"][1:]:
            camino.lineTo(punto(x, y))
        if trazo["closed"]:
            camino.closeSubpath()
        for hueco in trazo.get("holes", ()):
            camino.moveTo(punto(*hueco[0]))
            for x, y in hueco[1:]:
                camino.lineTo(punto(x, y))
            camino.closeSubpath()
        pintor.setBrush(QColor(tono) if trazo["closed"] else Qt.NoBrush)
        pintor.drawPath(camino)
    centro = punto(0, 0)
    pintor.setPen(QPen(QColor("#ff0000"), 2))
    pintor.drawLine(centro + QPointF(-4, -4), centro + QPointF(4, 4))
    pintor.drawLine(centro + QPointF(-4, 4), centro + QPointF(4, -4))
    pintor.end()
    return QIcon(imagen)
