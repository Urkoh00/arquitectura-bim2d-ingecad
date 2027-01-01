# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: LINEASAMURO: plan de conversión de solo lectura (clasificación y vista previa) y su
#   confirmación.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Read-only classification/preview and explicit commit, using the existing reader.

No external recognizer is copied. INSERT contents are read virtually and never
hidden; ambiguous/unsupported categories remain visible for manual processing.
"""

from __future__ import annotations
from .conversion_contextos import (
    ContextoDetectarTramosConversion,
    ContextoEmitirConversion,
    ContextoLeerFuentesConversion,
)

from .geom.tolerancias import (
    PRECISION_CONVERSION_PLANO,
)
from functools import partial

from .incidencias_ejecucion import ERRORES_DATOS, registrar
import math
from dataclasses import dataclass, field

from .conversion_capas import rol_de_capa
from .conversion_trazos import caras_de_trazo_grueso, huecos_sobre_muro, peldanos
from .entrada_revisada import es_capa_revisada, filtrar_huecos

ROLES = {
    "muros": "Muros",
    "medianeras": "Medianeras",
    "particiones": "Particiones",
    "pilares": "Pilares",
    "carpinteria": "Carpintería (puerta o ventana según el dibujo)",
    "ventanas": "Ventanas",
    "puertas": "Puertas",
    "vanos": "Vanos",
    "rejas": "Rejas",
    "barandillas": "Barandillas",
    "escaleras": "Escaleras",
    "armarios": "Armarios (nicho y frentes)",
}
WALLS = {"muros", "medianeras", "particiones"}
MANUAL = {"rejas", "barandillas", "escaleras", "armarios"}
OPENINGS = {"carpinteria", "puertas", "ventanas", "vanos"}
VOTES = {"puertas": "door", "ventanas": "window", "vanos": "void"}  # «carpinteria» no vota
BLOCK_DEPTH = 4
ROLE_ALIASES = {"tabiques": "particiones"}


def role_name(role):
    """Nombre vigente de una categoría de conversión (acepta el anterior)."""
    return ROLE_ALIASES.get(role, role)


@dataclass
class Classification:
    layers: dict = field(default_factory=dict)
    handles: dict = field(default_factory=dict)
    layers_confirmed: bool = False
    thickness_ranges: dict = field(default_factory=dict)
    reviewed_source: object = None
    reviewed_wall_role: str = ""

    def __post_init__(self):
        # v1.48.1: «tabiques» se llama «particiones»; se aceptan clasificaciones
        # y rangos guardados con el nombre anterior.
        self.layers = {k: role_name(v) for k, v in self.layers.items()}
        self.handles = {k: role_name(v) for k, v in self.handles.items()}
        self.thickness_ranges = {role_name(k): v for k, v in self.thickness_ranges.items()}
        self.reviewed_wall_role = role_name(self.reviewed_wall_role)

    def role(self, entity):
        if self.reviewed_source is not None:
            categoria = role_name(self.reviewed_source.categoria(entity))
            if (
                self.reviewed_wall_role
                and categoria in WALLS
                and categoria != self.reviewed_wall_role
            ):
                return None
            return categoria
        if es_capa_revisada(entity.dxf.layer):
            return None
        return self.handles.get(entity.dxf.handle, self.layers.get(entity.dxf.layer))

    def leaf_role(self, part, insert_layer, forced):
        """Role of an entity read inside a block: a graphical assignment of the
        block reference wins; otherwise the entity's OWN layer (layer «0» takes the
        reference's layer, as in DXF)."""
        if self.reviewed_source is not None:
            return None
        if es_capa_revisada(part.dxf.layer) or es_capa_revisada(insert_layer):
            return None
        if forced:
            return forced
        layer = part.dxf.layer
        return self.layers.get(insert_layer if layer == "0" else layer)

    def assign(self, handles, role):
        role = role_name(role)
        if role not in ROLES:
            raise ValueError("Categoría no válida")
        for h in handles:
            self.handles[str(h)] = role


