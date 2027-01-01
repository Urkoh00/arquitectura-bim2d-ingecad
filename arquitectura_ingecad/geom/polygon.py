# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: Núcleo de polígonos (Python puro): área, recorte por semiplano, trozos convexos, unión y
#   resta.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Planar polygon kernel for Arquitectura (pure Python, no host imports).

Small and deterministic on purpose: architectural footprints are built from
straight wall strips, so every boolean needed here reduces to clipping CONVEX
pieces by half-planes (Sutherland-Hodgman). Non-convex inputs are first cut
into triangles (ear clipping), results are glued back into loops by edge
cancellation. No fuzzy snapping: coordinates are compared with an explicit
``KEY`` precision (1e-9 m) only to recognise the SAME computed point.

All polygons are lists of (x, y) tuples; outer loops counter-clockwise,
holes clockwise.
"""
from __future__ import annotations

from .tolerancias import (
    ALINEACION_VERTICES,
    AREA_RESIDUAL_POLIGONO,
)

import logging
import math

from .soldadura import TOLERANCIA, Soldador

EPS_AREA = AREA_RESIDUAL_POLIGONO   # m2: pieces smaller than this are numerical dust
ALINEADO = ALINEACION_VERTICES    # m: un vértice a esta distancia de la cuerda de sus vecinos no es un quiebro


def mismo_punto(p, q):
    """Dos puntos 2D coinciden si distan como mucho TOLERANCIA (sin round())."""
    return math.dist((p[0], p[1]), (q[0], q[1])) <= TOLERANCIA


def mismo_anillo(primero, segundo):
    """Coincidencia cíclica sin depender del vértice inicial ni del sentido.

    Solo compara: nunca desplaza ni redondea los vértices del modelo.
    """
    if not primero or len(primero) != len(segundo):
        return False
    for puntos in (list(segundo), list(reversed(segundo))):
        for inicio, punto in enumerate(puntos):
            if mismo_punto(primero[0], punto) and all(
                mismo_punto(vertice, puntos[(inicio + indice) % len(puntos)])
                for indice, vertice in enumerate(primero)
            ):
                return True
    return False


class Claves:
    """Identidad de vértices por soldadura, sin fronteras de redondeo: una
    instancia por operación (boundary_edges, loops_from_edges)."""

    def __init__(self):
        self._soldador = Soldador()

    def __call__(self, p):
        return self._soldador.indice((float(p[0]), float(p[1]), 0.0))


def key(p):
    """Compatibilidad: clave estable de un punto aislado. El núcleo ya no la usa
    para identificar vértices (usa ``Claves``/``mismo_punto``)."""
    return (float(p[0]), float(p[1]))


def cross(a, b):
    return a[0] * b[1] - a[1] * b[0]


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1])


def add(a, b):
    return (a[0] + b[0], a[1] + b[1])


def mul(a, s):
    return (a[0] * s, a[1] * s)


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1]


def area(poly):
    """Signed area (positive when counter-clockwise)."""
    if not poly:
        return 0.0
    ox, oy = poly[0]
    terms = []
    for i, (x0,y0) in enumerate(poly):
        x1,y1 = poly[(i+1)%len(poly)]
        terms.append((x0-ox)*(y1-oy) - (x1-ox)*(y0-oy))
    return math.fsum(terms)/2.0


def ccw(poly):
    return list(poly) if area(poly) >= 0 else list(reversed(poly))


def dedupe(poly):
    """Drop repeated consecutive points and collinear middle points."""
    pts = []
    for p in poly:
        if not pts or not mismo_punto(p, pts[-1]):
            pts.append(p)
    if len(pts) > 1 and mismo_punto(pts[0], pts[-1]):
        pts.pop()
    changed = True
    while changed and len(pts) >= 3:
        changed = False
        for i in range(len(pts)):
            a, b, c = pts[i - 1], pts[i], pts[(i + 1) % len(pts)]
            ab, bc = sub(b, a), sub(c, b)
            lab, lbc = math.hypot(*ab), math.hypot(*bc)
            degenerate = lab < 1e-12 or lbc < 1e-12
            # Alineado: por ángulo o porque apenas se separa de la cuerda a–c. Solo por
            # ángulo, 1e-9 m de ruido en un tramo corto era un quiebro y daba astillas.
            giro = abs(cross(ab, bc))
            straight = dot(ab, bc) > 0 and (giro <= 1e-9 * lab * lbc or giro <= ALINEADO * math.dist(a, c))
            if degenerate or straight:
                pts.pop(i)
                changed = True
                break
    return pts


def is_convex(poly):
    n = len(poly)
    if n < 3:
        return False
    sign = 0
    for i in range(n):
        c = cross(sub(poly[(i + 1) % n], poly[i]), sub(poly[(i + 2) % n], poly[(i + 1) % n]))
        if abs(c) < 1e-14:
            continue
        s = 1 if c > 0 else -1
        if sign == 0:
            sign = s
        elif s != sign:
            return False
    return True


def clip_halfplane(poly, p, d):
    """Part of convex ``poly`` on the LEFT of the directed line p + t*d
    (boundary included). Intersection points are computed from the clipped
    edge's own endpoints, so two clips by the same line agree exactly."""
    out = []
    n = len(poly)
    if n == 0:
        return out
    side = [cross(d, sub(q, p)) for q in poly]
    scale = math.hypot(*d) * 1e-12
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        sa, sb = side[i], side[(i + 1) % n]
        ina, inb = sa >= -scale, sb >= -scale
        if ina:
            out.append(a)
        if ina != inb and abs(sa - sb) > 0:
            t = sa / (sa - sb)
            if 0.0 < t < 1.0:
                out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    out = dedupe(out)
    return out if len(out) >= 3 and area(out) > EPS_AREA else []


