# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: muros paralelos; conserva las operaciones y el único paso de Deshacer.
from __future__ import annotations
import math
from tools.base import Tool
from .architectural import metadata
from .architectural_v10 import create_wall
from .geom import curved_drafting as CD
from .geom import drafting as D
from .wall_operaciones import (
    line_of, spec_of, specs_in, apply, documento_de_contexto as _document,
)
from .incidencias_ejecucion import ERRORES_ORDEN
from .muros_interaccion import (WallTypeChoice, leer_espesor_con_aviso as _typed_thickness)


def maximo_paralelos():
    """Maximo paralelos; comparte la implementación usada por las órdenes."""
    from .bim_dialogs import MAX_PARALELOS
    return MAX_PARALELOS

# Alias interno conservado para los módulos que aún usan este nombre.
_max_paralelos = maximo_paralelos


def parallel_wall_lines(p, q, distance, side_point, thickness, body_point, count=1):
    """Líneas de referencia de ``count`` muros paralelos a p-q (sin Qt).

    El primero es ``D.parallel_wall``; cada siguiente se traslada
    ``distance + thickness`` hacia el lado de ``side_point``, de modo que entre
    caras de muros consecutivos queda siempre ``distance``."""
    a, b, ref = D.parallel_wall(p, q, distance, side_point, thickness, body_point=body_point)
    ux, uy = q[0] - p[0], q[1] - p[1]
    largo = math.hypot(ux, uy)
    nx, ny = -uy / largo, ux / largo
    if (side_point[0] - p[0]) * nx + (side_point[1] - p[1]) * ny < 0:
        nx, ny = -nx, -ny
    paso = distance + thickness
    return [((a[0] + nx * paso * i, a[1] + ny * paso * i),
             (b[0] + nx * paso * i, b[1] + ny * paso * i), ref) for i in range(int(count))]


