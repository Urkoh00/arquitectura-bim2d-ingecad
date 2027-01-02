# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: Mantiene juntos los datos BIM y su representación en planta sin depender de ganchos del
#   anfitrión.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Keep BIM data and plan representation together without host hooks.

Two pieces, both used by ``UNIONESARQ`` (RegenerateContoursCommand) inside
one undoable command, and by the optional follow-up reactor:

* ``sync_changes``: what a generic CAD edit left behind. A copy carries the
  identity of its original (COPY, MIRROR keeping the source, ARRAY, paste):
  the OLDEST entity (lowest DXF handle: handles only grow) keeps the ID and
  every later one gets a new identity with ``copied_from``. A wall whose
  visible axis was moved/rotated/stretched gets ``a``/``b`` rewritten from
  the axis; a column its ``center``. The CAD geometry is the authority.

* Selection groups: one native IngeCAD/AutoCAD GROUP per wall, "ARQ_<axis
  handle>", holding the hidden axis and the plan lines derived from it.
  IngeCAD's selection expands a pick to the whole selectable group (the
  axis on its switched-off layer included), so picking any visible line of
  a wall takes the wall: COPY/MOVE/ERASE/MIRROR act on the BIM object and
  its drawing together, never on the derived lines alone.
"""
from __future__ import annotations

import copy
from .indice_orden import con_indice, entidades as entidades_de_orden
import math
import uuid

from .architectural import metadata
from .capas_dxf import visible as capa_visible
from .incidencias_ejecucion import ERRORES_DATOS

GROUP_PREFIX = "ARQ_"
KINDS = ("wall", "column", "opening", "space", "slab", "virtual_partition", "furniture", "stair", "ramp", "elevator", "drain")


def _handle_key(entity):
    try:
        return int(entity.dxf.handle, 16)
    except (TypeError, ValueError):
        return 0


def _points(entity):
    return [tuple(map(float, p)) for p in entity.get_points("xy")]


def _mueble_level_offset(new, drawing, tol):
    """Para el mobiliario con nivel, el ``level_offset`` que debería tener
    (``base - cota del nivel``) y si difiere del guardado más de ``tol``.
    Devuelve ``(objetivo, cambia)``, o ``(None, False)`` si no hay nivel válido.
    Separa el recálculo de la decisión de marcarlo como cambio: antes se
    recalculaba siempre pero sin marcar `changed`, y el valor se perdía."""
    if not new.get('level_id'):
        return None, False
    from .levels import load
    nivel = next((nivel for nivel in load(drawing)['levels']
                  if nivel['id'] == new['level_id']), None)
    if nivel is None:
        return None, False
    objetivo = float(new['base']) - float(nivel['elevation'])
    return objetivo, abs(float(new.get('level_offset') or 0.0) - objetivo) > tol


@con_indice
def sync_changes(drawing, tol=1e-9, notes=None, marcos=None):
    """[(entity, new_metadata)] needed to make XDATA true to the drawing.
    Read-only: nothing is written here.  A generic IngeCAD transformation
    (move, rotate, scale, mirror, copy) is read from the element's frame
    (frame.py) and applied to its data; ``notes`` collects what could not
    be represented exactly."""
    from . import frame as FR
    tagged = []
    for e in entidades_de_orden(drawing):
        m = metadata(e)
        if m and m.get("kind") in KINDS and m.get("id"):
            tagged.append((e, m))
    tagged.sort(key=lambda em: _handle_key(em[0]))
    seen = set()
    changes = []
    catalogo = None                     # los niveles se leen una vez, no por muro
    for e, m in tagged:
        fr = (marcos or {}).get(e.dxf.handle, FR.read_frame(e))
        if FR.moved(fr):
            new = FR.reconcile(e, m, notes, marco=fr)
            m_ref = new                     # the checks below start from it
            changed = True                  # also resets the frame
        else:
            new = copy.deepcopy(m)
            m_ref = m
            changed = False
        es_copia = m["id"] in seen
        if es_copia:
            new["id"] = uuid.uuid4().hex
            new["copied_from"] = m["id"]
            new.pop("candados", None)     # una copia no sigue al vecino del original
            if m['kind']=='slab':new['hole_ids']=[uuid.uuid4().hex for _ in range(max(0,len(e.paths)-1))]
            changed = True
        if new.get('kind') in ('wall', 'column') and new.get('height_constraint')=='level':
            from .wall_constraints import resolve
            from .levels import load
            if catalogo is None:
                catalogo = load(drawing)
            try:
                resolved=resolve(new,catalogo,drawing)
            except ValueError as error:
                if (new.get('top_reference') == 'slab_underside'
                        or new.get('kind') == 'column'):
                    raise
                # p. ej. un muro pegado desde otro dibujo, con niveles que aquí
                # no existen: no debe impedir regenerar el resto del dibujo.
                # Conserva su base y su altura actuales y pasa a altura fija,
                # con aviso (revisión del 24-11).
                resolved={**new,'height_constraint':'fixed'}
                for clave in ('top_level_id','top_offset'):
                    resolved.pop(clave,None)
                if notes is not None:
                    nombre=new.get('name') or 'Muro'
                    notes.append(f'{nombre} {str(new.get("id",""))[:8]}: {error}; '
                                 'queda con su altura actual, fija')
            if resolved!=new:new=resolved;changed=True
        seen.add(new["id"])
        if e.dxftype() == "LWPOLYLINE":
            pts = _points(e)
            if m_ref["kind"] == "wall" and not e.closed and len(pts) == 2 and "a" in m_ref and "b" in m_ref:
                if math.dist(pts[0], m_ref["a"][:2]) > tol or math.dist(pts[1], m_ref["b"][:2]) > tol:
                    new["a"], new["b"] = list(pts[0]), list(pts[1])
                    changed = True
                # a curved axis keeps its curve as the polyline's bulge (a
                # MIRROR reverses it): the drawing is the authority here too
                bulge = float(e.get_points("xyb")[0][2])
                if abs(bulge - float(m_ref.get("bulge") or 0.0)) > 1e-9:
                    if abs(bulge) > 1e-12:
                        new["bulge"] = bulge
                    else:
                        new.pop("bulge", None)
                    changed = True
            elif m_ref["kind"] == "space" and pts and m_ref.get("ref_vertex") and m_ref.get("seed"):
                # the outline was moved/copied: its seed travels with it
                dx = pts[0][0] - float(m_ref["ref_vertex"][0])
                dy = pts[0][1] - float(m_ref["ref_vertex"][1])
                if math.hypot(dx, dy) > tol:
                    new["seed"] = [float(m_ref["seed"][0]) + dx, float(m_ref["seed"][1]) + dy]
                    new["ref_vertex"] = list(pts[0])
                    changed = True
            elif m_ref["kind"] == "column" and pts:
                c = [sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)]
                old = m_ref.get("center") or c
                if math.dist(c, old[:2]) > tol:
                    new["center"] = c
                    changed = True
                if m_ref.get("shape", "rect") in ("rect", "steel") and len(pts) == 4:
                    # a generic ROTATE turned the outline: its first edge is
                    # the local x axis (sections.local_footprint)
                    rot = math.degrees(math.atan2(pts[1][1] - pts[0][1], pts[1][0] - pts[0][0]))
                    was = float(m_ref.get("rotation") or 0.0)
                    if abs(((rot - was + 180.0) % 360.0) - 180.0) > 1e-6:
                        new["rotation"] = rot
                        changed = True
        if new.get('kind') == 'furniture':
            from .muebles import recinto_anfitrion

            anfitrion = recinto_anfitrion(drawing, new)
            if anfitrion != new.get('space_id'):
                new['space_id'] = anfitrion
                changed = True
        if new.get('kind') in ('furniture', 'stair', 'ramp', 'elevator', 'drain'):
            if new.get('level_id'):
                objetivo, cambia = _mueble_level_offset(new, drawing, tol)
                if objetivo is not None and cambia:
                    new['level_offset'] = objetivo
                    changed = True
        if new.get('kind') == 'column' and new.get('grid_link') and changed:
            # Un pilar movido o copiado a otra intersección se vincula a ella; una
            # copia fuera de la rejilla queda libre (TAREA 4, A2). Un ajuste pequeño
            # junto a su propia intersección conserva el vínculo y su desfase.
            from .grids import binding, ejes_copiados
            enlace = binding(drawing, new['center'])
            previo = new['grid_link']
            if enlace and (enlace['u'], enlace['v']) != (previo['u'], previo['v']):
                new['grid_link'] = enlace
            elif enlace is None and es_copia and not ejes_copiados(drawing):
                # con ejes copiados a la vez, el vínculo lo resuelve la rejilla (grids.copias)
                new.pop('grid_link')
                if notes is not None:
                    notes.append(f"{new.get('name') or 'Pilar'}: copia fuera de la rejilla; sin vínculo")
        if changed:
            changes.append((e, new))
    return changes


# --- selection groups --------------------------------------------------------

def vincular_copias(cambios):
    """Una carpintería copiada con su muro pertenece a la copia, incluso si coincide."""
    from . import openings
    from .geom.junctions import walls_from_records
    from .geom.soldadura import TOLERANCIA

    muros = {}
    for entidad, anterior, nuevo, _marco in cambios:
        if nuevo.get('kind') == 'wall' and nuevo.get('id') != anterior.get('id'):
            muros.setdefault(anterior['id'], []).append((entidad, nuevo))
    for entidad, anterior, nuevo, _marco in cambios:
        if nuevo.get('kind') != 'opening' or nuevo.get('id') == anterior.get('id'):
            continue
        candidatos = muros.get(anterior.get('wall_id'), ())
        if not candidatos or entidad.dxftype() != 'LWPOLYLINE':
            continue
        puntos = list(entidad.get_points('xy'))
        if len(puntos) != 2:
            continue
        coincidencias = []
        for eje, datos in candidatos:
            muro = walls_from_records([(datos['id'], datos)])[0]
            esperados = openings.carrier_points(muro, nuevo)
            distancia = max(math.dist(a, b) for a, b in zip(puntos, esperados))
            if distancia <= TOLERANCIA:
                coincidencias.append((distancia, eje.dxf.handle, datos['id']))
        if coincidencias:
            # El contorno de origen puede coincidir exactamente con el reflejado.
            # Se comparan solo los muros creados en esta misma operación.
            nuevo['wall_id'] = min(coincidencias)[2]


def arq_groups(drawing):
    """[(name, group)] of the plugin's selection groups."""
    try:
        return [(n, g) for n, g in drawing.groups if str(n).startswith(GROUP_PREFIX)]
    except ERRORES_DATOS:
        return []