def convex_intersection(a, b):
    """Intersection of two convex counter-clockwise polygons."""
    out = list(a)
    n = len(b)
    for i in range(n):
        if not out:
            return []
        p, q = b[i], b[(i + 1) % n]
        out = clip_halfplane(out, p, sub(q, p))
    return out


def convex_difference(subject, clipper):
    """``subject - clipper`` for convex ccw polygons, as convex pieces that
    do not overlap each other.

    Si no se tocan, ``subject`` vuelve entero: partirlo por las rectas de un
    pilar que está a varios metros prolonga su error de giro y deja astillas."""
    pieces = []
    remaining = list(subject)
    n = len(clipper)
    for i in range(n):
        if not remaining:
            break
        p, q = clipper[i], clipper[(i + 1) % n]
        d = sub(q, p)
        outside = clip_halfplane(remaining, q, mul(d, -1.0))   # right side
        if outside:
            pieces.append(outside)
        remaining = clip_halfplane(remaining, p, d)
    if len(pieces) > 1 and (not remaining or 2 * area(remaining) <= ALINEADO * sum(
            math.dist(remaining[i - 1], remaining[i]) for i in range(len(remaining)))):
        return [list(subject)]
    return pieces


def triangulate(poly):
    """Ear clipping of a simple polygon (ccw result triangles)."""
    pts = dedupe(ccw(poly))
    if len(pts) < 3:
        return []
    if is_convex(pts):
        return [pts]
    tris = []
    idx = list(range(len(pts)))
    # only a reflex vertex can lie inside an ear, and clipping never makes a
    # convex vertex reflex: the initial reflex ones are enough to test
    m = len(pts)
    reflex = [j for j in range(m)
              if cross(sub(pts[j], pts[j - 1]), sub(pts[(j + 1) % m], pts[j])) <= 1e-14]
    alive = set(idx)
    guard = 0
    while len(idx) > 3 and guard < 10000:
        guard += 1
        for k in range(len(idx)):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            a, b, c = pts[i0], pts[i1], pts[i2]
            if cross(sub(b, a), sub(c, b)) <= 1e-14:
                continue
            tri = [a, b, c]
            if any(_inside_tri(pts[j], tri) for j in reflex if j not in (i0, i1, i2) and j in alive):
                continue
            tris.append(tri)
            alive.discard(idx.pop(k))
            break
        else:
            break
    if len(idx) == 3:
        tri = [pts[i] for i in idx]
        if area(tri) > EPS_AREA:
            tris.append(tri)
    return tris


