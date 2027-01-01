# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: valida y descompone contornos horizontales, compartidos por forjados y recintos.
import math

from . import polygon as P


def _crosses(a, b, c, d, tol=1e-9):
    def orient(p, q, r):
        return P.cross(P.sub(q, p), P.sub(r, p))

    def on(p, q, r):
        return (
            abs(orient(p, q, r)) <= tol
            and min(p[0], q[0]) - tol <= r[0] <= max(p[0], q[0]) + tol
            and min(p[1], q[1]) - tol <= r[1] <= max(p[1], q[1]) + tol
        )

    aa, bb, cc, dd = orient(a, b, c), orient(a, b, d), orient(c, d, a), orient(c, d, b)
    return (
        aa * bb < 0
        and cc * dd < 0
        or on(a, b, c)
        or on(a, b, d)
        or on(c, d, a)
        or on(c, d, b)
    )


def ring(points):
    pts = [tuple(map(float, p[:2])) for p in points]
    if pts and pts[0] == pts[-1]:
        pts.pop()
    if not 3 <= len(pts) <= 2048 or not all(
        len(p) == 2 and all(math.isfinite(v) for v in p) for p in pts
    ):
        raise ValueError("Contorno: entre 3 y 2048 vértices XY finitos")
    edges = list(zip(pts, pts[1:] + pts[:1]))
    for i, (a, b) in enumerate(edges):
        if math.dist(a, b) < 1e-8:
            raise ValueError("Contorno con arista nula")
        for j, (c, d) in enumerate(edges[:i]):
            if (i - j) % len(edges) in (1, len(edges) - 1):
                continue
            if _crosses(a, b, c, d):
                raise ValueError("Contorno autointersecado o con contacto no adyacente")
    pts = P.dedupe(P.ccw(pts))
    if abs(P.area(pts)) < 1e-8:
        raise ValueError("Contorno sin superficie")
    return pts


def region(outer, holes=()):
    outer = ring(outer)
    holes = [ring(h) for h in holes]
    pieces = P.convex_parts(outer)
    if abs(sum(P.area(p) for p in pieces) - P.area(outer)) > 1e-7:
        raise ValueError("No se pudo descomponer el contorno")
    previous = []
    for h in holes:
        for loop in [outer, *previous]:
            if any(
                _crosses(a, b, c, d)
                for a, b in zip(h, h[1:] + h[:1])
                for c, d in zip(loop, loop[1:] + loop[:1])
            ):
                raise ValueError("Hueco que toca o cruza otro contorno")
        after = P.subtract(pieces, h)
        removed = sum(P.area(p) for p in pieces) - sum(P.area(p) for p in after)
        if abs(removed - P.area(h)) > 1e-7:
            raise ValueError("Hueco exterior, superpuesto o anidado")
        pieces = after
        previous.append(h)
    area = sum(P.area(p) for p in pieces)
    if area < 1e-8:
        raise ValueError("Forjado sin superficie neta")
    return {
        "outer": outer,
        "holes": holes,
        "pieces": pieces,
        "area": area,
        "gross_area": P.area(outer),
    }


# API compartida: un solo algoritmo; el nombre privado se conserva
# temporalmente para las llamadas internas y las pruebas existentes.
segmentos_se_cruzan = _crosses