def snapshot_groups(drawing):
    """[(name, [member handles], description)] to restore on undo."""
    out = []
    for name, g in arq_groups(drawing):
        out.append((name, [e.dxf.handle for e in g if e.is_alive],
                    str(g.dxf.get("description", "") or "")))
    return out


def delete_groups(drawing):
    for name, _g in arq_groups(drawing):
        try:
            _g.clear()  # detach persistent reactors before discarding the group
            drawing.groups.delete(name)
        except ERRORES_DATOS as error:
            from .incidencias_ejecucion import registrar

            registrar('sync.delete_groups', error)


def vaciar_grupos(drawing):
    """Separar los miembros sin destruir el objeto que puede estar guardando BORRA."""
    for nombre, grupo in arq_groups(drawing):
        grupo.clear()


def _in_layout(e):
    return e is not None and e.is_alive and e.dxf.get("owner") is not None


def create_group(drawing, name, entities, description="", handle=None):
    # only entities that are in the drawing (an erased one is kept alive,
    # unlinked, for undo: ezdxf rejects it as a group member)
    entities = [e for e in entities if _in_layout(e)]
    if not entities and name not in drawing.groups:
        return None
    if (name in drawing.groups and handle is not None
            and drawing.groups.get(name).dxf.handle != handle):
        drawing.groups.delete(name)
    g = drawing.groups.get(name) if name in drawing.groups else drawing.groups.new(name)
    if (handle is not None and g.dxf.handle != handle
            and not drawing.entitydb.reset_handle(g, handle)):
        drawing.groups.delete(name)
        raise ValueError('No se pudo restaurar la referencia del grupo ' + name)
    g.set_data(entities)
    g.dxf.selectable = 1
    g.dxf.description = description[:64]
    return g


