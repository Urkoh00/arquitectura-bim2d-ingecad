# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: muros recintos; conserva las operaciones y el único paso de Deshacer.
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


SPACE_LAYER = "ARQ-RECINTOS"


def create_space(seed, room, *, name, number, height, base=0.0, level="Planta baja", use="",
                 ceiling=False, enclosure="interior", cte=None, height_mode="manual",
                 boundary_mode="walls", level_id=None):
    """AddEntityCommand of a space: closed outline + its BIM record (seed)."""
    import uuid
    from core.actions import AddEntityCommand
    from .architectural import _xdata
    rec = {"kind": "space", "schema": 1, "id": uuid.uuid4().hex, "ifc_class": "IfcSpace",
           "seed": [float(seed[0]), float(seed[1])], "ref_vertex": list(room["outer"][0]),
           "name": name, "number": str(number), "use": use, "level": level,
           "base": float(base), "height": float(height), "ceiling": bool(ceiling), "enclosure": enclosure,
           "cte": dict(cte or {}), "area": room["area"],
           "perimeter": room["perimeter"], "islands": [[list(q) for q in h] for h in room["holes"]]}
    rec.update(height_mode=height_mode, boundary_mode=boundary_mode)
    if level_id:
        rec['level_id'] = level_id
    if boundary_mode == 'polyline':
        rec['boundary'] = [list(q) for q in room['outer']]

    def factory(msp):
        e = msp.add_lwpolyline([tuple(q) for q in room["outer"]], close=True)
        return _xdata(msp, e, rec)
    from .level_layers import tagged
    return tagged(AddEntityCommand("ARQ RECINTO", factory, layer=SPACE_LAYER),rec), rec


