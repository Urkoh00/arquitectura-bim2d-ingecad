# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: Sólidos 3D cerrados a partir de las huellas: prismas, muros con huecos y volumen exacto.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Closed boundary solids from the junction footprints (pure Python).

A wall is a 2.5D cell complex: its footprint pieces are cut by the opening
jambs (planes across the axis) and each cell keeps the z-intervals of
material left by the openings above/below it. The boundary of the union is
built face by face: coplanar faces of neighbouring cells are glued, faces
shared by two cells cancel (no internal faces), and T-junctions are fixed so
every edge borders exactly two faces. The output is what IngeTrazo's
``core.bim.face_set_volume`` calls *watertight*.

The volume is known exactly (sum of cell area x height) and is returned to
check the mesh against.
Partial niches also split cells at their transverse back plane; only cells
inside that depth lose material. This keeps the wall's residual thickness.
"""
from __future__ import annotations

from .tolerancias import (
    SOLDADURA_SOLIDOS,
)

import math

from . import polygon as P
from .soldadura import Soldador



def _cells(pieces, wall_frame, base, height, openings, spec=None):
    """[(convex_polygon, [(z0, z1), ...])] for one wall (``spec``: the
    junctions.Wall, needed for a curved wall: its jambs are radial)."""
    openings=[o for o in openings if o.get("cabinet_mode")!="adosado"]
    a, u = wall_frame
    curved = getattr(spec, "curved", False)
    cuts = sorted({float(o["offset"]) for o in openings} |
                  {float(o["offset"]) + float(o["width"]) for o in openings})
    regions = list(pieces)
    for s in cuts:
        if curved:
            p = spec.point(s, 0.0)
            t = spec.tangent(s)
            d = (-t[1], t[0])                  # the radius through the jamb
        else:
            p = (a[0] + u[0] * s, a[1] + u[1] * s)
            d = (-u[1], u[0])                  # line across the axis
        nxt = []
        for reg in regions:
            left = P.clip_halfplane(reg, p, d)                 # s <= cut
            right = P.clip_halfplane(reg, p, (-d[0], -d[1]))   # s >= cut
            nxt.extend(x for x in (left, right) if x)
        regions = nxt
    partial=[o for o in openings if o.get('cabinet')]
    if partial:
        from .cortes_huecos import cut_band
        for o in partial:
            for transverse in cut_band(spec,o):
                p=spec.point(0,transverse);nxt=[]
                for reg in regions:
                    nxt.extend(x for x in (P.clip_halfplane(reg,p,u),
                        P.clip_halfplane(reg,p,(-u[0],-u[1])))if x)
                regions=nxt
    cells = []
    for reg in regions:
        cx = sum(q[0] for q in reg) / len(reg)
        cy = sum(q[1] for q in reg) / len(reg)
        s_mid = spec.local((cx, cy))[0] if curved else (cx - a[0]) * u[0] + (cy - a[1]) * u[1]
        intervals = [(0.0, height)]
        for o in openings:
            s0 = float(o["offset"])
            s1 = s0 + float(o["width"])
            if s0 < s_mid < s1:
                if o.get('cabinet'):
                    lo,hi=cut_band(spec,o);across=spec.local((cx,cy))[1]
                    if not lo-1e-9<across<hi+1e-9:continue
                z0 = float(o["sill"])
                z1 = z0 + float(o["height"])
                intervals = _minus(intervals, z0, z1)
        for z0, z1 in intervals:
            if z1 - z0 > 1e-9:
                cells.append((reg, (base + z0, base + z1)))
    return cells


def _minus(intervals, z0, z1):
    out = []
    for a, b in intervals:
        if z1 <= a or z0 >= b:
            out.append((a, b))
            continue
        if z0 > a:
            out.append((a, z0))
        if z1 < b:
            out.append((z1, b))
    return out


def _prism_faces(reg, z0, z1):
    """(plane_key, orientation, 2D convex polygon in plane coords)."""
    out = [(("z", z0), -1, list(reg)),
           (("z", z1), +1, list(reg))]
    n = len(reg)
    for i in range(n):
        p, q = reg[i], reg[(i + 1) % n]
        dx, dy = q[0] - p[0], q[1] - p[1]
        ln = math.hypot(dx, dy)
        if ln < 1e-12:
            continue
        nx, ny = dy / ln, -dx / ln               # outward for a ccw region
        sign = 1
        if nx < -1e-12 or (abs(nx) <= 1e-12 and ny < 0):
            nx, ny, sign = -nx, -ny, -1          # canonical normal
        c = nx * p[0] + ny * p[1]
        e1 = (-ny, nx)                            # e1 x z == canonical normal
        t0 = e1[0] * p[0] + e1[1] * p[1]
        t1 = e1[0] * q[0] + e1[1] * q[1]
        lo, hi = sorted((t0, t1))
        rect = [(lo, z0), (hi, z0), (hi, z1), (lo, z1)]
        out.append((("v", nx, ny, c), sign, rect))
    return out


def _planos_verticales(caras):
    """{índice: (plano, signo, rectángulo)} con las caras alineadas en un mismo plano.

    Dos caras comparten plano si los extremos de una están SOBRE el de la otra.
    Comparar normales no basta: en una cara de 5 cm, 1e-9 m de ruido es un giro
    que a 12 m del origen separa los planos y deja una pared interna. Se empieza
    por las más largas, que son las que mejor definen el plano."""
    orden = sorted((i for i, c in enumerate(caras) if c[0][0] == "v"),
                   key=lambda i: caras[i][2][0][0] - caras[i][2][1][0])
    planos, salida = [], {}
    for i in orden:
        plano, signo, rect = caras[i]
        p, q = _to3d(plano, rect[0]), _to3d(plano, rect[1])
        for otro in planos:
            _v, nx, ny, c = otro
            if (abs(nx * p[0] + ny * p[1] - c) <= SNAP / 2
                    and abs(nx * q[0] + ny * q[1] - c) <= SNAP / 2
                    and abs(nx * plano[2] - ny * plano[1]) < 0.1):
                if nx * plano[1] + ny * plano[2] < 0:
                    signo = -signo
                lo, hi = sorted((nx * p[1] - ny * p[0], nx * q[1] - ny * q[0]))
                z0, z1 = rect[0][1], rect[2][1]
                rect = [(lo, z0), (hi, z0), (hi, z1), (lo, z1)]
                plano = otro
                break
        else:
            planos.append(plano)
        salida[i] = (plano, signo, rect)
    return salida


def _to3d(plane, pt):
    if plane[0] == "z":
        return (pt[0], pt[1], plane[1])
    _v, nx, ny, c = plane
    e1 = (-ny, nx)
    return (nx * c + e1[0] * pt[0], ny * c + e1[1] * pt[0], pt[1])


def boundary(cells):
    """Watertight faces of the union of cells: [(outer, [holes])], each loop
    a list of (x, y, z), counter-clockwise seen from outside.

    Se calcula en coordenadas locales: se resta un origen de metros enteros
    junto a las celdas y se suma al final. Lejos del origen (coordenadas UTM
    de cientos de kilómetros) un double solo conserva ~1e-10 m, y los
    recortes 2D y los planos acumulaban ahí diferencias que dejaban caras
    internas o vértices duplicados; en local el mismo punto sale siempre
    igual y el resultado vuelve a coordenadas absolutas de forma
    determinista."""
    cells = list(cells)
    if not cells:
        return []
    ox = math.floor(min(q[0] for reg, _z in cells for q in reg))
    oy = math.floor(min(q[1] for reg, _z in cells for q in reg))
    if not ox and not oy:
        return _boundary_local(cells)
    local = [([(q[0] - ox, q[1] - oy) for q in reg], z) for reg, z in cells]
    back = {}

    def absolute(v):
        key = id(v)
        if key not in back:
            back[key] = (v[0] + ox, v[1] + oy, v[2])
        return back[key]
    return [([absolute(v) for v in outer], [[absolute(v) for v in h] for h in holes])
            for outer, holes in _boundary_local(local)]


def _boundary_local(cells):
    planes = {}
    exact = {}
    # caras del mismo plano: se agrupan con tolerancia, no por redondeo (un
    # plano a ambos lados de una frontera de round() dejaba una cara interna)
    horizontal = Soldador()
    caras = [cara for reg, (z0, z1) in cells for cara in _prism_faces(reg, z0, z1)]
    verticales = _planos_verticales(caras)
    for i, (plane, sign, poly) in enumerate(caras):
        if plane[0] == "z":
            k = ("z", horizontal.indice((plane[1], 0.0, 0.0)))
        else:
            plane, sign, poly = verticales[i]
            k = plane
        exact.setdefault(k, plane)            # first exact plane wins
        planes.setdefault(k, ([], []))[0 if sign > 0 else 1].append(P.ccw(poly))
    faces = []
    # vértices iguales calculados por dos caminos: se unen con tolerancia, no
    # por redondeo (geom/soldadura.py explica por qué round() no basta)
    # La misma tolerancia que _snap: lo que se unió en planta se une en 3D (TAREA 2, A2).
    canon = Soldador(SNAP).punto
    for k, (plus, minus) in planes.items():
        plane = exact[k]
        net_p = plus
        for m in minus:
            net_p = [x for pc in net_p for x in P.convex_difference(pc, m)]
        net_m = minus
        for p in plus:
            net_m = [x for pc in net_m for x in P.convex_difference(pc, p)]
        for pieces, sign in ((net_p, 1), (net_m, -1)):
            if not pieces:
                continue
            for outer, holes in P.merge(pieces):
                loops = [outer] + holes
                if sign < 0:
                    loops = [list(reversed(l)) for l in loops]
                loops3 = [_clean_loop([canon(_to3d(plane, q)) for q in l]) for l in loops]
                if len(loops3[0]) < 3:
                    continue
                faces.append((loops3[0], [h for h in loops3[1:] if len(h) >= 3]))
    return _fix_tjunctions(faces)


def _clean_loop(loop):
    """El lazo sin vértices repetidos seguidos ni «púas» A→B→A.

    Tras soldar, dos líneas que solo diferían en el ruido de los recortes
    (~1e-10 m, de los cálculos en coordenadas absolutas) son la misma: un
    contorno que subía por una y bajaba por la otra queda como una púa sin
    anchura, que no es frontera de nada y hacía ver vértices repetidos."""
    out = list(loop)
    changed = True
    while changed and len(out) >= 3:
        changed = False
        n = len(out)
        for i in range(n):
            if out[i] is out[(i + 1) % n]:               # repetido seguido
                del out[(i + 1) % n]
                changed = True
                break
            if out[(i - 1) % n] is out[(i + 1) % n]:     # púa A→B→A
                for j in sorted({i, (i + 1) % n}, reverse=True):
                    del out[j]
                changed = True
                break
    return out if len(out) >= 3 else []


def _fix_tjunctions(faces):
    verts = {}
    for outer, holes in faces:
        for loop in (outer, *holes):
            for v in loop:
                verts[v] = v                # ya soldados por canon: el valor exacto basta
    import bisect
    vlist = sorted(verts.values())          # por x: solo se prueban los de la caja de la arista
    xs = [v[0] for v in vlist]

    def refine(loop):
        out = []
        n = len(loop)
        for i in range(n):
            a, b = loop[i], loop[(i + 1) % n]
            out.append(a)
            d = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
            ll = d[0] ** 2 + d[1] ** 2 + d[2] ** 2
            if ll < 1e-24:
                continue
            mids = []
            caja = [(min(p, q) - SNAP, max(p, q) + SNAP) for p, q in zip(a, b)]
            for v in vlist[bisect.bisect_left(xs, caja[0][0]):bisect.bisect_right(xs, caja[0][1])]:
                if not (caja[1][0] <= v[1] <= caja[1][1] and caja[2][0] <= v[2] <= caja[2][1]):
                    continue
                w = (v[0] - a[0], v[1] - a[1], v[2] - a[2])
                t = (w[0] * d[0] + w[1] * d[1] + w[2] * d[2]) / ll
                if not 1e-9 < t < 1 - 1e-9:
                    continue
                cx = w[1] * d[2] - w[2] * d[1]
                cy = w[2] * d[0] - w[0] * d[2]
                cz = w[0] * d[1] - w[1] * d[0]
                if (cx * cx + cy * cy + cz * cz) / ll < SNAP * SNAP:
                    mids.append((t, v))
            out.extend(v for _t, v in sorted(mids))
        return out

    return [(refine(o), [refine(h) for h in hs]) for o, hs in faces]


def face_volume(faces):
    """Divergence-theorem volume of closed faces with holes."""
    faces = list(faces)
    if not faces:
        return 0.0
    origin = faces[0][0][0]
    terms = []
    for outer, holes in faces:
        local = [[tuple(p[i]-origin[i] for i in range(3)) for p in loop] for loop in [outer]+holes]
        n,a = _newell(local[0])
        if a < 1e-18:
            continue
        net = a - math.fsum(_newell(h)[1] for h in local[1:])
        terms.append(math.fsum(n[i]*local[0][0][i] for i in range(3))*net/3.0)
    return math.fsum(terms)


def normal_newell(loop):
    """Normal newell; comparte la implementación usada por las órdenes."""
    nx = ny = nz = 0.0
    m = len(loop)
    for i in range(m):
        x0, y0, z0 = loop[i]
        x1, y1, z1 = loop[(i + 1) % m]
        nx += (y0 - y1) * (z0 + z1)
        ny += (z0 - z1) * (x0 + x1)
        nz += (x0 - x1) * (y0 + y1)
    ln = math.sqrt(nx * nx + ny * ny + nz * nz)
    if ln == 0:
        return (0.0, 0.0, 0.0), 0.0
    return (nx / ln, ny / ln, nz / ln), ln / 2.0

# Alias interno conservado para los módulos que aún usan este nombre.
_newell = normal_newell


SNAP = SOLDADURA_SOLIDOS     # m: vertices closer than this are one (IngeTrazo keeps float32 positions)


def _snap(cells, tol=SNAP):
    """Merge the vertices of the cells that lie closer than ``tol``: a cut
    (a jamb) landing a fraction of a micrometre from a vertex of a curved
    face would otherwise leave two points that single precision fuses,
    and the solid would no longer be closed."""
    grid = {}

    def rep(q):
        gx, gy = int(math.floor(q[0] / tol)), int(math.floor(q[1] / tol))
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for r in grid.get((gx + dx, gy + dy), ()):
                    if math.dist(r, q) <= tol:
                        return r
        grid.setdefault((gx, gy), []).append(q)
        return q
    out = []
    for reg, z in cells:
        poly = P.dedupe([rep(tuple(q)) for q in reg])
        if len(poly) >= 3 and abs(P.area(poly)) > 1e-12:
            out.append((poly, z))
    return out


LEJOS_DEL_ORIGEN = 1000.0   # m: a partir de aquí se calcula en un origen local


def _origen_local(pieces):
    """Origen entero junto a la huella. Restarlo es exacto en double y deja los
    recortes en coordenadas pequeñas: en UTM el ruido pasa de ~1e-9 m a ~1e-15 m
    y los recortes coplanares ya no dejan astillas (sólidos estancos)."""
    xs = [q[0] for pc in pieces for q in pc]
    ys = [q[1] for pc in pieces for q in pc]
    if not xs:
        return (0, 0)
    o = (math.floor(min(xs)), math.floor(min(ys)))
    # Cerca del origen el ruido ya es despreciable: el cálculo no cambia.
    return o if max(abs(o[0]), abs(o[1])) >= LEJOS_DEL_ORIGEN else (0, 0)


def _desplazar(q, o):
    return (q[0] - o[0], q[1] - o[1])


def _spec_local(spec, o):
    """El mismo muro (recto o curvo) expresado en el origen local ``o``."""
    if spec is None or not (o[0] or o[1]):
        return spec
    from .junctions import Wall
    local = Wall(spec.id, _desplazar(spec.a, o), _desplazar(spec.b, o), spec.thickness,
                 spec.reference, spec.priority, spec.order, spec.bulge)
    local.lo, local.hi = spec.lo, spec.hi          # conserva una banda ajustada (proxy)
    return local


def _a_absolutas(faces, o):
    """Devuelve las caras a coordenadas absolutas. Un mismo vértice (identidad) da
    siempre el mismo resultado, para que la soldadura posterior siga siendo exacta."""
    if not (o[0] or o[1]):
        return faces
    vuelta = {}

    def absoluta(v):
        clave = id(v)
        if clave not in vuelta:
            vuelta[clave] = (v[0] + o[0], v[1] + o[1], v[2])
        return vuelta[clave]
    return [([absoluta(v) for v in outer], [[absoluta(v) for v in h] for h in holes])
            for outer, holes in faces]


def wall_solid(pieces, a, u, base, height, openings=(), spec=None):
    """(faces, exact_volume) of one wall from its junction footprint.

    Se calcula en un origen local entero (``_origen_local``) y las caras vuelven a
    absolutas al final: los proyectos en UTM dan sólidos estancos."""
    o = _origen_local(pieces)
    local = [[_desplazar(q, o) for q in pc] for pc in pieces]
    cells = _snap(_cells(local, (_desplazar(a, o), u), float(base), float(height),
                         list(openings), _spec_local(spec, o)))
    vol = sum(P.area(reg) * (z1 - z0) for reg, (z0, z1) in cells)
    return _a_absolutas(boundary(cells), o), vol


def layered_wall_solid(bands, spec, base, openings=()):
    """Boundary of one element with piecewise-constant sections in Z (origen local)."""
    o = _origen_local([pc for _lo, _hi, g in bands for pc in g['pieces']])
    sl = _spec_local(spec, o)
    cells=[]
    for lo,hi,geometry in bands:
        shifted=[dict(op,sill=float(base)+float(op['sill'])-lo) for op in openings]
        piezas=[[_desplazar(q, o) for q in pc] for pc in geometry['pieces']]
        cells.extend(_cells(piezas,(sl.a,sl.u),lo,hi-lo,shifted,sl))
    cells=_snap(cells)
    return _a_absolutas(boundary(cells),o),math.fsum(P.area(poly)*(hi-lo) for poly,(lo,hi) in cells)


def prism_solid(polygon, base, height):
    poly = P.dedupe(P.ccw([tuple(map(float, q[:2])) for q in polygon]))
    cells = [(pc, (float(base), float(base) + float(height))) for pc in P.convex_parts(poly)]
    return boundary(cells), P.area(poly) * float(height)


def opening_box(a, u, n, lo, hi, opening, base):
    """Void volume of an opening as a closed box (IfcOpeningElement body)."""
    s0 = float(opening["offset"])
    s1 = s0 + float(opening["width"])
    z0 = float(base) + float(opening["sill"])
    z1 = z0 + float(opening["height"])

    def pt(s, off):
        return (a[0] + u[0] * s + n[0] * off, a[1] + u[1] * s + n[1] * off)
    reg = P.ccw([pt(s0, lo), pt(s1, lo), pt(s1, hi), pt(s0, hi)])
    return boundary([(reg, (z0, z1))])


# API compartida: un solo algoritmo; el nombre privado se conserva
# temporalmente para las llamadas internas y las pruebas existentes.
origen_local = _origen_local
a_absolutas = _a_absolutas
desplazar_punto = _desplazar
especificacion_local = _spec_local
soldar_celdas = _snap
resolver_uniones_en_t = _fix_tjunctions
