# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: Detecta las ediciones hechas con órdenes de IngeCAD sobre elementos BIM y lanza la
#   regeneración, como parte del mismo paso de Deshacer.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Keeps BIM data true after edits made with IngeCAD's own commands.

IngeCAD 0.8 runs plugin reactors (``PluginSpec.reactors``, the
generalisation of its associative-dimension reactor, proposed by this
plugin) after every recorded command, in the same undo step.  After a
MOVE, ROTATE, SCALE, MIRROR, COPY, STRETCH or grip edit that touched a BIM
element, the plan is regenerated: the regeneration reads each element's
frame (frame.py) and brings its data into line, gives copies their own
identity and redraws the outline.  One undo restores everything.

On an IngeCAD without reactors this module is not used: the same happens
at the next plugin order or UNIONESARQ.
"""
from __future__ import annotations

from collections import defaultdict, deque
from copy import deepcopy

from core.commands import Command

from .architectural import APPID, metadata
from .frame import FRAME_APPID
from .identidad_plugin import IDENTIFICADOR
from .incidencias_ejecucion import ERRORES_DATOS

KINDS = ("wall", "column", "space", "opening", "virtual_partition", "slab", "roof", "furniture", "stair", "ramp", "elevator", "drain",
         "roof_opening")   # portador de una ventana de tejado: se mueve, se copia y se borra solo
#: entidades que llevan un elemento BIM: los forjados son sombreados (HATCH)
TIPOS = ("LWPOLYLINE", "HATCH", "INSERT", "POINT")   # POINT: registros v1.2.4 sin migrar


def _geometria(e):
    """Coordenadas exactas de la entidad: dos instantáneas solo coinciden si
    nada se ha movido (sin redondear: un movimiento minúsculo también cuenta)."""
    if e.dxftype() == "INSERT":
        return (e.dxf.name, tuple(e.dxf.insert), e.dxf.rotation,
                e.dxf.xscale, e.dxf.yscale, e.dxf.zscale, tuple(e.dxf.extrusion))
    if e.dxftype() == "POINT":
        return (tuple(e.dxf.location),)
    if e.dxftype() == "LWPOLYLINE":
        return tuple(tuple(p) for p in e.get_points("xyb")) + (e.closed,)
    caminos = []
    for camino in e.paths:
        if hasattr(camino, "vertices"):
            caminos.append(tuple(tuple(v) for v in camino.vertices))
        else:
            caminos.append(tuple(_arista(a) for a in camino.edges))
    return tuple(caminos)


def _arista(a):
    """Huella exacta de una arista de sombreado: recta, arco, elipse o spline."""
    if hasattr(a, "start") and hasattr(a, "end"):
        return ("L", tuple(a.start), tuple(a.end))
    if hasattr(a, "radius"):
        return ("A", tuple(a.center), a.radius, a.start_angle, a.end_angle, a.ccw)
    if hasattr(a, "major_axis"):
        return ("E", tuple(a.center), tuple(a.major_axis), a.ratio, a.start_angle, a.end_angle, a.ccw)
    if hasattr(a, "control_points"):
        return ("S", tuple(tuple(p) for p in a.control_points), tuple(a.knot_values))
    return (type(a).__name__,)


def _fingerprint(e):
    try:
        pts = _geometria(e)
    except (AttributeError, TypeError, ValueError):
        return object()     # huella única: fuerza la sincronización en vez de ocultar el cambio
    try:
        frame = tuple((t.code, tuple(t.value) if hasattr(t.value, "__len__") else t.value)
                      for t in e.get_xdata(FRAME_APPID)) if e.has_xdata(FRAME_APPID) else None
    except ERRORES_DATOS:
        frame = None
    return pts, frame


def _snapshot(drawing):
    out = {}
    for e in drawing.modelspace():
        if e.dxftype() not in TIPOS:
            continue
        try:
            if not e.has_xdata(APPID):
                continue
        except ERRORES_DATOS:
            continue
        m = metadata(e)
        if m and m.get("kind") in KINDS:
            out[e.dxf.handle] = (m.get("id"), _fingerprint(e))
    return out


class ArquitecturaReactor:
    # El nombre es informativo (IngeCAD registra el reactor por el id del plugin).
    name = IDENTIFICADOR

    def before(self, document):
        if getattr(document, "_arq_reacting", False):
            return None
        # un dibujo aún sin elementos BIM devuelve {} (no None): si la orden
        # los trae (pegar, insertar), react los ve y sincroniza
        return _snapshot(document.doc)

    def react(self, document, state):
        if getattr(document, "_arq_reacting", False):
            return None
        if _snapshot(document.doc) == state:
            return None
        return SyncCommand(state)


class SyncCommand(Command):
    """The plan regenerated after a generic edit, as a follow-up of it."""
    name = "ARQ SINCRONIZAR BIM"
    needs_regen = True

    def __init__(self, antes=None):
        self._regen = None
        self._candados = None
        self._anteriores = set(antes or ())
        self._captura_anterior = deepcopy(antes or {})
        self._identidades = None

    def _marcos_de_operacion(self, document):
        from .frame import marco_bruto, marco_de_etiquetas, marco_relativo

        por_identidad = {identidad: huella for identidad, huella in self._captura_anterior.values()}
        marcos = {}
        for entidad in document.doc.modelspace():
            datos = metadata(entidad) or {}
            previo = self._captura_anterior.get(entidad.dxf.handle)
            huella = previo[1] if previo else por_identidad.get(datos.get('id'))
            if huella is not None and huella[1] is not None:
                anterior = marco_de_etiquetas(huella[1])
                relativo = marco_relativo(marco_bruto(entidad), anterior)
                if relativo is not None:
                    marcos[entidad.dxf.handle] = relativo
        return marcos

    def _marcos_para_deshacer(self, document, marcos):
        from .frame import Affine

        anteriores = {}
        for entidad in document.doc.modelspace():
            previo = self._captura_anterior.get(entidad.dxf.handle)
            relativo = marcos.get(entidad.dxf.handle)
            if previo is None or relativo is None:
                continue
            # La simetría nativa devuelve las entidades de coordenadas locales a
            # normal +Z. Su Deshacer restaura sus vértices, sin invertir la XDATA.
            # Las otras matrices sí aplican su inversa al marco y no se tocan aquí.
            if (entidad.dxftype() in TIPOS and Affine(relativo).mirrored
                    and entidad.dxf.extrusion.z > 0):
                anteriores[entidad.dxf.handle] = deepcopy(previo[1][1])
        return anteriores

    def _identidades_para_rehacer(self, actuales):
        pendientes = defaultdict(deque)
        for huella, identidad in self._identidades or ():
            pendientes[huella].append(identidad)
        resultado = {}
        for manejador, huella in actuales.items():
            if manejador not in self._anteriores and pendientes[huella]:
                resultado[manejador] = deepcopy(pendientes[huella].popleft())
        return resultado

    def _guardar_identidades(self, document, anteriores):
        self._identidades = []
        for manejador, huella in anteriores.items():
            if manejador in self._anteriores:
                continue
            entidad = document.doc.entitydb.get(manejador)
            datos = metadata(entidad) if entidad is not None else None
            if datos:
                identidad = {clave: deepcopy(datos[clave]) for clave in ('id', 'hole_ids')
                             if clave in datos}
                if datos.get('kind') == 'roof':
                    identidad['roof_ids'] = deepcopy(
                        self._regen.cubiertas.ids_copias.get(manejador, {}))
                self._identidades.append((huella, identidad))

    def _referencias_destruidas(self):
        return (any(not entidad.is_alive for entidad in self._regen.removed or ())
                or any(not entidad.is_alive for entidad, *_ in self._regen.sync or ())
                or (self._regen.cubiertas is not None
                    and self._regen.cubiertas.referencias_destruidas()))

    def _descartar_generados_sueltos(self, document):
        # Al sustituir el diario, sus dibujos deshechos ya no servirán para Rehacer.
        cubiertas = self._regen.cubiertas.nuevas if self._regen.cubiertas is not None else []
        for entidad in self._regen.added + self._regen.added_labels + cubiertas:
            if entidad.is_alive and entidad.dxf.owner is None:
                document.doc.entitydb.delete_entity(entidad)

    def do(self, document):
        from .wall_network import RegenerateContoursCommand
        document._arq_reacting = True
        aplicada = None                       # lo que esta llamada ha regenerado y aún sigue en el dibujo
        completado = False
        try:
            if self._regen is None or self._referencias_destruidas():
                anteriores = _snapshot(document.doc)
                identidades = self._identidades_para_rehacer(anteriores)
                marcos = self._marcos_de_operacion(document)
                regeneracion = RegenerateContoursCommand(
                    identidades_copias=identidades,
                    marcos_operacion=marcos,
                    marcos_deshacer=self._marcos_para_deshacer(document, marcos),
                )
                # COPIA, SIMETRÍA y MATRIZ crean entidades nuevas al rehacer. El diario
                # anterior apuntaba a sus copias destruidas, no a las que están ahora.
                regeneracion.do(document)
                aplicada = regeneracion
                if self._regen is not None:
                    self._descartar_generados_sueltos(document)
                self._regen = regeneracion
                if self._identidades is None:
                    self._guardar_identidades(document, anteriores)
                from .muros_vecinos import SeguirCandados
                self._candados = SeguirCandados()
            else:
                self._regen.do(document)
                aplicada = self._regen
            self._candados.do(document)       # los muros con candado siguen al vecino movido
            completado = True
        except ValueError as error:
            document._arq_aviso_cubiertas = (
                'El cambio nativo no pudo sincronizar el modelo BIM: ' + str(error)
                + '. Se ha retirado la regeneración. Use Deshacer para retirar también el cambio nativo.')
            raise
        finally:
            # El anfitrión no guarda un seguimiento que falla: lo regenerado aquí no tendría Deshacer.
            # La regeneración y los candados se retiran solos si fallan ellos; si falla lo que
            # viene después de una regeneración correcta, sea cual sea el error, esta se retira aquí.
            try:
                if not completado and aplicada is not None:
                    aplicada.undo(document)
                    self._regen = self._candados = None
            finally:
                document._arq_reacting = False

    def undo(self, document):
        if self._regen is not None:
            document._arq_reacting = True
            try:
                if self._candados is not None:
                    self._candados.undo(document)
                self._regen.undo(document)
            finally:
                document._arq_reacting = False
