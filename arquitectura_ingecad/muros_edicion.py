# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: muros edicion; conserva las operaciones y el único paso de Deshacer.
from __future__ import annotations

from .geom.tolerancias import (
    EDICION_TRAMOS_MURO,
)
import copy
import math
from core.commands import DeferredCommand
from tools.base import Tool
from .architectural import metadata
from .architectural_v10 import EditArchitecturalCommand, conservar_declarados, create_wall, edit_opening
from .geom import curved_drafting as CD
from .geom import drafting as D
from .wall_operaciones import (
    wall_from_pick, spec_of, sub_wall, reshape_wall, apply, documento_de_contexto as _document,
)
from .esquemas_modelo import propiedades_clonado_muro as _props
from .incidencias_ejecucion import ERRORES_ORDEN


_EPS = EDICION_TRAMOS_MURO


def marco_muro(m):
    """Marco muro; comparte la implementación usada por las órdenes."""
    return D.Frame(m["a"], m["b"], float(m["thickness"]), m.get("reference", "eje"))

# Alias interno conservado para los módulos que aún usan este nombre.
_wall_frame = marco_muro


def cambiar_anfitrion(opening, new_wall_cmd, offset, reversed_=False):
    """Deferred: the opening now belongs to the wall created by
    ``new_wall_cmd`` (known only after it runs), at ``offset`` from its start.
    ``reversed_``: the new wall runs against the old one (UNIRMURO of two
    walls drawn in opposite directions), so the opening keeps its place in
    space with its side and hinge mirrored in the new wall's frame."""
    from .architectural_v10 import opening_record, opening_symbol
    from . import openings as OP

    def factory(_doc):
        d = metadata(opening)
        wall = new_wall_cmd.entity
        v3 = {k: d[k] for k in OP.V3_KEYS if k in d and k != "operation"}
        if reversed_:
            v3["side"] = -int(d.get("side") or 1)
            v3["hinge"] = 0 if int(d.get("hinge") or 0) else 1
        rec, pt = opening_record(wall, offset, d["width"], d["sill"], d["height"], d["type"],
                                 existing=d["id"], **{k: d.get(k, "") for k in
                                                      ("name", "type_name", "material", "operation")},
                                 **v3)
        conservar_declarados(rec, d)
        if opening.dxftype() == "LWPOLYLINE":
            return EditArchitecturalCommand(opening, rec, points=opening_symbol(wall, rec))
        return EditArchitecturalCommand(opening, rec, position=(pt[0], pt[1], 0.0))
    return DeferredCommand("ARQ hueco", factory)

# Alias interno conservado para los módulos que aún usan este nombre.
_rehost = cambiar_anfitrion


def huecos_del_muro(entity, wall_id):
    """Huecos del muro; comparte la implementación usada por las órdenes."""
    return [e for e in entity.doc.modelspace()
            if (metadata(e) or {}).get("kind") == "opening" and metadata(e).get("wall_id") == wall_id]

# Alias interno conservado para los módulos que aún usan este nombre.
_openings_of = huecos_del_muro


