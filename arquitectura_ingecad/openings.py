# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: Carpinterías alojadas en un muro: una sola definición para el hueco, las piezas 3D (marco,
#   hojas, vidrio), el símbolo en planta y las medidas.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Carpentry (doors, windows, plain gaps) hosted by a wall: one definition
for the plan symbol, the plan cut of the wall, the 3D void and the filling
element exported to IngeTrazo.

Record (XDATA ``kind: 'opening'``, schema 3), in the host wall's frame
(``s`` along its reference line from ``a``; ``off`` across it, +n to the
left of a→b):

* ``offset``/``width``: the HOLE in the wall, s0 = offset, s1 = offset+width;
  ``sill``/``height``: its bottom above the wall base and its height.
* ``type``: ``door`` | ``window`` | ``gap`` (a plain opening, «vano»).
* ``leaves`` 1 | 2; ``leaf`` (main leaf) and ``leaf2`` (second leaf; for a
  door 2 × leaf when 0), ``frame_width`` (each jamb of the frame) and
  ``frame_depth`` (0 = automatic: 0,15 m for a door, 0,07 m for a window,
  never more than the wall thickness).
  Door: width = leaf (+ leaf2) + 2 · frame_width.
* ``side`` +1 | -1: the face the door swings to / the window opens to
  (the interior). ``hinge`` 0 | 1: the jamb carrying a single leaf (0 at s0).
  ``angle``: drawn opening angle (degrees).
* ``face``: where the frame sits in the thickness: ``interior`` (flush with
  the ``side`` face), ``centrada`` or ``exterior`` (flush with the other).
* ``sill_kind`` (windows): ``alfeizar`` | ``vierteaguas`` | ``ventanal``.

