# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: anchuras de paso de un recinto y recorrido más corto por su interior.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Anchura libre de los pasillos y longitud de los recorridos, sin dependencias.

``anchuras`` enfrenta las caras paralelas del suelo libre: cada pareja da un
paso de una anchura y una longitud. ``distancia`` recorre los vértices
entrantes (los únicos en los que dobla un camino más corto).
"""
from __future__ import annotations

from .tolerancias import (
    PRECISION_PASOS,
)

import heapq
import math

from . import origen_local as OL
from . import polygon as P

PARALELO = math.sin(math.radians(2))
RENDIJA = 0.40              # m: entre un obstáculo y la pared, por menos no se pasa


def _lados(lazo):
    return [(a, b) for a, b in zip(lazo, lazo[1:] + lazo[:1]) if math.dist(a, b) > 1e-6]


def anchuras(exterior, obstaculos=()):
    """[(anchura, longitud)] de los pasos entre caras enfrentadas, de menor a mayor.

    No cuentan los fondos de saco más cortos que anchos (un nicho o un armario
    sin frente), que no son un paso, ni las rendijas junto a un obstáculo."""
    origen = OL.elegir(exterior) or (0.0, 0.0)
    lazos = [P.ccw(OL.lazo_local(exterior, origen))]
    lazos += [P.ccw(OL.lazo_local(o, origen))[::-1] for o in obstaculos]      # el suelo, a la izquierda
    propios = len(_lados(lazos[0]))
    lados = [lado for lazo in lazos for lado in _lados(lazo)]
    salida = []
    for i, (a, b) in enumerate(lados):
        largo = math.dist(a, b)
        u = ((b[0] - a[0]) / largo, (b[1] - a[1]) / largo)
        for j, (c, d) in enumerate(lados[i + 1:], i + 1):
            otro = math.dist(c, d)
            v = ((d[0] - c[0]) / otro, (d[1] - c[1]) / otro)
            if u[0] * v[0] + u[1] * v[1] > 0 or abs(u[0] * v[1] - u[1] * v[0]) > PARALELO:
                continue
            s = sorted((p[0] - a[0]) * u[0] + (p[1] - a[1]) * u[1] for p in (c, d))
            alto = sum((p[1] - a[1]) * u[0] - (p[0] - a[0]) * u[1] for p in (c, d)) / 2
            desde, hasta = max(0.0, s[0]), min(largo, s[1])
            if hasta - desde <= 0.01 or alto <= (RENDIJA if j >= propios else 0.01):
                continue
            # el tramo tiene que ser suelo libre de lado a lado
            medio = (desde + hasta) / 2
            pie = (a[0] + u[0] * medio, a[1] + u[1] * medio)
            cima = (pie[0] - u[1] * alto, pie[1] + u[0] * alto)
            if any(_corta(pie, cima, lado, 1e-6) for lado in lados if lado not in ((a, b), (c, d))):
                continue
            longitud = hasta - desde
            if longitud < alto and _fondo(a, b, c, d, lados, desde, hasta, u):
                continue
            salida.append((alto, longitud))
    return sorted(salida)


def _fondo(a, b, c, d, lados, desde, hasta, u):
    """Una cara une los extremos de las dos enfrentadas: es un fondo de saco."""
    def extremo(p, q, s):
        largo = math.dist(a, b)
        origen = (a[0] + u[0] * s, a[1] + u[1] * s)
        return any(math.dist(x, origen) < 1e-6 for x in (p, q)) and 0 <= s <= largo + PRECISION_PASOS

    for p, q in lados:
        if {p, q} in ({b, c}, {d, a}) and (extremo(p, q, desde) or extremo(p, q, hasta)):
            return True
    return False


def _corta(p, q, lado, tol=1e-9):
    """El segmento abierto p–q cruza el lado (tocarlo en un extremo no cuenta)."""
    a, b = lado
    d1 = P.cross(P.sub(q, p), P.sub(a, p))
    d2 = P.cross(P.sub(q, p), P.sub(b, p))
    d3 = P.cross(P.sub(b, a), P.sub(p, a))
    d4 = P.cross(P.sub(b, a), P.sub(q, a))
    escala = math.dist(p, q) * tol
    otra = math.dist(a, b) * tol
    return ((d1 > escala and d2 < -escala) or (d1 < -escala and d2 > escala)) and (
        (d3 > otra and d4 < -otra) or (d3 < -otra and d4 > otra))


class Plano:
    """Varias estancias unidas por puertas, para medir recorridos."""

    def __init__(self, estancias, pasos):
        """``estancias``: [(exterior, islas)]; ``pasos``: [(i, punto_i, j, punto_j)]."""
        self.origen = OL.elegir(estancias[0][0]) or (0.0, 0.0)
        self.estancias = []
        for exterior, islas in estancias:
            lazos = [P.ccw(OL.lazo_local(exterior, self.origen))]
            lazos += [P.ccw(OL.lazo_local(i, self.origen))[::-1] for i in islas]
            entrantes = [lazo[k] for lazo in lazos for k in range(len(lazo))
                         if P.cross(P.sub(lazo[k], lazo[k - 1]),
                                    P.sub(lazo[(k + 1) % len(lazo)], lazo[k])) < -PRECISION_PASOS]
            self.estancias.append({"lados": [x for lazo in lazos for x in _lados(lazo)],
                                   "lazos": lazos, "nodos": entrantes})
        self.pasos = [(i, OL.a_local(p, self.origen), j, OL.a_local(q, self.origen)) for i, p, j, q in pasos]

    def _visible(self, estancia, p, q):
        if math.dist(p, q) < PRECISION_PASOS:
            return True
        if any(_corta(p, q, lado) for lado in estancia["lados"]):
            return False
        medio = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        if P.point_in_polygon(medio, estancia["lazos"][0]) and not any(
                P.point_in_polygon(medio, i) for i in estancia["lazos"][1:]):
            return True
        return any(abs(P.cross(P.sub(b, a), P.sub(medio, a))) <= 1e-6 * math.dist(a, b)
                   and P.dot(P.sub(medio, a), P.sub(medio, b)) <= 0 for a, b in estancia["lados"])

    def distancias(self, estancia, punto):
        """Recorrido más corto desde ``punto`` a cualquier otro: función (estancia, destino)."""
        salida = OL.a_local(punto, self.origen)
        nodos = [(k, n) for k, e in enumerate(self.estancias) for n in e["nodos"]]
        puertas = {}
        for i, p, j, q in self.pasos:
            a, b = len(nodos), len(nodos) + 1
            nodos += [(i, p), (j, q)]
            puertas[a], puertas[b] = (b, math.dist(p, q)), (a, math.dist(p, q))
        inicio = len(nodos)
        nodos.append((estancia, salida))
        coste = {inicio: 0.0}
        cola = [(0.0, inicio)]
        vistos = set()
        while cola:
            d, n = heapq.heappop(cola)
            if n in vistos:
                continue
            vistos.add(n)
            k, p = nodos[n]
            vecinos = [puertas[n]] if n in puertas else []
            vecinos += [(m, math.dist(p, q)) for m, (kk, q) in enumerate(nodos)
                        if kk == k and m not in vistos and self._visible(self.estancias[k], p, q)]
            for m, tramo in vecinos:
                if d + tramo < coste.get(m, math.inf):
                    coste[m] = d + tramo
                    heapq.heappush(cola, (d + tramo, m))

        def hasta(destino_estancia, destino):
            q = OL.a_local(destino, self.origen)
            return min((c + math.dist(nodos[n][1], q) for n, c in coste.items()
                        if nodos[n][0] == destino_estancia
                        and self._visible(self.estancias[destino_estancia], nodos[n][1], q)), default=None)
        return hasta
