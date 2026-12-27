# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: consulta y transformación de muros para compartir geometría y transacciones.
from __future__ import annotations

from .geom.tolerancias import (
    PRECISION_OPERACIONES_MURO,
)

import copy
import math

from core.commands import DeferredCommand

from .architectural import metadata
from .architectural_v10 import EditArchitecturalCommand, huecos_del_muro as _find_openings, edit_opening
from .geom import curved_drafting as CD
from .geom import drafting as D
from .transactions import SafeArchitecturalCommand as CompositeCommand


def walls_in(drawing):
    """({id: (a, b, thickness, reference)}, {id: entity}) of the drawing's walls."""
    geo, ents = {}, {}
    for e in drawing.modelspace():
        m = metadata(e) or {}
        if (
            m.get("kind") != "wall"
            or e.dxftype() != "LWPOLYLINE"
            or e.closed
            or len(e) != 2
        ):
            continue
        from .level_layers import target_available

        if not target_available(drawing, m):
            continue
        if float(m.get("bulge") or 0.0):
            continue  # curved: not a straight reference for the drawing aids
        a, b = [tuple(map(float, p)) for p in e.get_points("xy")]
        geo[m["id"]] = (a, b, float(m["thickness"]), m.get("reference", "eje"))
        ents[m["id"]] = e
    return geo, ents


def wall_from_pick(ctx, point):
    """(wall entity, picked line (p, q) or None) for a click on a wall's
    contour line or on its axis; (None, None) otherwise."""
    from .arq_properties import resolve_arch_entity
    from .compat import require_document

    services = getattr(ctx, "services", None)
    picked = services.pick_entity(point) if services else None
    if picked is None:
        return None, None
    entity, _err = resolve_arch_entity(require_document(ctx), picked)
    if entity is None or (metadata(entity) or {}).get("kind") != "wall":
        return None, None
    return entity, line_of(picked, point)


def refuse_curved(ctx, tool, entity):
    """True (and a message) when ``entity`` is a curved wall, which this
    tool does not handle yet."""
    if entity is not None and float((metadata(entity) or {}).get("bulge") or 0.0):
        ctx.echo(
            f"{tool}: aún no trabaja con muros curvos (use CURVAMURO con 0 para enderezarlo)."
        )
        return True
    return False


def line_of(entity, point=None):
    """The straight segment of a picked LINE or LWPOLYLINE (nearest segment)."""
    if entity is None:
        return None
    t = entity.dxftype()
    if t == "LINE":
        return (
            (entity.dxf.start.x, entity.dxf.start.y),
            (entity.dxf.end.x, entity.dxf.end.y),
        )
    if t == "LWPOLYLINE":
        pts = [tuple(map(float, p)) for p in entity.get_points("xy")]
        segs = list(zip(pts, pts[1:] + (pts[:1] if entity.closed else [])))
        if not segs:
            return None
        if point is None:
            return segs[0]
        return min(segs, key=lambda s: _dist_seg(point, *s))
    return None


def distancia_a_segmento(p, a, b):
    """Distancia a segmento; comparte la implementación usada por las órdenes."""
    ab = (b[0] - a[0], b[1] - a[1])
    L2 = ab[0] ** 2 + ab[1] ** 2
    if L2 == 0:
        return math.dist(p, a)
    t = max(0.0, min(1.0, ((p[0] - a[0]) * ab[0] + (p[1] - a[1]) * ab[1]) / L2))
    return math.dist(p, (a[0] + ab[0] * t, a[1] + ab[1] * t))

# Alias interno conservado para los módulos que aún usan este nombre.
_dist_seg = distancia_a_segmento


def spec_of(m):
    """The junction-engine wall (straight or curved) of a wall record."""
    from .geom import junctions as J

    return J.walls_from_records([(m["id"], m)])[0]


def sub_wall(m, s1, s2):
    """(a, b, bulge) of the part of a wall between s1 and s2 (metres along its
    reference line; beyond its ends too: a curved wall goes on along its
    circle). A straight wall: bulge 0."""
    return CD.sub_wall_of_spec(spec_of(m), s1, s2)


def specs_in(drawing):
    """({id: junctions.Wall}, {id: entity}) of ALL the drawing's walls, straight AND
    curved. ``walls_in`` keeps only the straight ones (tuples for ``drafting.py``);
    the gestures on curves (``geom/curved_drafting.py``) need both."""
    specs, ents = {}, {}
    for e in drawing.modelspace():
        m = metadata(e) or {}
        if (
            m.get("kind") != "wall"
            or e.dxftype() != "LWPOLYLINE"
            or e.closed
            or len(e) != 2
        ):
            continue
        from .level_layers import target_available

        if not target_available(drawing, m):
            continue
        try:
            specs[m["id"]] = spec_of(m)
        except ValueError:
            continue  # a wall that cannot be built is reported by ARQVALIDAR
        ents[m["id"]] = e
    return specs, ents


def reshape_wall(entity, a, b, end_moved, bulge=None):
    """Commands that set a wall's reference line to a-b (and its curve to
    ``bulge``, when given) keeping its identity, and move its openings so
    they keep their distance from the fixed end."""
    from .architectural_v10 import axis_points, check_curve

    m = copy.deepcopy(metadata(entity))
    old_len = spec_of(m).length
    m["a"], m["b"] = list(a), list(b)
    if bulge is not None:
        if abs(bulge) > PRECISION_OPERACIONES_MURO:
            m["bulge"] = float(bulge)
        else:
            m.pop("bulge", None)
    check_curve(m)
    new_len = spec_of(m).length
    ops = _find_openings(entity.doc, m["id"])
    ds = (old_len - new_len) if end_moved == 0 else 0.0
    shifted = D.shift_openings(ops, ds, new_len)  # raises if one falls out
    commands = [EditArchitecturalCommand(entity, m, points=axis_points(m))]
    by_id = {o["id"]: o for o in shifted}
    for e in entity.doc.modelspace():
        rec = metadata(e) or {}
        if (
            rec.get("kind") == "opening"
            and rec.get("wall_id") == m["id"]
            and rec["id"] in by_id
        ):
            new_off = by_id[rec["id"]]["offset"]
            if (
                abs(new_off - float(rec["offset"])) > 1e-12
                or e.dxftype() == "LWPOLYLINE"
            ):
                commands.append(
                    DeferredCommand(
                        "ARQ hueco",
                        lambda _doc, e=e, off=new_off: edit_opening(e, offset=off),
                    )
                )
    return commands


def apply(ctx, name, commands, kind="wall"):
    from .transactions import apply_architectural_change

    return apply_architectural_change(ctx, CompositeCommand(name, commands), kind=kind)


def documento_de_contexto(ctx):
    """Documento de contexto; comparte la implementación usada por las órdenes."""
    from .compat import require_document

    return require_document(ctx)

# Alias interno conservado para los módulos que aún usan este nombre.
_document = documento_de_contexto

huecos_del_muro = _find_openings