class RecintoTool(Tool):
    """Space (room) by a click inside it; associative to the walls."""
    name = "RECINTO"

    def wants_raw_text(self):
        from .linea_campos import entrada_con_prefijo
        return (getattr(self, 'pending', None) in ('name', 'use', 'enclosure')
                or entrada_con_prefijo(self.ctx, ('falso',)))

    @property
    def entity_picker(self):
        return self.wants_raw_text()

    def start(self):
        self.name = type(self).name
        from .parameters_arq import load_defaults
        d = load_defaults(_document(self.ctx))["wall"]
        self.slab_height = self.height = float(d["height"])
        self.ceiling = False
        self.height_mode = 'auto'
        self.boundary_mode = 'walls'
        self.points = []
        self.enclosure = "interior"
        self.level = d.get("level") or "Planta baja"
        self.use = ""
        self.cte = {}
        self.next_name = None
        self.number = None
        self.pending = None
        if not self._sheet(first=True):
            return
        self._prompt()

    def _sheet(self, first=False):
        """The space sheet for the next rooms; False if cancelled at the start."""
        from . import bim_dialogs
        try:
            if not bim_dialogs.available(self.ctx):
                return True
            values = bim_dialogs.space_properties(self.ctx, {
                "name": self.next_name or "", "use": self.use, "enclosure": self.enclosure, "cte": self.cte,
                "height": self.height, "height_mode": self.height_mode, "ceiling": self.ceiling, "level": self.level})
        except ERRORES_ORDEN as exc:
            self.ctx.echo(f"RECINTO: ficha no disponible ({type(exc).__name__}: {exc}).")
            return True
        if values is None:
            if first:
                self.ctx.echo("RECINTO: cancelado.")
                self.ctx.finish()
                return False
            return True
        self.apply_sheet(values)
        return True

    def apply_sheet(self, values):
        self.next_name = values.get("name") or None
        self.number = values.get("number") or None
        self.use = values.get("use") or ""
        self.cte = dict(values.get("cte") or {})
        self.enclosure = values.get("enclosure") or "interior"
        self.height = float(values.get("height") or self.height)
        self.ceiling = bool(values.get("ceiling"))
        self.height_mode = values.get("height_mode", self.height_mode)
        if not self.ceiling:
            self.slab_height = self.height
        self.level = values.get("level") or self.level

    def _prompt(self):
        mode = 'envolvente automática' if self.height_mode == 'auto' else 'altura manual'
        if self.boundary_mode == 'polyline':
            self.prompt(f'RECINTO ({mode}): puntos de la polilínea; Intro para cerrar [Retroceder/Clic]:')
        else:
            self.prompt(f'RECINTO ({mode}, altura de reserva {self.height:g} m): clic interior '
                        '[Polilínea/Nombre/Altura/Envolvente/Falso techo/Tipo/Uso/D ficha]:')

    def _count(self):
        return sum(1 for e in _document(self.ctx).doc.modelspace()
                   if (metadata(e) or {}).get("kind") == "space")

    def on_option(self, text):
        raw = str(text).strip()
        txt = raw.lower()
        if not self.pending:
            if txt in ('p', 'polilínea', 'polilinea'):
                self.boundary_mode = 'polyline'; self.points = []; self.last_point = None
                self._prompt(); return True
            if txt in ('clic',):
                self.boundary_mode = 'walls'; self.points = []; self.last_point = None
                self._prompt(); return True
            if txt in ('retroceder', 'r') and self.points:
                self.points.pop(); self.last_point = self.points[-1] if self.points else None
                self._prompt(); return True
            if txt in ('envolvente', 'e'):
                self.height_mode = 'auto'; self._prompt(); return True
        if self.pending:
            key, self.pending = self.pending, None
            if key == "name":
                self.next_name = raw
            elif key == "use":
                self.use = raw
            elif key == "enclosure":
                if txt.startswith(("d", "patio")):
                    self.enclosure = "exterior_descubierto"
                else:
                    self.enclosure = "exterior_cubierto" if txt.startswith(("e", "c")) else "interior"
            elif key == "ceiling":
                try:
                    v = float(txt.replace(",", ".")) if txt else 0.0
                    if not (math.isfinite(v) and v >= 0):
                        raise ValueError
                    if v > 0:
                        self.height, self.ceiling = v, True
                        self.height_mode = "auto"
                    else:
                        self.height, self.ceiling = self.slab_height, False
                except ValueError:
                    self.ctx.echo("Altura no válida.")
            else:
                try:
                    v = float(txt.replace(",", "."))
                    if not (math.isfinite(v) and v > 0):
                        raise ValueError
                    self.height = v
                    self.height_mode = "manual"
                except ValueError:
                    self.ctx.echo("Altura no válida.")
            self._prompt()
            return True
        if txt in ("n", "nombre"):
            self.pending = "name"
            self.prompt("Nombre del recinto:")
            return True
        if txt in ("a", "altura"):
            self.pending = "height"
            self.prompt(f"Altura libre del recinto (m) <{self.height:g}>:")
            return True
        if txt in ("t", "tipo"):
            self.pending = "enclosure"
            self.prompt("Tipo de recinto [Interior/Cubierto (terraza, balcón, porche)/Descubierto (patio)]:")
            return True
        if txt in ("f", "falso techo", "falsotecho", "techo"):
            self.pending = "ceiling"
            self.prompt("Altura libre bajo el falso techo (m; 0 = sin falso techo, hasta el forjado):")
            return True
        if txt in ("d", "ficha", "dialogo", "diálogo"):
            self._sheet()
            self._prompt()
            return True
        if txt in ("u", "uso"):
            self.pending = "use"
            self.prompt("Uso del recinto (p. ej. habitable, no habitable):")
            return True
        return False

    def on_enter(self):
        if self.pending:
            self.pending = None
            self._prompt()
            return
        if self.boundary_mode == 'polyline':
            from .slabs import region
            from .geom import spaces as SP, polygon as P
            try:
                room = region(self.points)
                room['perimeter'] = SP._perimeter(room['outer'])
                piece = max(room['pieces'], key=P.area)
                seed = tuple(sum(q[i] for q in piece)/len(piece) for i in (0, 1))
                if not self._create(seed, room):
                    return
            except ValueError as exc:
                self.ctx.echo('RECINTO: '+str(exc)); return
            self.points = []; self.last_point = None; self._prompt(); return
        self.ctx.finish()

    def preview_segments(self, cursor):
        if self.boundary_mode != 'polyline' or not self.points:
            return []
        pts = self.points + ([tuple(cursor[:2])] if cursor is not None else [])
        return list(zip(pts, pts[1:]+pts[:1]))

    def preview_entities(self, cursor):
        if self.boundary_mode != 'polyline' or not self.points or cursor is None:
            return []
        from ezdxf.entities import Text
        a, b = self.points[-1], tuple(cursor[:2])
        return [Text.new(dxfattribs={'text': f'{math.dist(a,b):.3f} m', 'height': .15,
                                    'insert': ((a[0]+b[0])/2, (a[1]+b[1])/2, 0)})]

    def on_point(self, p):
        if self.boundary_mode == 'polyline':
            self.points.append(tuple(map(float, p[:2])))
            self.last_point = self.points[-1]; self._prompt(); return
        from .exchange import read_model
        from .geom import spaces as SP
        doc = _document(self.ctx).doc
        records, columns, _ops, _issues = read_model(doc, strict=False)
        from .geom.bands import solve_records
        from .levels import load
        catalog = load(doc)
        lv = primero((v for v in catalog['levels'] if v['id'] == catalog['active']), "el nivel no figura en el catálogo de niveles")
        from . import particiones_virtuales as VP
        result = solve_records(records, columns, VP.read(doc))
        from .cabinets import red_recintos
        result = red_recintos(result, doc)
        room, why = SP.space_at(SP.network_at(result, lv['elevation']), p,
                                partitions=VP.segments_at(result.virtual_partitions, lv['elevation']))
        if room is None:
            self.ctx.echo("RECINTO: " + ("el punto está dentro de un muro o pilar."
                                         if why == "muro" else
                                         "la estancia no está cerrada (falta un muro o una separación)."))
            return
        for e in doc.modelspace():
            m = metadata(e) or {}
            if m.get("kind") == "space" and m.get("seed"):
                if abs(float(m.get('base', 0))-lv['elevation']) > 1e-7:
                    continue
                if m.get('level_id') and m['level_id'] != lv['id']:
                    continue
                from .space_envelope import outline
                other, _w = outline(m, result, e)
                if other is not None and other["outer"] == room["outer"]:
                    self.ctx.echo(f"RECINTO: esa estancia ya es el recinto {m.get('name')}.")
                    return
        self._create(p, room)

    def _create(self, p, room):
        from . import space_envelope as SE
        from .levels import load, catalog_steps
        from .transactions import SafeArchitecturalCommand
        doc = _document(self.ctx)
        if int(doc.doc.header.get('$INSUNITS', 0)) not in (0, 6):
            self.ctx.echo('RECINTO exige metros; convierta las unidades explícitamente')
            return False
        catalog = load(doc)
        lv = primero((v for v in catalog['levels'] if v['id'] == catalog['active']), "el nivel no figura en el catálogo de niveles")
        n = self._count() + 1
        name = self.next_name or f"Recinto {n}"
        number = self.number or n
        self.next_name = self.number = None
        cmd, rec = create_space(p, room, name=name, number=number, height=self.height,
                                level=self.level, use=self.use, ceiling=self.ceiling,
                                enclosure=self.enclosure, cte=self.cte,
                                base=lv['elevation'], level_id=lv['id'],
                                height_mode=self.height_mode, boundary_mode=self.boundary_mode)
        try:
            envelope = SE.resolve(rec, room, SE.boundaries(doc.doc))
            rec['level'] = lv['name']
            steps = [*catalog_steps(doc, catalog), cmd]
            apply(self.ctx, "ARQ RECINTO", [SafeArchitecturalCommand('ARQ recinto y nivel', steps)], kind="space")
        except ERRORES_ORDEN as exc:
            self.ctx.echo(f"RECINTO: {type(exc).__name__}: {exc}")
            return False
        islas = f", {len(room['holes'])} isla(s) descontada(s)" if room["holes"] else ""
        num = lambda v: f"{v:.2f}".replace(".", ",")  # noqa: E731
        self.ctx.echo(f"RECINTO: {name}: {num(room['area'])} m², perímetro {num(room['perimeter'])} m"
                      f"{islas}; altura libre máxima {num(envelope['height'])} m, límite {envelope['upper_limit']}"
                      f"{' hasta el falso techo' if self.ceiling else ''}.")
        self._prompt()
        return True
