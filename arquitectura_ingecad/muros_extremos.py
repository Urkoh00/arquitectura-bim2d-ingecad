# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: muros extremos; conserva las operaciones y el único paso de Deshacer.
from __future__ import annotations
import copy
import math
from core.commands import DeferredCommand
from .transactions import SafeArchitecturalCommand as CompositeCommand
from tools.base import Tool
from .architectural import metadata
from .architectural_v10 import EditArchitecturalCommand, conservar_declarados, create_wall, edit_opening, _find_openings
from .geom import curved_drafting as CD
from .geom import drafting as D
from .tools_v10 import MuroTool as _MuroV10
from .incidencias_ejecucion import primero
from .wall_operaciones import (
    walls_in, wall_from_pick, refuse_curved, line_of, _dist_seg, spec_of, sub_wall, specs_in, reshape_wall, apply, _document,
)
from .esquemas_modelo import propiedades_clonado_muro as _props
from .incidencias_ejecucion import ERRORES_ORDEN
from .muros_interaccion import (FACE_TOL)


class _EndTool(Tool):
    verb = ""

    @property
    def entity_picker(self):
        # Después de designar el muro, se pide un extremo geométrico.
        return getattr(self, 'wall', None) is None

    def start(self):
        self.name = type(self).name
        self.wall = None
        self.end = None
        self.prompt(f"{self.name}: designe el muro cerca del extremo que quiere {self.verb}:")

    def _pick_wall(self, p):
        entity, _line = wall_from_pick(self.ctx, p)
        if entity is None:
            self.ctx.echo(f"{self.name}: designe un muro (su contorno).")
            return False
        m = metadata(entity)
        self.wall = entity
        self.end = D.nearest_end(m["a"], m["b"], p)
        self.last_point = tuple(m["b"] if self.end == 0 else m["a"])     # fixed end
        return True

    def _apply(self, a, b):
        try:
            apply(self.ctx, f"ARQ {self.name}", reshape_wall(self.wall, a, b, self.end))
            self.ctx.echo(f"{self.name}: muro modificado; conserva su identidad BIM.")
        except ERRORES_ORDEN as exc:
            self.ctx.echo(f"{self.name}: {type(exc).__name__}: {exc}")