class MuroParaleloTool(WallTypeChoice, Tool):
    """Wall parallel to a line: distance, base line, side, thickness side.
    After a wall, a click on empty space (no line) is the side of the next
    parallel, measured from the far face of the wall just made."""
    name = "MUROPARALELO"
    _last_distance = None

    @property
    def entity_picker(self):
        fase = getattr(self, 'stage', 'face')
        # Elegir la referencia es selección; el lado y el cuerpo necesitan rastreo.
        return (self.wants_raw_text() or fase in ("thickness", "count", "distance")
                or (fase == 'face' and getattr(self, 'last', None) is None))

    def start(self):
        self.name = type(self).name
        from .parameters_arq import load_defaults
        d = load_defaults(_document(self.ctx))["wall"]
        self.thickness, self.height, self.base = d["thickness"], d["height"], d["base"]
        self.bim = {k: d[k] for k in ("name", "type_name", "material", "level", "wall_category", "orden_capas", "cara_exterior") if k in d}
        self.distance = type(self)._last_distance if type(self)._last_distance is not None else 1.0
        self.face = None
        self.side = None
        self.last = None            # (a, b, ref) of the last wall made
        self.last_spec = None       # the same wall as a junctions.Wall (curved or not)
        self.count = 1              # muros a la vez (ficha o opción N)
        self.stage = "face"
        if not self._ficha(inicio=True):
            return
        self._ask_face()

    def _ficha(self, inicio=False):
        """Ficha «Muros paralelos» (tipo, espesor, distancia, número, altura y cota).
        Sin interfaz gráfica no hace nada; cancelar al empezar termina la orden."""
        from . import bim_dialogs
        if not bim_dialogs.available(self.ctx):
            return True
        valores = {'type_name': self.bim.get('type_name') if self.bim.get('layers') else None,
                   'thickness': self.thickness, 'distancia': self.distance, 'numero': self.count,
                   'height': self.height, 'base': self.base}
        try:
            v = bim_dialogs.parallel_walls_dialog(self.ctx, valores, self._types())
        except ValueError as exc:
            self.ctx.echo(f"MUROPARALELO: {exc}")
            v = None
        if v is None:
            if inicio:
                self.ctx.finish()
            return False
        if v['tipo'] is not None:
            self._apply_type(v['tipo'])
        else:
            self._generic(v['thickness'])
        self.height, self.base = v['height'], v['base']
        self.distance = type(self)._last_distance = v['distancia']
        self.count = v['numero']
        return True

    def _ask_face(self):
        self.stage = "face"
        txt = "línea base o lado de paralela" if self.last else "línea base (cara, eje, línea o arco)"
        n = f"; {self.count} muros" if self.count > 1 else ""
        self.prompt(f"MUROPARALELO ({self._type_label()}; distancia {self.distance:g} m{n}): "
                    f"indique {txt}; o teclee [distancia/Espesor/Tipo/Número/Ficha]:")

    def on_option(self, text):
        raw = str(text).strip()
        txt = raw.lower().replace(",", ".")
        if self._type_answer(raw):
            self._ask_face()
            return True
        if self.stage == "thickness":
            self.stage = "face"
            v = _typed_thickness(self, raw)
            if not v:
                if v is None:
                    self.ctx.echo("Espesor no válido.")
                self._ask_face()
                return True
            if not self._set_thickness(v):
                self._ask_face()
            return True
        if txt in ("e", "espesor"):
            self.stage = "thickness"
            self.prompt(f"Espesor total del muro nuevo (m) <{self.thickness:g}>:")
            return True
        if txt in ("t", "tipo"):
            self._ask_type()
            return True
        if self.stage == "count":
            self.stage = "face"
            try:
                n = int(txt)
                if not 1 <= n <= _max_paralelos():
                    raise ValueError
                self.count = n
            except ValueError:
                self.ctx.echo(f"Número de muros entre 1 y {_max_paralelos()}.")
            self._ask_face()
            return True
        if txt in ("n", "numero", "número"):
            self.stage = "count"
            self.prompt(f"Número de muros paralelos (1 a {_max_paralelos()}) <{self.count}>:")
            return True
        if txt in ("f", "ficha"):
            self._ficha()
            self._ask_face()
            return True
        if txt in ("d", "distancia"):
            self.stage = "distance"
            self.prompt(f"Distancia entre caras (m) <{self.distance:g}>:")
            return True
        try:
            v = float(txt)
            if not (math.isfinite(v) and v >= 0):
                raise ValueError
        except ValueError:
            if self.stage == "distance":
                self.ctx.echo("MUROPARALELO: indique una distancia finita, mayor o igual que cero.")
                return True
            return False
        self.distance = type(self)._last_distance = v
        self.ctx.echo(f"MUROPARALELO: nueva distancia {v:g} m.")
        self._ask_face()
        return True

    def on_enter(self):
        if getattr(self, "type_candidates", None) is not None or getattr(self, "choosing_type", False):
            self.type_candidates, self.choosing_type = None, False
            self._ask_face()
            return
        if self.stage in ("side", "body", "thickness", "count", "distance"):
            self._ask_face()
            return
        self.ctx.finish()

    def _picked_line(self, p):
        services = getattr(self.ctx, "services", None)
        picked = services.pick_entity(p) if services else None
        line = line_of(picked, p)
        if line is None or math.dist(*line) < 1e-6:
            return None
        return line

    def _picked_curve(self, p):
        """A curve under the click: a curved wall (its face or axis, along the whole
        wall), or an ARC or CIRCLE of the drawing. A straight line or wall: None."""
        services = getattr(self.ctx, "services", None)
        picked = services.pick_entity(p) if services else None
        if picked is None:
            return None
        from .arq_properties import resolve_arch_entity
        from .compat import require_document
        entity, _err = resolve_arch_entity(require_document(self.ctx), picked)
        if entity is not None and (metadata(entity) or {}).get("kind") == "wall":
            m = metadata(entity)
            return CD.base_from_wall(spec_of(m), p) if float(m.get("bulge") or 0.0) else None
        kind = picked.dxftype()
        if kind in ("ARC", "CIRCLE"):
            c = picked.dxf.center
            start, end = ((picked.dxf.start_angle, picked.dxf.end_angle) if kind == "ARC"
                          else (0.0, 360.0))
            return CD.base_from_arc((float(c[0]), float(c[1])), float(picked.dxf.radius), start, end)
        return None

    def _make_arcs(self, p):
        """The parallel wall(s) to a curved base: concentric, same angles. A full circle
        is two half circles (like MUROCURVO, O); otherwise the ends go to the faces
        of the neighbouring walls, as with a straight base."""
        from .geom import junctions as J
        try:
            base = self.face["base"]
            walls = CD.parallel_arcs(base, self.distance, self.side, p)
            specs, _ents = specs_in(_document(self.ctx).doc)
            cmds, made = [], []
            for a, b, bulge, ref in walls:
                if len(walls) == 1:
                    a, b, bulge = CD.extend_arc_to_faces(a, b, bulge, specs,
                                                         self.distance + self.thickness + 0.5)
                cmds.append(create_wall(a, b, self.thickness, self.height, self.base, ref,
                                        bulge=bulge, **self.bim))
                made.append((a, b, ref, bulge))
            apply(self.ctx, "ARQ MURO PARALELO", cmds)
            a, b, ref, bulge = made[-1]
            if len(made) == 1:
                self.last, self.last_thickness = (a, b, ref), self.thickness
                self.last_spec = J.Wall("ultimo", a, b, self.thickness, ref, bulge=bulge)
            else:
                self.last = self.last_spec = None
            w = J.Wall("nuevo", a, b, self.thickness, ref, bulge=bulge)
            self.ctx.echo(f"MUROPARALELO: muro curvo de {self.thickness:g} m a {self.distance:g} m "
                          f"de la línea base (radio {w.r:.3f} m, desarrollo {w.length:.3f} m).")
        except ERRORES_ORDEN as exc:
            self.ctx.echo(f"MUROPARALELO: {type(exc).__name__}: {exc}")
        self._ask_face()

    def _arc_preview(self, cursor):
        from .curve_tools import outline
        from .geom import junctions as J
        base = self.face["base"]
        if self.stage == "side":                  # the reference arc(s) at the distance, on the cursor's side
            segs = []
            for a, b, bulge, _ref in CD.parallel_arcs(base, self.distance, cursor, cursor):
                w = J.Wall("v", a, b, 0.01, "eje", bulge=bulge)
                pts = [w.point(w.length * k / 48.0, 0.0) for k in range(49)]
                segs += list(zip(pts, pts[1:]))
            return segs
        segs = []
        for a, b, bulge, ref in CD.parallel_arcs(base, self.distance, self.side, cursor):
            segs += outline(a, b, bulge, self.thickness, ref)
        return segs

    def on_point(self, p):
        if self.stage == "face":
            base = self._picked_curve(p)
            if base is not None:                   # a curved wall, an ARC or a CIRCLE
                self.face = {"base": base}
                self.stage = "side"
                self.prompt("MUROPARALELO: lado de la paralela (dentro o fuera del arco):")
                return
            line = self._picked_line(p)
            if line is not None:
                self.face = line
                self.stage = "side"
                self.prompt("MUROPARALELO: lado de la paralela:")
                return
            if self.last is None:
                self.ctx.echo("Designe una línea recta (cara de muro, eje o línea) o un arco.")
                return
            if self.last_spec is not None and self.last_spec.curved:
                # chained after a curved wall: base = its far face, side = this click
                self.face = {"base": CD.far_face_base(self.last_spec, p)}
                self.side = p
                self.stage = "body"
                self.prompt("MUROPARALELO: lado del espesor:")
                return
            # chained: base = far face of the last wall, side = this click
            a, b, ref = self.last
            f = D.Frame(a, b, self.last_thickness, ref)
            o_click = f.local(p)[1]
            off = f.hi if abs(o_click - f.hi) < abs(o_click - f.lo) else f.lo
            self.face = (f.point(0.0, off), f.point(f.length, off))
            self.side = p
            self.stage = "body"
            self.prompt("MUROPARALELO: lado del espesor:")
            return
        if self.stage == "side":
            self.side = p
            self.stage = "body"
            self.prompt("MUROPARALELO: lado del espesor:")
            return
        if self.stage == "body" and isinstance(self.face, dict):
            self._make_arcs(p)
            return
        if self.stage == "body":
            try:
                lineas = parallel_wall_lines(self.face[0], self.face[1], self.distance, self.side,
                                             self.thickness, p, self.count)
                specs, _ents = specs_in(_document(self.ctx).doc)     # straight AND curved neighbours
                cmds, a, b, ref = [], None, None, None
                for i, (a, b, ref) in enumerate(lineas):
                    a, b = CD.extend_line_to_faces(
                        a, b, specs, max_gap=(i + 1) * (self.distance + self.thickness) + 0.5)
                    cmds.append(create_wall(a, b, self.thickness, self.height, self.base, ref, **self.bim))
                apply(self.ctx, "ARQ MURO PARALELO", cmds)
                self.last, self.last_thickness = (a, b, ref), self.thickness
                self.last_spec = None
                cuantos = f"{len(cmds)} muros" if len(cmds) > 1 else "muro"
                self.ctx.echo(f"MUROPARALELO: {cuantos} de {self.thickness:g} m a {self.distance:g} m "
                              f"de la línea base ({math.dist(a, b):.3f} m de longitud).")
            except ERRORES_ORDEN as exc:
                self.ctx.echo(f"MUROPARALELO: {type(exc).__name__}: {exc}")
            self._ask_face()

    def preview_segments(self, cursor):
        from .architectural_v10 import wall_corners
        try:
            if isinstance(self.face, dict) and self.stage in ("side", "body"):
                return self._arc_preview(cursor)
            if self.stage == "side" and self.face is not None:
                return [D.parallel_line(self.face[0], self.face[1], self.distance, cursor)]
            if self.stage == "body" and self.face is not None:
                segs = []
                for a, b, ref in parallel_wall_lines(self.face[0], self.face[1], self.distance,
                                                     self.side, self.thickness, cursor, self.count):
                    c = wall_corners(a, b, self.thickness, ref)
                    segs += list(zip(c, c[1:] + c[:1]))
                return segs
        except ValueError:
            return []
        return []

documento_de_contexto = _document

leer_espesor_con_aviso = _typed_thickness
