# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: escala de las vistas previas de los cuadros, sin división por cero ni escala negativa.
"""Escala de dibujo para las vistas previas (``paintEvent``) de los cuadros.

Una vista previa encaja un dibujo de ``dx`` × ``dy`` en ``util_x`` × ``util_y``
píxeles. Dos casos la rompían:

* un dibujo sin extensión en una dirección (un único tramo horizontal, una
  sección plana), que dividía por cero;
* un cuadro más pequeño que sus márgenes, que daba una escala negativa y un
  dibujo invertido.

``escala`` devuelve ``None`` cuando no hay nada que dibujar con sentido; la
vista previa entonces no dibuja. Si el dibujo solo tiene extensión en una
dirección, manda esa. Sin dependencias de Qt.
"""
from __future__ import annotations

import math

#: Extensión por debajo de la cual una dirección no cuenta (metros).
MINIMO = 1e-9
#: Área útil mínima, en píxeles, para dibujar.
PIXELES = 1.0


def escala(util_x, util_y, dx, dy):
    """Píxeles por metro para encajar dx × dy en util_x × util_y, o None."""
    if not (util_x > PIXELES and util_y > PIXELES):
        return None
    candidatas = [u / d for u, d in ((util_x, dx), (util_y, dy))
                  if math.isfinite(d) and d > MINIMO]
    if not candidatas:
        return None
    valor = min(candidatas)
    return valor if math.isfinite(valor) and valor > 0 else None


def escala_libre(util, extension):
    """Escala en una sola dirección (secciones con escala vertical propia), o None."""
    if not util > PIXELES or not math.isfinite(extension) or extension <= MINIMO:
        return None
    return util / extension
