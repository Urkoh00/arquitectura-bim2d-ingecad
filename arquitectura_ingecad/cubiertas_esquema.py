# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: planta y sección explicativas obtenidas de los paños reales de la cubierta.
import math
from itertools import pairwise

from . import cubiertas as C
from . import cubiertas_representacion as R
from .geom.soldadura import TOLERANCIA
from .pendientes import mostrar


def datos_esquema(modelo, elevacion=0):
    """Interseca una sección central con los contornos y planos, sin muestrear el hastial."""
    C.validar_solucion(modelo)
    puntos = modelo["solution"]["outer"]
    limites = [(min(p[i] for p in puntos), max(p[i] for p in puntos)) for i in range(2)]
    fijo = 0 if limites[0][1] - limites[0][0] >= limites[1][1] - limites[1][0] else 1
    variable = 1 - fijo
    centro = sum(limites[fijo]) / 2
    tramos = []
    cotas = []
    base = elevacion + modelo["base_offset"]
    for faceta in modelo["solution"]["facets"]:
        cortes = []
        for anillo in [faceta["outer"], *faceta["holes"]]:
            cotas.extend(base + C.cota(faceta["plane"], p) for p in anillo)
            for a, b in C.D.segmentos(anillo):
                delta = b[fijo] - a[fijo]
                if abs(delta) <= TOLERANCIA:
                    if abs(a[fijo] - centro) <= TOLERANCIA:
                        cortes.extend((a[variable], b[variable]))
                else:
                    t = (centro - a[fijo]) / delta
                    if 0 <= t <= 1:
                        cortes.append(a[variable] + t * (b[variable] - a[variable]))
        estaciones = []
        for estacion in sorted(cortes):
            if not estaciones or estacion - estaciones[-1] > TOLERANCIA:
                estaciones.append(estacion)
        for a, b in pairwise(estaciones):
            medio = [centro, centro]
            medio[variable] = (a + b) / 2
            # Los intervalos proceden de intersecciones exactas; el punto interior
            # solo clasifica el intervalo completo y conserva los patios vacíos.
            if not C.D.contiene(medio, faceta["outer"]):
                continue
            if any(C.D.contiene(medio, patio) for patio in faceta["holes"]):
                continue
            superior = []
            inferior = []
            for s in (a, b):
                punto = [centro, centro]
                punto[variable] = s
                superior.append([s, base + C.cota(faceta["plane"], punto)])
                inferior.append([s, base + C.cota(C.plano_inferior(modelo, faceta), punto)])
            tramos.append({"faldon_id": faceta["id"], "superior": superior, "inferior": inferior})
    cuadro = R.cuadro_superficies(modelo)
    return {
        "area_proyectada": cuadro["total_proyectada"],
        "area_real": cuadro["total_real"],
        "cota_alero": min(cotas),
        "cota_cumbrera": max(cotas),
        "ancho_seccion": limites[variable][1] - limites[variable][0],
        "limites": limites,
        "tramos": tramos,
        "eje_fijo": fijo,
        "centro_seccion": centro,
    }