@dataclass
class Plan:
    result: tuple
    sources: list
    warnings: list
    drawing: object
    fingerprint: str
    window: tuple
    height: float
    origin: str
    wall_roles: list = field(default_factory=list)
    curved_openings: list = field(default_factory=list)
    opening_details: list = field(default_factory=list)
    review_segments: list = field(default_factory=list)
    opening_reader: object = field(default=None, repr=False)
    _preview_symbols: object = field(default=None, init=False, repr=False)
    _leidos: dict = field(default_factory=dict, init=False, repr=False)
    reviewed_source: object = field(default=None, repr=False)
    curved_roles: list = field(default_factory=list)

    #: muros retirados con un clic: (curvo, índice)
    retirados: set = field(default_factory=set)

    def pulsar(self, punto):
        """Un clic en la vista previa: un hueco pasa a ventana, puerta, vano o nada; un muro se quita o se repone.

        Devuelve lo que ha cambiado, o None si allí no hay nada."""
        from .geom.junctions import Wall

        punto = (float(punto[0]), float(punto[1]))
        mejor = None
        for curvo, muros, huecos in (
            (False, self.result[0], self.result[1]),
            (True, self.result[3], self.curved_openings),
        ):
            for k, datos in enumerate(muros):
                muro = Wall("clic", *datos[:3], "eje", bulge=datos[3] if curvo else 0.0)
                s, o = muro.local(punto)
                if not -0.05 <= s <= muro.length + 0.05 or abs(o) > muro.thickness / 2 + 0.10:
                    continue
                if mejor is None or abs(o) < mejor[0]:
                    dentro = [
                        n for n, h in enumerate(huecos) if h[0] == k and abs(s - h[1]) <= h[2] / 2
                    ]
                    mejor = (abs(o), curvo, k, dentro[0] if dentro else None, huecos)
        if mejor is None:
            return None
        _d, curvo, k, numero, huecos = mejor
        self._preview_symbols = None
        if numero is None or (curvo, k) in self.retirados:
            self.retirados ^= {(curvo, k)}
            return (
                "Muro quitado de la conversión" if (curvo, k) in self.retirados else "Muro repuesto"
            )
        _k, pos, ancho, tipo, bisagra, lado = huecos[numero]
        nuevo = {"door": "window", "window": "void", "void": "nada", "nada": "door"}[tipo]
        if numero not in self._leidos.setdefault(curvo, {}):
            self._leidos[curvo][numero] = (
                tipo,
                bisagra,
                lado,
                None if curvo else self.opening_details[numero],
            )
        antes = self._leidos[curvo][numero]
        # Al volver a lo que se leyó en el plano se recuperan su mano y sus hojas.
        bisagra, lado, detalle = antes[1:] if nuevo == antes[0] else (-1, 1, {})
        huecos[numero] = (k, pos, ancho, nuevo, bisagra, lado)
        if not curvo:
            self.opening_details[numero] = dict(detalle)
        return {
            "door": "Puerta",
            "window": "Ventana",
            "void": "Vano",
            "nada": "Hueco quitado: el muro queda macizo",
        }[nuevo]

    def fuentes_finales(self):
        """Lo dibujado que se sustituye: las líneas de un muro o un hueco quitados siguen a la vista."""
        from .convert_tools import segmentos_de_entidad as _segments
        from .geom.junctions import Wall

        quitados = [
            Wall(
                "clic",
                *(self.result[3] if curvo else self.result[0])[k][:3],
                "eje",
                bulge=self.result[3][k][3] if curvo else 0.0,
            )
            for curvo, k in self.retirados
        ]
        tramos = [(w, 0.0, w.length) for w in quitados]
        for curvo, muros, huecos in (
            (False, self.result[0], self.result[1]),
            (True, self.result[3], self.curved_openings),
        ):
            tramos += [
                (
                    Wall("clic", *muros[h[0]][:3], "eje", bulge=muros[h[0]][3] if curvo else 0.0),
                    h[1] - h[2] / 2,
                    h[1] + h[2] / 2,
                )
                for h in huecos
                if h[3] == "nada"
            ]
        if not tramos:
            return self.sources

        def suyo(entidad):
            puntos = [((s[0] + s[2]) / 2, (s[1] + s[3]) / 2) for s in _segments(entidad)]
            return bool(puntos) and any(
                all(
                    lo - 0.05 <= w.local(q)[0] <= hi + 0.05
                    and abs(w.local(q)[1]) <= w.thickness / 2 + hi - lo
                    if w not in quitados
                    else abs(w.local(q)[1]) <= w.thickness / 2 + 0.05
                    and -0.05 <= w.local(q)[0] <= hi + 0.05
                    for q in puntos
                )
                for w, lo, hi in tramos
            )

        return [e for e in self.sources if not suyo(e)]

    @property
    def segments(self):
        from .geom.junctions import Wall

        lines = [
            (a, b)
            for k, (a, b, _t) in enumerate(self.result[0])
            if (False, k) not in self.retirados
        ]
        for k, (a, b, t, bulge) in enumerate(self.result[3]):
            if (True, k) in self.retirados:
                continue
            spec = Wall("preview", a, b, t, "eje", bulge=bulge)
            points = spec.run(0.0, a, b)
            lines.extend(zip(points, points[1:]))
        return (
            lines
            + [s for group in self.opening_symbols().values() for s in group]
            + self.review_segments
        )

    def opening_symbols(self):
        """Native carpentry symbols, flattened only for tool feedback.

        No entities or annotation system are added to the drawing. An X
        identifies an unfilled opening. Works through preview_segments on
        both supported hosts without requiring custom overlay colours.
        """
        if self._preview_symbols is not None:
            return self._preview_symbols
        from .geom.junctions import Wall
        from . import openings as OP, convert_tools as C

        groups = {"door": [], "window": [], "void": []}
        walls = [Wall("preview", a, b, t, "eje") for a, b, t in self.result[0]]
        curves = [Wall("preview", a, b, t, "eje", bulge=bulge) for a, b, t, bulge in self.result[3]]
        for hosts, operations in ((walls, self.result[1]), (curves, self.curved_openings)):
            for number, (k, pos, width, kind, hinge, side) in enumerate(operations):
                if kind == "nada" or (hosts is curves, k) in self.retirados:
                    continue
                spec = hosts[k]
                s0, s1 = pos - width / 2, pos + width / 2
                if kind == "void":
                    groups[kind].extend(
                        [
                            (spec.point(s0, spec.lo), spec.point(s1, spec.hi)),
                            (spec.point(s0, spec.hi), spec.point(s1, spec.lo)),
                        ]
                    )
                    continue
                rec = OP.normalise(
                    {
                        "type": kind,
                        "offset": s0,
                        "width": width,
                        "height": min(2.1, self.height),
                        "sill": 0.0,
                        "hinge": int(hinge > 0),
                        "side": 1 if side >= 0 else -1,
                        "chord": OP.chord_of(spec, width),
                        **(
                            self.opening_details[number]
                            if hosts is walls and self.opening_details
                            else {}
                        ),
                    }
                )
                for glyph in OP.plan_symbol(spec, rec):
                    if glyph[0] == "line":
                        groups[kind].append((glyph[1], glyph[2]))
                    elif glyph[0] == "poly":
                        points = glyph[1]
                        groups[kind].extend(
                            zip(points, points[1:] + (points[:1] if glyph[2] else []))
                        )
                    elif glyph[0] == "arc":
                        center, r, a0, a1 = glyph[1:]
                        a0, a1 = math.radians(a0), math.radians(a1)
                        if a1 <= a0:
                            a1 += math.tau
                        groups[kind].extend(
                            ((s[0], s[1]), (s[2], s[3])) for s in C.aplanar_arco(center, r, a0, a1)
                        )
        self._preview_symbols = groups
        return groups


def layers_present(drawing):
    """Layers of the drawn entities, including those inside block references
    (a plan is often a block): the classification sheet lists them all."""
    found = set()

    def walk(entity, insert_layer, depth):
        layer = entity.dxf.layer
        if entity.dxftype() == "INSERT":
            found.add(layer)
            if depth >= BLOCK_DEPTH:
                return
            try:
                for child in entity.virtual_entities():
                    walk(child, layer if layer != "0" else insert_layer, depth + 1)
            except ERRORES_DATOS as error:
                registrar("conversion.layers_present", error, entidad=entity)
            return
        found.add(insert_layer if (layer == "0" and insert_layer) else layer)

    for e in drawing.modelspace():
        walk(e, None, 0)
    return sorted(found)


