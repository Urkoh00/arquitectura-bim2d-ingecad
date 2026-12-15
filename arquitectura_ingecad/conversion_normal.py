# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: LINEASAMURO: lleva al plano +Z las entidades reflejadas y lee como giro las elipses
#   casi circulares de los bloques deformados. Trabaja siempre sobre copias.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Entidades reflejadas.

Un bloque insertado con escala −1 en un eje entrega sus arcos y polilíneas con
extrusión (0, 0, −1): el sistema de coordenadas de la entidad tiene la X al
revés. Es la forma corriente de dibujar una puerta a mano contraria o una
vivienda simétrica. Aquí se reescriben con extrusión +Z y la misma geometría.
"""
from __future__ import annotations

import math

#: relación mínima entre semiejes de una elipse que se lee como giro de puerta.
#: Con 0,85 el radio medio se aparta menos de un 8 % de cada semieje, dentro del
#: margen con que el lector relaciona un giro con su hueco.
ELIPSE_MINIMA = 0.85
_PLANO = 1e-8


def _normal(entidad):
    return tuple(float(v) for v in entidad.dxf.get("extrusion", (0.0, 0.0, 1.0)))


def _es(normal, z):
    return all(abs(a - b) <= _PLANO for a, b in zip(normal, (0.0, 0.0, z)))


def _atributos(entidad, **otros):
    return {"layer": entidad.dxf.layer, "color": entidad.dxf.get("color", 256), **otros}


def _arco_reflejado(entidad):
    c = entidad.dxf.center
    atributos = _atributos(entidad, center=(-c.x, c.y, -c.z), radius=entidad.dxf.radius)
    if entidad.dxftype() == "ARC":
        atributos.update(start_angle=180.0 - entidad.dxf.end_angle,
                         end_angle=180.0 - entidad.dxf.start_angle)
    return type(entidad).new(dxfattribs=atributos, doc=entidad.doc)


def _polilinea_reflejada(entidad):
    from ezdxf.entities import LWPolyline

    from .convert_tools import polyline_vertices

    leida = polyline_vertices(entidad)
    if leida is None:
        return None
    puntos, cerrada = leida
    elevacion = entidad.dxf.get("elevation", 0.0)
    elevacion = float(getattr(elevacion, "z", elevacion))
    nueva = LWPolyline.new(dxfattribs=_atributos(entidad, elevation=-elevacion), doc=entidad.doc)
    nueva.set_points([(-x, y, -b) for x, y, b in puntos], format="xyb")
    nueva.closed = cerrada
    return nueva


def _relleno_reflejado(entidad):
    vertices = entidad.wcs_vertices()
    # wcs_vertices da el contorno; un SOLID guarda sus dos últimos vértices cruzados
    orden = [*vertices[:2], *vertices[:1:-1]] if len(vertices) == 4 else list(vertices)
    atributos = {f"vtx{i}": p for i, p in enumerate(orden)}
    return type(entidad).new(dxfattribs=_atributos(entidad, **atributos), doc=entidad.doc)


def _rayado_reflejado(entidad):
    nuevo = entidad.copy()
    for camino in nuevo.paths:
        if hasattr(camino, "vertices"):
            camino.vertices = [(-v[0], v[1], -(v[2] if len(v) > 2 else 0.0)) for v in camino.vertices]
            continue
        for arista in camino.edges:
            if type(arista).__name__ != "LineEdge":
                return None               # curvo: lo rechaza el lector, como siempre
            arista.start = type(arista.start)(-arista.start[0], arista.start[1])
            arista.end = type(arista.end)(-arista.end[0], arista.end[1])
    z = entidad.dxf.elevation.z
    nuevo.dxf.elevation = (0.0, 0.0, -z)
    nuevo.dxf.extrusion = (0.0, 0.0, 1.0)
    return nuevo


_REFLEJAR = {"ARC": _arco_reflejado, "CIRCLE": _arco_reflejado, "LWPOLYLINE": _polilinea_reflejada,
             "POLYLINE": _polilinea_reflejada, "SOLID": _relleno_reflejado, "TRACE": _relleno_reflejado,
             "HATCH": _rayado_reflejado}


def en_planta(entidad):
    """``entidad``, o una copia equivalente con extrusión +Z si estaba reflejada.

    Lo que no se puede llevar al plano se devuelve igual: el lector lo rechaza
    con su aviso. El dibujo de origen no se modifica."""
    normal = _normal(entidad)
    if _es(normal, 1.0):
        return entidad
    tipo = entidad.dxftype()
    if tipo == "LINE":                     # una recta no depende de la extrusión
        return type(entidad).new(dxfattribs=_atributos(entidad, start=entidad.dxf.start, end=entidad.dxf.end),
                                 doc=entidad.doc)
    if not _es(normal, -1.0) or tipo not in _REFLEJAR:
        return entidad
    return _REFLEJAR[tipo](entidad) or entidad


def giro_aproximado(entidad):
    """El ARC más parecido a una ELLIPSE poco deformada, o ``None``."""
    if entidad.dxftype() != "ELLIPSE" or not ELIPSE_MINIMA <= entidad.dxf.ratio <= 1.0:
        return None
    normal = _normal(entidad)
    if not (_es(normal, 1.0) or _es(normal, -1.0)):
        return None
    from ezdxf.entities import Arc

    centro, mayor = entidad.dxf.center, entidad.dxf.major_axis.magnitude
    if abs(centro.z) > _PLANO:
        return None
    inicio, fin = ((p.x - centro.x, p.y - centro.y) for p in (entidad.start_point, entidad.end_point))
    a0, a1 = (math.degrees(math.atan2(y, x)) for x, y in (inicio, fin))
    if normal[2] < 0:
        a0, a1 = a1, a0
    if math.dist(inicio, fin) <= _PLANO:
        return None                        # elipse completa: no es un giro
    return Arc.new(dxfattribs=_atributos(entidad, center=(centro.x, centro.y, 0.0),
                                         radius=mayor * math.sqrt(entidad.dxf.ratio),
                                         start_angle=a0, end_angle=a1), doc=entidad.doc)