def _inside_tri(p, tri):
    a, b, c = tri
    # A reflex vertex ON an ear diagonal also blocks that ear. Otherwise
    # an L-shaped outline can produce overlapping triangles and excess area.
    return (cross(sub(b, a), sub(p, a)) >= -1e-14 and cross(sub(c, b), sub(p, b)) >= -1e-14
            and cross(sub(a, c), sub(p, c)) >= -1e-14)


def convex_parts(poly):
    poly = dedupe(ccw(poly))
    return [poly] if is_convex(poly) else triangulate(poly)


def subtract(pieces, clipper_poly):
    """Convex ``pieces`` minus an arbitrary simple polygon."""
    for part in convex_parts(clipper_poly):
        nxt = []
        for piece in pieces:
            nxt.extend(convex_difference(piece, part))
        pieces = nxt
    return pieces


def bbox(pieces):
    """(xmin, ymin, xmax, ymax) of polygons, or None when there are none."""
    xs = [p[0] for poly in pieces for p in poly]
    ys = [p[1] for poly in pieces for p in poly]
    return (min(xs), min(ys), max(xs), max(ys)) if xs else None


def boxes_apart(ba, bb, eps=1e-9):
    return (ba is None or bb is None or ba[2] < bb[0] - eps or bb[2] < ba[0] - eps
            or ba[3] < bb[1] - eps or bb[3] < ba[1] - eps)


def overlap_area(pieces_a, pieces_b):
    """Area common to two sets of convex pieces. The boxes go first: a
    curved wall is dozens of pieces, and most pairs of pieces are far apart
    (placing a door in a plan with two curved walls took a second)."""
    if boxes_apart(bbox(pieces_a), bbox(pieces_b)):
        return 0.0
    boxes_b = [(b, bbox([b])) for b in pieces_b]
    s = 0.0
    for a in pieces_a:
        box_a = bbox([a])
        for b, box_b in boxes_b:
            if boxes_apart(box_a, box_b):
                continue
            inter = convex_intersection(a, b)
            if inter:
                s += area(inter)
    return s


# -- gluing pieces back into loops --------------------------------------------------------

def _split_edges(edges, points):
    """Split directed edges at any of ``points`` lying strictly inside them.
    La distancia admitida es la misma con la que se sueldan los vértices: con una
    menor, un vértice desviado 1e-9 m no partía la arista y dos recintos se fundían.
    The points are sorted by x and only those in the edge's box are tried
    (the same result; a plan with curved walls has hundreds of each)."""
    import bisect
    pts = sorted(points)
    xs = [p[0] for p in pts]
    out = []
    for a, b in edges:
        d = sub(b, a)
        ll = dot(d, d)
        if ll < 1e-24:
            continue
        cuts = []
        length = math.sqrt(ll)
        lo = bisect.bisect_left(xs, min(a[0], b[0]) - 1e-6)
        hi = bisect.bisect_right(xs, max(a[0], b[0]) + 1e-6)
        ymin, ymax = min(a[1], b[1]) - 1e-6, max(a[1], b[1]) + 1e-6
        for p in pts[lo:hi]:
            if not ymin <= p[1] <= ymax:
                continue
            t = dot(sub(p, a), d) / ll
            if 1e-9 < t < 1 - 1e-9 and abs(cross(d, sub(p, a))) / length <= TOLERANCIA:
                cuts.append((t, p))
        cuts.sort()
        prev = a
        for _t, p in cuts:
            if not mismo_punto(p, prev):
                out.append((prev, p))
            prev = p
        if not mismo_punto(b, prev):
            out.append((prev, b))
    return out