def split_wall(entity, s1, s2):
    """Commands removing the stretch [s1, s2] (metres along the reference
    line) of a wall. The part before keeps the identity; the part after, if
    any, is a new wall that takes the openings lying on it. An opening in
    the removed stretch stops the operation."""
    from core.actions import EraseCommand
    from .architectural_v10 import axis_points
    m = copy.deepcopy(metadata(entity))
    f = spec_of(m)
    L = f.length
    s1, s2 = max(0.0, min(s1, s2)), min(L, max(s1, s2))
    if s2 - s1 < _EPS:
        raise ValueError("El tramo indicado no tiene longitud")
    ops = _openings_of(entity, m["id"])
    for o in ops:
        d = metadata(o)
        lo, hi = float(d["offset"]), float(d["offset"]) + float(d["width"])
        if hi > s1 + 1e-9 and lo < s2 - 1e-9:
            raise ValueError("Hay una carpintería en el tramo que se quiere quitar")
    keep_before, keep_after = s1 > _EPS, s2 < L - _EPS
    if not keep_before and not keep_after:
        from .sync import DropGroupsCommand
        return [DropGroupsCommand([entity]), EraseCommand([entity, *ops])], "muro completo borrado"
    if not keep_after:
        a, b, bulge = sub_wall(m, 0.0, s1)
        return reshape_wall(entity, a, b, 1, bulge), "tramo final quitado"
    if not keep_before:
        a, b, bulge = sub_wall(m, s2, L)
        return reshape_wall(entity, a, b, 0, bulge), "tramo inicial quitado"
    a1, b1, bulge1 = sub_wall(m, 0.0, s1)
    a2, b2, bulge2 = sub_wall(m, s2, L)
    m["b"] = list(b1)
    if abs(bulge1) > 1e-9:
        m["bulge"] = bulge1
    else:
        m.pop('bulge', None)
    cmds = [EditArchitecturalCommand(entity, m, points=axis_points(m))]
    new = create_wall(a2, b2, float(m["thickness"]), float(m["height"]),
                      float(m.get("base", 0.0)), m.get("reference", "eje"), bulge=bulge2, **_props(m))
    cmds.append(new)
    for o in ops:
        d = metadata(o)
        if float(d["offset"]) >= s2 - 1e-9:
            cmds.append(_rehost(o, new, float(d["offset"]) - s2))
    return cmds, "muro partido en dos"


def crossing_params(entity, drawing):
    """Positions (m along the wall) where other walls cross it or end on it."""
    from .geom import curves as CV
    m = metadata(entity)
    f = spec_of(m)
    out = []
    for e in drawing.modelspace():
        mg = metadata(e) or {}
        if mg.get("kind") != "wall" or mg.get("id") == m["id"] or e.dxftype() != "LWPOLYLINE":
            continue
        try:
            g = spec_of(mg)
        except (ValueError, KeyError):
            continue
        reach = f.thickness / 2.0 + 1e-6
        for x in CV.intersect(f.face((f.lo + f.hi) / 2), g.face((g.lo + g.hi) / 2)):
            s = f.local(x)[0]
            sg = g.local(x)[0]
            if _EPS < s < f.length - _EPS and -reach <= sg <= g.length + reach:
                out.append(s)
    return sorted(out)


class BorraTramoTool(Tool):
    """Delete the stretch of a wall between the crossings (or crossing and
    end) around the picked point; the junctions are rebuilt."""
    name = "BORRATRAMO"
    entity_picker = True

    def start(self):
        self.name = type(self).name
        self.prompt("BORRATRAMO: designe el tramo de muro que quiere borrar:")

    def on_point(self, p):
        entity, _line = wall_from_pick(self.ctx, p)
        if entity is None:
            self.ctx.echo("BORRATRAMO: designe un muro por su contorno.")
            return
        f = spec_of(metadata(entity))
        sp, _o = f.local(p)
        cuts = crossing_params(entity, _document(self.ctx).doc)
        s1 = max([c for c in cuts if c < sp], default=0.0)
        s2 = min([c for c in cuts if c > sp], default=f.length)
        try:
            cmds, how = split_wall(entity, s1, s2)
            apply(self.ctx, "ARQ BORRATRAMO", cmds)
            self.ctx.echo(f"BORRATRAMO: {how} ({s2 - s1:.3f} m).")
        except ERRORES_ORDEN as exc:
            self.ctx.echo(f"BORRATRAMO: {exc}")
        self.prompt("BORRATRAMO: designe otro tramo o Intro para terminar:")


