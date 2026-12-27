# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: Integridad de los datos BIM antes de exportar: informa, nunca bloquea.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Integrity of the BIM data before exporting: report, never block.

Before an export the whole drawing is checked and every problem is listed
with the entities it concerns, so the operator can see them highlighted in
the drawing and decide: export without those elements, or go back and fix
them.  Nothing here edits the drawing.

Problems found (the IDs are those of the independent audit of v1.15):
* ``ilegible``  - an entity carries plugin data that cannot be read (0024):
  before, it simply vanished from the export.
* ``sin_id``    - a BIM object without identity.
* ``duplicado`` - two objects with one identity, usually a generic COPY
  (0013, now also for spaces): the newest copy is left out; UNIONESARQ
  gives it an identity of its own.
* ``huerfano``  - a door, window or gap whose host wall does not exist
  (0001): before, it was dropped without a word.
* ``hueco``     - an opening that does not fit in its wall, overlaps
  another one or has impossible measures (0005).
* ``datos``     - a wall, column or space with missing or impossible measures.
"""
from __future__ import annotations

from .geom.tolerancias import (
    EJE_AUDITORIA_MURO,
)
from .indice_orden import entidades

import math

from .architectural import APPID, metadata

KINDS = ("wall", "column", "opening", "space", "slab", "roof", "furniture", "stair", "ramp", "elevator", "drain")
NAMES = {
    "wall": "Muro",
    "column": "Pilar",
    "opening": "Carpintería",
    "space": "Recinto",
    "slab": "Forjado",
    "roof": "Cubierta",
    "furniture": "Mueble",
    "stair": "Escalera",
    "ramp": "Rampa",
    "elevator": "Ascensor",
    "drain": "Bajante",
}
from .geom.soldadura import TOLERANCIA as TOL   # una sola tolerancia geométrica
from .incidencias_ejecucion import ERRORES_DATOS, ERRORES_ORDEN


def _num(value):
    if isinstance(value, bool):
        return None
    try:
        v = float(value)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def _label(m):
    kind = m.get("kind")
    name = m.get("name") or m.get("type_name") or ""
    if kind == "opening":
        kind_name = {"door": "Puerta", "window": "Ventana", "gap": "Hueco"}.get(m.get("type"), "Carpintería")
    else:
        kind_name = NAMES.get(kind, "Elemento")
    return f"{kind_name} {name}".strip() if name else f"{kind_name} {str(m.get('id', ''))[:8]}"


def _problem(code, text, entities, ids=()):
    return {"code": code, "text": text,
            "handles": [e.dxf.handle for e in entities],
            "ids": [i for i in ids if i]}


def audit(drawing):
    """[problem] of the drawing's BIM data; each problem is a dict with
    ``code``, ``text``, ``handles`` (entities to highlight / omit) and ``ids``."""
    problems = []
    tagged = _leer_etiquetadas(drawing, problems)
    valid = _validar_identidades(tagged, problems)
    data, catalogo_valido = _revisar_catalogo(drawing, valid, problems)
    walls = _revisar_medidas(valid, data, catalogo_valido, drawing, problems)
    _revisar_huecos(walls, valid, tagged, problems)
    return problems


def _leer_etiquetadas(drawing, problems):
    """Lee datos BIM sin omitir silenciosamente las entidades ilegibles."""
    tagged = []
    for e in entidades(drawing):
        try:
            has = e.has_xdata(APPID)
        except ERRORES_DATOS:
            has = False
        if not has:
            continue
        m = metadata(e)
        if m is None:
            problems.append(_problem(
                "ilegible", f"Datos BIM ilegibles en la entidad {e.dxf.handle} ({e.dxftype()}, capa "
                f"{e.dxf.layer}): no se puede exportar; restáurelos o vuelva a crear el elemento.", [e]))
            continue
        if m.get("kind") in KINDS:
            tagged.append((e, m))

    return tagged


def _validar_identidades(tagged, problems):
    """La entidad más antigua conserva la identidad; las copias se señalan."""
    # identities: the oldest entity keeps it, newer ones are copies
    def handle_key(em):
        try:
            return int(em[0].dxf.handle, 16)
        except (TypeError, ValueError):
            return 0
    tagged.sort(key=handle_key)
    seen, valid = {}, []
    for e, m in tagged:
        ident = m.get("id")
        if not ident or not isinstance(ident, str):
            problems.append(_problem("sin_id", f"{_label(m)} sin identificador BIM (entidad {e.dxf.handle}).", [e]))
            continue
        if ident in seen:
            first = seen[ident]
            problems.append(_problem(
                "duplicado", f"{_label(m)}: identificador BIM duplicado con la entidad {first.dxf.handle}; "
                "suele ser una COPIA. Se omite la copia; UNIONESARQ le da identidad propia.", [e], [ident]))
            continue
        seen[ident] = e
        from .validacion_fuentes import problemas
        errores_fuente = problemas(m)
        if errores_fuente:
            problems.append(_problem('datos', f'{_label(m)}: ' + '; '.join(errores_fuente),
                                     [e], [ident]))
            continue
        valid.append((e, m))

    return valid


def _revisar_catalogo(drawing, valid, problems):
    """Informa del catálogo y los vínculos a niveles sin inventar datos del modelo."""
    from . import levels as LV
    catalogo_valido = True
    try:
        data = LV.load(drawing)
    except LV.CatalogoNivelesInvalido as error:
        catalogo_valido = False
        # Los handles sirven para localizar, no para omitir una entidad al azar.
        problema = _problem('catalogo', str(error), [e for e, _m in valid])
        problema['scope'] = 'document'
        problems.append(problema)
        data = LV.default_catalog(drawing)
    if catalogo_valido and LV.KEY in drawing.rootdict:
        catalog = {nivel['id']: nivel for nivel in data['levels']}
        for e, m in valid:
            if m['kind'] not in LV.KINDS:
                continue
            lv = catalog.get(m.get('level_id'))
            if lv is None or (m['kind'] != 'roof' and lv['name'] != m.get('level')) or m['id'] in catalog:
                problems.append(_problem(
                    'nivel', 'Nivel no registrado o incoherente; use NIVELES/NIVELASIGNAR',
                    [e], [m['id']],
                ))
    return data, catalogo_valido


def _medidas_muro(m, data, catalogo_valido, drawing, bad):
    """Comprueba el muro y resuelve sus restricciones conservando el registro resultante."""
    from .wall_constraints import resolve
    if catalogo_valido:
        try:
            m = resolve(m, data, drawing)
        except (ValueError, KeyError, TypeError) as error:
            bad.append(str(error))
    t = _num(m.get("thickness"))
    if t is None or t <= 0:
        bad.append("espesor")
    try:
        a, b = (tuple(map(float, m[k][:2])) for k in ("a", "b"))
        if not all(map(math.isfinite, a + b)) or math.dist(a, b) < EJE_AUDITORIA_MURO:
            bad.append("eje")
    except (KeyError, TypeError, ValueError, IndexError):
        bad.append("eje")
    return m


def _medidas_recinto(e, m, bad):
    """Comprueba modo, contorno y punto interior del recinto."""
    if m.get('height_mode', 'manual') not in ('auto', 'manual'):
        bad.append('modo de altura')
    if m.get('boundary_mode', 'walls') not in ('walls', 'polyline'):
        bad.append('modo de contorno')
    if m.get('boundary_mode') == 'polyline':
        from .space_envelope import outline
        try:
            outline(m, None, e)
        except (ValueError, TypeError, KeyError) as exc:
            bad.append(str(exc))
    seed = m.get("seed")
    if not (isinstance(seed, (list, tuple)) and len(seed) >= 2 and all(_num(v) is not None for v in seed[:2])):
        bad.append("punto interior")


def _errores_elemento(e, m, data, catalogo_valido, drawing):
    """Devuelve medidas inválidas y el registro resuelto, sin mutar el original."""
    kind = m["kind"]
    bad = []
    if kind == 'roof':
        from .cubiertas_cad import leer
        try:
            if catalogo_valido:
                leer(e, data)
            else:
                from .cubiertas import validar_solucion

                # La solución se comprueba sin inventar una elevación para su nivel.
                validar_solucion(m)
        except (ValueError, TypeError, KeyError) as error:
            bad.append(str(error))
    if kind == 'stair':
        from .escaleras import leer as leer_escalera
        try:
            leer_escalera(e)
        except (ValueError, TypeError, KeyError) as error:
            bad.append(str(error))
    if kind == 'ramp':
        from .rampas import leer as leer_rampa
        try:
            leer_rampa(e)
        except (ValueError, TypeError, KeyError) as error:
            bad.append(str(error))
    if kind == 'elevator':
        from .ascensores import leer as leer_ascensor
        try:
            leer_ascensor(e)
        except (ValueError, TypeError, KeyError) as error:
            bad.append(str(error))
    if kind == 'drain':
        from .bajantes import leer as leer_bajante
        try:
            leer_bajante(e)
        except (ValueError, TypeError, KeyError) as error:
            bad.append(str(error))
    if kind=='slab':
        from .slabs import read
        try:read(e, vincular=False)
        except (ValueError,TypeError,KeyError)as exc:bad.append(str(exc))
    if kind in ("wall", "column", "space"):
        h = _num(m.get("height"))
        if h is None or h <= 0:
            bad.append("altura")
        if _num(m.get("base", 0)) is None:
            bad.append("cota")
    if kind == "wall":
        m = _medidas_muro(m, data, catalogo_valido, drawing, bad)
    if kind == "opening":
        from .openings import dimension_problems
        bad += dimension_problems(m)
    if kind == "space":
        _medidas_recinto(e, m, bad)
    return m, bad


def _revisar_medidas(valid, data, catalogo_valido, drawing, problems):
    """Recoge solo los muros válidos para comprobar sus huecos después."""
    walls = {}
    for e, m in valid:
        kind = m["kind"]
        m, bad = _errores_elemento(e, m, data, catalogo_valido, drawing)
        if bad:
            problems.append(_problem("datos", f"{_label(m)}: datos no válidos ({', '.join(bad)}).", [e], [m["id"]]))
            continue
        if kind == "wall":
            walls[m["id"]] = (e, m)

    return walls


def _encaje_hueco(m, wall_m, spec):
    """Comprueba dimensiones, protecciones y piezas del hueco en su anfitrión."""
    s, w, z, h = (_num(m.get(k)) for k in ("offset", "width", "sill", "height"))
    why = None
    if spec is None:
        why = "la geometría del muro anfitrión no es válida"
    elif None in (s, w, z, h) or w <= 0 or h <= 0:
        why = "medidas no válidas"
    elif s < -TOL or (spec is not None and s + w > spec.length + 1e-6):
        why = "no cabe en la longitud del muro"
    elif z < -TOL or z + h > float(wall_m["height"]) + 1e-6:
        why = "no cabe en la altura del muro"
    if why is None and m.get('cabinet')and spec is not None:
        from . import openings as OP
        from . import cabinets as CB
        try:OP.cut_band(spec,m);list(CB.fronts(spec,OP.normalise(m)))
        except ValueError as exc:why=str(exc)
    if why is None and m.get("proteccion", "ninguna") != "ninguna":
        from . import protecciones as PT
        try:
            PT.piezas(spec, m, 0.0)
        except ValueError as error:
            why = str(error)
    if why is None and spec is not None:
        from . import openings as OP
        from . import sombras_fijas as SF
        try:
            for elemento in SF.presentes(m):
                SF.piezas(spec, m, 0.0, elemento)
        except ValueError as error:
            why = str(error)
    return why, (s, w, z, h)


def _revisar_huecos(walls, valid, tagged, problems):
    """Distingue anfitriones inválidos, huérfanos y huecos solapados."""
    from .geom.junctions import walls_from_records
    specs = {}
    for identificador, (entidad, datos) in walls.items():
        try:
            especificaciones = walls_from_records([(identificador, datos)])
        except (ValueError, TypeError, OverflowError) as error:
            # Un muro dañado se señala por su entidad; los demás siguen
            # validándose y no se convierte el proyecto entero en un falso verde.
            problems.append(_problem(
                "datos", f"{_label(datos)}: geometría no válida ({error}).",
                [entidad], [identificador]))
        else:
            specs.update((muro.id, muro) for muro in especificaciones)
    fuentes_muro = {m.get('id'): e for e, m in tagged if m.get('kind') == 'wall'}
    by_host = {}
    for e, m in valid:
        if m["kind"] != "opening":
            continue
        host = m.get("wall_id")
        if host not in walls:
            if host in fuentes_muro:
                problems.append(_problem(
                    'anfitrion', f'{_label(m)}: revise los datos del muro anfitrión '
                    f'{host}; se conserva el vínculo.', [e, fuentes_muro[host]], [m['id'], host]))
                continue
            problems.append(_problem(
                "huerfano", f"{_label(m)} sin muro anfitrión (el muro {str(host)[:8]} no existe): "
                "no se puede exportar; bórrela o vuelva a colocarla en un muro.", [e], [m["id"]]))
            continue
        wall_e, wall_m = walls[host]
        why, (s, w, z, h) = _encaje_hueco(m, wall_m, specs.get(host))
        if why:
            problems.append(_problem("hueco", f"{_label(m)}: {why}.", [e, wall_e], [m["id"], host]))
            continue
        for other_e, o in by_host.get(host, []):
            if m.get('cabinet_mode')==o.get('cabinet_mode')=='adosado' and m.get('side')!=o.get('side'):continue
            ds = min(s + w, float(o["offset"]) + float(o["width"])) - max(s, float(o["offset"]))
            dz = min(z + h, float(o["sill"]) + float(o["height"])) - max(z, float(o["sill"]))
            if ds > 1e-6 and dz > 1e-6:
                problems.append(_problem("hueco", f"{_label(m)} se solapa con {_label(o)} en el mismo muro.",
                                         [e, other_e], [m["id"], o["id"]]))
                break
        else:
            by_host.setdefault(host, []).append((e, m))


def omitted_handles(problems):
    """Handles of the entities the export leaves out (the walls that are
    only mentioned as hosts are not left out)."""
    out = set()
    for p in problems:
        if p.get('scope') == 'document' or p['code'] == 'catalogo':
            continue
        if p["handles"]:
            out.add(p["handles"][0])
    return out


def document_problems(problems):
    """Los problemas de documento requieren reparación, no omisión por handle."""
    return [p for p in problems if p.get('scope') == 'document' or p['code'] == 'catalogo']


def summary(problems):
    from collections import Counter
    c = Counter(p["code"] for p in problems)
    names = {"ilegible": "datos ilegibles", "sin_id": "sin identificador", "duplicado": "copias sin identidad",
             "huerfano": "carpinterías sin muro", "hueco": "huecos que no caben o se solapan",
             "datos": "datos no válidos"}
    return ", ".join(f"{n} {names.get(k, k)}" for k, n in c.items())


def highlight(ctx, handles):
    """Select (and frame) the entities in IngeCAD.  IngeCAD 0.8 offers it
    (``select_entities``, ``zoom_to_window``); on an older one, the same
    through its selection set; without a window, nothing."""
    from .compat import document_of

    services = getattr(ctx, "services", None)
    if services is None:
        # Las órdenes reciben PluginContext; solo las herramientas llevan services.
        services = getattr(getattr(ctx, "host", None), "tools", None)
    # Una orden recibe ctx.document; una herramienta (ToolContext) no lo tiene
    # y su documento está en services.window.document.
    document = document_of(ctx)
    if services is None or document is None:
        return False
    handles = [h for h in handles if h]
    try:
        db = document.doc.entitydb
        ents = [e for e in (db.get(h) for h in handles) if e is not None and e.is_alive]
        if hasattr(services, "select_entities"):
            services.select_entities(ents)
        elif hasattr(services, "selection"):
            services.selection = set(handles)
            for attr in ("_highlight_cache", "_grips_cache"):
                if hasattr(services, attr):
                    setattr(services, attr, None)
            changed = getattr(services, "changed", None)
            if changed is not None and hasattr(changed, "emit"):
                changed.emit()
        if ents:
            from ezdxf import bbox
            box = bbox.extents(ents, fast=True)
            if box.has_data:
                pad = max(box.size.x, box.size.y, 1.0) * 0.6
                rect = (box.extmin.x - pad, box.extmin.y - pad, box.extmax.x + pad, box.extmax.y + pad)
                window = getattr(services, "window", None)
                if hasattr(services, "zoom_to_window"):
                    services.zoom_to_window(rect)
                elif window is not None and hasattr(window, "viewport"):
                    window.viewport.view.zoom_extents(*rect)
                    window.viewport.update()
        return True
    except ERRORES_ORDEN:
        return False
