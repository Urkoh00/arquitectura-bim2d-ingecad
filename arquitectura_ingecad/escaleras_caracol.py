# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: escalera de caracol: eje en arco alrededor de un núcleo, peldaños en sectores y contrahuellas radiales.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Geometría de una escalera de caracol. Módulo puro.

Se comporta como ``escaleras_trazado.Trazado``: ofrece sus bordes, sus paralelas y
su línea de marcha, de modo que la disposición de los peldaños, los sólidos, las
comprobaciones de tramo curvo del DB-SUA 1, los pasamanos y el hueco del forjado
son los de siempre.

Marco local, como en las demás escaleras: el origen es el centro del primer
peldaño y se sube hacia +x, girando a la izquierda. El centro del núcleo está en
(0, r + a/2), con ``r`` el radio del núcleo y ``a`` la anchura del peldaño. Una
escalera que gira a la derecha se guarda con ``mirrored``.

El giro total es menor que una vuelta: más, y la planta se solaparía consigo misma.
"""
from __future__ import annotations

import math

from . import escaleras_trazado as T

GIRO_MINIMO, GIRO_MAXIMO = 90.0, 355.0
NUCLEO_MAXIMO = 1.0


class Espiral:
    """Eje en arco alrededor del núcleo, con la interfaz de ``Trazado``."""

    def __init__(self, ancho, nucleo, giro_grados):
        if not GIRO_MINIMO - 1e-9 <= giro_grados <= GIRO_MAXIMO + 1e-9:
            raise ValueError(f"Escalera de caracol: giro total entre {GIRO_MINIMO:g} y {GIRO_MAXIMO:g} grados")
        if not 0.0 <= nucleo <= NUCLEO_MAXIMO:
            raise ValueError("Escalera de caracol: radio del núcleo entre 0 y 1 m")
        self.ancho, self.nucleo = float(ancho), float(nucleo)
        self.giro = math.radians(giro_grados)
        self.centro = (0.0, self.nucleo + self.ancho / 2)
        self.giros = [self.giro]
        self.u = [(1.0, 0.0)]
        self.ejes = [(0.0, 0.0)]
        self.rectos = [0.0, 0.0]
        self.izquierda, self.derecha = self.paralela(0.0), self.paralela(self.ancho)

    @property
    def giro_total(self):
        return self.giro

    def mismo_sentido(self):
        return True

    def radio(self, e):
        """Radio de la paralela a ``e`` del borde izquierdo, que es el del núcleo."""
        return self.nucleo + e

    def angulos(self, extra=()):
        """Ángulos de muestreo del arco: cada 3 grados y los que se pidan, ordenados."""
        n = max(1, math.ceil(self.giro / T.PASO_ARCO))
        valores = {self.giro * k / n for k in range(n + 1)} | {min(max(a, 0.0), self.giro) for a in extra}
        salida = []
        for a in sorted(valores):
            if not salida or a - salida[-1] > 1e-12:
                salida.append(a)
        return salida

    def punto(self, e, angulo):
        r = self.radio(e)
        return (self.centro[0] + r * math.sin(angulo), self.centro[1] - r * math.cos(angulo))

    def paralela(self, e, extra=()):
        return T.Polilinea([self.punto(e, a) for a in self.angulos(extra)])

    def huella_en(self):
        """``e`` de la línea de huella: a 50 cm del núcleo en escaleras anchas, en el centro si no."""
        return T.A_50 if self.ancho > 2 * T.A_50 else self.ancho / 2

    def curva(self, e):
        radio = self.radio(e)
        largo = radio * self.giro
        return T.Curva([("arco", 0.0, largo, (self.centro, radio, 0.0, self.giro))], largo)


def contrahuellas(espiral, risers):
    """(líneas, huella en la línea de huella): ``risers`` contrahuellas radiales repartidas por igual."""
    paso = espiral.giro / (risers - 1)
    angulos = [k * paso for k in range(risers)]
    # Los bordes llevan un vértice en cada contrahuella: así sus abscisas son las de la polilínea.
    espiral.izquierda = espiral.paralela(0.0, angulos)
    espiral.derecha = espiral.paralela(espiral.ancho, angulos)

    def abscisa(polilinea, punto):
        return min(zip(polilinea.s, polilinea.puntos), key=lambda par: math.dist(par[1], punto))[0]

    e = espiral.huella_en()
    lineas = []
    for a in angulos:
        izquierda, derecha = espiral.punto(0.0, a), espiral.punto(espiral.ancho, a)
        lineas.append(T.Linea(espiral.radio(e) * a, espiral.punto(e, a), izquierda, derecha,
                              abscisa(espiral.izquierda, izquierda), abscisa(espiral.derecha, derecha)))
    return lineas, espiral.radio(e) * paso