class ParteMuroTool(Tool):
    """Open a gap (a full-height void) in a wall between two points: the wall
    becomes two walls."""
    name = "PARTEMURO"
    entity_picker = True

    def start(self):
        self.name = type(self).name
        self.wall = None
        self.p1 = None
        self.prompt("PARTEMURO: designe el muro:")

    def on_point(self, p):
        if self.wall is None:
            entity, _line = wall_from_pick(self.ctx, p)
            if entity is None:
                self.ctx.echo("PARTEMURO: designe un muro por su contorno.")
                return
            self.wall = entity
            self.prompt("PARTEMURO: primer punto del vano:")
            return
        if self.p1 is None:
            self.p1 = tuple(p)
            self.last_point = self.p1
            self.prompt("PARTEMURO: segundo punto del vano (o longitud):")
            return
        f = spec_of(metadata(self.wall))
        s1, s2 = f.local(self.p1)[0], f.local(p)[0]
        try:
            cmds, how = split_wall(self.wall, s1, s2)
            apply(self.ctx, "ARQ PARTEMURO", cmds)
            self.ctx.echo(f"PARTEMURO: vano de {abs(s2 - s1):.3f} m; {how}.")
        except ERRORES_ORDEN as exc:
            self.ctx.echo(f"PARTEMURO: {exc}")
        self.wall = self.p1 = self.last_point = None
        self.prompt("PARTEMURO: designe otro muro o Intro para terminar:")


def exigir_mismas_propiedades(m1, m2):
    """UNIRMURO deja un solo muro con los datos del primero: si el segundo tiene
    otra altura, base, nivel, restricción, tipo o capas, se perderían sin avisar
    (TAREA 4, M4). Se pide igualarlos antes."""
    from .esquemas_modelo import propiedades_clonado_muro as propiedades
    claves = (set(propiedades(m1)) | set(propiedades(m2)) | {"height", "base", "reference"}) - {"name"}
    distintas = sorted(k for k in claves if m1.get(k) != m2.get(k))
    if distintas:
        raise ValueError("Los muros difieren en " + ", ".join(distintas)
                         + "; iguale sus propiedades antes de unirlos")

# Alias interno conservado para los módulos que aún usan este nombre.
_exigir_mismas_propiedades = exigir_mismas_propiedades