The DXF carrier of the record is a 2-point polyline along the middle of the
wall from s0 to s1 (on the hidden opening layer). The plan symbol and the
jambs are derived and redrawn by UNIONESARQ: the record is the authority.
"""
from __future__ import annotations

import math

from .he_huecos import CLAVES as CLAVES_HE
from . import fijos as FJ
from . import protecciones as PT
from . import sombras_fijas as SF
from . import doble as DB
from .geom.soldadura import TOLERANCIA
from .incidencias_ejecucion import primero

TYPES = ("door", "window", "gap")
NAMES = {"door": "Puerta", "window": "Ventana", "gap": "Hueco"}
IFC = {"door": "IfcDoor", "window": "IfcWindow", "gap": "IfcOpeningElement"}
FACES = ("interior", "centrada", "exterior", "distancia")
SILLS = ("alfeizar", "vierteaguas", "ventanal")
SYMBOL_LAYER = "ARQ-CARPINTERIA"
V3_KEYS = ("tapajuntas_umbral", "tapajuntas_ancho", "tapajuntas_espesor", "tapajuntas_caras", "leaves", "leaf", "leaf2", "frame_width", "frame_depth", "side", "hinge",
           "angle", "face", "setback", "setback_from", "sill_kind", "operation", "leaf_thickness",
           "frame_material", "leaf_material", "glass_material", "sill_material",
           "curve_mode", "facet_sagitta", "width_reference", "cabinet", "niche_depth", "cabinet_mode", "body_material", "mark", "mark_manual", "main_leaf", "handle_height", "handle_material", "handles_mode", "handles",
           "tamano_hoja", "forzar_par", "tramo_armario", "tramo_posicion", "maletero", "altura_division", "longitud_maxima", "altura_puertas",
           "tipologia") + CLAVES_HE + PT.CLAVES + FJ.CLAVES + SF.CLAVES + DB.CLAVES
# opening type (IFC names, as in the properties dialog)
OPERATIONS = {
    "door": ("SWINGING", "SLIDING"),
    "window": ("SIDEHUNG", "SLIDING", "FIXED", "TILTANDTURN"),
    "gap": ("",),
}
OPERATION_NAMES = {
    "TILTANDTURN": "oscilobatiente",
    "SWINGING": "abatible",
    "SLIDING": "corredera",
    "SIDEHUNG": "abatible",
    "FIXED": "fija",
    "": "",
}
# usual single-leaf doors (leaf width, m): UNE 56803 interior leaves 625, 725
# and 825 mm (entrance 825); 925 mm is a usual COMMERCIAL size, not in the
# standard's table (user's notes, 07/11/2026)
DOOR_LEAVES = {"62": 0.625, "72": 0.725, "82": 0.825, "92": 0.925}
COMMERCIAL_LEAVES = {"92"}
# DB-SUA, Anejo A, accessible route: clear width >= 0,80 m measured in the
# frame, given by one leaf; at its widest opening, reduced by the leaf's
# thickness, >= 0,78 m. Leaf thickness 35/40/45 mm (UNE 56803): 40 mm default.
SUA_FRAME_MIN = 0.80
SUA_OPEN_MIN = 0.78
LEAF_THICKNESS = 0.040
#: m: fondo automático del cerco de una ventana (``frame_depth`` = 0)
VENTANA_FONDO = 0.07

DEFAULTS = {
    "door": {"tapajuntas_ancho": 0.0, "tapajuntas_espesor": .018, "tapajuntas_caras": "ambas", "leaves": 1, "leaf": 0.825, "leaf2": 0.0, "frame_width": 0.03, "frame_depth": 0.0,
             "side": 1, "hinge": 0, "angle": 90.0, "face": "interior", "sill": 0.0,
             "height": 2.10, "sill_kind": ""},
    "window": {"tapajuntas_ancho": 0.0, "tapajuntas_espesor": .018, "tapajuntas_caras": "ambas", "leaves": 2, "leaf": 0.0, "leaf2": 0.0, "frame_width": 0.05, "frame_depth": 0.0,
               "side": 1, "hinge": 0, "angle": 0.0, "face": "interior", "sill": 0.90,
               "height": 1.20, "width": 1.20, "sill_kind": "alfeizar"},
    "gap": {"tapajuntas_ancho": 0.0, "tapajuntas_espesor": .018, "tapajuntas_caras": "ambas", "leaves": 0, "leaf": 0.0, "leaf2": 0.0, "frame_width": 0.0, "frame_depth": 0.0,
            "side": 1, "hinge": 0, "angle": 0.0, "face": "centrada", "sill": 0.0,
            "height": 2.10, "width": 0.90, "sill_kind": ""},
}
SILL_PROJECTION = {"alfeizar": 0.03, "vierteaguas": 0.05, "ventanal": 0.0}
SILL_OVERHANG = 0.03          # beyond each jamb


def kind_of(text):
    t = str(text or "").strip().lower()
    return {"puerta": "door", "door": "door", "p": "door", "ventana": "window",
            "window": "window", "v": "window", "hueco": "gap", "vano": "gap", "gap": "gap",
            "h": "gap"}.get(t)


# medidas de la carpintería que no pueden ser negativas (RG-01, revisión de Codex)
NON_NEGATIVE = (("frame_width", "ancho de cerco"), ("frame_depth", "fondo de cerco"),
                ("leaf", "hoja"), ("leaf2", "segunda hoja"), ("leaf_thickness", "grueso de hoja"),
                ("setback", "retranqueo"), ("niche_depth", "fondo de nicho"), ("handle_height", "altura de manilla"))


def dimension_problems(rec):
    """Medidas imposibles de una carpintería (negativas o no finitas), una
    frase por cada una. La usan la ficha, la creación y edición
    (opening_record) y ARQVALIDAR: un registro antiguo con una medida
    imposible se señala, pero no se corrige en silencio."""
    out = []
    for clave in ('tapajuntas_ancho', 'tapajuntas_espesor', 'tapajuntas_umbral'):
        if clave in rec:
            try:
                valor = float(rec[clave])
                if not math.isfinite(valor) or valor < 0:
                    out.append(clave + ': medida no válida')
            except (TypeError, ValueError):
                out.append(clave + ': medida no válida')
    if rec.get('tapajuntas_caras', 'ambas') not in ('ambas', 'interior', 'exterior', 'ninguna'):
        out.append('Caras de tapajuntas desconocidas')
    if rec.get("handles_mode", "activa") not in ("activa", "ambas"):
        out.append("hojas con manilla: activa o ambas")
    cantidad = rec.get("handles", 1)
    if type(cantidad) is not int or cantidad not in (1, 2):
        out.append("número de manillas de ventana: 1 o 2")
    for key, name in NON_NEGATIVE:
        if rec.get(key) is None:
            continue
        try:
            v = float(rec[key])
        except (TypeError, ValueError):
            out.append(f"{name} no numérico")
            continue
        if not math.isfinite(v) or v < 0:
            out.append(f"{name} negativo o no válido ({rec[key]})")
    if not out:
        try:
            FJ.validar({**DEFAULTS.get(rec.get("type"), {}), **rec})
            SF.validar(rec)
            DB.validar(rec)
        except (ValueError, TypeError) as error:
            out.append(str(error))
    if 'angle' in rec:
        try:
            angulo = float(rec['angle'])
            if not math.isfinite(angulo) or not 0 <= angulo <= 180:
                out.append('Ángulo de apertura fuera de 0 a 180 grados')
        except (ValueError, TypeError):
            out.append('Ángulo de apertura no numérico')
    if not out and "height" in rec and "width" in rec:
        try:
            alturas_manillas(rec)
        except ValueError as error:
            out.append(str(error))
    return out


def normalise(rec):
    """A copy of ``rec`` with every schema-3 field (older records: defaults
    that keep their hole: a schema-2 door keeps its width as the hole)."""
    from .esquemas_modelo import limpiar

    out = limpiar(rec, tipo='opening')
    out.setdefault('tapajuntas_umbral', 0.20)
    out.setdefault('tapajuntas_ancho', 0.0)
    out.setdefault('tapajuntas_espesor', .018)
    out.setdefault('tapajuntas_caras', 'ambas')
    from .he_huecos import validar
    # Se conservan incluso en Planos 2D: el perfil no transforma el modelo.
    out.update(validar(out))
    out.setdefault("mark", "")
    out.setdefault("mark_manual", False)
    out.setdefault("handle_height", 0.0)
    out.setdefault("handle_material", "Acero")
    out.setdefault("handles_mode", "activa")
    out.setdefault("handles", 1)
    if out["handles_mode"] not in ("activa", "ambas"):
        raise ValueError("Hojas con manilla: activa o ambas")
    if type(out["handles"]) is not int or out["handles"] not in (1, 2):
        raise ValueError("Número de manillas de ventana: 1 o 2")
    out.setdefault('curve_mode','plana')
    if out['curve_mode'] == 'curva' and out['tapajuntas_ancho']:
        raise ValueError('Tapajuntas curvos pendientes de soporte')
    out.setdefault('facet_sagitta',.005)
    out.setdefault('width_reference','cuerda' if out['curve_mode']=='plana' else 'eje')
    typ = out.get("type") if out.get("type") in TYPES else "door"
    if out.get('cabinet')and typ!='door':raise ValueError('El frente de armario debe ser una puerta')
    out["type"] = typ
    for k, v in DEFAULTS[typ].items():
        if k in ("sill", "height", "width"):
            continue
        out.setdefault(k, v)
    out["leaves"] = int(out.get("leaves") or 0)
    out["side"] = 1 if float(out.get("side") or 1) >= 0 else -1
    out["hinge"] = 1 if int(out.get("hinge") or 0) else 0
    out.setdefault("main_leaf", "left" if (out["hinge"] == 0) == (out["side"] > 0) else "right")
    if out["main_leaf"] not in ("left", "right"):
        raise ValueError("Hoja principal: izquierda o derecha vistas desde el exterior")
    if out["face"] not in FACES:
        out["face"] = "centrada"
    if out.get("operation") == "TILTANDTURN" and typ != "window":
        raise ValueError("La apertura oscilobatiente solo corresponde a ventanas")
    ops = OPERATIONS[typ]
    if out.get("operation") not in ops:
        out["operation"] = ops[0]
    if typ == "door":
        if out.get('cabinet'):
            if not 1<=out['leaves']<=128:raise ValueError('Armario: entre 1 y 128 hojas')
            out.setdefault('cabinet_mode','nicho')
            if out['cabinet_mode']not in ('adosado','nicho','tabique'):raise ValueError('Modo de armario no válido')
            from .cabinets import validar_opciones
            out.update(validar_opciones(out))
            depth=float(out.get('niche_depth',0))
            if not math.isfinite(depth)or depth<=0:raise ValueError('Fondo de nicho positivo y finito')
            out['niche_depth']=depth
            out['frame_depth']=min(float(out.get('frame_depth')or .05),depth)
        else:out["leaves"] = 2 if out["leaves"] >= 2 else 1
        # on a curved wall the carpentry is planar: its width is the chord
        # between the jambs (``chord``), the record's ``width`` runs along the wall
        real = float(out['width'] if out['curve_mode']=='curva' else (out.get("chord") or out["width"]))
        clear = real - FJ.laterales(out) - 2 * float(out["frame_width"])
        if clear <= 0:
            out["frame_width"], clear = 0.0, real
        if out["leaves"] == 1:
            out["leaf"], out["leaf2"] = clear, 0.0
        else:
            main = float(out.get("leaf") or 0)
            if not 0 < main < clear:
                main = clear / 2
            out["leaf"], out["leaf2"] = main, clear - main
    elif typ == "window":
        out["leaves"] = 1 if out["operation"] == "FIXED" else max(1, out["leaves"])
        if out["sill_kind"] not in SILLS:
            out["sill_kind"] = "alfeizar"
    out["ifc_class"] = IFC[typ] if typ != "gap" else "IfcOpeningElement"
    out.setdefault("setback", 0.0)
    out.setdefault("setback_from", "exterior")
    out["schema"] = 3
    if out['curve_mode']=='curva':out.pop('chord',None)
    from .curved_carpentry import validate
    validate(out)
    proteccion = PT.validar(out)
    for clave in PT.CLAVES:
        out.pop(clave, None)
    if proteccion:
        out.update(proteccion)
        # La protección dibujada es la que cuenta en el DB-HE: no se declara dos veces.
        out["he_proteccion"] = PT.TERMICA[proteccion["proteccion"]]
    sombras = SF.validar(out)
    for clave in SF.CLAVES:
        out.pop(clave, None)
    out.update(sombras)
    if sombras.get("toldo") and out.get("he_proteccion", "ninguna") == "ninguna":
        out["he_proteccion"] = "otra"            # el toldo es una protección móvil
    doble = DB.validar(out)
    for clave in DB.CLAVES:
        out.pop(clave, None)
    out.update(doble)
    panos = FJ.validar(out)
    for clave in FJ.CLAVES:
        out.pop(clave, None)
    out.update(panos)
    return out


def clear_width(rec):
    """(in the frame, at the widest opening) of a door, for DB-SUA: the
    widest single leaf between the frame's jambs, and that less the leaf's
    thickness when it swings (a sliding leaf leaves the frame free). The
    real figures depend on the frame (rebates): the manufacturer's data
    rule; ``frame_width`` and ``leaf_thickness`` let it be matched."""
    rec = normalise(rec)
    if rec["type"] != "door":
        return None
    frame = max(float(rec["leaf"]), float(rec.get("leaf2") or 0.0))
    t = float(rec.get("leaf_thickness") or LEAF_THICKNESS)
    opened = frame if rec.get("operation") == "SLIDING" else frame - t
    return frame, opened


def sua_text(rec):
    """What the clear width says about DB-SUA, and only that: a dimensional
    check of the door (Anejo A, accessible route), not a verdict on the
    route nor on the building (audit R10, H12)."""
    cw = clear_width(rec)
    if cw is None:
        return ""
    frame, opened = cw
    ok = sua_accessible(rec)

    def m(v, d=3):
        return f"{v:.{d}f}".replace(".", ",")
    return (f"Paso libre {m(frame)} m en el marco y {m(opened)} m abierta. "
            f"Ancho mínimo de puerta en itinerario accesible (DB-SUA, anejo A: "
            f"{m(SUA_FRAME_MIN, 2)} y {m(SUA_OPEN_MIN, 2)} m): {'cumple' if ok else 'no cumple'}. "
            "Es solo una comprobación dimensional de la puerta; no evalúa el itinerario.")


def sua_accessible(rec):
    cw = clear_width(rec)
    return cw is not None and cw[0] + 1e-9 >= SUA_FRAME_MIN and cw[1] + 1e-9 >= SUA_OPEN_MIN


def door_width(leaf, leaves=1, leaf2=0.0, frame_width=0.03):
    """Hole width of a door from its leaves (second leaf = main when 0)."""
    leaf = float(leaf)
    second = (float(leaf2) or leaf) if int(leaves) >= 2 else 0.0
    return leaf + second + 2 * float(frame_width)


def frame_band(spec, rec):
    """(f0, f1): the frame across the thickness (wall offsets)."""
    t = spec.hi - spec.lo
    depth = float(rec.get("frame_depth") or 0.0)
    if not math.isfinite(depth) or depth < 0:
        raise ValueError("Profundidad de cerco inválida")
    if depth == 0:
        # Ventana: 7 cm, el fondo habitual de un perfil de PVC o de aluminio con rotura de puente.
        depth = min(0.15 if rec["type"] == "door" else VENTANA_FONDO, t)
    if depth > t + 1e-9:
        raise ValueError("El cerco no cabe en el espesor disponible")
    face = rec.get("face", "centrada")
    if _carpinteria_con_tapajuntas(rec):
        # Con molduras, una partición fina lleva el cerco de cara a cara.
        # En un muro grueso el centrado automático se sustituye por el enrase interior.
        if t <= _umbral_tapajuntas(rec) + TOLERANCIA:
            if face == "distancia":
                retranqueo = float(rec.get("setback", 0))
                if not math.isfinite(retranqueo) or not 0 <= retranqueo <= TOLERANCIA:
                    raise ValueError("El cerco con tapajuntas debe estar enrasado, sin retranqueo")
            return spec.lo, spec.hi
        if face == "centrada":
            face = "interior"
    if face == "distancia":
        setback = float(rec.get("setback", 0.0))
        ref = rec.get("setback_from", "exterior")
        if ref not in ("interior", "exterior") or not math.isfinite(setback) or setback < 0:
            raise ValueError("Retranqueo o cara de referencia inválidos")
        if setback + depth > t + 1e-9:
            raise ValueError("Retranqueo imposible: el cerco sale del espesor disponible")
        toward_hi = (rec["side"] > 0) == (ref == "interior")
        return ((spec.hi - setback - depth, spec.hi - setback) if toward_hi
                else (spec.lo + setback, spec.lo + setback + depth))
    toward_hi = (rec["side"] > 0) == (face == "interior")
    if face == "centrada":
        mid = (spec.lo + spec.hi) / 2
        return mid - depth / 2, mid + depth / 2
    return (spec.hi - depth, spec.hi) if toward_hi else (spec.lo, spec.lo + depth)


# --- curved walls: the carpentry is planar, on the chord between the jambs ---------

def span_of(spec, chord, rec=None, side=1):
    """Length along the wall's reference line of a planar carpentry of
    width ``chord`` (the same on a straight wall)."""
    if not getattr(spec, "curved", False):
        return float(chord)
    if rec and (rec.get('curve_mode')=='curva' or rec.get('width_reference','cuerda')!='cuerda'):
        ref=rec.get('width_reference','eje')
        off=0.
        if ref in ('interior','exterior'):
            off=spec.hi if (side>0)==(ref=='interior') else spec.lo
        elif ref not in ('eje','cuerda'):raise ValueError('Referencia de ancho no válida')
        return float(chord)*spec.r/(spec.r-spec.d*off)
    r = spec.r
    if float(chord) >= 2 * r - 1e-9:
        raise ValueError("la carpintería es más ancha que el diámetro del muro curvo")
    return 2 * r * math.asin(float(chord) / (2 * r))


def chord_of(spec, width):
    """Planar width of a carpentry that takes ``width`` along the wall."""
    if not getattr(spec, "curved", False):
        return float(width)
    return 2 * spec.r * math.sin(float(width) / (2 * spec.r))

def measure_of(spec,width,rec,side=1):
    if not getattr(spec,'curved',False):return float(width)
    ref=rec.get('width_reference','cuerda')
    if rec.get('curve_mode')!='curva' and ref=='cuerda':return chord_of(spec,width)
    off=0.
    if ref in ('interior','exterior'):off=spec.hi if (side>0)==(ref=='interior') else spec.lo
    return float(width)*(spec.r-spec.d*off)/spec.r


def proxy(spec, rec):
    """(straight wall, record) on which a carpentry of a curved wall is drawn
    and built: the chord between its jambs on the reference line, with the
    band across the thickness that is wall at both jambs AND at mid span (a
    planar frame must fit in the curved wall). A straight wall is returned
    as it is."""
    if not getattr(spec, "curved", False):
        return spec, rec
    if rec.get('curve_mode')=='curva':return spec,rec
    from .geom.junctions import Wall
    s0 = float(rec["offset"])
    s1 = s0 + float(rec["width"])
    a, b = spec.point(s0, 0.0), spec.point(s1, 0.0)
    pw = Wall(spec.id, a, b, spec.thickness, spec.reference)
    shift = pw.local(spec.point((s0 + s1) / 2, 0.0))[1]      # rise of the arc at mid span
    lo, hi = pw.lo + max(0.0, shift), pw.hi + min(0.0, shift)
    if hi - lo < 0.02:
        raise ValueError("la carpintería es demasiado ancha para la curvatura del muro: "
                         "no cabe un cerco plano en su espesor")
    pw.lo, pw.hi = lo, hi
    return pw, {**rec, "offset": 0.0, "width": math.dist(a, b)}


def carrier_points(spec, rec):
    mid = (spec.lo + spec.hi) / 2
    s0 = float(rec["offset"])
    return [spec.point(s0, mid), spec.point(s0 + float(rec["width"]), mid)]


def cut_polygon(spec, rec, extra=None):
    """Canonical plan cut: full thickness, or the cabinet's partial band.
    Curved ordinary openings retain their radial jambs and arc faces.
    """
    if extra is None:
        from .geom.curves import CHORD
        extra = 2 * CHORD      # mayor que la flecha de cuerda: la jamba nunca roza la cara facetada
    s0 = float(rec["offset"])
    s1 = s0 + float(rec["width"])
    lo,hi=cut_band(spec,rec)
    if not rec.get('cabinet'):lo-=extra;hi+=extra
    if getattr(spec, "curved", False):
        return (spec.run(lo, spec.point(s0, lo), spec.point(s1, lo))
                + spec.run(hi, spec.point(s1, hi), spec.point(s0, hi)))
    return [spec.point(s0, lo), spec.point(s1, lo), spec.point(s1, hi), spec.point(s0, hi)]


def opening_cuts(specs, openings):
    """{wall id: [hole polygon]} for plan_outline, from the opening records
    (``specs``: {wall id: junctions.Wall})."""
    cuts = {}
    for o in openings:
        if o.get("cabinet_mode")=="adosado":continue
        spec = specs.get(o.get("wall_id"))
        if spec is not None:
            cuts.setdefault(spec.id, []).append(cut_polygon(spec, o))
    return cuts


def cut_band(spec,rec):
    """Canonical transverse bounds shared by plan, solid and exchange."""
    if not rec.get('cabinet'):return spec.lo,spec.hi
    if spec.curved:raise ValueError('Armario: anfitrión curvo no admitido')
    if rec.get('cabinet_mode') == 'tabique':
        return spec.lo, spec.hi
    if rec.get('cabinet_mode')=='adosado':
        depth=float(rec.get('niche_depth',0))
        if not math.isfinite(depth)or depth<=.07:raise ValueError('Armario adosado: fondo mayor de 0,07 m')
        return (spec.hi,spec.hi+depth) if rec.get('side',1)>0 else (spec.lo-depth,spec.lo)
    depth=float(rec.get('niche_depth',0))
    if not math.isfinite(depth)or depth<=0 or depth>spec.thickness-.01:
        raise ValueError('El nicho debe conservar al menos 0,01 m de muro')
    return (spec.hi-depth,spec.hi)if rec.get('side',1)>0 else(spec.lo,spec.lo+depth)


def _world_dir(spec, lx, ly):
    return (spec.u[0] * lx + spec.n[0] * ly, spec.u[1] * lx + spec.n[1] * ly)


def _arc(spec, center, radius, d_closed, d_open):
    """('arc', centre, r, start°, end°) sweeping CCW between two local dirs."""
    a = _world_dir(spec, *d_closed)
    b = _world_dir(spec, *d_open)
    ang_a = math.degrees(math.atan2(a[1], a[0]))
    ang_b = math.degrees(math.atan2(b[1], b[0]))
    if a[0] * b[1] - a[1] * b[0] >= 0:
        return ("arc", center, radius, ang_a, ang_b)
    return ("arc", center, radius, ang_b, ang_a)


def plan_symbol(spec, rec):
    """Derived plan drawing of an opening, in world coordinates:
    [('line', p, q) | ('poly', [pts], closed) | ('arc', c, r, a0, a1)]."""
    rec = normalise(rec)
    if rec.get('cabinet'):
        from .cabinets import symbols
        return symbols(spec,rec)
    if SF.presentes(rec):
        return plan_symbol(spec, SF.sin_sombras(rec)) + SF.simbolo(spec, rec)
    if DB.tiene(rec):
        return plan_symbol(spec, DB.sin_doble(rec)) + plan_symbol(spec, DB.segunda(rec))
    if PT.tipo(rec) != "ninguna":
        return plan_symbol(spec, PT.sin_proteccion(rec)) + PT.simbolo(spec, rec)
    if getattr(spec,'curved',False) and rec.get('curve_mode')=='curva':
        from .curved_carpentry import symbol
        return symbol(spec,rec)
    if getattr(spec, "curved", False):
        return plan_symbol(*proxy(spec, rec))
    if FJ.tiene(rec):
        return plan_symbol(spec, FJ.modulo(rec)) + _planta_fijos(spec, rec)
    s0 = float(rec["offset"])
    s1 = s0 + float(rec["width"])
    pt = spec.point
    out = []
    if rec["type"] == "gap":
        return out
    f0, f1 = frame_band(spec, rec)
    fw = float(rec.get("frame_width") or 0.0)
    sg = rec["side"]
    lt = min(float(rec.get("leaf_thickness") or LEAF_THICKNESS), f1 - f0)
    # La planta usa los mismos montantes que las piezas: también en ventanas
    # y correderas, que antes retornaban sin dibujar sus molduras.
    piezas = carpentry_parts(spec, rec, 0) if (
        _carpinteria_con_tapajuntas(rec)
        or rec["operation"] != "FIXED"
    ) else []
    for pieza in piezas:
        if pieza['role'] == 'trim' and pieza.get('trim_part') == 'jamb':
            a, b, p, q, _lo, _hi = pieza['box']
            out.append(('poly', [pt(a, p), pt(b, p), pt(b, q), pt(a, q)], True))
    if rec["type"] == "door":
        h = f1 if sg > 0 else f0            # the face of the frame it opens to
        if fw > 0:
            out += _jambs(pt, s0, s1, fw, f0, f1, h, lt)
        c0, c1 = s0 + fw, s1 - fw
        if rec["operation"] == "SLIDING":
            # leaves in their closed position on the face it opens to, each
            # overlapping the next one by 5 cm, and the direction it runs
            lap = 0.05
            if rec["leaves"] == 1:
                runs = [(c0, c1 + lap, sg * 0.02, 1 if rec["hinge"] == 0 else -1)]
            else:
                mid = c0 + float(rec["leaf"])
                runs = [(c0, mid + lap / 2, sg * 0.02, 1), (mid - lap / 2, c1, sg * 0.05, -1)]
            for a, b, d, direction in runs:
                out.append(("poly", [pt(a, h + d), pt(b, h + d), pt(b, h + d + sg * 0.02),
                                     pt(a, h + d + sg * 0.02)], True))
                tip = b if direction > 0 else a
                out.append(("line", pt((a + b) / 2, h + d + sg * 0.01), pt(tip, h + d + sg * 0.01)))
            from .manillas import simbolos as simbolos_manilla
            out.extend(simbolos_manilla(piezas, pt))
            return out
        ang = math.radians(float(rec.get("angle", 90.0)))
        leaves = []
        if rec["leaves"] == 1:
            if rec["hinge"] == 0:
                leaves.append((c0, 1, float(rec["leaf"])))
            else:
                leaves.append((c1, -1, float(rec["leaf"])))
        else:
            leaves.append((c0, 1, float(rec["leaf"])))
            leaves.append((c1, -1, float(rec["leaf2"])))
        for indice, (sh, direction, length) in enumerate(leaves):
            # the leaf is a board ``lt`` thick: opened ``ang`` about its hinge,
            # its thickness on the side that faces the opening
            dx, dy = direction * math.cos(ang), sg * math.sin(ang)
            qx, qy = direction * math.sin(ang), -sg * math.cos(ang)

            def at(u, v, sh=sh, dx=dx, dy=dy, qx=qx, qy=qy):
                return pt(sh + dx * u + qx * v, h + dy * u + qy * v)
            out.append(("poly", [at(0, 0), at(length, 0), at(length, lt), at(0, lt)], True))
            out.append(_arc(spec, pt(sh, h), length, (direction, 0.0), (dx, dy)))
            vistas = set()
            for pieza in piezas:
                hoja_herraje = pieza.get('leaf_index')
                if hoja_herraje is None and pieza['name'] == f'Manilla {indice + 1}':
                    hoja_herraje = indice
                if pieza['role'] != 'handle' or hoja_herraje != indice:
                    continue
                firma = pieza['axis']
                if firma in vistas:
                    continue
                vistas.add(firma)
                out.append(('poly', [at(direction * (abscisa - sh), sg * (h - fondo))
                                     for abscisa, fondo in dict.fromkeys(firma)], False))
        return out
    # window: the frame seen from above (its bottom member, from jamb to jamb,
    # under the cutting plane), the jambs, the leaves (profiles with their
    # glass), the mark where two leaves meet, the sill on the exterior face
    out.append(("poly", [pt(s0, f0), pt(s1, f0), pt(s1, f1), pt(s0, f1)], True))
    if fw > 0:
        for a, b in ((s0, s0 + fw), (s1 - fw, s1)):
            out.append(("poly", [pt(a, f0), pt(b, f0), pt(b, f1), pt(a, f1)], True))
    c0, c1 = s0 + fw, s1 - fw
    mid = (f0 + f1) / 2
    band = f1 - f0
    n = max(1, int(rec["leaves"]))
    if rec["operation"] == "SLIDING" and n > 1:
        # leaves on two tracks, overlapping 5 cm
        lap, step = 0.05, (c1 - c0) / n
        d = band / 3
        for k in range(n):
            a = c0 + k * step - (lap / 2 if k else 0)
            b = c0 + (k + 1) * step + (lap / 2 if k < n - 1 else 0)
            o0 = f0 + (d * 0.25 if (k % 2 == 0) == (rec["side"] > 0) else d * 1.75)
            out.append(("poly", [pt(a, o0), pt(b, o0), pt(b, o0 + d), pt(a, o0 + d)], True))
            out.append(("line", pt(a, o0 + d / 2), pt(b, o0 + d / 2)))
    else:
        dl = min(0.045, band * 0.8)
        lo, hi = mid - dl / 2, mid + dl / 2
        if rec["operation"] == "FIXED":
            n = 1
        step = (c1 - c0) / n
        for k in range(n):
            a, b = c0 + k * step, c0 + (k + 1) * step
            out.append(("poly", [pt(a, lo), pt(b, lo), pt(b, hi), pt(a, hi)], True))
            out.append(("line", pt(a, mid), pt(b, mid)))              # the glass
        for k in range(1, n):
            sk = c0 + k * step
            out.append(("line", pt(sk, f0 - 0.03), pt(sk, f1 + 0.03)))   # where two leaves meet
    if rec["operation"] in ("SIDEHUNG", "TILTANDTURN") and float(rec["angle"]) > 1e-9:
        # El giro lateral y la V distinguen la doble apertura; el sólido permanece cerrado.
        cara = f1 if sg > 0 else f0
        grueso_hoja = min(0.045, (f1 - f0) * 0.8)
        angulo = math.radians(float(rec.get("angle", 90.0)))
        paso = (c1 - c0) / n
        for indice in range(n):
            inicio = c0 + indice * paso
            final = inicio + paso
            bisagra = (rec["hinge"] + indice) % 2
            apoyo = inicio if bisagra == 0 else final
            sentido = 1 if bisagra == 0 else -1
            direccion = (sentido * math.cos(angulo), sg * math.sin(angulo))
            # La hoja abierta conserva su espesor (perfil de la hoja), como en las puertas.
            normal = (sentido * math.sin(angulo), -sg * math.cos(angulo))

            def girada(u, v, apoyo=apoyo, direccion=direccion, normal=normal):
                return pt(apoyo + direccion[0] * u + normal[0] * v,
                          cara + direccion[1] * u + normal[1] * v)
            out.append(("poly", [girada(0, 0), girada(paso, 0), girada(paso, grueso_hoja),
                                 girada(0, grueso_hoja)], True))
            out.append(_arc(spec, pt(apoyo, cara), paso, (sentido, 0.0), direccion))
            if indice == indice_hoja_principal(rec):
                vistos = set()
                for pieza in piezas:
                    if pieza['role'] != 'handle' or pieza['axis'] in vistos:
                        continue
                    vistos.add(pieza['axis'])
                    proyectados = []
                    for abscisa, fondo in pieza['axis']:
                        u = sentido * (abscisa - apoyo)
                        v = sg * (cara - fondo)
                        proyectados.append(pt(apoyo + direccion[0] * u + sentido * math.sin(angulo) * v,
                                              cara + direccion[1] * u - sg * math.cos(angulo) * v))
                    out.append(('poly', proyectados, False))
            if rec['operation'] == 'TILTANDTURN' and indice == indice_hoja_principal(rec):
                out.append(("poly", [pt(inicio, cara), pt((inicio + final) / 2, cara + sg * paso * 0.18),
                                      pt(final, cara)], False))
    out += _planta_remate(spec, rec)
    from .manillas import simbolos as simbolos_manilla
    if not (rec['operation'] in ('SIDEHUNG', 'TILTANDTURN') and float(rec['angle']) > 1e-9):
        out.extend(simbolos_manilla(piezas, pt))
    return out


def _planta_remate(spec, rec):
    """El alféizar o el vierteaguas, en planta."""
    proj = SILL_PROJECTION.get(rec.get("sill_kind"), 0.0) if rec["type"] == "window" else 0.0
    if proj <= 0 or rec.get("_modulo"):
        return []
    ext, e = (spec.lo, -1) if rec["side"] > 0 else (spec.hi, 1)
    a, b = float(rec["offset"]) - SILL_OVERHANG, float(rec["offset"]) + float(rec["width"]) + SILL_OVERHANG
    return [("poly", [spec.point(a, ext), spec.point(a, ext + e * proj), spec.point(b, ext + e * proj),
                      spec.point(b, ext)], True)]


def _planta_fijos(spec, rec):
    """Jambas exteriores y vidrio de los fijos laterales, molduras y remate de toda la carpintería."""
    pt, out = spec.point, []
    f0, f1 = frame_band(spec, rec)
    s0, s1, fw = float(rec["offset"]), float(rec["offset"]) + float(rec["width"]), float(rec["frame_width"])
    medio, grueso = (f0 + f1) / 2, min(GLASS_THICKNESS, (f1 - f0) * 0.6) / 2
    inicio, final, _superior = FJ.medidas(rec)
    for hay, jamba, vidrio in ((inicio, (s0, s0 + fw), (s0 + fw, s0 + inicio)), (final, (s1 - fw, s1), (s1 - final, s1 - fw))):
        if not hay:
            continue
        for (a, b), (p, q) in ((jamba, (f0, f1)), (vidrio, (medio - grueso, medio + grueso))):
            out.append(("poly", [pt(a, p), pt(b, p), pt(b, q), pt(a, q)], True))
    for pieza in _con_tapajuntas([], rec, 0.0, spec):
        if pieza["trim_part"] == "jamb":
            a, b, p, q, _lo, _hi = pieza["box"]
            out.append(("poly", [pt(a, p), pt(b, p), pt(b, q), pt(a, q)], True))
    return out + _planta_remate(spec, rec)


def indice_hoja_principal(rec):
    """Índice desde el inicio del muro; la elección se expresa desde el exterior."""
    numero = max(1, int(rec["leaves"]))
    izquierda_en_eje = (rec["main_leaf"] == "left") == (rec["side"] > 0)
    return 0 if izquierda_en_eje else numero - 1


def simbolos_apertura_alzado(rec):
    """Polilíneas (s, z) compartidas por la ficha y las vistas de memoria."""
    rec = normalise(rec)
    if rec["type"] == "gap" or rec["operation"] == "FIXED":
        return []
    if FJ.tiene(rec):
        return simbolos_apertura_alzado(FJ.modulo(rec))
    if rec["operation"] == "SLIDING":
        inicio = float(rec["offset"]) + float(rec["frame_width"])
        ancho = float(rec["width"]) - 2 * float(rec["frame_width"])
        numero = max(1, int(rec["leaves"]))
        altura = float(rec["sill"]) + (float(rec["height"]) - PT.descuento_marco(rec)) / 2
        trazos = []
        for indice in range(numero):
            izquierda = inicio + ancho * (indice + 0.2) / numero
            derecha = inicio + ancho * (indice + 0.8) / numero
            sentido = 1 if (rec["hinge"] + indice) % 2 == 0 else -1
            origen, punta = (izquierda, derecha) if sentido > 0 else (derecha, izquierda)
            ala = min(0.08, ancho / numero / 5)
            trazos.append([(origen, altura), (punta, altura)])
            trazos.append([(punta - sentido * ala, altura + ala / 2), (punta, altura),
                           (punta - sentido * ala, altura - ala / 2)])
        return trazos
    ancho_marco = float(rec["frame_width"])
    inicio = float(rec["offset"]) + ancho_marco
    final = float(rec["offset"]) + float(rec["width"]) - ancho_marco
    inferior = float(rec["sill"]) + (0.005 if rec["type"] == "door" else ancho_marco)
    superior = float(rec["sill"]) + float(rec["height"]) - PT.descuento_marco(rec) - ancho_marco
    numero = max(1, int(rec["leaves"]))
    if rec["type"] == "door" and numero == 2:
        division = inicio + float(rec["leaf"])
        hojas = [(inicio, division, 0), (division, final, 1)]
    else:
        paso = (final - inicio) / numero
        hojas = [(inicio + indice * paso, inicio + (indice + 1) * paso,
                  (rec["hinge"] + indice) % 2) for indice in range(numero)]
    trazos = []
    for indice, (izquierda, derecha, bisagra) in enumerate(hojas):
        apoyo, libre = (izquierda, derecha) if bisagra == 0 else (derecha, izquierda)
        trazos.append([(libre, superior), (apoyo, (inferior + superior) / 2), (libre, inferior)])
        if rec["operation"] == "TILTANDTURN" and indice == indice_hoja_principal(rec):
            # El vértice inferior representa el eje horizontal de basculación.
            trazos.append([(izquierda, superior), ((izquierda + derecha) / 2, inferior),
                           (derecha, superior)])
    return trazos


def _jambs(pt, s0, s1, fw, f0, f1, h, lt, stop=0.01):
    """The two jambs of a door frame, in plan: ``fw`` wide where the leaf
    closes (its thickness ``lt``, on the face ``h`` it opens to) and a stop
    of ``stop`` more on the rest of the frame depth (the rebate the leaf
    closes against)."""
    far = f0 if h == f1 else f1
    sgn = 1 if h == f1 else -1
    out = []
    if abs(f1 - f0) <= lt + 0.005:
        for a, b in ((s0, s0 + fw), (s1 - fw, s1)):
            out.append(("poly", [pt(a, f0), pt(b, f0), pt(b, f1), pt(a, f1)], True))
        return out
    r = h - sgn * lt                     # the rebate line
    for edge, d in ((s0, 1), (s1, -1)):
        out.append(("poly", [pt(edge, far), pt(edge + d * (fw + stop), far), pt(edge + d * (fw + stop), r),
                             pt(edge + d * fw, r), pt(edge + d * fw, h), pt(edge, h)], True))
    return out


# --- the carpentry in 3D: frame, leaves, glass and sill -----------------------
#
# The pieces come from the same record (and the same rules) as the plan
# symbol above: the jambs and the head of the frame, each leaf where it
# closes, the sash profiles and the glass of a window, the sill outside.
# Boxes in the wall's own coordinates (s along it, o across it, z up), a
# hair apart so that every piece is a closed solid of its own (one mesh in
# IngeTrazo, one IfcDoor/IfcWindow in the IFC). User's request and audit R10
# (S1): a door or a window must not reach IngeTrazo as a plain block.

PART_GAP = 0.0005
GLASS_THICKNESS = 0.024          # double glazing 4/16/4
SASH_PROFILE = 0.06
DOOR_FLOOR_GAP = 0.005
SILL_THICKNESS = 0.03
PART_NAMES = {"frame": "Marco", "leaf": "Hoja", "glass": "Vidrio", "sill": "Alféizar", "handle": "Manilla"}
MATERIALS = {"door": {"frame": "Madera", "leaf": "Madera", "handle": "Acero"},
             "window": {"frame": "Aluminio", "leaf": "Aluminio", "glass": "Vidrio", "sill": "Piedra", "handle": "Acero"}}


def part_material(rec, role):
    """The material of a piece: the record's own (``frame_material``...) or
    the usual one for its kind."""
    key = {"frame": "frame_material", "leaf": "leaf_material", "glass": "glass_material",
           "sill": "sill_material", "handle": "handle_material"}[role]
    return str(rec.get(key) or MATERIALS.get(rec.get("type"), {}).get(role) or "")


def limites_verticales_hoja(registro, base=0.0):
    """Mismos límites para construir la hoja y validar la altura de su manilla."""
    registro = FJ.modulo(registro)
    suelo = base + float(registro.get("sill", 0))
    alto = float(registro["height"]) - PT.descuento_marco(registro)
    marco = float(registro.get("frame_width", 0.05 if registro["type"] == "window" else 0.03))
    puerta = registro["type"] == "door"
    con_marco = 0 < 2 * marco < float(registro["width"]) and 2 * marco < alto
    inferior = suelo + (DOOR_FLOOR_GAP if puerta else (marco if con_marco else 0))
    superior = suelo + alto
    if con_marco:
        inferior += PART_GAP
        superior -= marco + PART_GAP
    return inferior, superior


def alturas_manillas(registro, base=0.0):
    """Alturas desde la misma hoja utilizada por ficha, memoria y sólido."""
    if registro.get("type") == "gap" or registro.get("operation") == "FIXED":
        return []
    from .geom.soldadura import TOLERANCIA

    inferior, superior = limites_verticales_hoja(registro, base)
    pedido = float(registro.get("handle_height") or 0)
    altura = base + pedido if pedido else (
        base + 1.05 if registro["type"] == "door" else (inferior + superior) / 2
    )
    if not inferior < altura < superior:
        if pedido:
            raise ValueError("Altura de manilla fuera de la hoja libre del marco")
        altura = (inferior + superior) / 2
    cantidad = registro.get("handles", 1) if registro["type"] == "window" else 1
    if registro.get("operation") == "SLIDING":
        cantidad = 1
    vertical = registro['type'] == 'window' and abs(float(registro.get('angle', 0))) <= 1e-9
    caida = 0.126 if vertical else 0.006
    if cantidad == 1:
        if altura - caida < inferior - TOLERANCIA or altura + .006 > superior + TOLERANCIA:
            raise ValueError('No cabe la manilla dentro de la hoja libre del marco')
        return [altura]
    # Las dos palancas conservan su tamaño: no se encogen para hacerlas caber.
    # El valor pedido es el centro de la pareja; sin petición quedan a tercios.
    separacion = (superior - inferior) / 3
    alturas = [altura - separacion / 2, altura + separacion / 2]
    if (alturas[0] - caida < inferior - TOLERANCIA
            or alturas[1] + 0.006 > superior + TOLERANCIA
            or separacion < caida + 0.006 + PART_GAP - TOLERANCIA):
        raise ValueError("No caben dos manillas dentro de la hoja libre del marco")
    return alturas


def parametros_tapajuntas(registro):
    """Completa solo las molduras; un tipo de catálogo no es un hueco ya colocado."""
    salida = {
        clave: registro.get(clave, defecto)
        for clave, defecto in (
            ("tapajuntas_ancho", 0.0), ("tapajuntas_espesor", 0.018),
            ("tapajuntas_caras", "ambas"), ("tapajuntas_umbral", 0.20),
        )
    }
    if salida["tapajuntas_caras"] in ("interior", "exterior"):
        salida["tapajuntas_caras"] = "ambas"
    return salida


def _umbral_tapajuntas(registro):
    """El límite constructivo lo fija el proyectista; no es una constante geométrica."""
    valor = float(registro.get("tapajuntas_umbral", 0.20))
    if not math.isfinite(valor) or valor < 0:
        raise ValueError("Umbral de espesor para tapajuntas no válido")
    return valor


def con_tapajuntas_carpinteria(registro):
    """Con tapajuntas carpinteria; comparte la implementación usada por las órdenes."""
    return (
        registro.get("type") in ("door", "window")
        and not registro.get("cabinet")
        and not registro.get("_cabinet_front")
        and float(registro.get("tapajuntas_ancho", 0)) > 0
        and float(registro.get("tapajuntas_espesor", 0.018)) > 0
        and registro.get("tapajuntas_caras", "ambas") != "ninguna"
    )

# Alias interno conservado para los módulos que aún usan este nombre.
_carpinteria_con_tapajuntas = con_tapajuntas_carpinteria


def caras_tapajuntas(spec, registro):
    """Caras construibles; una moldura no puede quedar separada del cerco."""
    pedido = registro.get("tapajuntas_caras", "ambas")
    if not _carpinteria_con_tapajuntas(registro):
        return ("interior", "exterior") if pedido == "ambas" else (pedido,)
    if spec.hi - spec.lo <= _umbral_tapajuntas(registro) + TOLERANCIA:
        return ("interior", "exterior")
    inferior, superior = frame_band(spec, registro)
    cara = registro.get("face", "centrada")
    if cara == "distancia":
        cara = registro.get("setback_from", "exterior")
    if cara == "centrada":
        cara = "interior"
    hacia_arriba = (registro["side"] > 0) == (cara == "interior")
    distancia = abs(superior - spec.hi) if hacia_arriba else abs(inferior - spec.lo)
    if distancia > TOLERANCIA:
        raise ValueError("El tapajuntas requiere un cerco enrasado; revise cara y retranqueo")
    return (cara,)


def _con_tapajuntas(piezas, registro, base, spec):
    """Montantes y cabeceros separados, sobre las caras reales del muro."""
    ancho = float(registro.get('tapajuntas_ancho', 0))
    espesor = float(registro.get('tapajuntas_espesor', .018))
    caras = registro.get('tapajuntas_caras', 'ambas')
    if not ancho or not espesor or caras == 'ninguna' or spec is None or registro.get('_modulo'):
        return piezas
    s0 = float(registro['offset']) + float(registro.get('frame_width', 0))
    s1 = float(registro['offset']) + float(registro['width']) - float(registro.get('frame_width', 0))
    z0 = base + float(registro['sill'])
    z1 = z0 + float(registro['height'])
    lado = registro['side']
    efectivas = caras_tapajuntas(spec, registro)
    for signo, nombre in ((lado, 'interior'), (-lado, 'exterior')):
        if nombre not in efectivas:
            continue
        cara = spec.hi if signo > 0 else spec.lo
        # La holgura del resto de piezas evita caras compartidas y sólidos abiertos.
        bajo, alto = sorted((cara + signo * PART_GAP, cara + signo * (PART_GAP + espesor)))
        cajas = [('jamb', (s0 - ancho, s0, bajo, alto, z0, z1 - PART_GAP)),
                 ('jamb', (s1, s1 + ancho, bajo, alto, z0, z1 - PART_GAP)),
                 ('head', (s0 - ancho, s1 + ancho, bajo, alto, z1, z1 + ancho))]
        for parte, caja in cajas:
            piezas.append({'name': 'Tapajuntas ' + nombre + ' ' + {'jamb': 'montante', 'head': 'cabecero'}[parte],
                           'role': 'trim', 'trim_part': parte,
                           'material': part_material(registro, 'frame'), 'box': caja})
    return piezas


def _con_manilla(piezas, registro, base, spec=None):
    """Palancas cerradas de sus hojas; las puertas abatibles tienen dos caras."""
    piezas = _con_tapajuntas(piezas, registro, base, spec)
    alturas = alturas_manillas(registro, base)
    if not alturas:
        return piezas
    hojas = {}
    for pieza in piezas:
        if pieza["role"] != "leaf":
            continue
        caja = pieza["box"]
        limites = hojas.setdefault(pieza["name"], list(caja))
        for minimo, maximo in ((0, 1), (2, 3), (4, 5)):
            limites[minimo] = min(limites[minimo], caja[minimo])
            limites[maximo] = max(limites[maximo], caja[maximo])
    ordenadas = sorted(hojas.values(), key=lambda caja: caja[0])
    if not ordenadas:
        return piezas
    enfrentadas = (
        registro["type"] == "door" and registro["operation"] == "SWINGING"
        and not registro.get("_cabinet_front")
    )
    indices = [indice_hoja_principal(registro)]
    if enfrentadas and registro.get("handles_mode", "activa") == "ambas":
        indices = list(range(len(ordenadas)))
    for indice in indices:
        bisagra = (registro["hinge"] + indice) % 2
        if registro["type"] == "door" and len(ordenadas) == 2:
            bisagra = indice
        from .manillas import piezas as piezas_manilla
        opciones = {'vertical': registro['type'] == 'window' and abs(float(registro['angle'])) <= 1e-9}
        nombre = f'Manilla {indice + 1}'
        if registro.get('_cabinet_front'):
            from .manillas import tiradores as piezas_manilla
            opciones = {'horizontal': bool(registro.get('_pull_horizontal'))}
            nombre = f'Tirador {indice + 1}'
        for altura in alturas:
            herrajes = piezas_manilla(
                ordenadas[indice], bisagra, altura, nombre=nombre,
                material=part_material(registro, 'handle'), ambas=enfrentadas,
                lado=registro['side'], separacion=PART_GAP, **opciones)
            for pieza in herrajes:
                pieza['leaf_index'] = indice
            piezas.extend(herrajes)
    return piezas


def carpentry_parts(spec, rec, base):
    """[{'name', 'role', 'material', 'box': (s0, s1, o0, o1, z0, z1)} or
    {..., 'prism': (outline, holes, o0, o1)}] of a door or a window (none for
    a gap): outlines in (s, z), extruded across o0..o1. On a curved wall, on
    its ``proxy``."""
    rec = normalise(rec)
    if rec.get('cabinet'):
        from .cabinets import parts
        return parts(spec,rec,base)
    if rec.get('_cabinet_front') and rec.get('maletero'):
        from .cabinets import piezas_con_maletero
        return piezas_con_maletero(spec, rec, base)
    if rec["type"] == "gap":
        return []
    if getattr(spec,'curved',False) and rec.get('curve_mode')=='curva':
        from .curved_carpentry import pieces
        return pieces(spec,rec,base)
    spec, rec = proxy(spec, rec)
    g = PART_GAP
    f0, f1 = frame_band(spec, rec)
    s0 = float(rec["offset"])
    s1 = s0 + float(rec["width"])
    z0 = float(base) + float(rec["sill"])
    z1 = z0 + float(rec["height"]) - PT.descuento_marco(rec)      # un cajón compacto va sobre el cerco
    fw = max(0.0, float(rec.get("frame_width") or 0.0))
    sg = rec["side"]
    out = []

    def add(role, box, k=None):
        a, b, p, q, lo, hi = box
        if b - a > 1e-4 and q - p > 1e-4 and hi - lo > 1e-4:
            name = PART_NAMES[role] + (f" {k}" if k else "")
            out.append({"name": name, "role": role, "material": part_material(rec, role),
                        "box": (a, b, p, q, lo, hi)})

    door = rec["type"] == "door"
    if FJ.tiene(rec):
        return _piezas_con_fijos(spec, rec, base, f0, f1, (s0, s1, z0, z1))
    if fw > 0 and 2 * fw < s1 - s0 and 2 * fw < z1 - z0:
        # the frame is ONE ring around the hole (jambs, head and, in a door,
        # a 5 mm threshold under the leaf): its face is the outline of the
        # whole door or window, what IngeTrazo measures their Width and
        # Height on (OverallWidth/OverallHeight in the IFC)
        bottom = z0 + (DOOR_FLOOR_GAP if door else fw)
        ring = ([(s0, z0), (s1, z0), (s1, z1), (s0, z1)],
                [[(s0 + fw, bottom), (s1 - fw, bottom), (s1 - fw, z1 - fw), (s0 + fw, z1 - fw)]])
        out.append({"name": PART_NAMES["frame"], "role": "frame",
                    "material": part_material(rec, "frame"), "prism": ring + (f0, f1)})
        c0, c1 = s0 + fw + g, s1 - fw - g
    else:
        c0, c1 = s0, s1
    zb, zt = limites_verticales_hoja(rec, base)
    if door:
        lt = min(float(rec.get("leaf_thickness") or LEAF_THICKNESS), f1 - f0)
        h = f1 if sg > 0 else f0
        if rec["operation"] == "SLIDING":
            lap = 0.05
            if rec["leaves"] == 1:
                runs = [(c0, c1 + lap, sg * 0.02)]
            else:
                mid = c0 + float(rec["leaf"])
                runs = [(c0, mid + lap / 2, sg * 0.02), (mid - lap / 2, c1, sg * 0.05)]
            for k, (a, b, d) in enumerate(runs, 1):
                p, q = sorted((h + d, h + d + sg * 0.02))
                add("leaf", (a, b, p, q, zb, zt), k if len(runs) > 1 else None)
            return _con_manilla(out, rec, base, spec)
        p, q = (h - lt, h) if sg > 0 else (h, h + lt)
        if rec["leaves"] == 1:
            add("leaf", (c0, c1, p, q, zb, zt))
        else:
            m = c0 + float(rec["leaf"])
            add("leaf", (c0, m - g / 2, p, q, zb, zt), 1)
            add("leaf", (m + g / 2, c1, p, q, zb, zt), 2)
        return _con_manilla(out, rec, base, spec)
    # window: sashes (stiles, rails) with their glass
    mid, band = (f0 + f1) / 2, f1 - f0
    n = max(1, int(rec["leaves"]))
    if rec["operation"] == "FIXED":
        n = 1
    leaves = []
    if rec["operation"] == "SLIDING" and n > 1:
        # El orden de carriles va referido al lado exterior, para que la simetría lo respete.
        lap, step, d = 0.05, (c1 - c0) / n, band / 3
        for k in range(n):
            a = c0 + k * step - (lap / 2 if k else 0)
            b = c0 + (k + 1) * step + (lap / 2 if k < n - 1 else 0)
            o0 = f0 + (d * 0.25 if (k % 2 == 0) == (rec["side"] > 0) else d * 1.75)
            leaves.append((a, b, o0, o0 + d))
    else:
        dl = min(0.045, band * 0.8)
        step = (c1 - c0) / n
        for k in range(n):
            a = c0 + k * step + (g / 2 if k else 0)
            b = c0 + (k + 1) * step - (g / 2 if k < n - 1 else 0)
            leaves.append((a, b, mid - dl / 2, mid + dl / 2))
    for k, (a, b, p, q) in enumerate(leaves, 1):
        tag = k if len(leaves) > 1 else None
        pr = min(SASH_PROFILE, (b - a) / 4, (zt - zb) / 4)
        add("leaf", (a, a + pr, p, q, zb, zt), tag)
        add("leaf", (b - pr, b, p, q, zb, zt), tag)
        add("leaf", (a + pr + g, b - pr - g, p, q, zb, zb + pr), tag)
        add("leaf", (a + pr + g, b - pr - g, p, q, zt - pr, zt), tag)
        gt = min(GLASS_THICKNESS, (q - p) * 0.6)
        gm = (p + q) / 2
        add("glass", (a + pr + g, b - pr - g, gm - gt / 2, gm + gt / 2, zb + pr + g, zt - pr - g), tag)
    out += _remate(spec, rec, base)
    return _con_manilla(out, rec, base, spec)


def _remate(spec, rec, base):
    """El alféizar o el vierteaguas, bajo todo el hueco."""
    proj = SILL_PROJECTION.get(rec.get("sill_kind"), 0.0) if rec["type"] == "window" else 0.0
    if proj <= 0 or rec.get("_modulo"):
        return []
    s0, z0 = float(rec["offset"]), float(base) + float(rec["sill"])
    ext, e = (spec.lo, -1) if rec["side"] > 0 else (spec.hi, 1)
    p, q = sorted((ext, ext + e * proj))
    return [{"name": PART_NAMES["sill"], "role": "sill", "material": part_material(rec, "sill"),
             "box": (s0 - SILL_OVERHANG, s0 + float(rec["width"]) + SILL_OVERHANG, p, q, z0 - SILL_THICKNESS, z0)}]


def _piezas_con_fijos(spec, rec, base, f0, f1, hueco):
    """Un solo cerco con todas sus luces, los vidrios fijos y las hojas del módulo que se abre."""
    s0, s1, z0, z1 = hueco
    modulo = FJ.modulo(rec)
    partes = carpentry_parts(spec, modulo, base)
    cerco = primero((p for p in partes if p["role"] == "frame"), "no se encuentra el dato buscado")
    luces = FJ.luces(rec, z0)
    anillo = lambda a, b, c, d: [(a, c), (b, c), (b, d), (a, d)]
    contorno = anillo(s0, s1, z0, z1)
    out = [{**cerco, "prism": (contorno, [*cerco["prism"][1], *(anillo(*luz) for _n, luz in luces)], f0, f1)}]
    out += [p for p in partes if p["role"] != "frame"]
    medio, grueso, g = (f0 + f1) / 2, min(GLASS_THICKNESS, (f1 - f0) * 0.6) / 2, PART_GAP
    material = str(rec.get("glass_material") or FJ.VIDRIO)
    out += [{"name": nombre, "role": "glass", "material": material,
             "box": (a + g, b - g, medio - grueso, medio + grueso, c + g, d - g)} for nombre, (a, b, c, d) in luces]
    out += _remate(spec, rec, base)
    return _con_tapajuntas(out, rec, base, spec)


def carpentry_spec(spec, rec):
    """The spec the pieces of ``carpentry_parts`` are measured on (the chord
    of a curved wall)."""
    return proxy(spec, normalise(rec))[0]


def filling_box(spec, rec, base):
    """(s0, s1, f0, f1, z0, z1) of the door/window body (frame + leaves as
    one solid filling the hole across the frame depth). On a curved wall the
    values are on its ``proxy`` (the planar carpentry on the chord)."""
    rec = normalise(rec)
    spec, rec = proxy(spec, rec)
    f0, f1 = frame_band(spec, rec)
    s0 = float(rec["offset"])
    z0 = float(base) + float(rec["sill"])
    return s0, s0 + float(rec["width"]), f0, f1, z0, z0 + float(rec["height"])


# --- clear spans («paramentos») --------------------------------------------

def face_spans(spec, segments, tol=1e-6):
    """{'lo': [(s0, s1)], 'hi': [...]}: the visible stretches of each face of
    the wall in the solved plan (segments: plan_outline lines of THIS wall)."""
    out = {"lo": [], "hi": []}
    for a, b in segments:
        sa, oa = spec.local(a)
        sb, ob = spec.local(b)
        for key, off in (("lo", spec.lo), ("hi", spec.hi)):
            if abs(oa - off) < tol and abs(ob - off) < tol and abs(sb - sa) > tol:
                out[key].append((min(sa, sb), max(sa, sb)))
    for key in out:
        merged = []
        for s0, s1 in sorted(out[key]):
            if merged and s0 <= merged[-1][1] + tol:
                merged[-1] = (merged[-1][0], max(merged[-1][1], s1))
            else:
                merged.append((s0, s1))
        out[key] = merged
    return out


def span_at(spans, s):
    """The stretch containing s (or the nearest one)."""
    if not spans:
        return None
    return min(spans, key=lambda r: 0.0 if r[0] - 1e-9 <= s <= r[1] + 1e-9
               else min(abs(s - r[0]), abs(s - r[1])))


def free_span(spec, segments, s, side):
    """(clicked-face stretch, other-face stretch, usable = both) at s."""
    spans = face_spans(spec, segments)
    mine = span_at(spans["hi" if side > 0 else "lo"], s)
    if mine is None:
        return None, None, None
    others = spans["lo" if side > 0 else "hi"]
    # the stretch of the other face in front of the click; only if there is
    # none there, the one sharing most with the clicked stretch (a column or
    # a wall against the other face splits it, and the longest piece may be
    # elsewhere: the door was refused as «no cabe», prueba del 10-11)
    facing = [r for r in others if r[0] - 1e-9 <= s <= r[1] + 1e-9]
    other = facing[0] if facing else max(
        others, key=lambda r: min(r[1], mine[1]) - max(r[0], mine[0]), default=None)
    if other is None or min(other[1], mine[1]) <= max(other[0], mine[0]):
        return mine, None, mine
    return mine, other, (max(mine[0], other[0]), min(mine[1], other[1]))


def place(mode, width, s, span, usable, distance=0.0, other=None, anchor="lateral"):
    """(s0, hinge, width) for a placement mode («libre» is decided by the
    tool with its second click):
    * ``distancia``: the jamb nearest the clicked end of the stretch at
      ``distance`` from its corner (``anchor='medio'``: the centre of the
      hole at that distance);
    * ``centrada``: centred on the clicked face's stretch;
    * ``centrada_ext``: centred on the other face's stretch;
    * ``maxima``: the whole usable stretch."""
    u0, u1 = usable
    if mode == "distancia":
        if anchor == "medio":             # the distance is to the centre of the hole
            distance -= width / 2
        if s - u0 <= u1 - s:
            return u0 + distance, 0, width
        return u1 - distance - width, 1, width
    if mode in ("centrada", "centrada_ext"):
        ref = other if mode == "centrada_ext" and other else span
        mid = (ref[0] + ref[1]) / 2
        return mid - width / 2, (0 if s <= mid else 1), width
    if mode == "maxima":
        return u0, 0, u1 - u0
    raise ValueError("Modo de colocación desconocido: " + str(mode))
