# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: Ediciones con órdenes de IngeCAD (DESPLAZA, GIRA, ESCALA, SIMETRÍA) sobre elementos BIM:
#   traduce el movimiento a sus datos.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Accept IngeCAD's own editing orders on BIM elements (user, 9-11-2026:
«no deseo hacer un programa dentro de otro»).

IngeCAD transforms a whole entity -its XDATA world points and vectors
included (DXF group codes 1011 and 1012, a DXF convention ezdxf follows)-
when it moves, rotates, scales, mirrors or copies it, and undo puts them
back.  So every BIM element carries an invisible reference frame: the world
origin and the three unit vectors, written whenever its data is written.
After any generic edit the frame holds exactly the transformation IngeCAD
applied, and the plugin brings the BIM data into line with it: positions,
thicknesses and sizes scale, a mirror swaps the side of a wall and the face
a door opens to, a room's interior point moves with its outline.

La deformación no uniforme o la inversión vertical de una escalera se informa
sin suponer un sólido equivalente.

It needs no hook or patch in IngeCAD: it is read when the plan is
regenerated (any plugin order, UNIONESARQ) and when exporting.  Drawings
without the frame (made before v1.17) keep the previous reading.
"""
from __future__ import annotations

from .geom.tolerancias import (
    CONCILIACION_MARCO,
)

import copy
import math
from .incidencias_ejecucion import ERRORES_DATOS

FRAME_APPID = "ARQMARCO"
KINDS = ("wall", "column", "opening", "space", "slab", "furniture", "stair", "ramp", "elevator", "drain")
TOL = CONCILIACION_MARCO


MAX_WITNESS = 16


def _vertices(entity):
    try:
        if entity.dxftype() == "INSERT":
            # El origen solo no detecta una simetría sobre el propio anclaje.
            # Dos puntos de sus ejes añaden el sentido real del bloque.
            matriz = entity.matrix44()
            return [
                tuple(matriz.transform(punto))[:2]
                for punto in ((0, 0, 0), (1, 0, 0), (0, 1, 0))
            ]
        if entity.dxftype() == "LWPOLYLINE":
            return [tuple(map(float, p)) for p in entity.get_points("xy")][:MAX_WITNESS]
    except ERRORES_DATOS as error:
        from .incidencias_ejecucion import registrar

        registrar('frame.vertices', error, entidad=entity)
    return None


def set_frame(entity):
    """Write the identity frame (the element's data is now current), and
    the outline it had then, in plain numbers IngeCAD does not transform."""
    doc = entity.doc
    if doc is not None and FRAME_APPID not in doc.appids:
        doc.appids.new(FRAME_APPID)
    tags = [(1011, (0.0, 0.0, 0.0)), (1012, (1.0, 0.0, 0.0)),
            (1012, (0.0, 1.0, 0.0)), (1012, (0.0, 0.0, 1.0))]
    pts = _vertices(entity)
    if pts:
        tags.append((1070, len(pts)))
        tags += [(1040, c) for p in pts for c in p]
    entity.set_xdata(FRAME_APPID, tags)


def read_frame(entity):
    """(origin, ex, ey, ez) as 3-tuples, or None (no frame, or a frame that
    does not belong to the current geometry).

    IngeCAD 0.x undoes a MIRROR of a polyline by restoring its properties
    and vertices but not its XDATA, which the mirror did transform (every
    other order is undone with the inverse matrix, XDATA included).  After
    «mirror + undo» the frame would still say «mirrored» on a polyline that
    is back where it was. Esta lectura aislada conserva la comprobación del
    testigo. Durante una edición, el reactor usa marco_relativo: conoce el
    antes y no descarta una simetría real sobre el propio eje."""
    try:
        if not entity.has_xdata(FRAME_APPID):
            return None
        tags = list(entity.get_xdata(FRAME_APPID))
    except ERRORES_DATOS:
        return None
    pts = [tuple(map(float, t.value)) for t in tags if t.code in (1011, 1012)]
    if len(pts) != 4 or not all(math.isfinite(c) for p in pts for c in p):
        return None
    nums = [float(t.value) for t in tags if t.code == 1040]
    count = next((int(t.value) for t in tags if t.code == 1070), 0)
    testigo_en_planta = True
    if entity.dxftype() == 'INSERT':
        # Un testigo XY no permite descartar un movimiento o escala real en Z.
        testigo_en_planta = abs(pts[0][2]) <= TOL and math.dist(pts[3], (0, 0, 1)) <= TOL
    if testigo_en_planta and count and len(nums) == 2 * count and moved(tuple(pts)):
        witness = [(nums[2 * i], nums[2 * i + 1]) for i in range(count)]
        now = _vertices(entity)
        if now is not None and len(now) == len(witness) and all(
                math.dist(a, b) <= 1e-9 for a, b in zip(now, witness)):
            return ((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
    return tuple(pts)


def marco_bruto(entidad):
    """Lee el marco transformado sin inferirlo de la coincidencia de vértices."""
    try:
        etiquetas = entidad.get_xdata(FRAME_APPID)
    except (AttributeError, ValueError):
        return None
    return marco_de_etiquetas((etiqueta.code, etiqueta.value) for etiqueta in etiquetas)


def marco_de_etiquetas(etiquetas):
    puntos = [tuple(map(float, valor)) for codigo, valor in etiquetas
              if codigo in (1011, 1012)]
    if len(puntos) != 4 or not all(math.isfinite(c) for punto in puntos for c in punto):
        return None
    return tuple(puntos)


def marco_relativo(actual, anterior):
    """Transformación entre dos capturas públicas del reactor, incluida la identidad."""
    if actual is None or anterior is None:
        return actual
    origen, eje_x, eje_y, eje_z = anterior
    determinante = eje_x[0] * eje_y[1] - eje_x[1] * eje_y[0]
    if abs(determinante) < 1e-12 or abs(eje_z[2]) < 1e-12:
        raise ValueError('El marco anterior del elemento es singular')
    transformacion = Affine(actual)
    nuevo_x = transformacion.vector((eje_y[1] / determinante, -eje_x[1] / determinante))
    nuevo_y = transformacion.vector((-eje_y[0] / determinante, eje_x[0] / determinante))
    escala_z = actual[3][2] / eje_z[2]
    nuevo_origen = (actual[0][0] - nuevo_x[0] * origen[0] - nuevo_y[0] * origen[1],
                    actual[0][1] - nuevo_x[1] * origen[0] - nuevo_y[1] * origen[1],
                    actual[0][2] - escala_z * origen[2])
    return nuevo_origen, (*nuevo_x, 0.0), (*nuevo_y, 0.0), (0.0, 0.0, escala_z)


def moved(frame, tol=TOL):
    """True when the frame is not the identity: IngeCAD transformed it."""
    if frame is None:
        return False
    ident = ((0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1))
    return any(abs(a - b) > tol for p, q in zip(frame, ident) for a, b in zip(p, q))


class Affine:
    """The transformation recorded in a frame."""

    def __init__(self, frame):
        self.o, self.ex, self.ey, self.ez = frame
        self.det = self.ex[0] * self.ey[1] - self.ex[1] * self.ey[0]
        self.kz = self.ez[2] if abs(self.ez[2]) > 1e-12 else 1.0

    def point(self, p):
        x, y = float(p[0]), float(p[1])
        return [self.o[0] + x * self.ex[0] + y * self.ey[0], self.o[1] + x * self.ex[1] + y * self.ey[1]]

    def vector(self, v):
        x, y = float(v[0]), float(v[1])
        return (x * self.ex[0] + y * self.ey[0], x * self.ex[1] + y * self.ey[1])

    @property
    def mirrored(self):
        return self.det < 0

    @property
    def uniform(self):
        sx, sy = math.hypot(*self.ex[:2]), math.hypot(*self.ey[:2])
        dot = self.ex[0] * self.ey[0] + self.ex[1] * self.ey[1]
        # tolerancia relativa a la escala: con max(..., 1) una escala muy pequeña
        # y desigual pasaba por uniforme (revisión del 24-11)
        escala = max(sx, sy)
        return escala > 0 and abs(sx - sy) <= 1e-9 * escala and abs(dot) <= 1e-9 * sx * sy

    @property
    def scale(self):
        """Plan scale factor (the mean one when it is not uniform)."""
        return math.sqrt(abs(self.det))

    def z(self, base):
        return self.o[2] + self.kz * float(base)


def _scaled(value, factor):
    return float(value) * factor


def transform_record(m, aff, entity=None, hosts=None):
    """(new metadata, [notes]) for the element ``m`` after the
    transformation ``aff``.  The CAD geometry stays the authority for what it
    holds (a wall's axis, a column's outline); the rest follows here."""
    new = copy.deepcopy(m)
    notes = []
    kind = m.get("kind")
    label = m.get("name") or {"wall": "Muro", "column": "Pilar", "opening": "Carpintería",
                              "space": "Recinto"}.get(kind, "Elemento")
    if "base" in m:
        new["base"] = aff.z(m.get("base", 0.0))
    if "height" in m and abs(aff.kz - 1.0) > 1e-12:
        new["height"] = _scaled(m["height"], abs(aff.kz))
    transformadores = {
        'wall': _transformar_muro,
        'column': _transformar_pilar,
        'opening': _transformar_hueco,
        'furniture': _transformar_mueble,
        'stair': _transformar_escalera,
        'ramp': _transformar_rampa,
        'drain': _transformar_bajante,
        'elevator': _transformar_ascensor,
        'slab': _transformar_forjado,
        'space': _transformar_recinto,
    }
    transformar = transformadores.get(kind)
    if transformar is not None:
        transformar(m, aff, new, notes, label, entity)
    return new, notes


def _transformar_muro(m, aff, new, notes, label, entity):
    """Reconcilia solo muro sobre la copia del registro, sin tocar el DXF."""
    a, b = m.get("a"), m.get("b")
    if a and b:
        bulge = float(m.get("bulge") or 0.0)
        if entity is not None and entity.dxftype() == "LWPOLYLINE" and len(entity) == 2:
            pts = [tuple(map(float, p)) for p in entity.get_points("xyb")]
            na, nb = list(pts[0][:2]), list(pts[1][:2])
            bulge = pts[0][2]                 # the drawing is the authority
        else:
            na, nb = aff.point(a), aff.point(b)
            if aff.mirrored:
                bulge = -bulge                # a mirror bows the arc the other way
        new["a"], new["b"] = na, nb
        if abs(bulge) > 1e-12:
            new["bulge"] = bulge
        else:
            new.pop("bulge", None)
        u = (b[0] - a[0], b[1] - a[1])
        lu = math.hypot(*u) or 1.0
        n = (-u[1] / lu, u[0] / lu)                    # left normal before
        u2 = (nb[0] - na[0], nb[1] - na[1])
        lu2 = math.hypot(*u2) or 1.0
        n2 = (-u2[1] / lu2, u2[0] / lu2)              # left normal now
        mn = aff.vector(n)
        factor = abs(mn[0] * n2[0] + mn[1] * n2[1])   # distance between the faces
        if abs(factor - 1.0) > 1e-9:
            new["thickness"] = _scaled(m["thickness"], factor)
            if m.get("layers"):
                new["layers"] = [[_scaled(t, factor), mat] for t, mat in m["layers"]]
        if aff.mirrored:
            ref = m.get("reference", "eje")
            new["reference"] = {"izquierda": "derecha", "derecha": "izquierda"}.get(ref, ref)
            cara = new.get('cara_exterior')
            if cara in ('izquierda', 'derecha'):
                # Una reflexión cambia la normal izquierda del sentido del muro.
                new['cara_exterior'] = {'izquierda': 'derecha', 'derecha': 'izquierda'}[cara]
        if not aff.uniform:
            notes.append(f"{label}: escalado desigual; el espesor se toma en la dirección "
                         "perpendicular al eje")


def _transformar_pilar(m, aff, new, notes, label, entity):
    """Reconcilia solo pilar sobre la copia del registro, sin tocar el DXF."""
    if m.get("center"):
        new["center"] = aff.point(m["center"])
    r = math.radians(float(m.get("rotation") or 0.0))
    X = aff.vector((math.cos(r), math.sin(r)))
    Y = aff.vector((-math.sin(r), math.cos(r)))
    fx, fy = math.hypot(*X), math.hypot(*Y)
    new["rotation"] = math.degrees(math.atan2(X[1], X[0]))
    shape = m.get("shape", "rect")
    if aff.mirrored and shape == "steel":
        new["mirrored"] = not bool(m.get("mirrored"))
    if abs(fx - 1.0) > 1e-9 or abs(fy - 1.0) > 1e-9:
        if shape == "steel":
            # Un perfil de catálogo tiene las medidas del catálogo: escalado dejaría
            # de existir. Se mueve con el conjunto y conserva su designación.
            notes.append(f"{label}: el perfil {m.get('profile') or 'metálico'} conserva su sección "
                         "de catálogo; ESCALA solo cambia su posición y su altura")
        elif shape == "rect":
            for k, f in (("width", fx), ("depth", fy)):
                if k in m:
                    new[k] = _scaled(m[k], f)
        else:
            if "radius" in m:
                new["radius"] = _scaled(m["radius"], math.sqrt(fx * fy))
            if abs(fx - fy) > 1e-9:
                notes.append(f"{label}: sección circular o regular escalada de forma desigual; "
                             "se toma la de igual área")
        if m.get("cover"):
            new["cover"] = _scaled(m["cover"], math.sqrt(fx * fy))
        for campo in ('insulation_thickness', 'insulation_resolved_thickness'):
            if campo in m:
                new[campo] = _scaled(m[campo], math.sqrt(fx * fy))
        dot = X[0] * Y[0] + X[1] * Y[1]
        if abs(dot) > 1e-9 * fx * fy:
            notes.append(f"{label}: la deformación no conserva los ángulos rectos; "
                         "se toma la sección rectangular equivalente")
    new.pop("polygon", None)


def _transformar_hueco(m, aff, new, notes, label, entity):
    """Reconcilia solo hueco sobre la copia del registro, sin tocar el DXF."""
    f = aff.scale
    if abs(f - 1.0) > 1e-9:
        for k in ("offset", "width", "leaf", "leaf2", "frame_width", "frame_depth",
                  "leaf_thickness", "chord"):
            if k in m and isinstance(m[k], (int, float)):
                new[k] = _scaled(m[k], f)
    if abs(aff.kz - 1.0) > 1e-12:
        new["sill"] = _scaled(m.get("sill", 0.0), aff.kz)
    if aff.mirrored:
        new["side"] = -int(m.get("side") or 1)
        if m.get("main_leaf") in ("left", "right"):
            # La hoja principal se nombra vista desde el exterior: al reflejar cambia de mano.
            new["main_leaf"] = {"left": "right", "right": "left"}[m["main_leaf"]]


def _transformar_mueble(m, aff, new, notes, label, entity):
    """Reconcilia solo mueble sobre la copia del registro, sin tocar el DXF."""
    # El INSERT ya ha sido transformado por IngeCAD. Solo se reconcilian
    # sus parámetros; no se crea otra representación ni se rehace el bloque.
    suelo = float(m['base']) - float(m.get('level_offset', 0))
    desfase = float(m.get('level_offset', 0)) * abs(aff.kz) + aff.o[2]
    new['base'] = suelo + desfase
    new['level_offset'] = desfase
    angulo = math.radians(float(m.get('rotation', 0)))
    eje = (math.cos(angulo), math.sin(angulo))
    normal = (-eje[1], eje[0])
    nuevo_eje = aff.vector(eje)
    nueva_normal = aff.vector(normal)
    new['position'] = aff.point(m['position'])
    new['rotation'] = math.degrees(math.atan2(nuevo_eje[1], nuevo_eje[0]))
    new['width'] = float(m['width']) * math.hypot(*nuevo_eje)
    new['depth'] = float(m['depth']) * math.hypot(*nueva_normal)
    escalas = m.get('detalle_escala', (1.0, 1.0, 1.0))
    new['detalle_escala'] = [escalas[0] * math.hypot(*nuevo_eje),
                             escalas[1] * math.hypot(*nueva_normal),
                             escalas[2] * abs(aff.kz)]
    new['mirrored'] = bool(m.get('mirrored')) != aff.mirrored


def _transformar_escalera(m, aff, new, notes, label, entity):
    """Reconcilia solo escalera sobre la copia del registro, sin tocar el DXF."""
    # Una semejanza conserva la forma y el número de contrahuellas. Sus
    # medidas físicas deben seguir a ESCALA, también en el contrato y la ficha.
    if not aff.uniform or aff.kz <= 0:
        raise ValueError('Escalera: escala en planta no uniforme o inversión vertical; '
                         'revise sus medidas antes de exportar')
    suelo = float(m['base']) - float(m.get('level_offset', 0))
    desfase = float(m.get('level_offset', 0)) * aff.kz + aff.o[2]
    new['base'] = suelo + desfase
    new['level_offset'] = desfase
    for campo in ('width', 'going', 'landing', 'gap'):
        new[campo] = float(m[campo]) * aff.scale
    if m.get('path'):
        new['path'] = [[float(v) * aff.scale for v in punto] for punto in m['path']]
    for campo in ('rise', 'waist'):
        new[campo] = float(m[campo]) * aff.kz
    angulo = math.radians(float(m.get('rotation', 0)))
    nuevo_eje = aff.vector((math.cos(angulo), math.sin(angulo)))
    new['position'] = aff.point(m['position'])
    new['rotation'] = math.degrees(math.atan2(nuevo_eje[1], nuevo_eje[0]))
    new['mirrored'] = bool(m.get('mirrored')) != aff.mirrored


def _transformar_rampa(m, aff, new, notes, label, entity):
    """Reconcilia solo rampa sobre la copia del registro, sin tocar el DXF."""
    # Como la escalera: una semejanza conserva la pendiente; sus medidas siguen a ESCALA.
    if not aff.uniform or aff.kz <= 0:
        raise ValueError('Rampa: escala en planta no uniforme o inversión vertical; '
                         'revise sus medidas antes de exportar')
    suelo = float(m['base']) - float(m.get('level_offset', 0))
    desfase = float(m.get('level_offset', 0)) * aff.kz + aff.o[2]
    new['base'] = suelo + desfase
    new['level_offset'] = desfase
    # La altura y la prolongación del pasamanos y la altura del zócalo son medidas de uso,
    # como en la escalera: no se escalan. La pendiente transversal es un porcentaje.
    for campo in ('width', 'max_run', 'landing', 'start_landing', 'end_landing', 'gap', 'radius'):
        if campo in m:
            new[campo] = float(m[campo]) * aff.scale
    for campo in ('rise', 'waist'):
        new[campo] = float(m[campo]) * aff.kz
    # La pendiente sigue al cociente de escalas (igual con una semejanza en 3D).
    new['slope'] = float(m['slope']) * aff.kz / aff.scale
    angulo = math.radians(float(m.get('rotation', 0)))
    nuevo_eje = aff.vector((math.cos(angulo), math.sin(angulo)))
    new['position'] = aff.point(m['position'])
    new['rotation'] = math.degrees(math.atan2(nuevo_eje[1], nuevo_eje[0]))
    new['mirrored'] = bool(m.get('mirrored')) != aff.mirrored


def _transformar_bajante(m, aff, new, notes, label, entity):
    """Reconcilia solo bajante sobre la copia del registro, sin tocar el DXF."""
    if not aff.uniform or abs(aff.scale - 1) > 1e-6 or abs(aff.kz - 1) > 1e-6:
        raise ValueError('Bajante: su diámetro es nominal y no admite cambios de escala; '
                         'insértela de nuevo')
    new['base'] = float(m['base']) + aff.o[2]
    new['level_offset'] = float(m.get('level_offset', 0)) + aff.o[2]
    angulo = math.radians(float(m.get('rotation', 0)))
    nuevo_eje = aff.vector((math.cos(angulo), math.sin(angulo)))
    new['position'] = aff.point(m['position'])
    new['rotation'] = math.degrees(math.atan2(nuevo_eje[1], nuevo_eje[0]))
    new['mirrored'] = bool(m.get('mirrored')) != aff.mirrored


def _transformar_ascensor(m, aff, new, notes, label, entity):
    """Reconcilia solo ascensor sobre la copia del registro, sin tocar el DXF."""
    if not aff.uniform or aff.kz <= 0:
        raise ValueError('Ascensor: escala en planta no uniforme o inversión vertical; '
                         'revise sus medidas antes de exportar')
    suelo = float(m['base']) - float(m.get('level_offset', 0))
    desfase = float(m.get('level_offset', 0)) * aff.kz + aff.o[2]
    new['base'] = suelo + desfase
    new['level_offset'] = desfase
    for campo in ('shaft_width', 'shaft_depth', 'cabin_width', 'cabin_depth', 'door_width'):
        new[campo] = float(m[campo]) * aff.scale
    for campo in ('rise', 'cabin_height'):
        new[campo] = float(m[campo]) * aff.kz
    angulo = math.radians(float(m.get('rotation', 0)))
    nuevo_eje = aff.vector((math.cos(angulo), math.sin(angulo)))
    new['position'] = aff.point(m['position'])
    new['rotation'] = math.degrees(math.atan2(nuevo_eje[1], nuevo_eje[0]))
    new['mirrored'] = bool(m.get('mirrored')) != aff.mirrored


def _transformar_forjado(m, aff, new, notes, label, entity):
    """Reconcilia solo forjado sobre la copia del registro, sin tocar el DXF."""
    new['thickness']=float(m['thickness'])*abs(aff.kz)


def _transformar_recinto(m, aff, new, notes, label, entity):
    """Reconcilia solo recinto sobre la copia del registro, sin tocar el DXF."""
    if m.get("boundary"):
        new["boundary"] = [aff.point(q) for q in m["boundary"]]
    for k in ("seed", "ref_vertex"):
        if m.get(k):
            new[k] = aff.point(m[k])
    if m.get("islands"):
        new["islands"] = [[aff.point(q) for q in h] for h in m["islands"]]


def reconcile(entity, m, notes=None, marco=None):
    """``m`` brought into line with the transformation in ``entity``'s
    frame (unchanged when there is none or it is the identity)."""
    frame = read_frame(entity) if marco is None else marco
    if not moved(frame):
        return m
    new, more = transform_record(m, Affine(frame), entity)
    if notes is not None:
        notes.extend(more)
    return new