class EstiraMuroTool(_EndTool):
    """Extend or shorten a wall from its picked end: to a free point
    (projected on the wall's direction), to a picked line, or to another
    wall's face (near face: T; far face: L, which cuts that wall). A typed
    length goes along the cursor direction from the moving end."""
    name = "ESTIRAMURO"
    verb = "alargar o acortar"

    def _pick_wall(self, p):
        ok = super()._pick_wall(p)
        if ok:
            m = metadata(self.wall)
            self.last_point = tuple(m["a"] if self.end == 0 else m["b"])     # moving end
        return ok

    def _target(self, p):
        """(new reference line a, b, extra host commands, message)."""
        m = metadata(self.wall)
        a, b = tuple(m["a"]), tuple(m["b"])
        fixed = b if self.end == 0 else a
        if float(m.get("bulge") or 0.0):
            return self._target_curved(m, p)
        services = getattr(self.ctx, "services", None)
        picked = services.pick_entity(p) if services else None
        own = picked is not None and (picked is self.wall or
                                      m["id"] in ((metadata(picked) or {}).get("wall_ids") or []))
        line = None if (picked is None or own) else line_of(picked, p)
        if line is None:
            # free point: projected on the wall's own direction
            f = D.Frame(a, b, float(m["thickness"]), m.get("reference", "eje"))
            s, _o = f.local(p)
            x = f.point(s)
            na, nb = (x, b) if self.end == 0 else (a, x)
            if math.dist(na, nb) < 1e-6 or (self.end == 1 and s <= 0) or (self.end == 0 and s >= f.length):
                raise ValueError("El punto queda al otro lado del extremo que se conserva")
            return na, nb, [], "hasta el punto indicado"
        na, nb = D.extend_to_line(a, b, self.end, *line)
        x = na if self.end == 0 else nb
        geo, ents = walls_in(_document(self.ctx).doc)
        geo.pop(m["id"], None)
        for wid, side, _s in D.face_at(geo, x, FACE_TOL):
            g = D.end_gesture(fixed, x, float(m["thickness"]), m.get("reference", "eje"),
                              geo[wid], side)
            if g["kind"] == "L":
                host_end = 1 if g["kept"] == "start" else 0
                extra = reshape_wall(ents[wid], g["host_a"], g["host_b"], host_end)
                ne = g["new_end"]
                na, nb = (ne, b) if self.end == 0 else (a, ne)
                return na, nb, extra, "en esquina (L) con el muro designado"
            return na, nb, [], "en T contra el muro designado"
        return na, nb, [], "hasta la línea designada"

    def _target_curved(self, m, p):
        """A curved wall goes on (or back) along its own circle: to the point
        (seen from its centre) or to the crossing with the picked line."""
        w = spec_of(m)
        services = getattr(self.ctx, "services", None)
        picked = services.pick_entity(p) if services else None
        own = picked is not None and (picked is self.wall or
                                      m["id"] in ((metadata(picked) or {}).get("wall_ids") or []))
        line = None if (picked is None or own) else line_of(picked, p)
        moving = w.point(0.0 if self.end == 0 else w.length, 0.0)
        if line is None:
            s = w.local(p)[0]
            how = "hasta el punto indicado"
        else:
            from .geom import curves as CV
            q0, q1 = line
            d = (q1[0] - q0[0], q1[1] - q0[1])
            ln = math.hypot(*d)
            hits = CV.intersect(w.face(0.0), ("line", q0, (d[0] / ln, d[1] / ln)))
            x = CV.nearest(hits, moving)
            if x is None:
                raise ValueError("La línea no corta la circunferencia del muro")
            s = w.local(x)[0]
            how = "hasta la línea designada"
        s0, s1 = (s, w.length) if self.end == 0 else (0.0, s)
        if s1 - s0 < 1e-6:
            raise ValueError("El punto queda al otro lado del extremo que se conserva")
        a, b, bulge = sub_wall(m, s0, s1)
        return a, b, [], how, bulge

    def on_point(self, p):
        if self.wall is None:
            if self._pick_wall(p):
                self.prompt("ESTIRAMURO: nuevo extremo (punto, línea o cara de otro muro) o longitud:")
            return
        try:
            a, b, extra, how, *bulge = self._target(p)
            apply(self.ctx, "ARQ ESTIRAMURO", extra + reshape_wall(self.wall, a, b, self.end, *bulge))
            self.ctx.echo(f"ESTIRAMURO: muro modificado {how}; conserva su identidad BIM.")
        except ERRORES_ORDEN as exc:
            self.ctx.echo(f"ESTIRAMURO: {exc}")
            return
        self.wall = None
        self.last_point = None
        self.prompt("ESTIRAMURO: designe otro muro cerca del extremo o Intro para terminar:")

    def preview_segments(self, cursor):
        if self.wall is None:
            return []
        m = metadata(self.wall)
        try:
            if float(m.get("bulge") or 0.0):
                from .curve_tools import outline
                a, b, _x, _how, bulge = self._target_curved(m, cursor)
                return outline(a, b, bulge, float(m["thickness"]), m.get("reference", "eje"))
            f = D.Frame(m["a"], m["b"], float(m["thickness"]), m.get("reference", "eje"))
            s, _o = f.local(cursor)
            x = f.point(s)
            a, b = (x, tuple(m["b"])) if self.end == 0 else (tuple(m["a"]), x)
            from .architectural_v10 import wall_corners
            c = wall_corners(a, b, float(m["thickness"]), m.get("reference", "eje"))
            return list(zip(c, c[1:] + c[:1]))
        except ValueError:
            return []


class PivotaMuroTool(_EndTool):
    name = "PIVOTAMURO"
    verb = "mover"

    def on_point(self, p):
        if self.wall is None:
            if self._pick_wall(p):
                self.prompt("PIVOTAMURO: nueva posición del extremo:")
            return
        m = metadata(self.wall)
        try:
            a, b = D.move_end(tuple(m["a"]), tuple(m["b"]), self.end, p)
        except ValueError as exc:
            self.ctx.echo(f"PIVOTAMURO: {exc}")
            return
        self._apply(a, b)
        self.wall = None
        self.last_point = None
        self.prompt("PIVOTAMURO: designe otro muro o Intro para terminar:")

    def preview_segments(self, cursor):
        if self.wall is None:
            return []
        m = metadata(self.wall)
        try:
            a, b = D.move_end(tuple(m["a"]), tuple(m["b"]), self.end, cursor)
            if float(m.get("bulge") or 0.0):
                from .curve_tools import outline
                return outline(a, b, float(m["bulge"]), float(m["thickness"]), m.get("reference", "eje"))
            from .architectural_v10 import wall_corners
            c = wall_corners(a, b, float(m["thickness"]), m.get("reference", "eje"))
            return list(zip(c, c[1:] + c[:1]))
        except ValueError:
            return []
