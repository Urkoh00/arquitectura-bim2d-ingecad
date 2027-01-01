# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: LINEASAMURO: de un plano antiguo dibujado con líneas a muros y carpinterías BIM.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""LINEASAMURO: an old plan drawn with lines becomes BIM walls and openings.

Two clicks frame the part of the plan to convert. Inside the window, pairs
of parallel lines a wall thickness apart (between the minimum and maximum
thickness) are read as the two faces of a wall; a gap of an opening's size
is an opening, a door when a swing is drawn in it, a window when glazing is
drawn, a plain gap otherwise. The reading is done by ``vendor.walldetect``
(from cad2ingetrazo, GPL-3.0-or-later).

The walls are created on their axis with the thickness found, the openings
with their position, width, hinge and side, and everything regenerated in
ONE undo step. The original lines are moved to a switched-off layer
(«ARQ-PLANO-ORIGEN») so that they do not double the new contour; option B
erases them instead, C keeps them where they are.
"""
from __future__ import annotations

import math

from tools.base import Tool

from .architectural import metadata
from .entrada_revisada import cargar_procedencia, es_capa_revisada, ruta_contigua
from .incidencias_ejecucion import ERRORES_DATOS, ERRORES_ORDEN

ORIGIN_LAYER = "ARQ-PLANO-ORIGEN"
SAGITTA = 0.01          # m: arcs flattened this finely for the swing reading


def _num(text):
    v = float(str(text).strip().replace(",", "."))
    if not math.isfinite(v):
        raise ValueError("medida no finita")
    return v


def _flatten(c, r, a0, a1):
    step = 2 * math.acos(max(-1.0, 1 - SAGITTA / r)) if r > SAGITTA else (a1 - a0)
    n = max(2, int(math.ceil((a1 - a0) / max(step, 1e-3))))
    pts = [(c[0] + r * math.cos(a0 + (a1 - a0) * k / n), c[1] + r * math.sin(a0 + (a1 - a0) * k / n))
           for k in range(n + 1)]
    return [(p[0], p[1], q[0], q[1]) for p, q in zip(pts, pts[1:])]


#: entity types read as plan lines. POLYLINE is the heavy 2D polyline of
#: DXF R12 and earlier (plans drawn since the 1980s); 3D ones are not read.
LINE_TYPES = ("LINE", "LWPOLYLINE", "POLYLINE", "ARC", "CIRCLE")
_SPLINE_FRAME = 16        # VERTEX flag: control point of a spline-fit polyline


def polyline_vertices(entity):
    """([(x, y, bulge)], closed) of an LWPOLYLINE or a 2D POLYLINE, or None
    for any other entity (3D polylines and meshes included). The control
    frame of a spline-fit POLYLINE is skipped: its fitted vertices are drawn."""
    t = entity.dxftype()
    if t == "LWPOLYLINE":
        return [tuple(map(float, p)) for p in entity.get_points("xyb")], bool(entity.closed)
    if t == "POLYLINE" and entity.is_2d_polyline:
        pts = [(float(v.dxf.location.x), float(v.dxf.location.y), float(v.dxf.get("bulge", 0.0)))
               for v in entity.vertices if not v.dxf.get("flags", 0) & _SPLINE_FRAME]
        return pts, bool(entity.is_closed)
    return None


def piezas_de_entidad(entity):
    """([(x0, y0, x1, y1)] straight pieces, [(centre, r, a0, a1)] arcs, the
    angles in radians counter-clockwise, a0 < a1) of a LINE, ARC, LWPOLYLINE
    or 2D POLYLINE (whose bulged segments are arcs)."""
    t = entity.dxftype()
    if t == "LINE":
        a, b = entity.dxf.start, entity.dxf.end
        return [(a.x, a.y, b.x, b.y)], []
    if t == "ARC":
        c, r = entity.dxf.center, float(entity.dxf.radius)
        a0, a1 = math.radians(entity.dxf.start_angle), math.radians(entity.dxf.end_angle)
        if a1 <= a0:
            a1 += 2 * math.pi
        return [], [((c.x, c.y), r, a0, a1)]
    polyline = polyline_vertices(entity)
    if polyline is not None:
        from .geom import curves as CV
        pts, closed = polyline
        if closed and len(pts) > 2:
            pts.append(pts[0])
        segs, arcs = [], []
        for p, q in zip(pts, pts[1:]):
            if abs(p[2]) < 1e-9 or math.dist(p[:2], q[:2]) < 1e-9:
                segs.append((p[0], p[1], q[0], q[1]))
                continue
            c, r, t0, sweep = CV.arc_of(p[:2], q[:2], p[2])
            a0, a1 = (t0, t0 + sweep) if sweep > 0 else (t0 + sweep, t0)
            arcs.append((c, r, a0, a1))
        return segs, arcs
    return [], []

# Alias interno conservado para los módulos que aún usan este nombre.
_pieces = piezas_de_entidad


def segmentos_de_entidad(entity):
    """[(x0, y0, x1, y1)] of a LINE, ARC or polyline (arcs flattened)."""
    segs, arcs = _pieces(entity)
    for c, r, a0, a1 in arcs:
        segs = segs + _flatten(c, r, a0, a1)
    return segs

# Alias interno conservado para los módulos que aún usan este nombre.
_segments = segmentos_de_entidad


#: layer names that say what a plan's lines are (any language the plans
#: are drawn in; lower case, «contains»).  Used only when the operator has
#: not chosen the layers (option K/L/R): with none of them in the window,
#: every layer is read, as before.
WALL_HINTS = ("pared", "muro", "wall", "tabique", "partici", "cerramiento", "fachada", "medianer")
COLUMN_HINTS = ("pilar", "column", "soporte")
CARPENTRY_HINTS = ("carp", "puert", "ventan", "door", "window", "hueco")
#: lines INSIDE a wall (its cavity or insulation): never a wall face
CAVITY_HINTS = ("camara", "cámara", "aislam", "cavity", "insul")
MAX_DEPTH = 4             # blocks inside blocks


def _hint(name, hints):
    n = str(name).lower()
    return any(h in n for h in hints)


#: Bloques que no se pudieron descomponer en la última lectura (se avisan).
OMITIDOS: list = []


def _entities(drawing):
    """(entity, from_block) of the model space and of the blocks inserted in
    it (their entities as placed, read only: a block is never changed)."""
    def walk(insert, depth):
        if es_capa_revisada(insert.dxf.layer):
            return
        try:
            parts = list(insert.virtual_entities())
        except ERRORES_DATOS as exc:  # un bloque ilegible se omite, y se avisa
            aviso = f"Bloque {insert.dxf.name} ({insert.dxf.handle}) no leído: {exc}"
            if aviso not in OMITIDOS:
                OMITIDOS.append(aviso)
            return
        for v in parts:
            if es_capa_revisada(v.dxf.layer):
                continue
            if v.dxftype() == "INSERT":
                if depth < MAX_DEPTH:
                    yield from walk(v, depth + 1)
            elif v.dxftype() in LINE_TYPES:
                yield v, True
    for e in drawing.modelspace():
        if es_capa_revisada(e.dxf.layer):
            continue
        if e.dxftype() == "INSERT":
            if not str(e.dxf.layer).upper().startswith("ARQ"):
                yield from walk(e, 1)
        else:
            yield e, False


def _closed_outline(e):
    """The vertices of a closed polyline or a circle (as a polygon), or None."""
    polyline = polyline_vertices(e)
    if polyline is not None and polyline[1]:
        pts = [p[:2] for p in polyline[0]]
        return pts if len(pts) >= 3 else None
    if e.dxftype() == "CIRCLE":
        c, r = e.dxf.center, float(e.dxf.radius)
        return [(c.x + r * math.cos(2 * math.pi * k / 24), c.y + r * math.sin(2 * math.pi * k / 24))
                for k in range(24)]
    return None


def layers_in(drawing, lo, hi):
    """{layer: number of entities} of the lines inside the window (blocks too)."""
    x0, x1 = sorted((lo[0], hi[0]))
    y0, y1 = sorted((lo[1], hi[1]))
    out = {}
    for e, _v in _entities(drawing):
        if e.dxftype() not in LINE_TYPES or metadata(e):
            continue
        segs = _segments(e) if e.dxftype() != "CIRCLE" else [(e.dxf.center.x, e.dxf.center.y) * 2]
        if segs and all(x0 - 1e-9 <= x <= x1 + 1e-9 and y0 - 1e-9 <= y <= y1 + 1e-9
                        for s in segs for x, y in ((s[0], s[1]), (s[2], s[3]))):
            out[e.dxf.layer] = out.get(e.dxf.layer, 0) + 1
    return out


def choose_layers(present, walls=None, columns=None, carpentry=None):
    """(wall, column, carpentry) layer sets for the window: the ones chosen
    by the operator, else the ones whose names say so, else (walls only)
    every layer -None-, as LINEASAMURO always did.  When the operator chose
    wall layers and none is in the window, walls are an EMPTY set, never
    «every layer»: furniture or dimensions must not become walls (review of
    24-11); the order says so and converts nothing."""
    from .conversion_capas import rol_de_capa

    def pick(chosen, hints, papeles):
        if chosen:
            return {c for c in present if c.lower() in {x.lower() for x in chosen}}
        found = {c for c in present if _hint(c, hints) or rol_de_capa(c) in papeles}
        return found
    w = pick(walls, WALL_HINTS, ("muros", "medianeras", "particiones"))
    if not w and not walls:
        w = None                          # nothing chosen and no name says so
    c = pick(columns, COLUMN_HINTS, ("pilares",))
    k = pick(carpentry, CARPENTRY_HINTS, ("carpinteria", "puertas", "ventanas", "vanos"))
    if w is not None:
        c -= w
        k -= w
    return w, c, k


def collect(drawing, lo, hi, wall_layers=None, column_layers=(), carpentry_layers=()):
    """(wall-face candidates, context, source entities, arcs, columns, block
    entities used) inside the window.  Wall faces come from ``wall_layers``
    (None: every layer); the rest is context for the openings (a door's
    swing, a window's glazing).  Closed outlines on ``column_layers`` are
    columns.  The plugin's own entities are never read; entities inside a
    block are read but never changed (not in ``sources``)."""
    x0, x1 = sorted((lo[0], hi[0]))
    y0, y1 = sorted((lo[1], hi[1]))

    def inside(s):
        return all(x0 - 1e-9 <= x <= x1 + 1e-9 and y0 - 1e-9 <= y <= y1 + 1e-9
                   for x, y in ((s[0], s[1]), (s[2], s[3])))
    faces, context, sources, arcs, columns = [], [], [], [], []
    others = []                           # lines of other layers (party walls' outer face)
    in_blocks = 0
    column_layers = set(column_layers or ())
    carpentry_layers = set(carpentry_layers or ())
    for e, virtual in _entities(drawing):
        if e.dxftype() not in LINE_TYPES:
            continue
        layer = e.dxf.layer
        if metadata(e) or str(layer).upper().startswith("ARQ"):
            continue
        if layer in column_layers:
            outline = _closed_outline(e)
            if outline and all(x0 <= x <= x1 and y0 <= y <= y1 for x, y in outline):
                columns.append(outline)
                if virtual:
                    in_blocks += 1
                else:
                    sources.append(e)
            continue
        if e.dxftype() == "CIRCLE":
            continue
        straight, curved = _pieces(e)
        segs = _segments(e)
        if not segs or not all(inside(s) for s in segs):
            continue
        if wall_layers is None or layer in wall_layers:
            faces += [list(s) + [0] for s in straight]
            for c, r, a0, a1 in curved:
                arcs.append((c, r, a0, a1, [list(s) + [0] for s in _flatten(c, r, a0, a1)]))
        else:
            context += [list(s) + [0] for s in segs]
            if layer not in carpentry_layers:
                if not _hint(layer, CAVITY_HINTS):
                    others += [list(s) for s in straight]
                continue                  # stays where it is (stairs, texts, furniture...)
        if virtual:
            in_blocks += 1
        else:
            sources.append(e)
    return faces, context, sources, arcs, columns, in_blocks, others


TIE_COVER = 0.05     # party walls: coverages this close (share of the face) are a tie


def party_walls(unpaired, others, tmin, tmax, min_len, ang_tol=1.5, overlap=0.6, notes=None):
    """Walls whose second face is not on a wall layer: a party wall drawn
    with its inner face only, closed by the neighbour's boundary or a
    reference line.  Parallel lines of other layers a wall thickness away
    are grouped by distance (5 mm); the group that runs along MOST of the
    face wins (fragments of one boundary add up), and only on a tie the
    NEAREST one, as before.  A tie between different thicknesses is
    reported in ``notes`` (a list of messages) so the operator can check it.
    -> ([(a, b, thickness)], faces used)."""
    out, used = [], []
    for f in unpaired:
        p, q = f[:2], f[2:4]
        L = math.dist(p, q)
        if L < min_len:
            continue
        u = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
        n = (-u[1], u[0])
        groups = []                      # [distance, [(t0, t1)]], distance of the first line
        for g in others:
            a, b = g[:2], g[2:4]
            lg = math.dist(a, b)
            if lg < 1e-6:
                continue
            v = ((b[0] - a[0]) / lg, (b[1] - a[1]) / lg)
            if abs(u[0] * v[1] - u[1] * v[0]) > math.sin(math.radians(ang_tol)):
                continue
            da = (a[0] - p[0]) * n[0] + (a[1] - p[1]) * n[1]
            db = (b[0] - p[0]) * n[0] + (b[1] - p[1]) * n[1]
            d = (da + db) / 2
            if da * db <= 0 or not tmin - 1e-6 <= abs(d) <= tmax + 1e-6:
                continue
            ta = (a[0] - p[0]) * u[0] + (a[1] - p[1]) * u[1]
            tb = (b[0] - p[0]) * u[0] + (b[1] - p[1]) * u[1]
            lo, hi = max(0.0, min(ta, tb)), min(L, max(ta, tb))
            if hi <= lo:
                continue
            for grp in groups:
                if abs(grp[0] - d) <= 0.005:
                    grp[1].append((lo, hi))
                    break
            else:
                groups.append([d, [(lo, hi)]])
        eligible = []
        for d, spans in groups:
            cover, reach = 0.0, -1.0
            for lo, hi in sorted(spans):          # union of the pieces
                if lo > reach:
                    cover += hi - lo
                else:
                    cover += max(0.0, hi - reach)
                reach = max(reach, hi)
            if cover >= overlap * L:
                eligible.append((d, cover / L))
        if not eligible:
            continue
        top = max(c for d, c in eligible)
        tied = [d for d, c in eligible if c >= top - TIE_COVER]    # within 5 % of the best
        best = min(tied, key=abs)
        if notes is not None and len(tied) > 1:
            notes.append('Medianera con varias líneas candidatas a distinto espesor (%s m): se toma %.3f m; revíselo'
                         % (', '.join('%.3f' % abs(d) for d in sorted(tied, key=abs)), abs(best)))
        off = (n[0] * best / 2, n[1] * best / 2)
        out.append(((p[0] + off[0], p[1] + off[1]), (q[0] + off[0], q[1] + off[1]), abs(best)))
        used.append(f)
    return out, used


def curved_walls(arcs, tmin, tmax, tol=1e-3):
    """Curved walls read from concentric arcs a wall thickness apart:
    ([(a, b, thickness, bulge)], indices of the arcs used). The axis runs
    counter-clockwise over the angles both faces cover; more than half a
    circle is split in two walls."""
    used, out = set(), []
    pairs = []
    for i, (ci, ri, a0i, a1i, _s) in enumerate(arcs):
        for j in range(i + 1, len(arcs)):
            cj, rj, a0j, a1j, _sj = arcs[j]
            t = abs(ri - rj)
            if math.dist(ci, cj) > tol or not (tmin - 1e-9 <= t <= tmax + 1e-9):
                continue
            # the angles both arcs cover (a1j shifted to the same turn)
            shift = 2 * math.pi * round((a0i - a0j) / (2 * math.pi))
            lo, hi = max(a0i, a0j + shift), min(a1i, a1j + shift)
            if hi - lo > 1e-3:
                pairs.append((t, i, j, lo, hi))
    for t, i, j, lo, hi in sorted(pairs):
        if i in used or j in used:
            continue
        used |= {i, j}
        c = arcs[i][0]
        r = (arcs[i][1] + arcs[j][1]) / 2
        n = 1 if hi - lo <= math.pi + 1e-9 else 2
        for k in range(n):
            t0 = lo + (hi - lo) * k / n
            t1 = lo + (hi - lo) * (k + 1) / n
            a = (c[0] + r * math.cos(t0), c[1] + r * math.sin(t0))
            b = (c[0] + r * math.cos(t1), c[1] + r * math.sin(t1))
            out.append((a, b, t, math.tan((t1 - t0) / 4)))
    return out, used


def detect(drawing, lo, hi, tmin=0.07, tmax=0.50, wall_layers=None, column_layers=(),
           carpentry_layers=(), parallel=None):
    """(walls, openings, sources, curved) as before; with ``detail=True``
    callers use ``detect_all``.  ``parallel``: how far the two faces of a
    wall may stray from parallel over its length (m; old walls are rarely
    true), by default the reader's 5 mm."""
    return detect_all(drawing, lo, hi, tmin, tmax, wall_layers, column_layers,
                      carpentry_layers, parallel)[:4]


#: drawing units an old plan may be in, as (factor to metres, name): a plan
#: drawn in centimetres has its walls a hundred times thicker than in metres.
OTHER_UNITS = ((0.01, "centímetros"), (0.001, "milímetros"), (0.1, "decímetros"))


def _coma(value):
    """A number as the messages write it: decimal comma."""
    return f"{value:g}".replace(".", ",")


def unit_hint(drawing, lo, hi, tmin, tmax, wall_layers, column_layers, carpentry_layers, parallel):
    """A sentence for the «no walls found» message when the walls ARE found with
    the thicknesses in other units (an old plan in centimetres or millimetres,
    without $INSUNITS); "" otherwise. Only reads the drawing."""
    for factor, name in OTHER_UNITS:
        walls, _o, _s, curved, *_rest = detect_all(
            drawing, lo, hi, tmin / factor, tmax / factor, wall_layers, column_layers,
            carpentry_layers, None if parallel is None else parallel / factor)
        if walls or curved:
            return (f" Con los espesores en {name} sí aparecen muros: el plano parece dibujado en "
                    f"{name}. Escálelo con ESCALA (factor {_coma(factor)}) desde un punto y "
                    "repita LINEASAMURO.")
    return ""


def detect_all(drawing, lo, hi, tmin=0.07, tmax=0.50, wall_layers=None, column_layers=(),
               carpentry_layers=(), parallel=None, recognition=None):
    """(walls, openings, sources, curved, columns, unpaired faces, entities in blocks)."""
    OMITIDOS.clear()
    try:
        return _detectar(drawing, lo, hi, tmin, tmax, wall_layers, column_layers,
                         carpentry_layers, parallel, recognition)
    finally:
        # Una interrupción tampoco deja avisos para la orden siguiente.
        OMITIDOS.clear()


def _detectar(drawing, lo, hi, tmin, tmax, wall_layers, column_layers,
              carpentry_layers, parallel, recognition):
    from .vendor import walldetect as WD
    faces, context, sources, arcs, columns, in_blocks, others = collect(
        drawing, lo, hi, wall_layers, column_layers, carpentry_layers)
    curved, used = curved_walls(arcs, tmin, tmax)
    # arcs that are not wall faces (a door's swing) are context for the openings
    context = faces + context + [s for k, arc in enumerate(arcs) if k not in used for s in arc[4]]
    from .conversion_openings import Reader
    glyphs=[]
    for e,_virtual in _entities(drawing):
        if metadata(e):continue
        if wall_layers is not None and e.dxf.layer not in set(carpentry_layers or ()):
            continue
        segs=_segments(e)
        if segs and all(min(lo[0],hi[0])-1e-9<=x<=max(lo[0],hi[0])+1e-9
                        and min(lo[1],hi[1])-1e-9<=y<=max(lo[1],hi[1])+1e-9
                        for s in segs for x,y in (s[:2],s[2:4])):
            glyphs.append((e,'carpinteria'))
    reader=Reader(faces,context,glyphs)
    saved = WD.PAR_TOL
    try:
        if parallel is not None:
            WD.PAR_TOL = max(saved, float(parallel))
        walls, openings = WD.walls_from(faces, tmin, tmax, context=context,
                                        gap_reader=reader.read,gap_adjust=reader.adjust)
        from .conversion_evidence import recover_terminal_doors,recover_short_links
        walls,_links=recover_short_links(walls,faces,tmin,tmax)
        walls,openings,_recovered=recover_terminal_doors(walls,openings,reader)
    finally:
        WD.PAR_TOL = saved
    unpaired = [f for f in faces if not _on_a_wall(f, walls)]
    if wall_layers is not None:
        # party walls: only with known wall layers (otherwise every line is
        # already a candidate face)
        party_notes = []
        extra, used_faces = party_walls(unpaired, others, tmin, tmax, max(tmax + 0.05, 1.5), notes=party_notes)
        reader.warnings.update(party_notes)
        walls = list(walls) + extra
        unpaired = [f for f in unpaired if f not in used_faces]
    if recognition is not None:
        recognition.update(attributes=reader.attributes(walls,openings),
                           warnings=sorted(set(reader.warnings) | set(OMITIDOS)))
    return walls, openings, sources, curved, columns, unpaired, in_blocks


def entities_in_rect(drawing, a, b, crossing=False):
    """Handles of the model-space entities inside the rectangle a-b (window), or
    touching it (crossing), on visible layers and not already BIM elements."""
    from core.select import GeometryIndex
    from types import SimpleNamespace
    index = GeometryIndex(SimpleNamespace(doc=drawing,current_space=drawing.modelspace))
    return indexed_entities(drawing,index,a,b,crossing)


def indexed_entities(drawing,index,a,b,crossing=False):
    from .conversion_plan import hidden_layers
    rect=(min(a[0],b[0]),min(a[1],b[1]),max(a[0],b[0]),max(a[1],b[1]))
    hidden=hidden_layers(drawing)
    return [h for h in (index.crossing(rect) if crossing else index.window(rect))
            if (e:=drawing.entitydb.get(h)) is not None and not metadata(e) and e.dxf.layer not in hidden]


def classified_source(entity,classification):
    if classification is None:
        return not es_capa_revisada(entity.dxf.layer)
    if classification.reviewed_source is not None or es_capa_revisada(entity.dxf.layer):
        return bool(classification.role(entity))
    if classification.handles.get(entity.dxf.handle):return True
    if entity.dxftype()!='INSERT':return bool(classification.role(entity))
    def walk(part,layer,depth):
        if depth>=MAX_DEPTH:return False
        if part.dxftype()=='INSERT':
            here=part.dxf.layer if part.dxf.layer!='0' else layer
            return any(walk(c,here,depth+1) for c in part.virtual_entities())
        return bool(classification.leaf_role(part,layer,None))
    return walk(entity,entity.dxf.layer,0)


def _on_a_wall(face, walls, tol=0.02):
    """Does the face line lie on a face of one of the detected walls?"""
    x0, y0, x1, y1 = face[:4]
    m = ((x0 + x1) / 2, (y0 + y1) / 2)
    for a, b, t in walls:
        ux, uy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(ux, uy)
        if L < 1e-9:
            continue
        ux, uy = ux / L, uy / L
        along = (m[0] - a[0]) * ux + (m[1] - a[1]) * uy
        off = abs(-(m[0] - a[0]) * uy + (m[1] - a[1]) * ux)
        if -tol <= along <= L + tol and abs(off - t / 2) <= tol + 0.02 * t:
            return True
    return False


def column_values(outline, height):
    """PILAR values for a column drawn as a closed outline: a rectangle (its
    sides and turn), a circle, or any other shape by its bounding rectangle."""
    n = len(outline)
    c = (sum(p[0] for p in outline) / n, sum(p[1] for p in outline) / n)
    base = {"height": height, "base": 0.0, "name": "Pilar", "type_name": "Pilar (plano)",
            "material": "Sin definir"}
    if n >= 16:
        r = sum(math.dist(p, c) for p in outline) / n
        return c, dict(base, shape="circ", radius=r, width=2 * r, depth=2 * r, rotation=0.0)
    if n == 4:
        sides = [(outline[(i + 1) % 4][0] - outline[i][0], outline[(i + 1) % 4][1] - outline[i][1]) for i in range(4)]
        lens = [math.hypot(*v) for v in sides]
        if min(lens) > 1e-6 and all(abs(sides[i][0] * sides[(i + 1) % 4][0] + sides[i][1] * sides[(i + 1) % 4][1])
                                    <= 1e-3 * lens[i] * lens[(i + 1) % 4] for i in range(4)):
            rot = math.degrees(math.atan2(sides[0][1], sides[0][0]))
            return c, dict(base, shape="rect", width=lens[0], depth=lens[1], rotation=rot)
    xs, ys = [p[0] for p in outline], [p[1] for p in outline]
    c = ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2)
    return c, dict(base, shape="rect", width=max(xs) - min(xs), depth=max(ys) - min(ys), rotation=0.0)


