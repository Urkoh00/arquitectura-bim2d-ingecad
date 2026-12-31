# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: Encuentros por franjas de altura (muros de distinta altura) y entrada de pilares al motor.
#   Lleva las particiones virtuales al resultado.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Junctions solved by height bands (independent audit of v1.15,
ARQ-AUD-0002: walls that do not share any height must not cut each other).

The heights where some wall or column starts or ends split the building
into bands; the junctions are solved in each band with the elements that
occupy it (the same band set is solved once).  Each wall keeps its
footprint per band, so its solid is exact, and the plan shows the union.
For a one-storey plan there is a single band and nothing changes.
Adapted from the correction delivered with that audit."""
from __future__ import annotations

import math

from . import junctions as J
from . import origen_local as OL
from . import polygon as P


def column_inputs(columns, elevation=None):
    """[(id, footprint, core, cover)] for ``junctions.solve`` from column
    records: the core is the column without its covering, so that walls get
    back the covering inside them."""
    out = []
    for cid, m in columns:
        if elevation is not None and m.get('insulation_bands'):
            from .recubrimientos_pilar import en_altura
            from .secciones_pilar import column_geometry
            m = en_altura(m, elevation)
            m['polygon'] = column_geometry(m['center'], m)['footprint']
        core, cover = None, 0.0
        try:
            cover = float(m.get('cover') or 0.0) + float(m.get('insulation_resolved_thickness') or 0.0)
            if cover > 1e-9 and m.get('center') is not None:
                from .secciones_pilar import column_geometry
                core = column_geometry(m['center'], {**m, 'cover': 0.0,
                                                     'insulation_resolved_thickness': 0.0})['footprint']
        except (KeyError, TypeError, ValueError) as exc:   # registro antiguo: la huella es todo
            import logging
            logging.getLogger(__name__).warning(
                "Pilar %s: recubrimiento no interpretable (%s); se usa su huella completa", cid, exc)
            core, cover = None, 0.0
        out.append((cid, m['polygon'], core, cover))
    return out


def solve_records(walls, columns, partitions=()):
    """Junction result with ``vertical_networks`` [((lo, hi), result)] and,
    per wall, ``bands`` [(lo, hi, geometry)] besides the usual fields.

    ``partitions``: las particiones virtuales del dibujo
    (particiones_virtuales.read). No intervienen en los encuentros; se
    cuelgan del resultado (``virtual_partitions``) para que los recintos se
    repartan por ellas (space_envelope.outline).

    Lejos del origen (UTM) se resuelve junto a un origen entero cercano y se
    entrega en coordenadas del dibujo: véase ``origen_local``."""
    walls, columns, partitions = list(walls), list(columns), list(partitions or ())
    origen = OL.elegir([p for _i, m in walls for p in (m['a'], m['b'])]
                       or [p for _i, m in columns for p in m['polygon']])
    if origen is not None:
        local = _solve_records([(i, OL.muro_local(m, origen)) for i, m in walls],
                               [(i, OL.pilar_local(m, origen)) for i, m in columns],
                               [OL.particion_local(p, origen) for p in partitions])
        return OL.entregar(local, origen, {w.id: w for w in J.walls_from_records(walls)}, partitions)
    return _solve_records(walls, columns, partitions)


def _solve_records(walls, columns, partitions):
    specs = J.walls_from_records(walls)
    wall_z = {i: (float(m.get('base', 0)), float(m.get('base', 0)) + float(m['height'])) for i, m in walls}
    col_z = {i: (float(m.get('base', 0)), float(m.get('base', 0)) + float(m['height'])) for i, m in columns}
    heights = sorted({v for z in list(wall_z.values()) + list(col_z.values()) for v in z})
    heights = sorted(set(heights) | {cota for _identificador, pilar in columns
                     for franja in pilar.get('insulation_bands', [])
                     for cota in (franja['base'], franja['base'] + franja['height'])})
    combined = J.Result()
    combined.virtual_partitions = list(partitions or ())
    combined.specs = {w.id: w for w in specs}
    combined.vertical_networks = []
    combined.columns = {i: m['polygon'] for i, m in columns}
    combined.column_bands = {identificador: [] for identificador, _pilar in columns}
    wall_bands = {w.id: [] for w in specs}
    cache = {}
    from .recubrimientos_pilar import en_altura, recortar_al_interior
    for lo, hi in zip(heights, heights[1:]):
        if hi - lo <= 1e-9:
            continue
        mid = lo + (hi - lo) / 2
        inputs = column_inputs(columns, mid)
        ws = [w for w in specs if wall_z[w.id][0] <= mid < wall_z[w.id][1]]
        cs = [c for c in inputs if col_z[c[0]][0] <= mid < col_z[c[0]][1]]
        pilares_activos = [(identificador, en_altura(datos, mid)) for identificador, datos in columns
                           if col_z[identificador][0] <= mid < col_z[identificador][1]]
        if any(datos.get('cover_sides') for _identificador, datos in pilares_activos):
            huellas = J.Result(columns={columna[0]: columna[1] for columna in cs})
            recortar_al_interior(huellas, pilares_activos, ws)
            cs = [(identificador, huellas.columns[identificador], nucleo, espesor)
                  for identificador, _contorno, nucleo, espesor in cs]
        if not ws and not cs:
            continue
        caras = tuple((identificador, tuple(sorted(datos.get('cover_sides', {}).items())))
                      for identificador, datos in pilares_activos)
        key = (tuple(w.id for w in ws), tuple((c[0], tuple(map(tuple, c[1])), c[3]) for c in cs), caras)
        if key not in cache:
            cache[key] = J.solve(ws, cs)
        part = cache[key]
        combined.vertical_networks.append(((lo, hi), part))
        for ident, geo in part.walls.items():
            wall_bands[ident].append((lo, hi, geo))
        combined.columns.update({c[0]: part.columns[c[0]] for c in cs if c[0] in part.columns})
        for identificador, contorno in part.columns.items():
            combined.column_bands[identificador].append((lo, hi, contorno))
    for ident, bands in wall_bands.items():
        projection, projected = [], set()
        for lo, hi, geo in bands:
            if id(geo) in projected:
                continue
            projected.add(id(geo))
            if not projection:
                projection.extend(geo['pieces'])
                continue
            previous = list(projection)
            additions = []
            for piece in geo['pieces']:
                fragments = [piece]
                for occupied in previous:
                    fragments = [q for f in fragments for q in P.convex_difference(f, occupied)]
                additions.extend(fragments)
            projection.extend(additions)
        combined.walls[ident] = dict(pieces=projection, loops=P.merge(projection),
                                     area=math.fsum(P.area(p) for p in projection), bands=bands)
    for part in cache.values():
        for field in ('nodes', 'tees', 'clips', 'warnings'):
            getattr(combined, field).extend(getattr(part, field))
    return combined