def wall_axes(drawing):
    """{wall id: axis entity} for the current (already synchronised) walls."""
    out = {}
    for e in drawing.modelspace():
        m = metadata(e) or {}
        if m.get("kind") == "wall" and m.get("id") and e.dxftype() == "LWPOLYLINE":
            out.setdefault(m["id"], e)
    return out


def build_wall_groups(drawing, lines_by_wall, handles=None):
    """One selectable group per wall: its axis + its derived plan lines."""
    axes = wall_axes(drawing)
    names = []
    for ident, axis in axes.items():
        name = GROUP_PREFIX + str(axis.dxf.handle).upper()
        m = metadata(axis) or {}
        label = m.get("name") or "Muro"
        # El índice de selección de IngeCAD no incluye el eje de una capa apagada.
        # Un contorno visible presta sus agarres al propietario, nunca su geometría.
        if not m.get('bulge'):
            portador = next((e for e in lines_by_wall.get(ident, [])
                             if e.dxftype() == 'LINE'
                             and capa_visible(drawing, e.dxf.layer)), None)
            if portador is not None:
                from .architectural import guardar_datos_bim as _xdata
                datos_portador = metadata(portador)
                propietarios = set(datos_portador.get('grip_sources', []))
                propietarios.add(axis.dxf.handle)
                datos_portador['grip_sources'] = sorted(propietarios)
                _xdata(drawing.modelspace(), portador, datos_portador)
        create_group(drawing, name, [axis, *lines_by_wall.get(ident, [])],
                     f"{label} BIM {ident[:8]} (Arquitectura)", handle=(handles or {}).get(name))
        names.append(name)
    return names


class DropGroupsCommand:
    """Removes the selection groups holding ``entities`` before they are
    erased, and restores them on undo. Undo runs it AFTER the erase is
    undone, so the restored group finds its members back in the drawing."""
    name = "ARQ GRUPOS"

    def __init__(self, entities):
        self.handles = {e.dxf.handle for e in entities}
        self.saved = None

    def do(self, document):
        drawing = document.doc
        if self.saved is None:
            self.saved = [(n, hs, d) for n, hs, d in snapshot_groups(drawing)
                          if self.handles & set(hs)]
        for name, _hs, _d in self.saved:
            if name in drawing.groups:
                drawing.groups.delete(name)

    def undo(self, document):
        drawing = document.doc
        db = drawing.entitydb
        for name, hs, desc in self.saved or []:
            create_group(drawing, name, [db.get(h) for h in hs], desc)
