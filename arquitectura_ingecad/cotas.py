# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: COTAMUROS: cotas automáticas en cadena a través de los muros.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""COTAMUROS: automatic chain dimensions across walls.

Two clicks draw a line through the plan; every wall face, column outline
and jamb it crosses is dimensioned (a line drawn outside, along a façade,
dimensions that façade's corners and openings instead), in one chain of IngeCAD aligned
dimensions (``core.actions.AddDimensionCommand``) plus an optional overall
dimension.  The points come from the same derived outline the 3D model
uses (``junction_edge`` entities), so the dimensions are the real faces.

Dimensions are ordinary IngeCAD DIMENSION entities on ARQ-COTAS with the
``ARQ`` dimension style (metres, 2 decimals, comma, tick marks), so the
user edits them with IngeCAD's own tools.  They follow the walls: see
``cotas_asociadas``.
"""
from __future__ import annotations

from .geom.tolerancias import (
    PRECISION_ACOTACION,
)

import math
from .incidencias_ejecucion import ERRORES_DATOS
from .incidencias_ejecucion import primero

DIM_LAYER = "ARQ-COTAS"
DIM_STYLE = "ARQ"
MERGE = 0.005          # points closer than 5 mm are the same face


def _seg_seg(p, q, a, b):
    """Parameter t on p->q where it crosses segment a-b, or None."""
    rx, ry = q[0] - p[0], q[1] - p[1]
    sx, sy = b[0] - a[0], b[1] - a[1]
    den = rx * sy - ry * sx
    if abs(den) < 1e-12:
        return None
    qpx, qpy = a[0] - p[0], a[1] - p[1]
    t = (qpx * sy - qpy * sx) / den
    u = (qpx * ry - qpy * rx) / den
    if -PRECISION_ACOTACION <= t <= 1 + PRECISION_ACOTACION and -PRECISION_ACOTACION <= u <= 1 + PRECISION_ACOTACION:
        return t
    return None


def _seg_arc(p, q, c, r, a0, a1):
    """Parameters t on p->q where it crosses the arc (degrees, CCW a0->a1)."""
    dx, dy = q[0] - p[0], q[1] - p[1]
    fx, fy = p[0] - c[0], p[1] - c[1]
    A = dx * dx + dy * dy
    B = 2 * (fx * dx + fy * dy)
    C = fx * fx + fy * fy - r * r
    disc = B * B - 4 * A * C
    if A < 1e-18 or disc < 0:
        return []
    out = []
    span = (a1 - a0) % 360.0 or 360.0
    for s in (-1, 1):
        t = (-B + s * math.sqrt(disc)) / (2 * A)
        if -PRECISION_ACOTACION <= t <= 1 + PRECISION_ACOTACION:
            x, y = p[0] + t * dx, p[1] + t * dy
            ang = math.degrees(math.atan2(y - c[1], x - c[0]))
            if (ang - a0) % 360.0 <= span + 1e-7:
                out.append(t)
    return out


def crossings(edges, p, q):
    """Sorted, merged points where p->q crosses the outline ``edges``.

    ``edges``: ("line", a, b) or ("arc", centre, radius, start°, end°)."""
    ts = []
    for e in edges:
        if e[0] == "line":
            t = _seg_seg(p, q, e[1], e[2])
            if t is not None:
                ts.append(t)
        else:
            ts.extend(_seg_arc(p, q, e[1], e[2], e[3], e[4]))
    length = math.hypot(q[0] - p[0], q[1] - p[1])
    if length < PRECISION_ACOTACION:
        return []
    ts.sort()
    pts, last = [], None
    for t in ts:
        if last is not None and (t - last) * length < MERGE:
            continue
        last = t
        pts.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
    return pts


def facade_points(edges, p, q, reach=3.0, tol_deg=1.0):
    """For a line drawn OUTSIDE the building, parallel to a façade: the
    corners and jambs of the nearest façade face (what is dimensioned on a
    façade: walls and openings), as (points on that face, offset of the
    drawn line from it along p->q's left normal).  ([], 0) if no straight
    face parallel to p->q lies within ``reach`` of it."""
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy)
    if L < PRECISION_ACOTACION:
        return [], 0.0
    ux, uy = dx / L, dy / L
    cand = []
    for e in edges:
        if e[0] != "line":
            continue
        a, b = e[1], e[2]
        ex, ey = b[0] - a[0], b[1] - a[1]
        le = math.hypot(ex, ey)
        if le < 1e-6 or abs(ex * uy - ey * ux) / le > math.sin(math.radians(tol_deg)):
            continue
        d = (a[0] - p[0]) * -uy + (a[1] - p[1]) * ux          # signed offset
        if abs(d) > reach:
            continue
        ta = (a[0] - p[0]) * ux + (a[1] - p[1]) * uy
        tb = (b[0] - p[0]) * ux + (b[1] - p[1]) * uy
        if max(ta, tb) < 0 or min(ta, tb) > L:
            continue
        cand.append((abs(d), ta, tb, d))
    if not cand:
        return [], 0.0
    near = min(c[0] for c in cand)
    face = primero((c[3] for c in cand if c[0] == near), "no se encuentra el dato buscado")
    ts = sorted(min(max(t, 0.0), L) for c in cand if c[0] <= near + 0.01 for t in c[1:3])
    pts, last = [], None
    for t in ts:
        if last is not None and t - last < MERGE:
            continue
        last = t
        pts.append((p[0] + ux * t - uy * face, p[1] + uy * t + ux * face))
    return pts, -face


def nivel_de_trabajo(documento):
    """La planta activa, si el dibujo tiene varias superpuestas; None si no hay que distinguirlas."""
    from .levels import load
    catalogo = load(documento)
    if catalogo.get("layer_managed") and len(catalogo["levels"]) > 1:
        return catalogo["active"]
    return None


def capa_de(dibujo, nivel, prefijo=DIM_LAYER):
    """La capa de la planta: se enciende y se apaga con ella."""
    if nivel is None:
        return prefijo
    from .level_layers import suffix
    from .levels import load
    catalogo = load(dibujo)
    return prefijo + suffix(catalogo, nivel) if any(v["id"] == nivel for v in catalogo["levels"]) else prefijo


def outline_edges(drawing, nivel=None):
    """The derived wall/column outline of the plan, as plain geometry.

    With ``nivel``, only that storey's: the storeys of a building lie one
    over another in the drawing."""
    from .architectural import metadata
    edges = []
    for e in drawing.modelspace():
        if e.dxftype() not in ("LINE", "ARC"):
            continue
        datos = metadata(e) or {}
        if datos.get("kind") != "junction_edge":
            continue
        if nivel is not None and datos.get("display_level_id", nivel) != nivel:
            continue
        if e.dxftype() == "LINE":
            edges.append(("line", (e.dxf.start.x, e.dxf.start.y), (e.dxf.end.x, e.dxf.end.y)))
        else:
            edges.append(("arc", (e.dxf.center.x, e.dxf.center.y), float(e.dxf.radius),
                          float(e.dxf.start_angle), float(e.dxf.end_angle)))
    return edges


def thin_out(points, minimum):
    """The chain without the distances shorter than ``minimum`` (general
    options): such a point is merged with the next one, so the chain stays
    continuous; the two ends are always kept.  0 keeps everything."""
    if minimum <= 0 or len(points) < 3:
        return list(points)
    out = [points[0]]
    for q in points[1:-1]:
        if math.dist(out[-1], q) >= minimum - PRECISION_ACOTACION:
            out.append(q)
    last = points[-1]
    if len(out) > 1 and math.dist(out[-1], last) < minimum - PRECISION_ACOTACION:
        out[-1] = last
    else:
        out.append(last)
    return out


def ensure_style(drawing, text_height=0.20, capa=DIM_LAYER):
    """Layer ARQ-COTAS and dimension style ARQ (metres at 1:100: 2 mm
    text, ticks, two decimals with a comma).  True when the style was
    created; for an existing style, the sizes it had (to undo the change)."""
    if capa not in drawing.layers:
        drawing.layers.add(capa, color=2)
    created = DIM_STYLE not in drawing.dimstyles
    st = drawing.dimstyles.new(DIM_STYLE) if created else drawing.dimstyles.get(DIM_STYLE)
    h = float(text_height)
    sizes = (("dimtxt", h), ("dimasz", 0.75 * h), ("dimtsz", 0.75 * h),
             ("dimexe", 0.5 * h), ("dimgap", 0.25 * h))
    if not created:
        old = {k: st.dxf.get(k) for k, _v in sizes}
        for key, value in sizes:
            st.dxf.set(key, value)
        return old
    for key, value in sizes + (("dimexo", 0.0),
                       ("dimtad", 1), ("dimtih", 0), ("dimtoh", 0), ("dimdec", 2),
                       ("dimdsep", ord(",")), ("dimzin", 0), ("dimlfac", 1.0),
                       ("dimscale", 1.0), ("dimtofl", 1)):
        try:
            st.dxf.set(key, value)
        except ERRORES_DATOS as error:
            from .incidencias_ejecucion import registrar

            registrar('cotas.estilo', error)
    return True


class EstablecerEstiloCotas:
    """Create layer + dimension style once; undo removes what it created."""
    name = "ARQ ESTILO DE COTAS"

    def __init__(self, h, capa=DIM_LAYER):
        self.h, self.capa, self.made_style, self.made_layer = h, capa, False, False

    def do(self, document):
        d = document.doc
        self.made_layer = self.capa not in d.layers
        self.made_style = ensure_style(d, self.h, self.capa)

    def undo(self, document):
        d = document.doc
        if isinstance(self.made_style, dict):          # sizes changed: put them back
            st = d.dimstyles.get(DIM_STYLE)
            for k, v in self.made_style.items():
                if v is not None:
                    st.dxf.set(k, v)
        elif self.made_style is True and DIM_STYLE in d.dimstyles and not _en_uso(d, 'dimstyle', DIM_STYLE):
            try:
                d.dimstyles.remove(DIM_STYLE)
            except (ValueError, KeyError) as exc:
                import logging
                logging.getLogger(__name__).warning('Estilo de cota %s no retirado: %s', DIM_STYLE, exc)
        if self.made_layer and self.capa in d.layers and not _en_uso(d, 'layer', self.capa):
            try:
                d.layers.remove(self.capa)
            except (ValueError, KeyError) as exc:
                import logging
                logging.getLogger(__name__).warning('Capa de cota %s no retirada: %s', self.capa, exc)

# Alias interno conservado para los módulos que aún usan este nombre.
_StyleCommand = EstablecerEstiloCotas


def _en_uso(dibujo, atributo, nombre):
    """True si alguna entidad del modelo, de un bloque o del papel usa ese estilo o capa:
    entonces Deshacer no los borra (una cota del usuario quedaría huérfana).

    Los bloques *D son el dibujo de una cota: la que cuenta es la cota."""
    for bloque in dibujo.blocks:
        if bloque.name.upper().startswith("*D"):
            continue
        for entidad in bloque:
            # ``dxf.get`` lanza DXFAttributeError si la entidad no admite el atributo
            # (una LWPOLYLINE no tiene ``dimstyle``): solo se consultan las que lo admiten.
            if entidad.dxf.is_supported(atributo) and entidad.dxf.get(atributo) == nombre:
                return True
    return False


def chain(points, p, q, offset=0.0, total_offset=None):
    """[(a, b, location)] for the chain along p->q (offset to its left,
    0 = on the drawn line) and, with ``total_offset``, the overall one."""
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / L, dx / L
    out = []
    for a, b in zip(points, points[1:]):
        out.append((a, b, (a[0] + nx * offset, a[1] + ny * offset)))
    if total_offset is not None and len(points) > 2:
        a, b = points[0], points[-1]
        out.append((a, b, (a[0] + nx * total_offset, a[1] + ny * total_offset)))
    return out


def dimension_commands(spans, documento=None, capa=DIM_LAYER):
    from core import actions
    from .presentacion import anulaciones_cota

    anulaciones = anulaciones_cota(documento)
    cmds = []
    for inicio, fin, ubicacion in spans:
        dx = fin[0] - inicio[0]
        dy = fin[1] - inicio[1]
        longitud = math.hypot(dx, dy) or 1.0
        distancia = ((ubicacion[0] - inicio[0]) * -dy
                     + (ubicacion[1] - inicio[1]) * dx) / longitud

        def crear(espacio, documento, inicio=inicio, fin=fin, distancia=distancia):
            # El constructor público acepta esta fábrica. La orden nativa sigue
            # encargándose del renderizado, la capa, las asociaciones y Deshacer.
            return espacio.add_aligned_dim(
                p1=inicio, p2=fin, distance=distancia, dimstyle=DIM_STYLE,
                override=dict(anulaciones),
            )

        comando = actions.AddDimensionCommand(crear)
        comando.layer = capa
        cmds.append(comando)
    return cmds


def _tool_base():
    from tools.base import Tool
    return Tool


class CotaMurosTool(_tool_base()):
    """COTAMUROS: two points across the walls; each face is dimensioned."""
    name = "COTAMUROS"

    def start(self):
        from .compat import require_document
        self.doc = require_document(self.ctx)
        self.p1 = None
        self.h = 0.20
        self.total = True
        self.pending = None
        self._prompt()

    def _prompt(self):
        tot = "con total" if self.total else "sin total"
        if self.p1 is None:
            self.prompt(f"COTAMUROS (texto {self.h:g} m, {tot}): primer punto de la línea de cota, "
                        "fuera de los muros, o [altura de Texto/tOtal/Fin]:".replace(".", ",", 1))
        else:
            self.prompt("COTAMUROS: segundo punto (la línea debe atravesar los muros):")

    def preview_lines(self, cursor):
        if self.p1 is None:
            return []
        return [(self.p1, (float(cursor[0]), float(cursor[1])))]

    def on_point(self, p):
        p = (float(p[0]), float(p[1]))
        if self.p1 is None:
            self.p1 = p
            self._prompt()
            return
        self._make(self.p1, p)
        self.p1 = None
        self._prompt()

    def _make(self, p, q):
        from .transactions import SafeArchitecturalCommand
        nivel = nivel_de_trabajo(self.doc)
        edges = outline_edges(self.doc.doc, nivel)
        capa = capa_de(self.doc.doc, nivel)
        pts = crossings(edges, p, q)
        offset, modo = 0.0, "muros"
        if len(pts) < 2:                 # outside, parallel to a façade
            pts, offset = facade_points(edges, p, q)
            modo = "fachada"
        if len(pts) < 2:
            self.ctx.echo("COTAMUROS: la línea no atraviesa ningún muro ni corre paralela a una fachada "
                          "(a menos de 3 m); dibújela de lado a lado o junto a la fachada.")
            return
        from .parameters_arq import general_options
        minimum = float(general_options(self.doc)["cota_minima"])
        full = len(pts)
        pts = thin_out(pts, minimum)
        away = 1.0 if offset >= 0 else -1.0
        spans = chain(pts, p, q, offset, offset + away * 3.0 * self.h if self.total else None)
        from .cotas_asociadas import comandos, datos_comunes
        claves = [*range(len(pts) - 1), "total"]
        cmds = [_StyleCommand(self.h, capa)] + comandos(
            self.doc.doc, [(k, *span) for k, span in zip(claves, spans)], p, q,
            datos_comunes(modo, self.h, self.total, minimum, nivel), self.doc)
        self.ctx.execute(SafeArchitecturalCommand("ARQ COTAS DE MUROS", cmds))
        self.ctx.echo(f"COTAMUROS: {len(pts) - 1} cotas"
                      + (" y la total" if self.total and len(pts) > 2 else "")
                      + (f" (omitidas {full - len(pts)} distancias menores de {minimum:g} m)".replace(".", ",")
                         if full > len(pts) else "")
                      + f" en la capa {capa}. Siga con otra línea o Intro para terminar.")

    def on_option(self, text):
        t = str(text).strip().lower()
        if self.pending == "h":
            self.pending = None
            try:
                v = float(t.replace(",", "."))
                if not v > 0:
                    raise ValueError
                self.h = v
            except ValueError:
                self.ctx.echo("COTAMUROS: altura de texto no válida.")
            self._prompt()
            return True
        if t in ("t", "texto"):
            self.pending = "h"
            self.prompt("Altura del texto de las cotas (m; 0,20 a escala 1:100):")
            return True
        if t in ("o", "total"):
            self.total = not self.total
            self._prompt()
            return True
        if t in ("f", "fin"):
            self.ctx.finish()
            return True
        return False

    def on_enter(self):
        self.ctx.finish()