class MoveToLayerCommand:
    name = "ARQ líneas de origen"

    def __init__(self, entities, layer):
        self.entities, self.layer = list(entities), layer
        self.old = [e.dxf.layer for e in self.entities]

    def do(self, document):
        for e in self.entities:
            e.dxf.layer = self.layer

    def undo(self, document):
        for e, layer in zip(self.entities, self.old):
            e.dxf.layer = layer


class LineasAMuroTool(Tool):
    name = "LINEASAMURO"

    def start(self):
        self.name=type(self).name
        self._zone_index=None
        self.first = None
        self.tmin, self.tmax = 0.07, 0.50
        self.height = 3.00
        self.origin = "ocultar"          # ocultar | borrar | conservar
        self.pending = None
        from .compat import require_document
        from .parameters_arq import general_options
        self.lineas = dict(general_options(require_document(self.ctx))["lineas"])
        self.classification = None
        self.conversion_preview = None
        self.pick_role = None
        self.pick_first = None
        ruta_procedencia = ruta_contigua(require_document(self.ctx))
        if ruta_procedencia is not None:
            self._cargar_procedencia(ruta_procedencia)
        self._prompt()
        from . import bim_dialogs
        if self._classification_available():
            self._classification_dialog()

    def _cargar_procedencia(self, ruta):
        from .compat import require_document
        from .conversion_plan import Classification
        self.conversion_preview = None
        anterior = self.classification
        if anterior is not None:
            anterior.reviewed_source = None
        try:
            procedencia = cargar_procedencia(ruta, require_document(self.ctx).doc)
        except ValueError as error:
            if anterior is not None and not anterior.layers_confirmed and not anterior.layers and not anterior.handles:
                self.classification = None
            # El lector normal mantiene su comportamiento, salvo que nunca
            # reconoce REV-* por el nombre de capa ni como contexto auxiliar.
            self.ctx.echo("Entrada revisada no activada: " + str(error))
            return False
        if self.classification is None:
            self.classification = Classification()
        self.classification.reviewed_source = procedencia
        cantidad = len(procedencia.asignaciones)
        self.ctx.echo(f"Entrada revisada: {cantidad} entidades confirmadas; las demás no se convierten.")
        return True

    def _layers_text(self):
        def show(v):
            return ", ".join(v) if v else "por nombre"
        return (f"capas: muros {show(self.lineas['muros'])}; pilares {show(self.lineas['pilares'])}; "
                f"carpintería {show(self.lineas['carpinteria'])}")

    def _save_lineas(self):
        """The layer choice is kept in the drawing (general options), so the
        next plan of the same office is read the same way; one undo step."""
        from .compat import require_document
        from .parameters_arq import SetArchitecturalDefaults, load_defaults
        doc = require_document(self.ctx)
        values = load_defaults(doc)
        values["general"]["lineas"] = dict(self.lineas)
        self.ctx.execute(SetArchitecturalDefaults(values))

    def _prompt(self):
        if self.conversion_preview is not None:
            self.prompt("LINEASAMURO: previsualización; pulse un hueco para cambiarlo o un muro para quitarlo [Confirmar/Cancelar]; Intro confirma:")
            return
        if self.pick_role:
            if self.pick_first is not None:
                self.prompt("LINEASAMURO: esquina opuesta (hacia la derecha, objetos dentro; "
                            "hacia la izquierda, objetos que toca):")
                return
            self.prompt("LINEASAMURO: designe objetos uno a uno o con ventana (pulse en vacío); "
                        "Intro vuelve al cuadro de clasificación:")
            return
        if self.first is not None:
            self.prompt("LINEASAMURO: esquina opuesta de la ventana:")
            return
        fmt = (lambda v: f"{v:g}".replace(".", ","))  # noqa: E731
        self.prompt(f"LINEASAMURO (espesores {fmt(self.tmin)}–{fmt(self.tmax)} m, altura {fmt(self.height)} m, "
                    f"paralelismo {fmt(self.lineas['paralelismo'])} m, {self._layers_text()}, "
                    f"líneas de origen: {self.origin}): primera esquina de la ventana o "
                    "[Diálogo/Procedencia/Espesores/Altura/Origen/capas de muro K/capas de piLar/capas de caRpintería/Paralelismo]:")

    def on_option(self, text):
        t = str(text).strip().lower()
        if t == "procedencia":
            self.pending = "procedencia"
            self.conversion_preview = None
            self.prompt("Fichero de procedencia revisada (.procedencia.json):")
            return True
        if t in ('d', 'dialogo', 'diálogo', 'clasificar'):
            return self._classification_dialog()
        if self.conversion_preview is not None:
            if t in ('confirmar', 'si', 'sí'):
                self._confirm_conversion()
                return True
            if t in ('cancelar', 'no'):
                self.conversion_preview = None
                self._prompt()
                return True
            return False
        if self.pending:
            key, self.pending = self.pending, None
            try:
                if key == "procedencia":
                    self._cargar_procedencia(str(text).strip().strip('"'))
                elif key == "espesores":
                    vals = [_num(v) for v in t.replace(";", " ").split()]
                    if len(vals) != 2 or min(vals) <= 0:
                        raise ValueError("dos espesores positivos, p. ej. 0,05 0,50")
                    self.tmin, self.tmax = sorted(vals)
                elif key == "altura":
                    h = _num(t)
                    if h <= 0:
                        raise ValueError("altura positiva")
                    self.height = h
                elif key == "paralelismo":
                    v = _num(t)
                    if not 0 <= v <= 0.5:
                        raise ValueError("entre 0 y 0,5 m")
                    self.lineas["paralelismo"] = v
                    self._save_lineas()
                elif key in ("muros", "pilares", "carpinteria"):
                    raw = str(text).strip()
                    names = [] if raw in ("", "*", "-") else [n.strip() for n in raw.replace(";", ",").split(",") if n.strip()]
                    self.lineas[key] = names
                    self._save_lineas()
            except ValueError as exc:
                self.ctx.echo(f"LINEASAMURO: {exc}")
            self._prompt()
            return True
        if t in ("e", "espesores"):
            self.pending = "espesores"
            self.prompt("Espesor mínimo y máximo de muro (m):")
            return True
        if t in ("a", "altura"):
            self.pending = "altura"
            self.prompt("Altura de los muros (m):")
            return True
        for keys, key, ask in ((("k", "muros"), "muros", "Capas de las caras de muro"),
                               (("l", "pilares"), "pilares", "Capas de los pilares"),
                               (("r", "carpinteria", "carpintería"), "carpinteria", "Capas de la carpintería")):
            if t in keys:
                self.pending = key
                self.prompt(f"{ask}, separadas por comas (- = reconocerlas por su nombre):")
                return True
        if t in ("p", "paralelismo"):
            self.pending = "paralelismo"
            self.prompt("Desviación admitida entre las dos caras de un muro antiguo (m; 0,005 dibujo nuevo, "
                        "0,03 levantamiento):")
            return True
        if t in ("o", "origen"):
            order = ("ocultar", "borrar", "conservar")
            self.origin = order[(order.index(self.origin) + 1) % 3]
            self._prompt()
            return True
        return False

    def on_point(self, p):
        p = (float(p[0]), float(p[1]))
        if self.pick_role:
            if self.pick_first is None:
                pick = getattr(self.ctx.services, 'pick_entity', None)
                e = pick(p) if callable(pick) else None
                if e is not None:
                    self.classification.assign([e.dxf.handle], self.pick_role)
                    self.ctx.echo('Objeto asignado a ' + self.pick_role)
                    return
                self._zone_index=None
                self.pick_first = p          # nothing under the cursor: a window
                self._prompt()
                return
            first, self.pick_first = self.pick_first, None
            from .compat import require_document
            handles = self._candidates(first,p,graphical=True)
            if handles:
                self.classification.assign(handles, self.pick_role)
            self.ctx.echo(f'{len(handles)} objetos asignados a {self.pick_role}')
            self._prompt()
            return
        if self.conversion_preview is not None:
            cambio = self.conversion_preview.pulsar(p)
            self.ctx.echo('LINEASAMURO: ' + (cambio or 'pulse sobre un hueco o un muro de la vista previa.'))
            return
        if self.first is None:
            self.first = p
            self._zone_index=None
            self._prompt()
            return
        lo, self.first = self.first, None
        try:
            self._convert(lo, p)
        except ERRORES_ORDEN as exc:
            self.ctx.echo(f"LINEASAMURO: {type(exc).__name__}: {exc}")
        self._prompt()

    def _classification_available(self):
        try:
            from PySide6.QtWidgets import QApplication, QWidget
            from .bim_dialogs import padre_dialogo as _parent
            return QApplication.instance() is not None and isinstance(_parent(self.ctx), QWidget)
        except ImportError:
            return False

    def _classification_dialog(self):
        from . import bim_dialogs
        from .compat import require_document
        if not self._classification_available():
            self.ctx.echo('El cuadro requiere una ventana Qt; puede usar las opciones K/L/R.')
            return True
        from .conversion_plan import Classification
        from .conversion_dialog import classification_form
        current = self.classification or Classification()
        dlg, read = classification_form(self.ctx, require_document(self.ctx).doc, current)
        status = dlg.exec()
        if status in (1, 2):
            self.classification = read()
            self.conversion_preview = None
            self.first = None
            self.pick_role = dlg._pick_role
            self.entity_picker = bool(self.pick_role)
        elif status == 0:
            self.ctx.finish()
            return True
        self._prompt()
        return True

    def _confirm_conversion(self):
        from .conversion_plan import commit
        plan = self.conversion_preview
        self.conversion_preview = None
        try:
            if plan is not None:
                if commit(self.ctx, plan):
                    self.ctx.echo('Conversión confirmada; un Deshacer restaura el plano.')
                else:
                    self.ctx.echo('Sin candidatos convertibles: no se modifica el dibujo.')
        except ERRORES_ORDEN as exc:
            self.ctx.echo('Conversión no aplicada: ' + str(exc))
        self._prompt()

    def on_enter(self):
        if self.pick_role:
            self.pick_role = None
            self.pick_first = None
            self.entity_picker = False
            self._classification_dialog()
        elif self.conversion_preview is not None:
            self._confirm_conversion()
        else:
            self.ctx.finish()

    def on_cancel(self):
        self.first=None;self.pick_first=None;self.conversion_preview=None;self._zone_index=None
        super().on_cancel()

    def _zone(self,cursor):
        if self.pending is not None:return None
        first=self.pick_first if self.pick_role else self.first
        if first is None or cursor is None:return None
        return first,tuple(map(float,cursor[:2]))

    def _candidates(self,first,cursor,graphical=False):
        from .compat import require_document
        doc=require_document(self.ctx)
        index=getattr(self.ctx.services,'index',None)
        if index is None:
            from core.select import GeometryIndex
            if self._zone_index is None:self._zone_index=GeometryIndex(doc)
            index=self._zone_index
        handles=indexed_entities(doc.doc,index,first,cursor,cursor[0]<first[0])
        return handles if graphical else [h for h in handles if classified_source(doc.doc.entitydb[h],self.classification)]

    def _highlight(self,handles):
        from .compat import require_document
        drawing=require_document(self.ctx).doc
        out=[]
        native=getattr(self.ctx.services,'edges_geometry',None)
        if callable(native):
            segs,circles=native(handles)
            out=[((s[0],s[1]),(s[2],s[3])) for s in segs]
            for c,r,a,b in circles:out.extend(((s[0],s[1]),(s[2],s[3])) for s in _flatten(c,r,a,b))
        def walk(e,depth=0):
            if e.dxftype()=='INSERT' and depth<MAX_DEPTH:
                for part in e.virtual_entities():walk(part,depth+1)
            elif e.dxftype()=='CIRCLE':
                c=e.dxf.center;r=float(e.dxf.radius)
                out.extend(((s[0],s[1]),(s[2],s[3])) for s in _flatten((c.x,c.y),r,0.,math.tau))
            else:
                from .conversion_plan import contornos_de_entidades as _outlines
                try:outlines=_outlines(e)
                except ValueError:outlines=None
                if outlines:
                    for points in outlines:out.extend(zip(points,points[1:]+points[:1]))
                else:out.extend(((x0,y0),(x1,y1)) for x0,y0,x1,y1 in _segments(e))
        for h in handles:
            entity=drawing.entitydb[h]
            # The native edge service traces ordinary primitives, but indexes
            # a regular block reference by its bounding box, not its contents.
            if not callable(native) or entity.dxftype()=='INSERT':walk(entity)
        return out

    def preview_segments(self,cursor):
        if self.conversion_preview is not None:return self.conversion_preview.segments
        zone=self._zone(cursor)
        if zone is None:return []
        (x0,y0),(x1,y1)=zone;c=[(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
        lines=[(c[k],c[(k+1)%4]) for k in range(4)]
        if not hasattr(Tool,'overlay'):lines+=self._highlight(self._candidates(*zone,graphical=bool(self.pick_role)))
        return lines

    def overlay(self,cursor):
        if self.conversion_preview is not None:return {'chosen':self.conversion_preview.review_segments}
        zone=self._zone(cursor)
        if zone is None or self.conversion_preview is not None:return {}
        return {'chosen':self._highlight(self._candidates(*zone,graphical=bool(self.pick_role)))}

    def _convert(self, lo, hi):
        if self.classification is not None:
            from .conversion_plan import analyse
            from .compat import require_document
            self.conversion_preview = analyse(require_document(self.ctx).doc, lo, hi,
                self.classification, self.tmin, self.tmax, self.height,
                self.lineas['paralelismo'], self.origin,
                selected_handles=self._candidates(lo,hi))
            p = self.conversion_preview
            self.ctx.echo(f'Previsualización: {len(p.result[0])+len(p.result[3])} muros, '
                          f'{len(p.result[1])+len(p.curved_openings)} huecos y {len(p.result[4])} pilares.')
            self.ctx.echo('Símbolos: puertas con giro, ventanas con vidrio y vanos con una X; revise antes de confirmar.')
            for warning in p.warnings:
                self.ctx.echo(warning)
            return
        from core.actions import EraseCommand
        from core.commands import DeferredCommand
        from .transactions import SafeArchitecturalCommand as CompositeCommand

        from .architectural_v10 import create_opening, create_wall
        from .compat import require_document
        from .transactions import apply_architectural_change
        doc = require_document(self.ctx)
        present = layers_in(doc.doc, lo, hi)
        wl, cl, kl = choose_layers(present, self.lineas["muros"], self.lineas["pilares"],
                                   self.lineas["carpinteria"])
        if wl is not None and not wl:
            self.ctx.echo("LINEASAMURO: ninguna de las capas elegidas como caras de muro ("
                          + ", ".join(sorted(self.lineas["muros"])) + ") está en la ventana; "
                          "no se convierte nada (opción K para cambiarlas).")
            return
        if wl is not None:
            self.ctx.echo("LINEASAMURO: caras de muro en " + ", ".join(sorted(wl))
                          + (("; pilares en " + ", ".join(sorted(cl))) if cl else "")
                          + (("; carpintería en " + ", ".join(sorted(kl))) if kl else "")
                          + " (opciones K, L y R para cambiarlo).")
        recognition={}
        walls, openings, sources, curved, columns, unpaired, in_blocks = detect_all(
            doc.doc, lo, hi, self.tmin, self.tmax, wl, cl, kl, self.lineas["paralelismo"],recognition)
        # lines of a wall layer left without a partner (a party wall with one
        # face drawn, a wall too thin or too thick): kept visible and selected
        # (only with known wall layers, and longer than a wall is thick: the
        # short lines closing a wall's end or a jamb never have a partner)
        # segments identified by welding their ends with a tolerance (never
        # by rounding coordinates)
        from .geom.soldadura import Soldador
        welder = Soldador(1e-6)

        def seg_key(s):
            return (welder.indice((float(s[0]), float(s[1]), 0.0)),
                    welder.indice((float(s[2]), float(s[3]), 0.0)))
        loose = {seg_key(f) for f in unpaired
                 if math.dist(f[:2], f[2:4]) > self.tmax + 0.05}
        doubtful = [e for e in sources
                    if wl is not None and e.dxf.layer in wl and e.dxftype() != "CIRCLE"
                    and any(seg_key(s) in loose for s in _pieces(e)[0])]
        sources = [e for e in sources if e not in doubtful]
        if not walls and not curved and not columns:
            self.ctx.echo("LINEASAMURO: no se han encontrado pares de líneas paralelas con un espesor "
                          f"entre {_coma(self.tmin)} y {_coma(self.tmax)} m en la ventana."
                          + unit_hint(doc.doc, lo, hi, self.tmin, self.tmax, wl, cl, kl,
                                      self.lineas["paralelismo"]))
            return
        wall_cmds = [create_wall(a, b, float(t), self.height, 0.0, "eje", name="Muro")
                     for a, b, t in walls]
        door_h, win_sill, win_h = min(2.10, self.height), 0.90, 1.20
        if win_sill + win_h > self.height:
            win_sill = max(0.0, self.height - win_h)

        import uuid
        # Identidades reservadas fuera de la fábrica: DeferredCommand la vuelve a
        # construir en cada Rehacer y los huecos deben conservar su GlobalId
        # (como conversion_plan.commit; TAREA 4, M1).
        opening_ids = [uuid.uuid4().hex for _ in openings]

        def openings_cmd(_document):
            cmds = []
            for index,(k, pos, width, kind, hinge, face) in enumerate(openings):
                wall = wall_cmds[k].entity
                if wall is None:
                    raise ValueError("Un muro reconocido no se creó; no se colocan sus huecos")
                extra = {"side": 1 if face >= 0 else -1, "hinge": 1 if hinge > 0 else 0,
                         "existing": opening_ids[index],
                         **recognition["attributes"][index]}
                if kind == "door":
                    cmds.append(create_opening(wall, pos - width / 2, width, 0.0, door_h, kind="door", **extra))
                elif kind == "window":
                    cmds.append(create_opening(wall, pos - width / 2, width, win_sill,
                                               min(win_h, self.height - win_sill), kind="window", **extra))
                else:
                    cmds.append(create_opening(wall, pos - width / 2, width, 0.0, door_h, kind="gap", **extra))
            return CompositeCommand("ARQ huecos detectados", cmds) if cmds else None

        curved_cmds = [create_wall(a, b, float(t), self.height, 0.0, "eje", bulge=bulge, name="Muro")
                       for a, b, t, bulge in curved]
        from .columns import column_command
        column_cmds = [column_command(*column_values(outline, self.height)) for outline in columns]
        steps = (list(wall_cmds) + curved_cmds + [DeferredCommand("ARQ huecos detectados", openings_cmd)]
                 + column_cmds)
        if self.origin == "borrar":
            steps.append(EraseCommand(sources))
        elif self.origin == "ocultar":
            from core.layers import NewLayerCommand
            if ORIGIN_LAYER not in doc.doc.layers:
                steps.insert(0, NewLayerCommand(ORIGIN_LAYER, color=8))
            steps.append(MoveToLayerCommand(sources, ORIGIN_LAYER))
            steps.append(_LayerOff(ORIGIN_LAYER))
        apply_architectural_change(self.ctx, CompositeCommand("ARQ líneas a muros", steps), kind="opening")
        kinds = {"door": 0, "window": 0, "void": 0}
        for o in openings:
            kinds[o[3]] = kinds.get(o[3], 0) + 1
        self.ctx.echo(f"LINEASAMURO: {len(walls) + len(curved)} muros ({len(curved)} curvos), {len(columns)} pilares, "
                      f"{kinds['door']} puertas, {kinds['window']} ventanas y "
                      f"{kinds['void']} vanos a partir de {len(sources)} entidades; líneas de origen: "
                      f"{self.origin}. Revise espesores y tipos con PROPIEDADESARQ.")
        if in_blocks:
            self.ctx.echo(f"  Leídas {in_blocks} entidades dentro de bloques; los bloques no se modifican "
                          "(apague su capa o descompóngalos si estorban).")
        if doubtful:
            from .integrity import highlight
            highlight(self.ctx, [e.dxf.handle for e in doubtful])
            self.ctx.echo(f"  {len(doubtful)} líneas de muro sin pareja quedan visibles y seleccionadas: una "
                          "medianera con una sola cara, un muro fuera del espesor admitido o caras poco "
                          "paralelas (opción P). Revíselas o dibuje esos muros con MURO.")


class ApagarCapa:
    """ApagarCapa; comparte la implementación usada por las órdenes."""
    name = "ARQ capa apagada"

    def __init__(self, layer):
        self.layer, self.was = layer, None

    def do(self, document):
        # Una capa que no está en la tabla no se puede apagar: se deja como está.
        from .capas_dxf import capa
        lay = capa(document.doc, self.layer)
        self.was = None if lay is None else lay.is_off()
        if lay is not None:
            lay.off()

    def undo(self, document):
        from .capas_dxf import capa
        lay = capa(document.doc, self.layer)
        if self.was is False and lay is not None:
            lay.on()

# Alias interno conservado para los módulos que aún usan este nombre.
_LayerOff = ApagarCapa


# API compartida: un solo algoritmo; el nombre privado se conserva
# temporalmente para las llamadas internas y las pruebas existentes.
aplanar_arco = _flatten
sobre_cara_de_muro = _on_a_wall
