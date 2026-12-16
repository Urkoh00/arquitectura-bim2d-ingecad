# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: mayor círculo libre dentro de un recinto y círculo de un diámetro dado más cercano a un punto.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Círculos inscritos en un recinto con obstáculos, sin dependencias.

Se divide la caja del recinto en celdas cuadradas y se descartan las que no
pueden mejorar el resultado: la distancia al borde no cambia más deprisa que
el punto. El resultado es exacto salvo ``precision`` (1 mm).
"""
from __future__ import annotations

import heapq
import itertools
import math

from . import origen_local as OL
from . import polygon as P

PRECISION = 1e-3


class Dominio:
    """Suelo libre: contorno, islas y obstáculos (polígonos simples)."""

    def __init__(self, exterior, islas=(), obstaculos=()):
        self.origen = OL.elegir(exterior) or (0.0, 0.0)
        self.exterior = OL.lazo_local(exterior, self.origen)
        xs, ys = zip(*self.exterior)
        self.caja = (min(xs), min(ys), max(xs), max(ys))
        self.huecos = []
        for lazo in (*islas, *obstaculos):
            lazo = OL.lazo_local(lazo, self.origen)
            if not P.boxes_apart(self.caja, P.bbox([lazo])):
                self.huecos.append(lazo)
        self.lados = [(a, b) for lazo in (self.exterior, *self.huecos)
                      for a, b in zip(lazo, lazo[1:] + lazo[:1]) if a != b]

    def distancia(self, p):
        """Distancia al obstáculo más próximo; negativa si el punto no está en suelo libre."""
        menor = math.inf
        for (ax, ay), (bx, by) in self.lados:
            dx, dy = bx - ax, by - ay
            t = ((p[0] - ax) * dx + (p[1] - ay) * dy) / (dx * dx + dy * dy)
            t = min(1.0, max(0.0, t))
            menor = min(menor, math.hypot(p[0] - ax - t * dx, p[1] - ay - t * dy))
        libre = P.point_in_polygon(p, self.exterior) and not any(
            P.point_in_polygon(p, h) for h in self.huecos)
        return menor if libre else -menor

    def _celdas(self):
        x0, y0, x1, y1 = self.caja
        lado = min(x1 - x0, y1 - y0)
        if lado <= PRECISION:
            return []
        medio = lado / 2
        nx, ny = math.ceil((x1 - x0) / lado), math.ceil((y1 - y0) / lado)
        return [(x0 + medio + i * lado, y0 + medio + j * lado, medio) for i in range(nx) for j in range(ny)]


def _cuartos(x, y, medio):
    m = medio / 2
    return ((x - m, y - m, m), (x + m, y - m, m), (x - m, y + m, m), (x + m, y + m, m))


def mayor(exterior, islas=(), obstaculos=(), precision=PRECISION):
    """(diámetro, centro) del mayor círculo libre; ``(0.0, None)`` si no cabe ninguno."""
    dominio = Dominio(exterior, islas, obstaculos)
    orden = itertools.count()
    mejor, centro, cola = 0.0, None, []

    def visitar(x, y, medio):
        nonlocal mejor, centro
        d = dominio.distancia((x, y))
        if d > mejor:
            mejor, centro = d, (x, y)
        alcance = d + medio * math.sqrt(2)
        if alcance > mejor + precision / 2:
            heapq.heappush(cola, (-alcance, next(orden), x, y, medio))

    for celda in dominio._celdas():
        visitar(*celda)
    while cola:
        alcance, _n, x, y, medio = heapq.heappop(cola)
        if -alcance <= mejor + precision / 2:
            break
        for celda in _cuartos(x, y, medio):
            visitar(*celda)
    return 2 * mejor, OL.a_dibujo(centro, dominio.origen) if centro else None


def mas_cercano(exterior, islas, obstaculos, diametro, punto, precision=PRECISION):
    """(separación, centro) del círculo libre de ``diametro`` más próximo a ``punto``.

    La separación va del punto al borde del círculo, y es cero si lo alcanza.
    ``None`` si no cabe."""
    dominio = Dominio(exterior, islas, obstaculos)
    p = OL.a_local(punto, dominio.origen)
    radio = diametro / 2 - precision / 2
    orden = itertools.count()
    mejor, centro, cola = math.inf, None, []

    def visitar(x, y, medio):
        nonlocal mejor, centro
        d, lejos = dominio.distancia((x, y)), math.dist((x, y), p)
        if d >= radio and lejos < mejor:
            mejor, centro = lejos, (x, y)
        vuelo = medio * math.sqrt(2)
        if d + vuelo >= radio and lejos - vuelo < mejor - precision and medio > precision / 4:
            heapq.heappush(cola, (lejos - vuelo, next(orden), x, y, medio))

    for celda in dominio._celdas():
        visitar(*celda)
    while cola:
        cerca, _n, x, y, medio = heapq.heappop(cola)
        if cerca >= mejor - precision:
            break
        for celda in _cuartos(x, y, medio):
            visitar(*celda)
    if centro is None:
        return None
    return max(0.0, mejor - diametro / 2), OL.a_dibujo(centro, dominio.origen)
