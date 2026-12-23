# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: las plantas 2D del dibujo, como segmentos por nivel, para llevarlas a IngeTrazo de referencia.
"""Plantas 2D de referencia para IngeTrazo.

Cada nivel lleva su planta tal como está dibujada en IngeCAD: las líneas, polilíneas,
arcos, círculos, elipses y curvas de las capas de ese nivel (sufijo ``@código``) y de los
elementos que lo declaran. Los arcos y curvas se aproximan con una flecha de 1 cm. Los
textos, cotas, sombreados e imágenes no se llevan; tampoco las capas apagadas o
inutilizadas ni las vistas generadas (secciones, alzados, perspectivas). En IngeTrazo es solo referencia: no se exporta al IFC."""
from ezdxf.lldxf.const import DXFError

from .architectural import metadata

#: Flecha máxima al aproximar arcos y curvas (m).
FLECHA = 0.01
#: Límite de segmentos por nivel: un dibujo enorme no debe inflar el modelo.
MAXIMO = 200000
#: Portadores editables que no son lo que se ve en planta: el eje del muro (sus caras
#: las dibujan las aristas de encuentro).
PORTADORES = {"wall"}
#: Claves que citan lo que una vista proyecta o de qué depende, no dónde está la entidad.
NO_CITAS = {"source_ids", "projected_ids", "dependency_ids"}
TIPOS = {"LINE", "LWPOLYLINE", "POLYLINE", "ARC", "CIRCLE", "ELLIPSE", "SPLINE"}


def _segmentos(entidad):
    from ezdxf import path

    tipo = entidad.dxftype()
    if tipo == "INSERT":
        for virtual in entidad.virtual_entities():
            yield from _segmentos(virtual)
        return
    if tipo not in TIPOS:
        return
    if tipo == "LINE":
        a, b = entidad.dxf.start, entidad.dxf.end
        yield (a.x, a.y, b.x, b.y)
        return
    puntos = list(path.make_path(entidad).flattening(FLECHA))
    for a, b in zip(puntos, puntos[1:]):
        if (a.x, a.y) != (b.x, b.y):
            yield (a.x, a.y, b.x, b.y)


def _citados(datos):
    """Identificadores de elementos que cita una entidad derivada (``wall_ids``, ``roof_id``,
    ``host``…): su nivel es el del elemento."""
    for clave, valor in datos.items():
        if clave in NO_CITAS:
            continue
        if clave == "host" or clave.endswith("_id"):
            if isinstance(valor, str):
                yield valor
        elif clave.endswith("_ids") and isinstance(valor, list):
            yield from (v for v in valor if isinstance(v, str))


def _de_vista(capa, datos):
    """Las secciones, alzados, perspectivas y vistas de recinto se dibujan en el modelo, pero
    no son la planta: van en las capas ARQ-VISTA-… y citan su vista."""
    return (capa.upper().startswith(("ARQ-VISTA", "ARQ-PROYECCION-"))
            or "view_id" in datos or "projection_id" in datos
            or datos.get("kind") in ("arq_view", "arq_projection_set", "arq_projection_detail"))


def _visible(dibujo, nombre):
    capa = dibujo.layers.get(nombre) if nombre in dibujo.layers else None
    return capa is None or (capa.is_on() and not capa.is_frozen())


def por_nivel(dibujo, catalogo):
    """[{"level_id", "level", "elevation", "segments": [[x1, y1, x2, y2], ...]}], un registro
    por nivel con algo dibujado. Avisos aparte: ``(registros, avisos)``."""
    from .level_layers import suffix

    sufijos = {nivel["id"]: suffix(catalogo, nivel["id"]) for nivel in catalogo["levels"]}
    segmentos = {nivel["id"]: [] for nivel in catalogo["levels"]}
    from .indice_orden import entidades as entidades_de_orden

    entidades = list(entidades_de_orden(dibujo))
    # Nivel de cada elemento BIM, para las líneas derivadas que lo citan (caras de muro…).
    de_elemento = {d["id"]: d["level_id"] for e in entidades
                   if (d := metadata(e) or {}).get("id") and d.get("level_id") in segmentos}
    avisos = []
    for entidad in entidades:
        capa = entidad.dxf.layer
        if not _visible(dibujo, capa) or entidad.dxf.get("invisible", 0):
            continue
        datos = metadata(entidad) or {}
        if datos.get("kind") in PORTADORES or _de_vista(capa, datos):
            continue
        nivel = (datos.get("level_id") if datos.get("level_id") in segmentos
                 else next((de_elemento[c] for c in _citados(datos) if c in de_elemento), None)
                 or next((ident for ident, sufijo in sufijos.items() if capa.endswith(sufijo)), None))
        if nivel is None:
            continue
        try:
            segmentos[nivel].extend(_segmentos(entidad))
        except (ValueError, TypeError, AttributeError, DXFError) as error:
            avisos.append(f"Planta de referencia: se omite una entidad {entidad.dxftype()} ({error})")
    registros = []
    for nivel in catalogo["levels"]:
        # Orden canónico: el contrato no depende del orden de las entidades en el dibujo
        # (Deshacer y regenerar lo cambian) y un tramo repetido solo cuenta una vez.
        lista = sorted({min((s[0], s[1], s[2], s[3]), (s[2], s[3], s[0], s[1]))
                        for s in segmentos[nivel["id"]]})
        if not lista:
            continue
        if len(lista) > MAXIMO:
            avisos.append(f"Planta de referencia de {nivel['name']}: {len(lista)} segmentos; "
                          f"se llevan los primeros {MAXIMO}")
            lista = lista[:MAXIMO]
        registros.append({"level_id": nivel["id"], "level": nivel["name"], "elevation": nivel["elevation"],
                          "segments": [list(s) for s in lista]})
    return registros, avisos
