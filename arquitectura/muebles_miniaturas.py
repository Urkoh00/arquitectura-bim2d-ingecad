# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: miniaturas ligeras del mismo símbolo y un aspa de inserción que nunca pasa al dibujo.
# El render con QPainter de las ~142 piezas a la vez bloquea la biblioteca casi un
# minuto; por eso se cachea cada miniatura en memoria y en disco (una sola vez por
# pieza y versión de dibujo), y las siguientes aperturas son inmediatas.
import hashlib
import json
import os
from pathlib import Path

# Se sube cuando cambia el *dibujo* de las miniaturas (colores, trazos…), para
# invalidar las imágenes cacheadas de versiones anteriores.
RENDER_VERSION = "2"

_memoria = {}


def _directorio_cache():
    ruta = os.environ.get("ARQ_MINIATURAS_CACHE")
    if ruta:
        return Path(ruta)
    return Path.home() / ".cache" / "arquitectura" / "miniaturas"


def _clave(identificador, datos, lado):
    canonico = json.dumps(datos, sort_keys=True, ensure_ascii=False,
                          separators=(",", ":"), default=str)
    huella = hashlib.sha256(canonico.encode("utf-8")).hexdigest()[:16]
    return f"{identificador}-{lado}-{RENDER_VERSION}-{huella}"


def icono_cacheado(datos, identificador, lado=112):
    """Como ``icono`` pero reutilizando la miniatura ya renderizada: primero la
    memoria de la sesión, luego el PNG en disco, y solo si falta se dibuja y se
    guarda. Nunca falla por la caché: si el disco no deja leer/escribir, cae a
    renderizar en memoria."""
    from PySide6.QtGui import QIcon, QPixmap

    clave = _clave(identificador, datos, lado)
    icono_memoria = _memoria.get(clave)
    if icono_memoria is not None:
        return icono_memoria

    fichero = _directorio_cache() / f"{clave}.png"
    try:
        if fichero.is_file():
            mapa = QPixmap(str(fichero))
            if not mapa.isNull():
                icono_memoria = QIcon(mapa)
                _memoria[clave] = icono_memoria
                return icono_memoria
    except OSError:
        pass

    mapa = _pixmap(datos, lado)
    try:
        fichero.parent.mkdir(parents=True, exist_ok=True)
        mapa.save(str(fichero), "PNG")
    except OSError:
        pass
    icono_memoria = QIcon(mapa)
    _memoria[clave] = icono_memoria
    return icono_memoria


def icono(datos, lado=112):
    from PySide6.QtGui import QIcon

    return QIcon(_pixmap(datos, lado))


def _pixmap(datos, lado=112):
    from PySide6.QtCore import Qt, QPointF
    from PySide6.QtGui import QPainter, QPainterPath, QPen, QPixmap, QColor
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
    return imagen