class UnirMuroTool(Tool):
    """Join two walls lying on the same axis with the same thickness into
    one (closing the gap between them). The first keeps its identity and
    receives the openings of the second."""
    name = "UNIRMURO"
    entity_picker = True

    def start(self):
        self.name = type(self).name
        self.first = None
        self.prompt("UNIRMURO: designe el primer muro (conserva su identidad):")

    def on_point(self, p):
        from core.actions import EraseCommand
        entity, _line = wall_from_pick(self.ctx, p)
        if entity is None:
            self.ctx.echo("UNIRMURO: designe un muro por su contorno.")
            return
        if self.first is None:
            self.first = entity
            self.prompt("UNIRMURO: designe el segundo muro:")
            return
        first, self.first = self.first, None
        try:
            m1, m2 = copy.deepcopy(metadata(first)), metadata(entity)
            if m1["id"] == m2["id"]:
                raise ValueError("Designe dos muros distintos")
            if float(m1.get("bulge") or 0.0) or float(m2.get("bulge") or 0.0):
                self._join_curved(first, entity, m1, m2)
                self.prompt("UNIRMURO: designe el primer muro de otra pareja o Intro para terminar:")
                return
            _exigir_mismas_propiedades(m1, m2)
            f1, f2 = _wall_frame(m1), _wall_frame(m2)
            if abs(f1.t - f2.t) > 1e-6:
                raise ValueError("Los muros tienen distinto espesor")
            if abs(D.producto_vectorial(f1.u, f2.u)) > 1e-6:
                raise ValueError("Los muros no son paralelos")
            for q in (f2.axis_point(0.0), f2.axis_point(f2.length)):
                if abs(f1.local(q)[1] - f1.mid) > 1e-3:
                    raise ValueError("Los muros no están sobre el mismo eje")
            ss = [0.0, f1.length] + [f1.local(f1.reference_point_from_axis(q))[0]
                                     for q in (f2.axis_point(0.0), f2.axis_point(f2.length))]
            smin, smax = min(ss), max(ss)
            ops1 = _openings_of(first, m1["id"])
            m1["a"], m1["b"] = list(f1.point(smin)), list(f1.point(smax))
            cmds = [EditArchitecturalCommand(first, m1, points=[f1.point(smin), f1.point(smax)])]
            for o in ops1:
                if abs(smin) > 1e-12:
                    cmds.append(DeferredCommand("ARQ hueco", lambda _d, o=o, ds=smin: edit_opening(
                        o, offset=float(metadata(o)["offset"]) - ds)))
            class _Done:                       # the first wall plays "the new wall" for _rehost
                entity = first
            for o in _openings_of(entity, m2["id"]):
                d = metadata(o)
                ends = [f1.local(f2.point(float(d["offset"]) + k))[0] - smin
                        for k in (0.0, float(d["width"]))]
                cmds.append(_rehost(o, _Done, min(ends), reversed_=ends[1] < ends[0]))
            from .sync import DropGroupsCommand
            cmds += [DropGroupsCommand([entity]), EraseCommand([entity])]
            apply(self.ctx, "ARQ UNIRMURO", cmds)
            self.ctx.echo(f"UNIRMURO: un solo muro de {smax - smin:.3f} m.")
        except ERRORES_ORDEN as exc:
            self.ctx.echo(f"UNIRMURO: {exc}")
        self.prompt("UNIRMURO: designe el primer muro de otra pareja o Intro para terminar:")

    def _join_curved(self, first, entity, m1, m2):
        """Two curved walls on the same circle (same centre, axis radius and
        thickness) become one arc, if it is not more than ``curves.MAX_SWEEP``."""
        from core.actions import EraseCommand
        from .architectural_v10 import axis_points
        try:
            _exigir_mismas_propiedades(m1, m2)
            f1, f2 = spec_of(m1), spec_of(m2)
            if not (f1.curved and f2.curved):
                raise ValueError("Un muro recto y uno curvo no se pueden unir")
            if abs(f1.thickness - f2.thickness) > 1e-6:
                raise ValueError("Los muros tienen distinto espesor")
            r1 = f1.r - f1.d * (f1.lo + f1.hi) / 2
            r2 = f2.r - f2.d * (f2.lo + f2.hi) / 2
            if math.dist(f1.c, f2.c) > 1e-3 or abs(r1 - r2) > 1e-3:
                raise ValueError("Los muros no están sobre la misma circunferencia")
            smin, smax = CD.joined_span(f1, f2)       # also when the result is over half a circle
            a, b, bulge = sub_wall(m1, smin, smax)
            m1["a"], m1["b"], m1["bulge"] = list(a), list(b), bulge
            cmds = [EditArchitecturalCommand(first, m1, points=axis_points(m1))]
            for o in _openings_of(first, m1["id"]):
                if abs(smin) > 1e-12:
                    cmds.append(DeferredCommand("ARQ hueco", lambda _d, o=o, ds=smin: edit_opening(
                        o, offset=float(metadata(o)["offset"]) - ds)))

            class _Done:
                entity = first
            for o in _openings_of(entity, m2["id"]):
                d = metadata(o)
                ends = [f1.local(f2.point(float(d["offset"]) + k, 0.0))[0] - smin
                        for k in (0.0, float(d["width"]))]
                cmds.append(_rehost(o, _Done, min(ends), reversed_=ends[1] < ends[0]))
            from .sync import DropGroupsCommand
            cmds += [DropGroupsCommand([entity]), EraseCommand([entity])]
            apply(self.ctx, "ARQ UNIRMURO", cmds)
            self.ctx.echo(f"UNIRMURO: un solo muro curvo de {smax - smin:.3f} m de desarrollo.")
        except ERRORES_ORDEN as exc:
            self.ctx.echo(f"UNIRMURO: {exc}")

documento_de_contexto = _document

propiedades_clonado_muro = _props