def guess_roles(layers):
    """{layer: role} proposed from the layer names; the operator confirms or
    changes them in the sheet. Layers with no hint are left out (not converted)."""
    out = {}
    for name in layers:
        if es_capa_revisada(name):
            continue
        n = str(name).lower()
        canonical = {
            "arq-muros": "muros",
            "arq-tabiques": "particiones",
            "arq-particiones": "particiones",
            "arq-pilares": "pilares",
            "arq-puertas": "puertas",
            "arq-ventanas": "ventanas",
            "arq-armarios": "armarios",
            "arq-escaleras": "escaleras",
        }
        if n.startswith("arq-"):
            if n in canonical:
                out[name] = canonical[n]
            continue
        role = rol_de_capa(name)
        if role:
            out[name] = role
    return out


def fingerprint(drawing):
    """Conservative concurrency guard; includes source entity state, not file names."""
    import hashlib
    from ezdxf.lldxf.tagwriter import TagCollector

    digest = hashlib.sha256()
    for e in drawing.modelspace():
        digest.update(repr(TagCollector.dxftags(e)).encode())
        # a heavy POLYLINE keeps its vertices as entities of their own
        for vertex in getattr(e, "vertices", ()) if e.dxftype() == "POLYLINE" else ():
            digest.update(repr(TagCollector.dxftags(vertex)).encode())
    # INSERT references do not contain their definitions. Editing a nested
    # block after preview must invalidate the plan too, as must unit changes.
    for block in sorted(drawing.blocks, key=lambda b: b.name):
        digest.update(block.name.encode())
        digest.update(repr(TagCollector.dxftags(block.block)).encode())
        for e in block:
            digest.update(repr(TagCollector.dxftags(e)).encode())
    digest.update(repr(drawing.header.get("$INSUNITS", 0)).encode())
    return digest.hexdigest()


RECINTO_MINIMO = 0.60  # m: lado menor de un recinto rodeado por un muro relleno


def _borde_de_rayado(path):
    if not hasattr(path, "vertices"):
        # A polygon made of native HATCH line edges needs no flattening.
        edges = list(path.edges)
        if not edges or any(type(e).__name__ != "LineEdge" for e in edges):
            raise ValueError("Rayado con aristas curvas: revisión manual")
        if any(
            math.dist(e.end, edges[(i + 1) % len(edges)].start) > PRECISION_CONVERSION_PLANO
            for i, e in enumerate(edges)
        ):
            raise ValueError("Contorno de rayado abierto: revisión manual")
        return [tuple(e.start) for e in edges]
    if any(abs(p[2]) > 1e-12 for p in path.vertices):
        raise ValueError("Rayado curvo: revisión manual")
    return [tuple(p[:2]) for p in path.vertices]


def contornos_de_entidades(entity, con_huecos=False):
    """Contornos de entidades; comparte la implementación usada por las órdenes."""
    typ = entity.dxftype()
    if typ in ("SOLID", "TRACE"):
        if any(abs(p.z) > PRECISION_CONVERSION_PLANO for p in entity.wcs_vertices()):
            raise ValueError("Relleno fuera del plano XY: revisión manual")
        return [[(float(p.x), float(p.y)) for p in entity.wcs_vertices()]]
    if typ == "HATCH":
        # Un muro relleno puede rodear recintos: todos sus bordes son caras. Los
        # demás rayados con agujeros, y los de borde curvo, quedan sin leer.
        paths = list(entity.paths)
        if len(paths) != 1 and not (con_huecos and paths):
            raise ValueError("Rayado con agujeros: revisión manual")
        bordes = [_borde_de_rayado(path) for path in paths]
        # Un agujero más estrecho que una habitación no es un recinto: es una
        # cámara, una rejilla… y rellenarlo inventaría el muro.
        if len(bordes) > 1 and sum(
            min(max(p[i] for p in b) - min(p[i] for p in b) for i in (0, 1)) < RECINTO_MINIMO
            for b in bordes
        ):
            raise ValueError("Rayado con agujeros: revisión manual")
        return bordes
    return None


# Alias interno conservado para los módulos que aún usan este nombre.
_outlines = contornos_de_entidades


def hidden_layers(drawing):
    """Names of the layers switched off or frozen: what the operator has hidden
    is not converted (unless designated graphically)."""
    out = set()
    for layer in drawing.layers:
        try:
            if layer.is_off() or layer.is_frozen():
                out.add(layer.dxf.name)
        except ERRORES_DATOS as error:
            registrar("conversion.hidden_layers", error, entidad=layer)
    return out


SWING_MIN = 0.35  # m: a door's swing (or a leaf) is never smaller than this


GIRO_ENORME = 20.0  # ningún giro llega a 20 m: el plano está en cm o en mm