def boundary_edges(pieces, tags=None):
    """Directed boundary edges of the union of NON-OVERLAPPING pieces.

    ``tags`` (one per piece) travel with each edge; an edge shared by two
    pieces cancels whatever their tags. Returns [(a, b, tag), ...]."""
    tags = tags if tags is not None else [None] * len(pieces)
    key = Claves()
    allpts = {key(p): p for pc in pieces for p in pc}
    pts = list(allpts.values())
    edges = {}
    for pc, tag in zip(pieces, tags):
        raw = [(pc[i], pc[(i + 1) % len(pc)]) for i in range(len(pc))]
        for a, b in _split_edges(raw, pts):
            ka, kb = key(a), key(b)
            if (kb, ka) in edges:
                edges[(kb, ka)].pop()
                if not edges[(kb, ka)]:
                    del edges[(kb, ka)]
            else:
                edges.setdefault((ka, kb), []).append((a, b, tag))
    return [e for lst in edges.values() for e in lst]


def loops_from_edges(edges):
    """Chain directed edges into closed loops (each edge used once)."""
    key = Claves()
    nxt = {}
    for a, b, *_ in edges:
        nxt.setdefault(key(a), []).append((a, b))
    loops = []
    while nxt:
        k0 = next(iter(nxt))
        a, b = nxt[k0].pop()
        if not nxt[k0]:
            del nxt[k0]
        loop = [a]
        cur = b
        guard = 0
        while key(cur) != key(loop[0]) and guard < 100000:
            guard += 1
            loop.append(cur)
            cand = nxt.get(key(cur))
            if not cand:
                # Antes se cerraba en silencio: queda constancia del contorno abierto.
                logging.getLogger(__name__).warning(
                    "Contorno abierto al unir piezas: vértice sin continuación en %r", cur)
                break
            # at a vertex used twice, take the sharpest left turn
            if len(cand) > 1:
                din = sub(cur, loop[-2])
                cand.sort(key=lambda e: -math.atan2(cross(din, sub(e[1], e[0])),
                                                   dot(din, sub(e[1], e[0]))))
            a2, b2 = cand.pop(0)
            if not cand:
                del nxt[key(cur)]
            cur = b2
        loop = dedupe(loop)
        if len(loop) >= 3 and abs(area(loop)) > EPS_AREA:
            loops.append(loop)
    return loops


def merge(pieces):
    """Union of non-overlapping pieces -> [(outer_ccw, [holes_cw])]."""
    loops = loops_from_edges(boundary_edges(pieces))
    outers = [l for l in loops if area(l) > 0]
    holes = [l for l in loops if area(l) < 0]
    result = [(o, []) for o in outers]
    for h in holes:
        probe = _interior_probe(h)
        best = None
        for i, (o, _hs) in enumerate(result):
            if point_in_polygon(probe, o) and (best is None or area(o) < area(result[best][0])):
                best = i
        if best is not None:
            result[best][1].append(h)
    return result


def _interior_probe(loop):
    a, b = loop[0], loop[1]
    m = mul(add(a, b), 0.5)
    d = sub(b, a)
    n = (-d[1], d[0])
    ln = math.hypot(*n) or 1.0
    s = 1e-7 / ln
    # for a cw hole the material side is on the left of its edges
    return (m[0] + n[0] * s, m[1] + n[1] * s) if area(loop) > 0 else (m[0] - n[0] * s, m[1] - n[1] * s)


def point_in_polygon(pt, poly):
    x, y = pt
    inside = False
    n = len(poly)
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        if (a[1] > y) != (b[1] > y):
            xx = a[0] + (y - a[1]) * (b[0] - a[0]) / (b[1] - a[1])
            if xx > x:
                inside = not inside
    return inside


def line_intersection(p, d, q, e):
    """Intersection of p + s*d and q + t*e, or None when parallel."""
    den = cross(d, e)
    if abs(den) < 1e-12 * math.hypot(*d) * math.hypot(*e):
        return None
    s = cross(sub(q, p), e) / den
    return (p[0] + d[0] * s, p[1] + d[1] * s)


# API compartida: un solo algoritmo; el nombre privado se conserva
# temporalmente para las llamadas internas y las pruebas existentes.
punto_de_sondeo_interior = _interior_probe
