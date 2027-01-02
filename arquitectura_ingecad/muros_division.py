# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: muros division; conserva las operaciones y el único paso de Deshacer.
from __future__ import annotations
import math
from tools.base import Tool
from .architectural_v10 import create_wall
from .geom import curved_drafting as CD
from .wall_operaciones import (
    specs_in, apply, documento_de_contexto as _document,
)
from .esquemas_modelo import propiedades_clonado_muro as _props
from .incidencias_ejecucion import ERRORES_ORDEN
from .muros_interaccion import (FACE_TOL, WallTypeChoice, leer_espesor_con_aviso as _typed_thickness)


class DivideMuroTool(WallTypeChoice, Tool):
    """Divide the span between two points into N equal clear spans with
    walls perpendicular to it (to the left of the first->second direction).
    Length: typed with L; without it, each wall reaches the facing wall."""
    name = "DIVIDEMURO"

    def start(self):
        self.name = type(self).name
        from .parameters_arq import load_defaults
        d = load_defaults(_document(self.ctx))["wall"]
        self.thickness, self.height, self.base = d["thickness"], d["height"], d["base"]
        self.bim = {k: d[k] for k in ("name", "type_name", "material", "level", "wall_category", "orden_capas", "cara_exterior") if k in d}
        self.parts = getattr(type(self), "_last_parts", 2)
        self.length = None
        self.p1 = None
        self.specs = {}             # every wall (straight and curved), read at the first point
        self.pending = None
        self._prompt()

    def _prompt(self):
        ln = f"{self.length:g} m" if self.length else "hasta el muro de enfrente"
        self.prompt(f"DIVIDEMURO ({self.parts} partes, {self._type_label()}, longitud {ln}): "
                    "primer punto o [número de partes/Longitud/Espesor/Tipo]:")

    def on_option(self, text):
        raw = str(text).strip()
        txt = raw.lower().replace(",", ".")
        if self._type_answer(raw):
            self._prompt()
            return True
        if self.pending:
            key, self.pending = self.pending, None
            if key == 'parts':
                # La respuesta pertenece a este campo: «Espesor» o «2,5» no
                # deben convertirse en otra opción de la herramienta.
                try:
                    cantidad = int(raw)
                    if cantidad < 2:
                        raise ValueError
                except ValueError:
                    self.ctx.echo('Indique un número entero de partes, al menos 2.')
                else:
                    self.parts = type(self)._last_parts = cantidad
                self._prompt()
                return True
            try:
                v = float(txt)
                if not (math.isfinite(v) and v >= 0):
                    raise ValueError
            except ValueError:
                self.ctx.echo("Valor no válido.")
                self._prompt()
                return True
            if key == "length":
                self.length = v or None
            elif v > 0:
                v = _typed_thickness(self, raw)
                if v is None:
                    self.ctx.echo("Espesor no válido.")
                if v and self._set_thickness(v):
                    return True
            self._prompt()
            return True
        if txt in ('n', 'número', 'numero', 'número de partes', 'numero de partes'):
            self.pending = 'parts'
            self.prompt(f'Número de partes (entero, al menos 2) <{self.parts}>:')
            return True
        if txt in ("l", "longitud"):
            self.pending = "length"
            self.prompt("Longitud de los muros (m; 0 = hasta el muro de enfrente):")
            return True
        if txt in ("e", "espesor"):
            self.pending = "thickness"
            self.prompt(f"Espesor total (m) <{self.thickness:g}>:")
            return True
        if txt in ("t", "tipo"):
            self._ask_type()
            return True
        if txt.isdigit() and self.p1 is None:
            n = int(txt)
            if n < 2:
                self.ctx.echo("Indique al menos 2 partes.")
            else:
                self.parts = type(self)._last_parts = n
            self._prompt()
            return True
        return False

    def on_enter(self):
        if self.pending or getattr(self, "type_candidates", None) is not None \
                or getattr(self, "choosing_type", False):
            self.pending, self.type_candidates, self.choosing_type = None, None, False
            self._prompt()
            return
        self.ctx.finish()

    def _arc_span(self, p1, p2):
        """(centre, +1 | -1) when both points lie on the same face (or axis) of ONE curved
        wall: the span is then the ARC between them along that wall (+1: counter-clockwise
        from the first point to the second), and the dividing walls are radial."""
        for w in self.specs.values():
            if not w.curved:
                continue
            (s1, o1), (s2, o2) = w.local(p1), w.local(p2)
            mid = (w.lo + w.hi) / 2
            if abs(o1 - o2) > FACE_TOL or min(abs(o1 - off) for off in (w.lo, mid, w.hi)) > FACE_TOL:
                continue
            if not all(-FACE_TOL <= s <= w.length + FACE_TOL for s in (s1, s2)) or abs(s2 - s1) < 1e-6:
                continue
            return w.c, (w.d if s2 > s1 else -w.d)
        return None

    def _lines(self, p1, p2, length, specs):
        arc = self._arc_span(p1, p2)
        if arc is not None:
            return CD.divide_arc_walls(arc[0], p1, p2, arc[1], self.parts, self.thickness, length, specs)
        return CD.divide_walls(p1, p2, self.parts, self.thickness, length, specs)

    def on_point(self, p):
        if self.p1 is None:
            self.p1 = tuple(p)
            self.last_point = self.p1
            try:
                self.specs, _ents = specs_in(_document(self.ctx).doc)
            except ERRORES_ORDEN:
                self.specs = {}
            self.prompt("DIVIDEMURO: segundo punto (los muros se dibujan a la izquierda del sentido; "
                        "con los dos puntos sobre un muro curvo, se divide su arco):")
            return
        p1, self.p1, self.last_point = self.p1, None, None
        try:
            lines = self._lines(p1, p, self.length, self.specs)
            cmds = [create_wall(a, b, self.thickness, self.height, self.base, ref, **_props(self.bim))
                    for a, b, ref in lines]
            apply(self.ctx, "ARQ DIVIDEMURO", cmds)
            self.ctx.echo(f"DIVIDEMURO: {len(cmds)} muro(s); {self.parts} partes iguales.")
        except ERRORES_ORDEN as exc:
            self.ctx.echo(f"DIVIDEMURO: {exc}")
        self._prompt()

    def preview_segments(self, cursor):
        if self.p1 is None or math.dist(self.p1, cursor) < 1e-6:
            return []
        try:
            lines = self._lines(self.p1, tuple(cursor), self.length or 1.0, None)
        except ValueError:
            return [(self.p1, tuple(cursor))]
        from .architectural_v10 import wall_corners
        segs = [(self.p1, tuple(cursor))]
        for a, b, ref in lines:
            c = wall_corners(a, b, self.thickness, ref)
            segs += list(zip(c, c[1:] + c[:1]))
        return segs

documento_de_contexto = _document

propiedades_clonado_muro = _props

leer_espesor_con_aviso = _typed_thickness