def scale_check(leaves):
    """ValueError when the plan is clearly not at full size in metres: the
    swings drawn in the carpentry are far too small for a door (a plan drawn at
    1:4, 1:5…, or in other units without $INSUNITS). Returns quietly otherwise."""
    radii = []
    for part, role in leaves:
        if role not in OPENINGS:
            continue
        try:
            if part.dxftype() == "ARC" and part.dxf.end_angle != part.dxf.start_angle:
                radii.append(float(part.dxf.radius))
            elif part.dxftype() in ("LWPOLYLINE", "POLYLINE"):
                from .convert_tools import polyline_vertices

                pts = (polyline_vertices(part) or ([], False))[0]
                for (x0, y0, b), (x1, y1, _b) in zip(pts, pts[1:]):
                    if abs(b) > 0.05:
                        chord = math.hypot(x1 - x0, y1 - y0)
                        radii.append(chord * (1 + b * b) / (4 * abs(b)))
        except ERRORES_DATOS as error:
            registrar("conversion.scale_check", error, entidad=part)
    if len(radii) < 2:
        return
    radii.sort()
    r = radii[len(radii) // 2]
    if r >= GIRO_ENORME:
        unidad, factor = ("milímetros", "0,001") if r >= 200 else ("centímetros", "0,01")
        raise ValueError(
            f"el plano parece dibujado en {unidad}: los giros de las puertas miden {r:.0f} de radio y en metros "
            f"medirían en torno a 0,80. Redúzcalo con ESCALA (factor {factor}) desde un punto y repita LINEASAMURO"
        )
    if r >= SWING_MIN or r <= 0:
        return
    k = max(2, round(0.8 / r))
    fmt = lambda v: f"{v:.3f}".replace(".", ",")  # noqa: E731
    raise ValueError(
        f"el plano no parece estar a escala real en metros: los giros de las puertas miden "
        f"{fmt(r)} de radio y a escala real medirían en torno a 0,80. Probablemente está "
        f"dibujado a 1/{k}: escale el dibujo con ESCALA (factor {k}) desde un punto y repita "
        f"LINEASAMURO"
    )


PARALELISMO_AMPLIO = 0.03  # m: el de un levantamiento, que es el que se propone


def aviso_paralelismo(doc, lo, hi, tmin, tmax, parallel, resultado):
    """Avisa, con cifras, cuando quedan caras sin pareja solo porque no son bien paralelas."""
    from .convert_tools import detect_all

    def sueltas(leido):
        return math.fsum(
            math.dist(f[:2], f[2:4]) for f in leido[5] if math.dist(f[:2], f[2:4]) > 1.0
        )

    antes = sueltas(resultado)
    if parallel >= PARALELISMO_AMPLIO or antes < 2.0:
        return []
    ahora = sueltas(
        detect_all(doc, lo, hi, tmin, tmax, {"WALL"}, {"COLUMN"}, {"OPENING"}, PARALELISMO_AMPLIO)
    )
    if ahora > 0.7 * antes:
        return []
    metros = lambda v: f"{v:.1f}".replace(".", ",")  # noqa: E731
    return [
        f"{metros(antes)} m de caras de muro no tienen pareja porque no son bien paralelas; con un paralelismo de 0,03 m "
        f"quedarían {metros(ahora)} m. Cámbielo y repita."
    ]


# Los colaboradores reciben las capturas al llamar: los cambios de widgets y frentes siguen siendo actuales.
def _conversion_categoria(role):
    if role not in ROLES:
        raise ValueError("Categoría no válida")
    return "WALL" if role in WALLS else "COLUMN" if role == "pilares" else "OPENING"


def _conversion_conservar_manual(part, role, *, manual_counts, cabinet_bounds):
    manual_counts[role] += 1
    if role == "armarios":
        from ezdxf import bbox

        box = bbox.extents([part])
        if box.has_data:
            cabinet_bounds.append((box.extmin, box.extmax))


def _conversion_linea_representada(segment, *, C, result, source_specs):
    if C.sobre_cara_de_muro(segment, result[0]):
        return True
    for w in source_specs:
        sa, oa = w.local(segment[:2])
        sb, ob = w.local(segment[2:4])
        if min(sa, sb) < -0.02 or max(sa, sb) > w.length + 0.02:
            continue
        cap = (
            abs(sa - sb) < 0.02
            and abs(min(oa, ob) - w.lo) < 0.02
            and abs(max(oa, ob) - w.hi) < 0.02
        )
        face = w.curved and max(abs(abs(o) - w.thickness / 2) for o in (oa, ob)) < 0.002
        if cap or face:
            return True
    return False


def _conversion_arco_representado(arc, *, curve_specs):
    center, radius, a0, a1 = arc
    for step in range(9):
        angle = a0 + (a1 - a0) * step / 8
        pt = (center[0] + radius * math.cos(angle), center[1] + radius * math.sin(angle))
        if not any(
            math.dist(w.c, center) < 1e-5
            and abs(abs(radius - w.r) - w.thickness / 2) < 1e-5
            and -1e-6 <= w.local(pt)[0] <= w.length + 1e-6
            for w in curve_specs
        ):
            return False
    return True


def _conversion_papel_cercano(centro, *, leaves, bbox):
    cercano = None
    for entidad, papel in leaves:
        if papel not in WALLS:
            continue
        try:
            caja = bbox.extents([entidad])
            if not caja.has_data:
                continue
            distancia = math.dist((caja.center.x, caja.center.y), centro)
            if cercano is None or distancia < cercano[0]:
                cercano = (distancia, papel)
        except ERRORES_DATOS as error:
            registrar("conversion.bbox_muro", error, entidad=entidad)
            continue
    return cercano[1] if cercano else "muros"


def _conversion_emitir(*, campos_formulario: ContextoEmitirConversion):
    part = campos_formulario.part
    if part.dxftype() == "INSERT":
        if campos_formulario.depth >= BLOCK_DEPTH:
            campos_formulario.warnings.append("Bloque anidado demasiado profundo; conservado")
            return
        here = part.dxf.layer if part.dxf.layer != "0" else campos_formulario.insert_layer
        try:
            for child in part.virtual_entities():
                campos_formulario.emit(
                    child,
                    campos_formulario.source,
                    here,
                    campos_formulario.forced,
                    campos_formulario.depth + 1,
                )
        except ERRORES_DATOS as exc:
            registrar("conversion.analyse", exc, entidad=part)
            campos_formulario.warnings.append("Bloque no legible: " + type(exc).__name__)
        return
    if (
        campos_formulario.depth
        and not campos_formulario.forced
        and part.dxf.layer in campos_formulario.hidden
    ):
        return
    leaf = (
        campos_formulario.classification.leaf_role(
            part, campos_formulario.insert_layer, campos_formulario.forced
        )
        if campos_formulario.depth
        else campos_formulario.role
    )
    if not leaf:
        return
    if part.dxftype() == "MLINE":
        for child in part.virtual_entities():
            campos_formulario.emit(
                child,
                campos_formulario.source,
                campos_formulario.insert_layer,
                leaf,
                campos_formulario.depth + 1,
            )
        return
    # Un bloque reflejado entrega sus arcos y polilíneas con extrusión −Z:
    # se leen en una copia equivalente; la fuente no se toca.
    part = campos_formulario.en_planta(part)
    if leaf in OPENINGS and (giro := campos_formulario.giro_aproximado(part)) is not None:
        part = giro
        campos_formulario.deformados[part.dxf.layer] += 1
    if leaf in MANUAL:
        campos_formulario.keep_manual(part, leaf)
        return
    inherited = campos_formulario.category_of(leaf)
    if inherited not in campos_formulario.doc.layers:
        campos_formulario.doc.layers.new(inherited)
    campos_formulario.leaves.append((part, leaf))
    try:
        typ = part.dxftype()
        normal = part.dxf.get("extrusion", (0.0, 0.0, 1.0))
        if any(
            abs(float(a) - b) > PRECISION_CONVERSION_PLANO for a, b in zip(normal, (0.0, 0.0, 1.0))
        ):
            raise ValueError("Entidad fuera del plano XY: revisión manual")
        z = []
        if typ == "LINE":
            z = [part.dxf.start.z, part.dxf.end.z]
        elif typ in ("ARC", "CIRCLE"):
            z = [part.dxf.center.z]
        elif typ == "LWPOLYLINE":
            z = [float(part.dxf.get("elevation", 0.0))]
        elif typ == "POLYLINE":
            if campos_formulario.C.polyline_vertices(part) is None:
                raise ValueError("Polilínea 3D o malla: revisión manual")
            z = [part.dxf.elevation.z]
        elif typ == "HATCH":
            z = [part.dxf.elevation.z]
        if any(abs(float(v)) > PRECISION_CONVERSION_PLANO for v in z):
            raise ValueError("Entidad con elevación: revisión manual")
        outlines = _outlines(part, con_huecos=leaf in WALLS)
    except ValueError as exc:
        campos_formulario.rechazados[str(exc), part.dxf.layer] += 1
        return
    entities = []
    if outlines:
        entities = [
            campos_formulario.msp.add_lwpolyline(p, close=True, dxfattribs={"layer": inherited})
            for p in outlines
        ]
    elif leaf in WALLS and (
        gruesa := caras_de_trazo_grueso(part, campos_formulario.tmin, campos_formulario.tmax)
    ):
        entities = [
            campos_formulario.msp.add_line(a, b, dxfattribs={"layer": inherited}) for a, b in gruesa
        ]
    elif part.dxftype() == "POLYLINE":
        # read as the equivalent LWPOLYLINE (same vertices and bulges)
        points, closed = campos_formulario.C.polyline_vertices(part)
        entities = [
            campos_formulario.msp.add_lwpolyline(
                points, format="xyb", close=closed, dxfattribs={"layer": inherited}
            )
        ]
    elif part.dxftype() in ("LINE", "ARC", "LWPOLYLINE", "CIRCLE"):
        v = part.copy()
        v.dxf.layer = inherited
        campos_formulario.msp.add_entity(v)
        entities = [v]
    for v in entities:
        campos_formulario.source_map[v.dxf.handle] = campos_formulario.source


def _conversion_leer_fuentes(*, campos_formulario: ContextoLeerFuentesConversion):
    skipped = campos_formulario.skipped
    for e in campos_formulario.drawing.modelspace():
        if (
            campos_formulario.selected_handles is not None
            and e.dxf.handle not in campos_formulario.selected_handles
        ):
            continue
        if (
            campos_formulario.excluded_handles
            and e.dxf.handle in campos_formulario.excluded_handles
        ):
            continue
        if campos_formulario.metadata(e):
            continue
        if (
            e.dxf.layer in campos_formulario.hidden
            and e.dxf.handle not in campos_formulario.classification.handles
        ):
            skipped += 1
            continue
        role = campos_formulario.classification.role(e)
        if e.dxftype() == "INSERT":
            # a plan inside a block: each entity by its own layer, unless the
            # reference itself was designated graphically
            forced = campos_formulario.classification.handles.get(e.dxf.handle)
            if forced is not None and forced not in ROLES:
                raise ValueError("Categoría no válida")
            if forced in MANUAL:
                campos_formulario.keep_manual(e, forced)
                continue
        elif not role:
            continue
        else:
            campos_formulario.category_of(role)
            if role in MANUAL:
                campos_formulario.keep_manual(e, role)
                continue

        def emit(part, source, insert_layer, forced, depth=0, role=role):
            return _conversion_emitir(
                campos_formulario=ContextoEmitirConversion(
                    part=part,
                    source=source,
                    insert_layer=insert_layer,
                    forced=forced,
                    depth=depth,
                    role=role,
                    warnings=campos_formulario.warnings,
                    emit=emit,
                    hidden=campos_formulario.hidden,
                    classification=campos_formulario.classification,
                    en_planta=campos_formulario.en_planta,
                    giro_aproximado=campos_formulario.giro_aproximado,
                    deformados=campos_formulario.deformados,
                    keep_manual=campos_formulario.keep_manual,
                    category_of=campos_formulario.category_of,
                    doc=campos_formulario.doc,
                    leaves=campos_formulario.leaves,
                    C=campos_formulario.C,
                    rechazados=campos_formulario.rechazados,
                    tmin=campos_formulario.tmin,
                    tmax=campos_formulario.tmax,
                    msp=campos_formulario.msp,
                    source_map=campos_formulario.source_map,
                )
            )

        if e.dxftype() == "INSERT":
            emit(e, e, e.dxf.layer, campos_formulario.classification.handles.get(e.dxf.handle))
        else:
            emit(e, e, None, None)
    return skipped


def _conversion_identificar_huecos(
    *,
    bbox,
    cabinet_bounds,
    cabinet_vetoes,
    cara_exterior,
    details,
    leaves,
    ops,
    reader,
    recognition,
    result,
    warnings,
):
    for op in result[1]:
        k, pos, width, kind, hinge, face = op
        a, b, _t = result[0][k]
        length = math.dist(a, b)
        center = (a[0] + (b[0] - a[0]) * pos / length, a[1] + (b[1] - a[1]) * pos / length)
        if any(
            lo.x - 0.005 <= center[0] <= hi.x + 0.005 and lo.y - 0.005 <= center[1] <= hi.y + 0.005
            for lo, hi in cabinet_bounds
        ):
            cabinet_vetoes += 1
            continue  # No through-cut can be inferred from an explicit cabinet.
        votes = set()
        for e, role in leaves:
            if role not in VOTES:
                continue
            try:
                box = bbox.extents([e])
                p = box.center
                if box.has_data and math.dist((p.x, p.y), center) < max(width, 0.5):
                    votes.add(VOTES[role])
            except ERRORES_DATOS as error:
                registrar("conversion.bbox_hueco", error, entidad=e)
                continue
        evidence = reader.swings(
            center, width, ((b[0] - a[0]) / length, (b[1] - a[1]) / length), _t
        ) or reader.sliding(center, width, ((b[0] - a[0]) / length, (b[1] - a[1]) / length), _t)
        attrs = recognition["attributes"][len(ops) + cabinet_vetoes]
        if evidence:
            (kind, hinge, face), attrs = evidence
        if len(votes) == 1:
            kind = votes.pop()
        elif len(votes) > 1:
            warnings.append(
                "Hueco con clasificaciones contradictorias; conserva lectura geométrica"
            )
        if kind == "window":
            from .conversion_evidence import window_frame

            interior, placement = window_frame(
                reader,
                center,
                width,
                ((b[0] - a[0]) / length, (b[1] - a[1]) / length),
                _t,
                cara_exterior(k, pos),
            )
            if interior is not None:
                face = interior
            if placement:
                attrs = placement
            else:
                attrs = {"face": "centrada"}
                warnings.append(
                    "Ventana sin posición de marco inequívoca: se conserva el dibujo para revisar lado y retranqueo"
                )
        ops.append((k, pos, width, kind, hinge, face))
        details.append(attrs if kind in ("door", "window") else {})
    return cabinet_vetoes


def _conversion_fuentes_representadas(
    *, C, represented_arc, represented_line, result, source_map, tmax, unpaired, used
):
    for v in result[2]:
        source = source_map.get(v.dxf.handle)
        # Partially read blocks must remain visible; never alter definitions.
        if source is None or source.dxftype() == "INSERT":
            continue
        segs, arcs = C.piezas_de_entidad(v)
        if v.dxf.layer == "WALL" and not all(represented_line(s) for s in segs):
            continue  # even a very short unrecognised source must not disappear
        if v.dxf.layer == "WALL" and arcs and not all(represented_arc(arc) for arc in arcs):
            continue  # a source containing an unpaired arc must stay visible
        doubtful = any(
            math.dist(f[:2], f[2:4]) > tmax + 0.05
            and any(all(abs(a - b) < 1e-6 for a, b in zip(f[:4], s)) for s in segs)
            for f in unpaired
        )
        if v.dxf.layer == "OPENING" and not result[1]:
            continue
        if not doubtful and source not in used:
            used.append(source)


def _conversion_carpinteria_pendiente(*, C, details, leaves, ops, reader, result, used):
    review = []
    unresolved = set()
    for entity, role in leaves:
        if role not in OPENINGS:
            continue
        supported = False
        for number, (k, pos, width, kind, hinge, side) in enumerate(ops):
            a, b, t = result[0][k]
            u = ((b[0] - a[0]) / math.dist(a, b), (b[1] - a[1]) / math.dist(a, b))
            mid = (a[0] + u[0] * pos, a[1] + u[1] * pos)
            if reader.owns(entity, mid, width, u, t, kind, details[number]):
                supported = True
                break
        if not supported:
            if entity in used:
                used.remove(entity)
            if C.segmentos_de_entidad(entity):
                review.extend(((s[0], s[1]), (s[2], s[3])) for s in C.segmentos_de_entidad(entity))
                unresolved.add(entity.dxf.handle or id(entity))
    return review, unresolved


def _conversion_detectar_tramos(*, campos_formulario: ContextoDetectarTramosConversion):
    for (motivo, capa), cuantos in sorted(campos_formulario.rechazados.items()):
        campos_formulario.warnings.append(f"{motivo} ({cuantos} en la capa {capa})")
    for capa, cuantos in sorted(campos_formulario.deformados.items()):
        campos_formulario.warnings.append(
            f"Giro en bloque con escalas distintas en X e Y: hoja aproximada, revísela "
            f"({cuantos} en la capa {capa})"
        )
    if campos_formulario.skipped:
        campos_formulario.warnings.append(
            f"{campos_formulario.skipped} objetos en capas apagadas o inutilizadas no se han leído"
        )
    for role, count in sorted(campos_formulario.manual_counts.items()):
        if role == "escaleras":
            campos_formulario.warnings.append(
                f"Escaleras: {count} objetos clasificados; se conservan como dibujo; redibújelas con ESCALERAARQ"
            )
        else:
            campos_formulario.warnings.append(
                f"{ROLES[role]}: {count} objetos clasificados; geometría conservada; autoría BIM pendiente"
            )
    scale_check(campos_formulario.leaves)
    lineas = [v for v in campos_formulario.msp if v.dxf.layer == "WALL" and v.dxftype() == "LINE"]
    escalera = peldanos([(v.dxf.start.x, v.dxf.start.y, v.dxf.end.x, v.dxf.end.y) for v in lineas])
    for indice in escalera:
        campos_formulario.msp.delete_entity(lineas[indice])
    if escalera:
        campos_formulario.warnings.append(
            f"{len(escalera)} líneas iguales y equidistantes son peldaños, no muros: se conservan como dibujo; "
            "dibuje la escalera con ESCALERAARQ"
        )
    read_lo, read_hi = campos_formulario.lo, campos_formulario.hi
    if campos_formulario.selected_handles is not None:
        from ezdxf import bbox

        bounds = bbox.extents(campos_formulario.doc.modelspace())
        if bounds.has_data:
            read_lo = (bounds.extmin.x - 1e-6, bounds.extmin.y - 1e-6)
            read_hi = (bounds.extmax.x + 1e-6, bounds.extmax.y + 1e-6)
    recognition = {}
    result = campos_formulario.C.detect_all(
        campos_formulario.doc,
        read_lo,
        read_hi,
        campos_formulario.tmin,
        campos_formulario.tmax,
        {"WALL"},
        {"COLUMN"},
        {"OPENING"},
        campos_formulario.parallel,
        recognition,
    )
    return result, recognition, read_lo, read_hi


def analyse(
    drawing,
    lo,
    hi,
    classification,
    tmin=0.07,
    tmax=0.5,
    height=3.0,
    parallel=0.005,
    origin="ocultar",
    selected_handles=None,
    excluded_handles=None,
):
    if classification.reviewed_source is not None:
        classification.reviewed_source.comprobar(drawing)
    if classification.thickness_ranges:
        from .conversion_ranges import analyse_ranges

        return analyse_ranges(
            drawing, lo, hi, classification, tmin, tmax, height, parallel, origin, selected_handles
        )
    if selected_handles is not None:
        selected_handles = set(selected_handles)
    import ezdxf
    from . import convert_tools as C
    from .architectural import metadata

    if not (
        0 < tmin <= tmax
        and height > 0
        and 0 <= parallel <= 0.5
        and all(map(math.isfinite, (tmin, tmax, height, parallel)))
    ):
        raise ValueError("Dimensiones de conversión inválidas")
    if origin not in ("ocultar", "conservar", "borrar"):
        raise ValueError("Tratamiento de origen no válido")
    if int(drawing.header.get("$INSUNITS", 0)) not in (0, 6):
        raise ValueError("LINEASAMURO exige metros; convierta las unidades explícitamente")
    doc = ezdxf.new()
    msp = doc.modelspace()
    source_map = {}
    warnings = []
    leaves = []  # (entity as read, role): votes and wall kinds, blocks included

    category_of = _conversion_categoria

    hidden = hidden_layers(drawing)
    skipped = 0
    from collections import Counter
    from .conversion_normal import en_planta, giro_aproximado

    manual_counts = Counter()
    rechazados = Counter()
    deformados = Counter()
    cabinet_bounds = []

    keep_manual = partial(
        _conversion_conservar_manual, manual_counts=manual_counts, cabinet_bounds=cabinet_bounds
    )

    skipped = _conversion_leer_fuentes(
        campos_formulario=ContextoLeerFuentesConversion(
            C=C,
            category_of=category_of,
            classification=classification,
            deformados=deformados,
            doc=doc,
            drawing=drawing,
            en_planta=en_planta,
            excluded_handles=excluded_handles,
            giro_aproximado=giro_aproximado,
            hidden=hidden,
            keep_manual=keep_manual,
            leaves=leaves,
            metadata=metadata,
            msp=msp,
            rechazados=rechazados,
            selected_handles=selected_handles,
            skipped=skipped,
            source_map=source_map,
            tmax=tmax,
            tmin=tmin,
            warnings=warnings,
        )
    )
    result, recognition, read_lo, read_hi = _conversion_detectar_tramos(
        campos_formulario=ContextoDetectarTramosConversion(
            C=C,
            deformados=deformados,
            doc=doc,
            hi=hi,
            leaves=leaves,
            lo=lo,
            manual_counts=manual_counts,
            msp=msp,
            parallel=parallel,
            rechazados=rechazados,
            selected_handles=selected_handles,
            skipped=skipped,
            tmax=tmax,
            tmin=tmin,
            warnings=warnings,
        )
    )
    if classification.reviewed_source is None:
        warnings.extend(aviso_paralelismo(doc, read_lo, read_hi, tmin, tmax, parallel, result))
    from .conversion_curves import recover

    x0, x1 = sorted((read_lo[0], read_hi[0]))
    y0, y1 = sorted((read_lo[1], read_hi[1]))
    inside_leaves = []
    for entity, role in leaves:
        segments = C.segmentos_de_entidad(entity)
        if segments and all(
            x0 - 1e-9 <= x <= x1 + 1e-9 and y0 - 1e-9 <= y <= y1 + 1e-9
            for seg in segments
            for x, y in (seg[:2], seg[2:])
        ):
            inside_leaves.append((entity, role))
    curved, curved_ops, curve_warnings = recover(result[3], inside_leaves)
    warnings.extend(curve_warnings)
    sobre_muro = (
        []
        if classification.reviewed_source is not None
        else huecos_sobre_muro(result[0], result[1], inside_leaves)
    )
    if sobre_muro:
        recognition["attributes"] = [*recognition["attributes"], *({} for _ in sobre_muro)]
        warnings.append(
            f"{len(sobre_muro)} huecos leídos de su carpintería, porque el muro está dibujado sin interrumpir"
        )
    result = (result[0], [*result[1], *sobre_muro], result[2], curved, *result[4:])
    used = []
    unpaired = result[5]
    from .geom.junctions import Wall

    curve_specs = [Wall("source-check", a, b, t, "eje", bulge=bulge) for a, b, t, bulge in curved]
    source_specs = [Wall("source-check", a, b, t, "eje") for a, b, t in result[0]] + curve_specs

    def represented_line(segment):
        return _conversion_linea_representada(
            segment,
            C=C,
            result=result,
            source_specs=source_specs,
        )

    def represented_arc(arc):
        return _conversion_arco_representado(
            arc,
            curve_specs=curve_specs,
        )

    _conversion_fuentes_representadas(
        C=C,
        represented_arc=represented_arc,
        represented_line=represented_line,
        result=result,
        source_map=source_map,
        tmax=tmax,
        unpaired=unpaired,
        used=used,
    )
    # Explicit classifications override geometric heuristics only on existing
    # gaps with unambiguous nearby glyphs. No opening is guessed in a solid wall.
    ops = []
    from .conversion_openings import Reader

    reader = Reader([], [], inside_leaves)
    details = []
    cabinet_vetoes = 0
    from .conversion_evidence import CaraExterior

    cara_exterior = CaraExterior(result[0])
    from ezdxf import bbox

    cabinet_vetoes = _conversion_identificar_huecos(
        bbox=bbox,
        cabinet_bounds=cabinet_bounds,
        cabinet_vetoes=cabinet_vetoes,
        cara_exterior=cara_exterior,
        details=details,
        leaves=leaves,
        ops=ops,
        reader=reader,
        recognition=recognition,
        result=result,
        warnings=warnings,
    )
    if cabinet_vetoes:
        warnings.append(
            f"Armarios: {cabinet_vetoes} cortes pasantes evitados; nicho parcial pendiente de definición explícita"
        )
    warnings.extend(w for w in recognition["warnings"] if w.startswith(("Jambas", "Medianera")))
    warnings.extend(sorted(reader.warnings))
    review, unresolved = _conversion_carpinteria_pendiente(
        C=C,
        details=details,
        leaves=leaves,
        ops=ops,
        reader=reader,
        result=result,
        used=used,
    )
    if unresolved:
        warnings.append(
            f"Carpintería: {len(unresolved)} objetos sin lectura completa; se conservan y resaltan para designación o revisión"
        )
    if classification.reviewed_source is not None:
        muros_revisados, ops, curvas_revisadas, curved_ops, details, pendientes = filtrar_huecos(
            result[0],
            ops,
            result[3],
            curved_ops,
            details,
            leaves,
        )
        result = (muros_revisados, ops, result[2], curvas_revisadas, *result[4:])
        curve_specs = [
            Wall("revision", a, b, t, "eje", bulge=bulge) for a, b, t, bulge in curvas_revisadas
        ]
        source_specs = [
            Wall("revision", a, b, t, "eje") for a, b, t in muros_revisados
        ] + curve_specs
        fuentes_revisadas = []
        for entidad in used:
            categoria = classification.role(entidad)
            if categoria in WALLS:
                segmentos, arcos = C.piezas_de_entidad(entidad)
                contornos = _outlines(entidad)
                if contornos:
                    segmentos = [
                        (*inicio, *fin)
                        for contorno in contornos
                        for inicio, fin in zip(contorno, contorno[1:] + contorno[:1])
                    ]
                if (
                    (segmentos or arcos)
                    and all(represented_line(segmento) for segmento in segmentos)
                    and all(represented_arc(arco) for arco in arcos)
                ):
                    fuentes_revisadas.append(entidad)
            elif categoria in ("puertas", "ventanas"):
                for numero, (indice, posicion, ancho, clase, bisagra, lado) in enumerate(ops):
                    muro = Wall("revision", *muros_revisados[indice], "eje")
                    centro = muro.point(posicion, 0.0)
                    if reader.owns(
                        entidad, centro, ancho, muro.u, muro.thickness, clase, details[numero]
                    ):
                        fuentes_revisadas.append(entidad)
                        break
        used = fuentes_revisadas
        if pendientes:
            warnings.append(
                f"Entrada revisada: {pendientes} muros con vanos sin confirmar se conservan para revisión"
            )

    papel_cercano = partial(_conversion_papel_cercano, leaves=leaves, bbox=bbox)

    wall_roles = [
        papel_cercano(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)) for a, b, _espesor in result[0]
    ]
    curved_roles = []
    for inicio, final, espesor, curvatura in result[3]:
        muro = Wall("clasificacion", inicio, final, espesor, "eje", bulge=curvatura)
        # La mitad del arco pertenece al muro; la mitad de la cuerda puede
        # quedar lejos del dibujo fuente y atribuirle otra categoría.
        centro = muro.point(muro.length / 2, 0.0)
        curved_roles.append(papel_cercano(centro))
    result = (result[0], ops, *result[2:])
    return Plan(
        result,
        used,
        list(dict.fromkeys(warnings)),
        drawing,
        fingerprint(drawing),
        (lo, hi),
        height,
        origin,
        wall_roles,
        curved_ops,
        details,
        review,
        opening_reader=reader,
        reviewed_source=classification.reviewed_source,
        curved_roles=curved_roles,
    )