def crear_widget(parent=None):
    """La figura pertenece al diálogo; no añade entidades ni un segundo modelo CAD."""
    from PySide6.QtCore import QPointF, QRectF, Qt
    from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen
    from PySide6.QtWidgets import QWidget

    class EsquemaCubierta(QWidget):
        def __init__(self):
            super().__init__(parent)
            self.setMinimumSize(390, 540)
            self.modelo = None
            self.datos = None
            self.error = "Defina una cubierta válida para ver su planta y sección."

        def actualizar(self, modelo, elevacion=0, error=""):
            self.modelo = modelo
            self.datos = datos_esquema(modelo, elevacion) if modelo is not None else None
            self.error = error
            self.update()

        def paintEvent(self, evento):
            pintor = QPainter(self)
            pintor.setRenderHint(QPainter.Antialiasing)
            pintor.fillRect(self.rect(), QColor("#fafbfc"))
            pintor.setFont(QFont("Sans Serif", 10))
            pintor.setPen(QColor("#243746"))
            if self.datos is None:
                pintor.drawText(self.rect().adjusted(20, 20, -20, -20), Qt.TextWordWrap, self.error)
                return
            ancho = self.width()
            alto_planta = self.height() * 0.52
            limites = self.datos["limites"]
            dx = limites[0][1] - limites[0][0]
            dy = limites[1][1] - limites[1][0]
            from .escala_dibujo import escala as _escala
            escala = _escala(ancho - 100, alto_planta - 85, dx, dy)
            if escala is None:
                return
            cx = sum(limites[0]) / 2
            cy = sum(limites[1]) / 2

            def planta(punto):
                return QPointF(
                    ancho / 2 + (punto[0] - cx) * escala,
                    alto_planta / 2 + 10 - (punto[1] - cy) * escala,
                )

            pintor.drawText(QRectF(10, 10, ancho - 20, 25), Qt.AlignCenter, "PLANTA DE LA CUBIERTA")
            nombres = R.nombrar_faldones(self.modelo)
            for indice, faceta in enumerate(self.modelo["solution"]["facets"]):
                camino = QPainterPath()
                camino.setFillRule(Qt.OddEvenFill)
                for anillo in [faceta["outer"], *faceta["holes"]]:
                    camino.moveTo(planta(anillo[0]))
                    for punto in anillo[1:]:
                        camino.lineTo(planta(punto))
                    camino.closeSubpath()
                pintor.setBrush(QColor.fromHsv(192, 30 + indice % 3 * 14, 245))
                pintor.setPen(QPen(QColor("#26758a"), 1.4))
                pintor.drawPath(camino)
                centroide = planta(C.D.centroide(faceta["outer"]))
                pendiente = math.hypot(*faceta["plane"]["gradient"])
                unidad = (self.modelo.get("representation") or {}).get("pendiente_unidad", "%")
                pintor.drawText(
                    QRectF(centroide.x() - 50, centroide.y() - 20, 100, 40),
                    Qt.AlignCenter,
                    f"{nombres[faceta['id']]}\n{mostrar(pendiente, unidad)}",
                )
            pintor.setBrush(Qt.NoBrush)
            pintor.setPen(QPen(QColor("#526672"), 1, Qt.DashLine))
            fijo = self.datos["eje_fijo"]
            a = [limites[0][0], limites[1][0]]
            b = [limites[0][1], limites[1][1]]
            a[fijo] = b[fijo] = self.datos["centro_seccion"]
            pintor.drawLine(planta(a), planta(b))
            pintor.setPen(QColor("#243746"))
            pintor.drawText(
                QRectF(10, alto_planta - 25, ancho - 20, 24),
                Qt.AlignCenter,
                f"Proyección: {self.datos['area_proyectada']:.2f} m² · "
                f"Real: {self.datos['area_real']:.2f} m²",
            )

            y_seccion = alto_planta + 25
            pintor.drawText(
                QRectF(10, y_seccion, ancho - 20, 25),
                Qt.AlignCenter,
                "SECCIÓN POR EL CENTRO DEL CONTORNO",
            )
            tramos = self.datos["tramos"]
            if not tramos:
                return
            puntos = [p for tramo in tramos for k in ("superior", "inferior") for p in tramo[k]]
            s0, s1 = min(p[0] for p in puntos), max(p[0] for p in puntos)
            z0, z1 = min(p[1] for p in puntos), max(p[1] for p in puntos)
            altura = self.height() - y_seccion - 110
            from .escala_dibujo import escala as _escala
            escala_seccion = _escala(ancho - 100, altura, max(s1 - s0, TOLERANCIA), max(z1 - z0, 0.5))
            if escala_seccion is None:
                return
            y_base = self.height() - 65

            def seccion(punto):
                return QPointF(
                    ancho / 2 + (punto[0] - (s0 + s1) / 2) * escala_seccion,
                    y_base - (punto[1] - z0) * escala_seccion,
                )

            for tramo in tramos:
                pintor.setPen(QPen(QColor("#26758a"), 2))
                pintor.drawLine(seccion(tramo["superior"][0]), seccion(tramo["superior"][1]))
                pintor.setPen(QPen(QColor("#748895"), 1))
                pintor.drawLine(seccion(tramo["inferior"][0]), seccion(tramo["inferior"][1]))
            pintor.setPen(QColor("#243746"))
            pintor.drawText(
                QRectF(10, self.height() - 47, ancho - 20, 24),
                Qt.AlignCenter,
                f"Proyección: {self.datos['ancho_seccion']:.3g} m · "
                f"Incremento: {self.datos['cota_cumbrera'] - self.datos['cota_alero']:.3g} m",
            )
            pintor.drawText(
                QRectF(10, y_seccion + 30, ancho - 20, 24),
                Qt.AlignCenter,
                f"Cota mínima: {self.datos['cota_alero']:+.3f} m · "
                f"Cota máxima: {self.datos['cota_cumbrera']:+.3f} m",
            )

    return EsquemaCubierta()