def commit(ctx, plan):
    from .compat import require_document
    from .architectural_v10 import create_wall, create_opening
    from .columns import column_command
    from .convert_tools import (
        column_values,
        MoveToLayerCommand,
        ApagarCapa as _LayerOff,
        ORIGIN_LAYER,
    )
    from .transactions import SafeArchitecturalCommand, apply_architectural_change
    from core.commands import DeferredCommand
    from core.actions import EraseCommand
    from core.layers import NewLayerCommand

    doc = require_document(ctx)
    if doc.doc is not plan.drawing or fingerprint(doc.doc) != plan.fingerprint:
        raise ValueError("El dibujo cambió después de la previsualización; vuelva a analizar")
    if plan.reviewed_source is not None:
        plan.reviewed_source.comprobar(doc.doc)
    walls, ops, _src, curved, cols, _loose, _blocks = plan.result
    if len(plan.curved_roles) != len(curved):
        raise ValueError("Clasificación de muros curvos incompleta; vuelva a analizar")
    fuera = plan.retirados
    if len(fuera) == len(walls) + len(curved) and not cols:
        return False
    commands = [
        None
        if (False, k) in fuera
        else create_wall(
            a,
            b,
            float(t),
            plan.height,
            0.0,
            "eje",
            name=ROLES[plan.wall_roles[k]],
            type_name=ROLES[plan.wall_roles[k]],
            wall_role=plan.wall_roles[k],
        )
        for k, (a, b, t) in enumerate(walls)
    ]
    curved_commands = [
        None
        if (True, indice) in fuera
        else create_wall(
            a,
            b,
            float(t),
            plan.height,
            0.0,
            "eje",
            bulge=bulge,
            name=ROLES[plan.curved_roles[indice]],
            type_name=ROLES[plan.curved_roles[indice]],
            wall_role=plan.curved_roles[indice],
        )
        for indice, (a, b, t, bulge) in enumerate(curved)
    ]
    steps = [c for c in (*commands, *curved_commands) if c is not None]
    # DeferredCommand rebuilds against newly recreated wall entities on redo.
    # Allocate source identities outside its factory, never afresh on redo.
    import uuid

    opening_ids = [uuid.uuid4().hex for _ in range(len(ops) + len(plan.curved_openings))]

    def openings(_doc):
        out = []
        for number, (k, pos, w, kind, hinge, face) in enumerate(ops):
            if kind == "nada" or commands[k] is None:
                continue
            sill = 0.9 if kind == "window" else 0.0
            h = min(1.2 if kind == "window" else 2.1, plan.height - sill)
            if h <= 0:
                raise ValueError("Altura insuficiente para ventana")
            out.append(
                create_opening(
                    commands[k].entity,
                    pos - w / 2,
                    w,
                    sill,
                    h,
                    kind="gap" if kind == "void" else kind,
                    existing=opening_ids[number],
                    hinge=int(hinge > 0),
                    side=1 if face >= 0 else -1,
                    **(plan.opening_details[number] if plan.opening_details else {}),
                )
            )
        for number, (k, pos, w, kind, hinge, face) in enumerate(
            plan.curved_openings, start=len(ops)
        ):
            if kind == "nada" or curved_commands[k] is None:
                continue
            sill = 0.9 if kind == "window" else 0.0
            h = min(1.2 if kind == "window" else 2.1, plan.height - sill)
            if h <= 0:
                raise ValueError("Altura insuficiente para ventana")
            out.append(
                create_opening(
                    curved_commands[k].entity,
                    pos - w / 2,
                    w,
                    sill,
                    h,
                    kind="gap" if kind == "void" else kind,
                    existing=opening_ids[number],
                    hinge=int(hinge > 0),
                    side=1 if face >= 0 else -1,
                )
            )
        return SafeArchitecturalCommand("Huecos reconocidos", out)

    steps.append(DeferredCommand("Huecos reconocidos", openings))
    steps += [column_command(*column_values(p, plan.height)) for p in cols]
    fuentes = plan.fuentes_finales()
    if plan.origin == "ocultar" and fuentes:
        if ORIGIN_LAYER not in doc.doc.layers:
            steps.insert(0, NewLayerCommand(ORIGIN_LAYER, color=8))
        steps += [MoveToLayerCommand(fuentes, ORIGIN_LAYER), _LayerOff(ORIGIN_LAYER)]
    elif plan.origin == "borrar":
        steps.append(EraseCommand(fuentes))
    apply_architectural_change(
        ctx, SafeArchitecturalCommand("Conversión confirmada", steps), kind="opening"
    )
    return True
