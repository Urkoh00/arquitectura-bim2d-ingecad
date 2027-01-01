# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: El contrato .arqbim: read_model lee muros, pilares y huecos del dibujo; build compone
#   elementos, sólidos 3D, cantidades, Psets, niveles y relaciones para IngeTrazo.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""IngeCAD -> IngeTrazo exchange contract ``arqbim`` v1 (JSON, metres).

The plugin computes the FINAL constructive geometry once (geom.junctions +
geom.solids) and writes it with its semantics. IngeTrazo only builds meshes
from the faces it is given (``arquitectura_ingetrazo/arquitectura_bim.py``): no
geometry is recomputed on the other side, so plan, 3D and IFC come from the
same polygons.

Which geometry is authoritative: the CAD entity the user sees. A wall axis
is its open two-vertex LWPOLYLINE, a column its closed LWPOLYLINE; the
XDATA copies (a/b, center) are compared and any divergence is reported, so
a MOVE/ROTATE/MIRROR done with generic CAD commands is never exported
silently with stale data.
"""
from __future__ import annotations
from .indice_orden import entidades, con_indice

import json
import math
import uuid

from .architectural import ilegible, metadata, nombre_ilegible
from .geom import junctions as J
from .geom import polygon as P
from .geom import solids as S
from .geom.soldadura import TOLERANCIA
from . import openings as OP

FORMAT = "arqbim"
VERSION = 1
_GUID_CHARS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz_$"

PSET = {"IfcBeam": "Pset_BeamCommon", "IfcMember": "Pset_MemberCommon",
        "IfcRoof": "Pset_RoofCommon", "IfcWall": "Pset_WallCommon", "IfcColumn": "Pset_ColumnCommon", "IfcSpace": "Pset_SpaceCommon",
        "IfcRailing": "Pset_RailingCommon",
        "IfcCovering": "Pset_CoveringCommon", "IfcDoor": "Pset_DoorCommon",
        "IfcWindow": "Pset_WindowCommon", "IfcBuildingElementProxy":"Pset_BuildingElementProxyCommon",
        "IfcShadingDevice": "Pset_ShadingDeviceCommon",
        # Red de pluviales de cubierta (v1.49.53): canalones, bajantes y cazoletas.
        "IfcPipeSegment": "Pset_PipeSegmentTypeCommon", "IfcWasteTerminal": "Pset_WasteTerminalTypeCommon"}


def ifc_guid(hex_id):
    """Stable IFC GlobalId (22 chars) from the element's persistent UUID:
    the same wall keeps the same GlobalId in every export."""
    try:
        n = uuid.UUID(hex=str(hex_id)).int
    except ValueError:
        n = uuid.uuid5(uuid.NAMESPACE_OID, str(hex_id)).int
    return "".join(_GUID_CHARS[(n >> (6 * i)) & 63] for i in range(21, -1, -1))


def _pts(entity):
    return [tuple(map(float, p)) for p in entity.get_points("xy")]


def read_model(drawing, tol=1e-5, strict=True, skip=(), *, avisos_recubrimiento=None):
    """Tagged walls/columns/openings of the drawing, CAD geometry first.

    Returns (walls, columns, openings, issues). Raises on duplicated IDs:
    exporting two objects with one identity would corrupt the IFC. With
    ``strict=False`` (plan regeneration) a duplicate is kept under a
    provisional key and reported, so the drawing can still be displayed.
    avisos_recubrimiento recoge opcionalmente solo esos avisos para filtrarlos
    al mostrarlos; issues y los resultados geométricos se conservan completos.
    """
    msp = entidades(drawing)
    from . import frame as FR
    walls, columns, openings, issues, seen = [], [], [], [], {}
    from . import levels as LV

    catalogo_valido = True
    try:
        catalogo = LV.load(drawing)
    except LV.CatalogoNivelesInvalido as error:
        if strict:
            raise
        # Solo el diagnóstico puede leer las últimas alturas guardadas.
        catalogo_valido = False
        catalogo = LV.default_catalog(drawing)
        issues.append(str(error))
    for e in msp:
        if skip and e.dxf.handle in skip:
            continue
        m = metadata(e) or {}
        if not m and not strict and ilegible(e):
            issues.append(f"Datos BIM dañados en el {nombre_ilegible(e)}: "
                          "se conserva su dibujo y no interviene en el modelo (ARQVALIDAR)")
        kind = m.get("kind")
        if kind not in ("wall", "column", "opening"):
            continue
        # an IngeCAD MOVE/ROTATE/SCALE/MIRROR not yet regenerated: read as
        # it will be (frame.py); the drawing is not touched
        m = FR.reconcile(e, m, issues)
        ident = m.get("id")
        if not ident:
            issues.append(f"{kind} sin identificador (entidad {e.dxf.handle})")
            continue
        if ident in seen and not strict:
            issues.append(f"Identificador BIM duplicado {ident} (entidad {e.dxf.handle}): "
                          "copia sin reidentificar")
            ident = f"{ident}#{e.dxf.handle}"
        elif ident in seen:
            raise ValueError(f"Identificador BIM duplicado {ident} (entidades {seen[ident]} y "
                             f"{e.dxf.handle}); probablemente una COPIA: ejecute UNIONESARQ, que le asigna identidad nueva")
        seen[ident] = e.dxf.handle
        m = dict(m)
        if kind == "wall":
            from .wall_constraints import resolve
            if catalogo_valido:
                m = resolve(m, catalogo, drawing)
            if e.dxftype() == "LWPOLYLINE" and not e.closed and len(e) == 2:
                a, b = _pts(e)
                if math.dist(a, m["a"]) > tol or math.dist(b, m["b"]) > tol:
                    issues.append(f"Muro {ident}: el eje CAD no coincide con XDATA; se exporta el eje CAD")
                m["a"], m["b"] = list(a), list(b)
                # the curvature too comes from the drawing (ARQ-AUD-0004)
                bulge = float(e.get_points("xyb")[0][2])
                if abs(bulge) > 1e-9:
                    m["bulge"] = bulge
                else:
                    m.pop("bulge", None)
            walls.append((ident, m))
        elif kind == "column":
            if catalogo_valido and m.get('height_constraint') == 'level':
                from .wall_constraints import resolve
                m = resolve(m, catalogo, drawing)
            if e.dxftype() != "LWPOLYLINE":
                continue
            m["polygon"] = _pts(e)
            columns.append((ident, m))
        else:
            openings.append(m)
    if columns:
        from .recubrimientos_pilar import resolver_modelo
        from .materiales_constructivos import catalogo
        from .parameters_arq import general_options
        clases = general_options(drawing).get('materiales_constructivos', {})
        columns, avisos = resolver_modelo(walls, columns, catalogo(clases), read_spaces(drawing, skip))
        issues.extend(avisos)
        if avisos_recubrimiento is not None:
            # La presentación necesita distinguirlos de los avisos de sincronización CAD.
            avisos_recubrimiento.extend(avisos)
    return walls, columns, openings, issues


def read_spaces(drawing, skip=()):
    """[(id, metadata, entity)] of the drawing's spaces (rooms)."""
    out = []
    for e in entidades(drawing):
        if skip and e.dxf.handle in skip:
            continue
        from .frame import reconcile
        m = reconcile(e, metadata(e) or {})
        if m.get("kind") == "space" and m.get("id") and m.get("seed"):
            out.append((m["id"], dict(m), e))
    return out


def _recubrimientos_pilar(identificador, datos, resultado, nivel):
    """Cada material conserva identidad y cantidades propias, también entre plantas."""
    from .recubrimientos_pilar import capas_geometricas
    from .sections import column_geometry
    from .geom.spaces import network_at

    capas = capas_geometricas(datos, resultado)
    nucleo = column_geometry(datos['center'], {**datos, 'cover': 0,
                             'insulation_resolved_thickness': 0})['sections']
    piezas_nucleo = [pieza for seccion in nucleo for pieza in P.convex_parts(seccion)]
    elementos = []
    referencia = J.Wall('recubrimiento', (0, 0), (1, 0), 0.1)
    for papel, franjas in capas.items():
        por_material = {}
        for franja in franjas:
            por_material.setdefault(franja['material'], []).append(franja)
        for material, tramos in por_material.items():
            bandas = [(tramo['base'], tramo['base'] + tramo['height'], {'pieces': tramo['pieces']})
                      for tramo in tramos]
            caras, volumen = S.layered_wall_solid(bandas, referencia, float(datos.get('base', 0)))
            if volumen <= 1e-12:
                continue
            es_aislamiento = papel == 'INSULATION'
            sufijo = '-ais-' + uuid.uuid5(uuid.NAMESPACE_OID, material).hex[:12] if es_aislamiento else '-rec'
            nombre = 'Aislamiento de pilar' if es_aislamiento else 'Partición de recubrimiento'
            base = min(tramo['base'] for tramo in tramos)
            cima = max(tramo['base'] + tramo['height'] for tramo in tramos)
            registro = {'name': nombre, 'type_name': datos.get('cover_type') or nombre,
                        'material': material, 'base': base, 'height': cima - base}
            if not es_aislamiento and not float(datos.get('cover') or 0):
                registro['type_name'] = 'Interior del cajeado del perfil'
            area_planta = max(math.fsum(P.area(pieza) for pieza in tramo['pieces']) for tramo in tramos)
            elemento = _element(identificador + sufijo, 'IfcCovering', registro, caras, volumen, area_planta, nivel)
            elemento['enums'] = {'PredefinedType': papel}
            elemento['host'] = identificador
            elemento['params'].update(host=identificador, franjas=[
                {clave: tramo[clave] for clave in ('base', 'height', 'thickness', 'material')}
                for tramo in tramos])
            elemento['psets']['ARQ_Recubrimiento'] = {'Pilar': identificador, 'Papel': papel,
                                                      'AreaEnPlanta': area_planta}
            superficie = 0.0
            proyeccion = []
            for tramo in tramos:
                cota = tramo['base'] + tramo['height'] / 2
                parcial = network_at(resultado, cota)
                if es_aislamiento:
                    exteriores = P.merge(piezas_nucleo + tramo['pieces'])
                else:
                    exteriores = [(parcial.columns[identificador], [])]
                superficie += math.fsum(_exposed_length(contorno, parcial, propias=tramo['pieces'])
                                        for contorno, _huecos in exteriores) * tramo['height']
                # Las piezas de un tramo ya son disjuntas: solo se restan las de tramos anteriores.
                previas = [(anterior, P.bbox([anterior])) for anterior in proyeccion]
                for pieza in tramo['pieces']:
                    nuevas = [pieza]
                    for anterior, caja in previas:
                        if P.boxes_apart(P.bbox(nuevas), caja):
                            continue
                        nuevas = [parte for fragmento in nuevas for parte in P.convex_difference(fragmento, anterior)
                                  if P.area(parte) > TOLERANCIA * sum(math.dist(u, v) for u, v in zip(parte, parte[1:] + parte[:1]))]
                        if not nuevas:
                            break
                    proyeccion.extend(nuevas)
            elemento['footprint'] = [[[list(punto) for punto in exterior],
                                      [[list(punto) for punto in hueco] for hueco in huecos]]
                                     for exterior, huecos in P.merge(proyeccion)]
            elemento['quantities'] = {'GrossArea': superficie, 'NetArea': superficie,
                                      'GrossVolume': volumen, 'NetVolume': volumen}
            espesores = [tramo['thickness'] for tramo in tramos]
            if not es_aislamiento and max(espesores) <= 1e-9:
                # El relleno del cajeado metálico conserva su sección en planta;
                # con espesor cero no representa una superficie de revestimiento.
                elemento['quantities'].update(GrossArea=area_planta, NetArea=area_planta)
            if max(espesores) - min(espesores) <= 1e-9:
                elemento['quantities']['Width'] = espesores[0]
                elemento['psets']['ARQ_Recubrimiento']['Espesor'] = espesores[0]
            elementos.append(elemento)
    return elementos


def _exposed_length(outline, result, *, propias=None):
    """Length of the edges of a column's outline that are in the open: an
    edge is against a wall when the point just outside its middle is in that
    wall's footprint."""
    from .geom import polygon as P
    loop = P.dedupe(P.ccw([tuple(map(float, q[:2])) for q in outline]))
    pieces = [pc for geo in result.walls.values() for pc in geo.get("pieces", ())]
    paso = 4 * TOLERANCIA
    total = 0.0
    for i, a in enumerate(loop):
        b = loop[(i + 1) % len(loop)]
        length = math.dist(a, b)
        if length < 1e-9:
            continue
        # ccw: the outside is on the right of a -> b
        n = ((b[1] - a[1]) / length, -(b[0] - a[0]) / length)
        medio = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        if propias is not None:
            interior = (medio[0] - n[0] * paso, medio[1] - n[1] * paso)
            if not any(P.point_in_polygon(interior, pieza) for pieza in propias):
                # El núcleo puede quedar desnudo hacia fuera: esa cara no es partición.
                continue
        probe = (medio[0] + n[0] * paso, medio[1] + n[1] * paso)
        if not any(P.point_in_polygon(probe, pc) for pc in pieces):
            total += length
    return total


@con_indice
def build(drawing, project="Proyecto", generator="Arquitectura IngeCAD", problems=None,
          source_insunits=None, cuerpos=None):
    """The contract of the drawing.  ``problems`` (from ``integrity.audit``,
    computed here when not given) are not fatal: the elements they concern
    are left out and the problems are listed in ``issues`` and ``problems``.
    The operator has already seen them in EXPORTARBIM's dialog.

    ``cuerpos`` recoge, si se pasa un diccionario, el muro sin huecos de cada
    muro: ``[(cota inferior, cota superior, piezas en planta)]`` o, bajo una
    cubierta, ``{"faces": caras}``. Lo usa la exportación directa a IFC."""
    from . import integrity as IG
    if problems is None:
        problems = IG.audit(drawing)
    problemas_documento = IG.document_problems(problems)
    if problemas_documento:
        from .levels import CatalogoNivelesInvalido

        raise CatalogoNivelesInvalido(problemas_documento[0]['text'])
    skip = IG.omitted_handles(problems)
    walls, columns, openings, issues = read_model(drawing, skip=skip)
    issues = [p["text"] for p in problems] + issues
    specs = J.walls_from_records(walls)
    from .geom.bands import solve_records
    from . import particiones_virtuales as VP
    partitions = VP.read(drawing)
    result = solve_records(walls, columns, partitions)   # by height bands (0002)
    issues += result.warnings
    from .capas_envolvente import lados_del_modelo, lados_para_capas
    recintos_modelo = read_spaces(drawing, skip=skip)
    # IsExternal sigue la cara expuesta; las capas, además, los recintos contiguos.
    external = set(lados_del_modelo(result, recintos_modelo))
    lados_exteriores = lados_para_capas(result, recintos_modelo, walls)
    by_wall = {}
    for o in openings:
        by_wall.setdefault(o.get("wall_id"), []).append(o)
    levels = {}
    elements = []
    albardillas = []
    for spec, (ident, m) in zip(specs, walls):
        level = m.get("level") or "Planta baja"
        levels.setdefault(level, float(m.get("base", 0.0)))
        ops = sorted(by_wall.get(ident, []), key=lambda o: float(o["offset"]))
        geo = result.walls[ident]
        from .wall_categories import category
        cat=category(m,ident in external)
        if cat=='defensa':
            # barandilla, balaustrada o antepecho (defensas.py): misma huella
            # que en planta; la barandilla con pasamanos y montantes
            from . import defensas as DF
            cls,predefined=DF.ifc(m)
            voids=DF.void_ratio(m)
            if DF.built(m) and not spec.curved:
                faces, volume = DF.railing_solid(geo, spec, float(m.get("base", 0.0)), float(m["height"]), voids,
                                                 DF.defense_type(m))
            else:
                faces, volume = S.layered_wall_solid(geo["bands"], spec, float(m.get("base", 0.0)), ())
            el = _element(ident, cls, m, faces, volume, geo["area"], level)
            el['enums']={'PredefinedType':predefined}
            if DF.object_type(m):
                el.setdefault('attributes', {})['ObjectType'] = DF.object_type(m)
        else:
            volumen_bruto_cubierta = None
            if m.get('height_constraint') == 'roof':
                from .cubiertas_cad import encontrar, nivel
                from .cubiertas_muros import solido_muro
                from .levels import load
                catalogo = load(drawing)
                cubierta = encontrar(drawing, m['roof_id'], catalogo)
                elevacion = nivel(cubierta, catalogo)['elevation']
                faces, volume = solido_muro(geo['bands'], spec, m, cubierta, elevacion, ops)
                caras_brutas, volumen_bruto_cubierta = solido_muro(
                    geo['bands'], spec, m, cubierta, elevacion)
                if cuerpos is not None:
                    cuerpos[ident] = {"faces": caras_brutas}
            else:
                if cuerpos is not None:
                    cuerpos[ident] = [(lo, hi, franja["pieces"]) for lo, hi, franja in geo["bands"]]
                faces, volume = S.layered_wall_solid(geo["bands"], spec, float(m.get("base", 0.0)), ops)
            el = _element(ident, "IfcWall", m, faces, volume, geo["area"], level)
            # tipo IFC según la categoría (wall_categories.IFC_TYPES)
            from .wall_categories import ifc_type
            predefined, object_type = ifc_type(cat)
            el['enums'] = {'PredefinedType': predefined}
            if object_type:
                el.setdefault('attributes', {})['ObjectType'] = object_type
        el['params'].update(wall_category=cat,wall_role=m.get('wall_role',''))
        el['psets']['ARQ_IngeCAD'].update(Categoria=cat,Medianera=cat=='medianera',ContactoTerreno=cat=='sotano')
        # envelope: a face on the outer boundary of the building (calculated)
        el["psets"].setdefault("Pset_WallCommon", {})["IsExternal"] = cat in ("fachada","medianera","sotano")
        el["psets"]["ARQ_IngeCAD"]["IsExternalSource"] = "categoría" if m.get("wall_category") else "deducido"
        el["is_external"] = cat in ("fachada","medianera","sotano")
        if cat=='defensa':
            # exterior si está en el contorno del edificio (terraza, balcón)
            el["is_external"] = ident in external
            el["psets"].pop("Pset_WallCommon", None)
            el["psets"].update(DF.psets(m, el["is_external"]))
            el["params"].update(defense_type=DF.defense_type(m), void_ratio=voids)
            if DF.coping(m) != "ninguna":
                albardillas.append((ident, m, spec, geo, level))
        el["footprint"] = [[list(map(list, o)), [list(map(list, h)) for h in hs]]
                           for o, hs in geo["loops"]]
        el["params"].update({k: m[k] for k in (
            "height_constraint", "level_id", "base_offset", "top_level_id", "top_offset",
            "roof_id", "top_reference", "top_slab_id") if k in m})
        el["params"].update(a=list(spec.a), b=list(spec.b), thickness=spec.thickness,
                            reference=spec.reference)
        if spec.curved:
            el["params"].update(bulge=spec.bulge, center=list(spec.c), radius=spec.r)
        wall_type_data(el, m, spec.thickness, issues, lados=lados_exteriores)
        el["quantities"] = {"Length": spec.length, "Height": float(m["height"]),
                            "Width": spec.thickness, "GrossFootprintArea": geo["area"],
                            "GrossVolume": math.fsum(g["area"] * (hi - lo) for lo, hi, g in geo["bands"]),
                            "NetVolume": volume}
        if m.get('height_constraint') == 'roof':
            el['quantities']['GrossVolume'] = volumen_bruto_cubierta
        # superficie de paramento (Qto_WallBaseQuantities): volumen / espesor,
        # exacta para muros rectos y curvos de espesor constante; la neta
        # descuenta los huecos pasantes (y la parte proporcional de un nicho).
        # IngeTrazo no puede medirla bien en un muro curvo ni con una puerta
        # que llega al suelo (la toma de la cara mayor de la malla).
        if spec.thickness > 0:
            q = el["quantities"]
            q["GrossSideArea"] = q["GrossVolume"] / spec.thickness
            q["NetSideArea"] = min(volume / spec.thickness, q["GrossSideArea"])
        el["openings"] = []
        fillings = []
        for o in ops:
            o = OP.normalise(o)
            from .level_layers import opening_level
            opening_storey=opening_level(drawing,o,m)['name']
            choque = OP.PT.ocupa_vecinos(spec, o, ops) or OP.SF.ocupa_vecinos(spec, o, ops)
            if choque:
                issues.append(f"Muro {m.get('name') or ident}: {choque}")
            if o.get('cabinet'):
                from .cabinets import niche_warning
                aviso=niche_warning(m,o.get('cabinet_mode','nicho'))
                if aviso:issues.append(f"Muro {m.get('name') or ident}: {aviso}")
            if o.get('cabinet_mode')=='adosado':
                from . import cabinets as C
                front=_filling(o,spec,m,opening_storey,None,ident)
                front.pop('fills',None)
                front['params'].update(cabinet_mode='adosado',body_id=o['id']+'-cuerpo')
                fillings.extend([C.body_element(spec,o,m,opening_storey),front])
                continue
            if o.get('cabinet_mode') == 'tabique':
                from .cabinets import body_element
                fillings.append(body_element(spec, o, m, opening_storey))
            if spec.curved:          # the radial jambs and curved faces of the hole
                box = S.prism_solid(OP.cut_polygon(spec, o, 0.0),
                                    float(m.get("base", 0.0)) + float(o["sill"]), float(o["height"]))[0]
            else:
                cut_lo,cut_hi=OP.cut_band(spec,o)
                if not o.get('cabinet'):cut_lo-=.01;cut_hi+=.01
                box = S.opening_box(spec.a, spec.u, spec.n, cut_lo, cut_hi,
                                    o, float(m.get("base", 0.0)))
            filled = o["type"] in ("door", "window")
            # the void is derived from the door/window: the door keeps the
            # record's identity, its hole gets a stable one of its own
            void_id = o["id"] + "-hueco" if filled else o["id"]
            if cuerpos is not None and spec.curved:
                # Las caras del hueco no deben coincidir con las del muro: un
                # programa que reste uno de otro no sabría qué lado quitar.
                cuerpos[void_id] = S.prism_solid(OP.cut_polygon(spec, o, 0.01), float(m.get("base", 0.0)) + float(o["sill"]),
                                                 float(o["height"]))[0]
            el["openings"].append({"id": void_id, "guid": ifc_guid(void_id),
                                   "name": ("Hueco de " + (o.get("name") or OP.NAMES[o["type"]]))
                                   if filled else (o.get("name") or "Hueco"),
                                   "kind": o["type"],
                                   "params": {k: o[k] for k in ("offset", "width", "sill", "height", "niche_depth")if k in o},
                                   "faces": _faces_json(box)})
            if filled:
                if o.get('curve_mode')=='curva' and not any('IFC: dimensiones curvas' in note for note in issues):
                    issues.append('IFC: dimensiones curvas y relaciones de huecos no fiables en el ensayo del exportador oficial; las medidas de origen permanecen en el contrato.')
                fillings.append(_filling(o, spec, {**m, "_external": el["is_external"]}, opening_storey,
                                         ifc_guid(void_id), ident))
                proteccion = _proteccion(o, spec, m, opening_storey, bool(el["is_external"]))
                if proteccion is not None:
                    fillings.append(proteccion)
                fillings.extend(_sombras_fijas(o, spec, m, opening_storey, bool(el["is_external"])))
                if OP.DB.tiene(o):
                    try:
                        OP.DB.comprobar_sitio(spec, o)
                    except ValueError as error:
                        issues.append(f"Muro {m.get('name') or ident}: {error}")
                    else:
                        fillings.append(_filling(OP.DB.segunda(o), spec, {**m, "_external": el["is_external"]},
                                                 opening_storey, ifc_guid(void_id), ident))
        elements.append(el)
        elements.extend(fillings)
    for ident, m, spec, geo, level in albardillas:
        elements.append(_albardilla(ident, m, spec, geo, level))
    for ident, m in columns:
        level = m.get("level") or "Planta baja"
        base, height = float(m.get("base", 0.0)), float(m["height"])
        levels.setdefault(level, base)
        footprint = [tuple(p) for p in m["polygon"]]
        try:
            from .sections import column_geometry
            sections = column_geometry(m["center"], m)["sections"]
        except (ValueError, KeyError, TypeError) as exc:  # registros antiguos: el polígono es la sección
            issues.append(f"Pilar {m.get('name') or ident[:8]}: perfil ilegible ({exc}); se exporta su contorno")
            sections = [footprint]
        from .geom import polygon as P
        sec_pieces = [pc for sec in sections for pc in P.convex_parts(sec)]
        faces, volume = S.wall_solid(sec_pieces, (0.0, 0.0), (1.0, 0.0), base, height, ())
        sec_area = sum(P.area(pc) for pc in sec_pieces)
        el = _element(ident, "IfcColumn", m, faces, volume, sec_area, level)
        if m.get("grid_link"):
            from .grids import current_link
            el["params"]["grid_link"]=current_link(drawing,m)
            el["psets"].setdefault("Pset_ColumnCommon",{})["Reference"]=el['params']['grid_link']['mark']
            # The official writer keeps Name but not source psets. Preserve
            # the CAD name and explicitly enrich only the export.
            el['params']['source_name']=el['name']
            el['name']+=' ['+el['params']['grid_link']['mark']+']'
        el["params"].update({k: m[k] for k in (
            "height_constraint", "level_id", "base_offset", "top_level_id", "top_offset",
            "top_reference", "top_slab_id") if k in m})
        el["params"].update({k: m.get(k) for k in ("shape", "width", "depth", "radius",
                                                   "rotation", "center", "profile", "cover")})
        el["footprint"] = [[[list(p) for p in result.columns[ident]], []]]
        el["quantities"] = {"Length": height, "CrossSectionArea": sec_area,
                            "GrossVolume": volume, "NetVolume": volume}
        if m.get("shape") == "steel":
            from . import profiles as PR
            prof = PR.parse(m.get("profile", ""))
            el["psets"]["ARQ_Perfil"] = {"Perfil": PR.designation(prof),
                                         "AreaNominal_cm2": PR.nominal_area(prof) * 1e4,
                                         "Masa_kg_m": PR.mass_per_metre(prof)}
            el["quantities"]["NetWeight"] = PR.mass_per_metre(prof) * height
        elements.append(el)
        elements.extend(_recubrimientos_pilar(ident, m, result, level))
    from . import superficies as SU
    res_u = SU.useful_result(specs, columns, records=walls, partitions=partitions)
    from .parameters_arq import general_options
    by_use = general_options(drawing)["usar_usos"]
    from . import space_envelope as SE
    limits = SE.boundaries(drawing, skip)
    from . import cabinets as C
    cabinet_items=C.placed(drawing,skip)
    from .huecos_planta import leer as leer_huecos
    huecos = leer_huecos(drawing)
    for ident, m, ent in read_spaces(drawing, skip=skip):
        level = m.get("level") or "Planta baja"
        levels.setdefault(level, float(m.get("base", 0.0)))
        room, why = SE.outline(m, result, ent)
        name = m.get("name") or "Recinto"
        if room is None:
            issues.append(f"Recinto {name}: " + ("su punto interior queda dentro de un muro o pilar"
                          if why == "muro" else "no está cerrado") + "; no se exporta")
            continue
        envelope = SE.resolve(m, room, limits)
        from . import cabinets as C
        # Criterio de los programas de cálculo para el IfcSpace (19-11-2026): el armario es
        # mobiliario y no limita el espacio. El sólido y las cantidades IFC
        # llegan a las caras de los muros; el generador del modelo analítico
        # exige caras coplanarias con muros y forjados, y un recorte contra el
        # armario las haría ininterpretables. La planta de los armarios solo
        # afecta a la superficie útil, según el criterio del proyecto.
        obstacles=C.obstacles(drawing,SE.effective(m,envelope),room,cabinet_items)
        m = SE.effective(m, envelope)
        base, height = m["base"], m["height"]
        faces, volume = envelope["faces"], envelope["volume"]
        from .recintos_modelo import crear_elemento

        room_u = SE.outline(m, res_u, ent)[0] if res_u is not None else None
        criterio_armarios = general_options(drawing).get('armarios_superficie_util', 'computan')
        el = crear_elemento(ident, m, room, envelope, room_u, obstacles,
                            criterio_armarios, _usos(drawing), by_use, issues, huecos)
        for furniture in elements:
            cid=furniture.get('params',{}).get('cabinet_id') or (furniture.get('id') if furniture.get('params',{}).get('cabinet_mode')=='adosado' else None)
            if cid and any(o[3]==cid for o in obstacles):
                furniture['params'].setdefault('space_ids',[]).append(ident)
                furniture['psets'].setdefault('ARQ_Armario',{})['Recintos']=', '.join(furniture['params']['space_ids'])
        elements.append(el)
        if envelope["ceiling_cells"]:
            elements.append(_ceiling(ident, m, room, base + height, level, envelope["ceiling_cells"]))
    from .slabs import elements as slab_elements
    elements.extend(slab_elements(drawing,skip))
    from .obstaculos import elements as obstaculos
    elements.extend(obstaculos(drawing, skip))
    from .cubiertas_cad import avisos_pluviales, elementos as elementos_cubierta
    elements.extend(elementos_cubierta(drawing, skip, cuerpos))
    issues.extend(texto for _entidad, texto in avisos_pluviales(drawing, skip))
    from .cubiertas_huecos_cad import avisos_dibujo as avisos_tejado
    issues.extend(texto for _entidad, texto in avisos_tejado(drawing, skip))
    from .muebles_modelo import elementos as elementos_mobiliario
    elements.extend(elementos_mobiliario(drawing, skip))
    from .escaleras import elementos as elementos_escalera
    elements.extend(elementos_escalera(drawing, skip))
    from .rampas import elementos as elementos_rampa
    elements.extend(elementos_rampa(drawing, skip))
    from .ascensores import elementos as elementos_ascensor
    elements.extend(elementos_ascensor(drawing, skip))
    from .bajantes import elementos as elementos_bajante
    elements.extend(elementos_bajante(drawing, skip))
    from . import levels as LV
    catalog=None
    if LV.KEY in drawing.rootdict or any(el['ifc_class'] in ('IfcSlab', 'IfcRoof') for el in elements):
        try:catalog=LV.load(drawing)
        except (ValueError,TypeError,KeyError) as exc:
            if any(el['ifc_class'] in ('IfcSlab', 'IfcRoof') for el in elements):
                # Sin catálogo el contrato baja a v1/v2 y la extensión lo rechaza («contrato v3»).
                raise ValueError('Catálogo de niveles inválido con forjados o cubiertas: '
                                 'repárelo con NIVELES antes de exportar ('+str(exc)+')') from exc
            issues.append('Catálogo de niveles inválido: consulte el diagnóstico')
    # fases de reforma (fases.py): ``status`` en lo que tiene fase
    from .fases import aplicar_al_contrato
    aplicar_al_contrato({m["id"]: m for e in entidades(drawing)
                         if isinstance((m := metadata(e)), dict) and m.get("id")}, elements)
    # resistencia al fuego (fuego.py): ``FireRating`` del Pset común
    from .fuego import aplicar_al_contrato as aplicar_fuego
    from .parameters_arq import load_defaults
    try:
        tipologias = load_defaults(drawing)
    except ValueError as exc:
        tipologias = {}
        issues.append(f"Parámetros del dibujo no válidos ({exc}): resistencia al fuego solo de los elementos")
    aplicar_fuego({m["id"]: m for e in entidades(drawing)
                   if isinstance((m := metadata(e)), dict) and m.get("id")}, elements, tipologias)
    # clase del vidrio y del suelo (seguridad_sua.py), en los grupos propios del plugin
    from .seguridad_sua import aplicar_al_contrato as aplicar_sua
    aplicar_sua({m["id"]: m for e in entidades(drawing)
                 if isinstance((m := metadata(e)), dict) and m.get("id")}, elements, tipologias)
    # last guard: one identity, one GlobalId, also for the derived objects
    # (holes, false ceilings); a repeat is never written to the contract
    ids, kept = set(), []
    for el in elements:
        keys = [el["guid"]] + [o.get("guid") for o in el.get("openings", []) if o.get("guid")]
        if el["id"] in ids or any(k in ids for k in keys):
            issues.append(f"{el['ifc_class']} {el.get('name') or el['id']}: identidad repetida; se omite")
            continue
        ids.update([el["id"], *keys])
        kept.append(el)
    elements = kept
    from .grids import contract as grid_contract
    references=grid_contract(drawing)
    extended=bool(references['grids']) or any(el.get('params',{}).get('curve_mode')=='curva' for el in elements)
    if catalog:
        from .recintos_modelo import vincular_nivel

        byname={v['name']:v for v in catalog['levels']}
        for el in elements:
            vincular_nivel(el, byname)
        level_rows=[{**v,'guid':ifc_guid(v['id'])}for v in catalog['levels']]
        from .plantas_referencia import por_nivel
        plantas, avisos_plantas = por_nivel(drawing, catalog)
        for planta in plantas:      # identidad estable por nivel, para reimportar sin duplicar
            planta.update(id="planta-" + planta["level_id"], guid=ifc_guid("planta-" + planta["level_id"]))
        issues += avisos_plantas
    else:
        level_rows=[{'name':n,'elevation':z}for n,z in sorted(levels.items(),key=lambda kv:kv[1])]
        plantas=[]
    return {
        # Una copia escalada desde mm no es el origen editable (otra huella): sin edición de vuelta.
        "roundtrip": None if source_insunits else __import__(__package__+".roundtrip",fromlist=["export_snapshot"]).export_snapshot(drawing),
        "reference_grids": references,
        "format": FORMAT, "version": 3 if catalog else 2 if extended else VERSION, "units": "m",
        # Procedencia de las unidades: si el dibujo estaba en milímetros y se
        # exportó una copia escalada, se recuerda el $INSUNITS de origen.
        **({"source_insunits": int(source_insunits)} if source_insunits else {}),
        "generator": generator,
        # north_deg: norte del proyecto (PARAMETROSARQ > General), grados en
        # sentido horario desde +Y; la extensión lo pasa a la escena de IngeTrazo
        "project": {"name": project, **_usos(drawing), "north_deg": _north(drawing),
                    'materiales_constructivos': general_options(drawing).get('materiales_constructivos', {})},
        "levels": level_rows,
        **({'active_level_id':catalog['active']}if catalog else{}),
        "elements": elements,
        # particiones virtuales: límites de recinto sin geometría (IfcVirtualElement
        # cuando IngeTrazo lo admita; véase particiones_virtuales.py)
        # plantas 2D por nivel, de referencia en IngeTrazo (v1.49.55); no van al IFC
        **({"plan_references": plantas} if plantas else {}),
        "virtual_partitions": [{"id": p["id"], "guid": ifc_guid(p["id"]), "ifc_class": "IfcVirtualElement",
                                "level": p["level"], "base": p["base"], "height": p["height"],
                                "points": [list(q) for q in p["points"]]} for p in partitions],
        "joins": {"nodes": [{"walls": n["walls"], "point": list(n["point"])} for n in result.nodes],
                  "tees": result.tees,
                  "clips": [{"loser": c["loser"], "winner": c["winner"], "area": c["area"]}
                            for c in result.clips]},
        "issues": issues,
    }


def wall_type_data(el, record, thickness, issues=None, *, lados=None):
    """Shared semantic data for source export and extension type previews."""
    issues=issues if issues is not None else []
    layers=record.get('layers') or []
    el['material']=record.get('material') or ''
    el['type_name']=record.get('type_name') or ''
    if _sin_nombre(record,'Muro'):
        el['name']=nombre_muro({**record,'thickness':thickness},record.get('wall_category') or el['params'].get('wall_category'))
    common=el['psets'].setdefault('Pset_WallCommon',{})
    arq=el['psets'].setdefault('ARQ_IngeCAD',{})
    common.pop('Reference',None);common.pop('FireRating',None);arq.pop('Material',None)
    if el['material']:arq['Material']=el['material']
    if el['type_name']:common['Reference']=el['type_name']
    # La de la tipología la pone IngeCAD al exportar: aquí solo la propia.
    if record.get('resistencia_fuego'):common['FireRating']=record['resistencia_fuego']
    el.pop('material_layers',None);el['psets'].pop('ARQ_Capas',None)
    if layers:
        total=sum(float(t) for t,_ in layers)
        if abs(total-thickness)>5e-4:issues.append('Muro '+record['id']+': las capas no suman el espesor')
        if el.get('ifc_class','IfcWall')=='IfcWall':
            # IfcRailing/IfcCovering no admiten apilado de capas en el contrato (ONLY_FOR)
            el['material_layers']=[{'thickness':float(t),'material':mat}for t,mat in layers]
        el['psets']['ARQ_Capas']={f'Capa {i}':f'{float(t):.3f} m {mat}'.strip()for i,(t,mat)in enumerate(layers,1)}
    from .capas_envolvente import colocar, lado_exterior
    parametros = el['params']
    for campo in ('orden_capas', 'cara_exterior'):
        if campo in record:
            parametros[campo] = record[campo]
        else:
            parametros.pop(campo, None)
    if lados is None:
        lados = {record.get('id'): record.get('cara_exterior_resuelta')}
    parametros['cara_exterior_resuelta'] = lado_exterior(record, lados)
    parametros.pop('capas_colocadas', None)
    if layers:
        especificacion = None
        if 'a' in record and 'b' in record:
            especificacion = J.Wall(record['id'], record['a'], record['b'], thickness,
                                    record.get('reference', 'eje'), bulge=record.get('bulge', 0))
        if record.get('orden_capas') == 'exterior-interior' and especificacion is None:
            avisos = ['No se colocan capas sin una referencia geométrica de muro']
            colocadas = None
        else:
            colocadas, avisos = colocar(record, especificacion, lados)
        if colocadas is not None:
            parametros['capas_colocadas'] = colocadas
        for aviso in avisos:
            if aviso not in issues:
                issues.append(aviso)
    el['params'].pop('wall_type',None);arq.pop('TypeThickness',None)
    if el['type_name']:
        width=sum(float(t)for t,_ in layers)if layers else thickness
        el['params']['wall_type']={'name':el['type_name'],'width':width,'layers':[[float(t),str(mat)]for t,mat in layers]}
        arq['TypeThickness']=width


def caras_a_json(faces):
    """Caras a json; comparte la implementación usada por las órdenes."""
    return [{"outer": [list(v) for v in o], "holes": [[list(v) for v in h] for h in hs]}
            for o, hs in faces]

# Alias interno conservado para los módulos que aún usan este nombre.
_faces_json = caras_a_json


CEILING_THICKNESS = 0.015     # one plasterboard sheet


def _north(drawing):
    """Norte del proyecto en grados, normalizado a (-180, 180]."""
    from .parameters_arq import general_options
    value = float(general_options(drawing).get("norte", 0.0)) % 360.0
    return value - 360.0 if value > 180.0 else value


def _usos(drawing):
    """The building's three classifications (USOSARQ), never mixed."""
    try:
        from .parameters_arq import load_defaults
        u = load_defaults(drawing)["usos"]
    except (ValueError, KeyError, TypeError):
        import logging
        logging.getLogger(__name__).warning("USOSARQ ilegible: el proyecto se exporta sin usos", exc_info=True)
        return {}
    out = {"TipoDeEdificio": u["tipo_edificio_cee"], "UsoDBHE": u["uso_dbhe"], "UsoDBSI": u["uso_dbsi"]}
    if u["uso_dbhe"] == "otros usos":
        out.update(CargaInternaDBHE=u["carga_dbhe"], HorarioDBHE=u["horario_dbhe"] + " h")
    return out


def crear_techo(space_id, m, room, z, level, cells=None):
    """The false ceiling of a room as an IfcCovering .CEILING.: its outline,
    from the top of the room upwards, so the room's top face is coplanar
    with the ceiling's underside (what thermal analysis tools require)."""
    t = float(m.get("ceiling_thickness") or CEILING_THICKNESS)
    faces, volume = S.wall_solid(room["pieces"], (0.0, 0.0), (1.0, 0.0), z, t, ())
    if cells is not None:
        from .geom import polygon as P
        faces = S.boundary(cells)
        volume = sum(P.area(p)*(hi-lo) for p, (lo, hi) in cells)
        room = {**room, 'area': sum(P.area(p) for p, _ in cells)}
        z = min(lo for _, (lo, hi) in cells)
    cm = {"name": "Falso techo de " + (m.get("name") or "Recinto"), "height": t, "base": z,
          "type_name": m.get("ceiling_type") or "", "material": m.get("ceiling_material") or ""}
    el = _element(space_id + "-techo", "IfcCovering", cm, faces, volume, room["area"], level)
    el["enums"] = {"PredefinedType": "CEILING"}
    el["psets"]["ARQ_IngeCAD"].update({"Recinto": space_id, "Tipo": "falso techo"})
    for k in ("Thickness", "Reference"):
        el["psets"]["ARQ_IngeCAD"].pop(k, None)
    el["quantities"] = {"Width": t, "GrossArea": room["area"], "NetArea": room["area"]}
    el["footprint"] = []
    return el

# Alias interno conservado para los módulos que aún usan este nombre.
_ceiling = crear_techo


def _albardilla(ident, m, spec, geo, level):
    """La albardilla de un antepecho (defensas.coping): IfcCovering USERDEFINED
    «Albardilla» con la huella del antepecho, sobre su coronación."""
    from . import defensas as DF

    clase = DF.coping(m)
    cima = float(m.get("base", 0.0)) + float(m["height"])
    caras, volumen = DF.coping_solid(geo["loops"], spec, cima, clase, DF.overhang(m))
    canto = DF.COPING_THICKNESS[1]
    datos = {"name": f"Albardilla de {(m.get('name') or 'antepecho').lower()}", "height": canto, "base": cima,
             "type_name": DF.COPINGS[clase], "material": m.get("coping_material") or "Piedra artificial"}
    el = _element(ident + "-albardilla", "IfcCovering", datos, caras, volumen, geo["area"], level)
    el["enums"] = {"PredefinedType": "USERDEFINED"}
    el["attributes"] = {"ObjectType": "Albardilla"}
    el["host"] = ident
    el["psets"]["ARQ_IngeCAD"].update({"Antepecho": ident, "Tipo": DF.COPINGS[clase], "Vuelo": DF.overhang(m),
                                       "Vierte": {"plana": "", "izquierda": "izquierda",
                                                  "derecha": "derecha"}[clase]})
    for k in ("Thickness", "Reference"):
        el["psets"]["ARQ_IngeCAD"].pop(k, None)
    ancho = spec.thickness + 2 * DF.overhang(m)
    # superficie en planta: el volumen entre el canto (medio, si tiene caída)
    medio = canto if clase == "plana" else sum(DF.COPING_THICKNESS) / 2
    el["quantities"] = {"Length": spec.length, "Width": ancho, "GrossArea": volumen / medio,
                        "NetArea": volumen / medio}
    el["footprint"] = []
    return el


def _door_enums(o):
    if o["type"] == "door":
        if o["leaves"] == 2:
            op = "DOUBLE_DOOR_SLIDING" if o["operation"] == "SLIDING" else "DOUBLE_DOOR_SINGLE_SWING"
        else:
            # IFC: hinge side seen in the direction the door opens
            left = (o["hinge"] == 0) == (o["side"] > 0)
            op = (("SLIDING_TO_LEFT" if not left else "SLIDING_TO_RIGHT") if o["operation"] == "SLIDING"
                  else ("SINGLE_SWING_LEFT" if left else "SINGLE_SWING_RIGHT"))
        return {"PredefinedType": "DOOR", "OperationType": op}
    part = {1: "SINGLE_PANEL", 2: "DOUBLE_PANEL_VERTICAL", 3: "TRIPLE_PANEL_VERTICAL"}
    if OP.FJ.tiene(o):
        inicio, final, superior = OP.FJ.medidas(o)
        panos = o["leaves"] + bool(inicio) + bool(final)
        if superior:
            return {"PredefinedType": "WINDOW", "PartitioningType": "DOUBLE_PANEL_HORIZONTAL" if panos == 1 else "USERDEFINED"}
        return {"PredefinedType": "WINDOW", "PartitioningType": part.get(panos, "USERDEFINED")}
    return {"PredefinedType": "WINDOW", "PartitioningType": part.get(o["leaves"], "NOTDEFINED")}


def _solidos(pieces, spec, base):
    """(caras, piezas, volumen) de las piezas de una carpintería o de su protección."""
    faces, parts, volume = [], [], 0.0
    for piece in pieces:
        if 'faces' in piece:
            box,vol=piece['faces'],piece['volume']
        elif 'boxes' in piece:
            from .manillas import solido
            vol = math.fsum((b - a) * (q - p) * (hi - lo)
                            for a, b, p, q, lo, hi in piece['boxes'])
            box = solido(piece['boxes'], spec.point)
        elif "prism" in piece:
            outline, holes, p, q = piece["prism"]
            box = _wall_prism(spec, outline, holes, p, q)
            area = abs(P.area(outline)) - sum(abs(P.area(h)) for h in holes)
            vol = area * (q - p)
        else:
            a, b, p, q, lo, hi = piece["box"]
            fake = {"offset": a, "width": b - a, "sill": lo - base, "height": hi - lo}
            box = S.opening_box(spec.a, spec.u, spec.n, p, q, fake, base)
            vol = (b - a) * (q - p) * (hi - lo)
        faces.extend(box)
        parts.append({"name": piece["name"], "role": piece["role"], "material": piece["material"],
                      "faces": len(box), "volume": vol})
        volume += vol
    return faces, parts, volume


def repartir_piezas(el, parts):
    """Cada cara recuerda a qué pieza pertenece (``part``)."""
    start = 0
    for k, part in enumerate(parts):
        for face in el["faces"][start:start + part["faces"]]:
            face["part"] = k
        start += part.pop("faces")
    el["parts"] = parts

# Alias interno conservado para los módulos que aún usan este nombre.
_repartir_piezas = repartir_piezas


def _proteccion(o, spec, wall_meta, level, exterior):
    """``IfcShadingDevice`` de la contraventana o la persiana de una carpintería, o None."""
    from . import protecciones as PT

    if PT.tipo(o) == "ninguna":
        return None
    base = float(wall_meta.get("base", 0.0))
    o = OP.normalise(o)
    clase = o["proteccion"]
    faces, parts, volume = _solidos(PT.piezas(spec, o, base), OP.carpentry_spec(spec, o), base)
    s0, s1, _f0, _f1, z0, z1 = OP.filling_box(spec, o, base)
    xs, ys = ([v[eje] for outer, _holes in faces for v in outer] for eje in (0, 1))
    m = {"name": f"{PT.NOMBRES[clase]} de {nombre_carpinteria(o, s1 - s0, z1 - z0)}",
         "type_name": PT.descripcion(o), "material": o["proteccion_material"], "height": z1 - z0, "base": z0}
    el = _element(o["id"] + "-proteccion", "IfcShadingDevice", m, faces, volume,
                  (max(xs) - min(xs)) * (max(ys) - min(ys)), level)
    _repartir_piezas(el, parts)
    el["host"] = o["id"]
    el["enums"] = {"PredefinedType": "SHUTTER"}
    el["psets"]["Pset_ShadingDeviceCommon"].update(IsExternal=exterior)
    arq = el["psets"]["ARQ_IngeCAD"]
    for clave in ("Thickness", "Reference"):
        arq.pop(clave, None)
    arq.update({"Carpinteria": o["id"], "Proteccion": PT.NOMBRES[clase]})
    if clase == "persiana":
        arq.update(Cajon=PT.NOMBRES_CAJON[o["proteccion_cajon"]], Bajada=o["proteccion_cierre"])
    else:
        arq.update(Hojas=PT.hojas(o), Apertura=o["proteccion_apertura"], Cerrada=bool(o["proteccion_cierre"]))
    el["params"].update({clave: o[clave] for clave in PT.CLAVES}, shading_of=o["id"], width=s1 - s0)
    el["quantities"] = {"Height": z1 - z0, "Width": s1 - s0, "Area": (s1 - s0) * (z1 - z0)}
    el["footprint"] = []
    return el


def _sombras_fijas(o, spec, wall_meta, level, exterior):
    """Un ``IfcShadingDevice`` por cada lama, aleta o toldo de la carpintería."""
    from . import sombras_fijas as SF

    o = OP.normalise(o)
    salida = []
    base = float(wall_meta.get("base", 0.0))
    s0, s1, _f0, _f1, z0, z1 = OP.filling_box(spec, o, base)
    for elemento in SF.presentes(o):
        faces, parts, volume = _solidos(SF.piezas(spec, o, base, elemento), OP.carpentry_spec(spec, o), base)
        xs, ys, zs = ([v[eje] for outer, _holes in faces for v in outer] for eje in (0, 1, 2))
        material = o[{"lamas": "lamas_material", "aletas": "aletas_material", "toldo": "toldo_material"}[elemento]]
        m = {"name": f"{SF.NOMBRES[elemento]} de {nombre_carpinteria(o, s1 - s0, z1 - z0)}",
             "type_name": SF.descripcion(o, elemento), "material": material, "height": max(zs) - min(zs), "base": min(zs)}
        el = _element(f"{o['id']}-{elemento}", "IfcShadingDevice", m, faces, volume,
                      (max(xs) - min(xs)) * (max(ys) - min(ys)), level)
        _repartir_piezas(el, parts)
        el["host"] = o["id"]
        el["enums"] = {"PredefinedType": SF.IFC[elemento]}
        if SF.IFC[elemento] == "USERDEFINED":
            el["attributes"] = {"ObjectType": SF.NOMBRES[elemento]}
        el["psets"]["Pset_ShadingDeviceCommon"].update(IsExternal=exterior)
        if elemento != "toldo":
            el["psets"]["Pset_ShadingDeviceCommon"]["MechanicalOperated"] = False
        arq = el["psets"]["ARQ_IngeCAD"]
        for clave in ("Thickness", "Reference"):
            arq.pop(clave, None)
        arq.update({"Carpinteria": o["id"], "Sombra": SF.NOMBRES[elemento], "Descripcion": SF.descripcion(o, elemento)})
        claves = [c for c in SF.CLAVES if c.startswith({"lamas": "lamas", "aletas": "alet", "toldo": "toldo"}[elemento])]
        el["params"].update({c: o[c] for c in claves if c in o}, shading_of=o["id"], shading_kind=elemento)
        el["quantities"] = {"Height": max(zs) - min(zs), "Width": max(s1 - s0, 0.0), "Area": (s1 - s0) * (z1 - z0)}
        el["footprint"] = []
        salida.append(el)
    return salida


def nombre_carpinteria(o, ancho, alto):
    """«P1 · 0,80 × 2,10»: la marca de la memoria, o la clase, y el hueco."""
    medida = f"{ancho:.2f} × {alto:.2f}".replace(".", ",")
    return f"{o.get('mark') or OP.NAMES[o['type']]} · {medida}"


def _sin_nombre(registro, generico):
    """El usuario no ha puesto nombre: está vacío o es el genérico de la clase."""
    return str(registro.get("name") or "").strip().casefold() in ("", generico.casefold())


def nombre_muro(registro, categoria):
    """El tipo del muro o, si no tiene, su categoría y su espesor."""
    from .wall_categories import CATEGORIES

    titulo = next((t.split(" (")[0] for t, valor in CATEGORIES if valor == categoria), "Muro")
    espesor = f"{float(registro['thickness']):.2f}".replace(".", ",")
    return registro.get("type_name") or f"{titulo} de {espesor} m"


def crear_relleno(o, spec, wall_meta, level, void_guid, wall_id):
    """IfcDoor/IfcWindow filling a wall's hole (IfcRelFillsElement in the
    IFC), built of its real pieces: frame, leaves, glass and sill
    (``openings.carpentry_parts``, the same record and rules as its plan
    symbol). Each face says which piece it belongs to (``part``); the pieces
    are listed in ``parts`` with their material. The volume is that of the
    pieces, not of the hole."""
    from . import openings as OP
    base = float(wall_meta.get("base", 0.0))
    o = OP.normalise(o)
    s0, s1, f0, f1, z0, z1 = OP.filling_box(spec, o, base)
    pieces = OP.carpentry_parts(spec, o, base)
    spec = OP.carpentry_spec(spec, o)          # a curved wall: the planar carpentry on its chord
    faces, parts, volume = _solidos(pieces, spec, base)
    if not faces:                              # nothing left of it (a frame wider than the hole)
        fake = {"offset": s0, "width": s1 - s0, "sill": z0 - base, "height": z1 - z0}
        faces = S.opening_box(spec.a, spec.u, spec.n, f0, f1, fake, base)
        volume = (s1 - s0) * (f1 - f0) * (z1 - z0)
    cls = OP.IFC[o["type"]]
    generico = "Armario" if o.get("cabinet") else OP.NAMES[o["type"]]
    propio = o.get("name") if o.get("cabinet") or not _sin_nombre(o, generico) else nombre_carpinteria(o, s1 - s0, z1 - z0)
    m = {"name": propio or OP.NAMES[o["type"]], "type_name": o.get("type_name") or "",
         "material": o.get("material") or "", "height": z1 - z0, "base": z0}
    el = _element(o["id"], cls, m, faces, volume, (s1 - s0) * (f1 - f0), level)
    if parts:
        _repartir_piezas(el, parts)
    el["params"].update({k:o.get(k) for k in ("curve_mode","facet_sagitta","width_reference")})
    el["params"]["main_leaf"] = OP.normalise(o)["main_leaf"]
    el["fills"] = void_guid
    el["enums"] = _door_enums(o)
    if el["enums"].get("PartitioningType") == "USERDEFINED":
        el["attributes"] = {"UserDefinedPartitioningType": f"{o['leaves']} hojas, {OP.FJ.descripcion(o).lower()}"}
    if o.get('cabinet'):
        el['enums']['PredefinedType']='USERDEFINED'
        if o['leaves']>2:
            el['enums']['OperationType']='USERDEFINED'
            el['attributes']={'ObjectType':'ARMARIO','UserDefinedOperationType':f"{o['leaves']}_HOJAS_{o['operation']}"}
        else:el['attributes']={'ObjectType':'ARMARIO'}
        el['psets']['ARQ_Armario']={'Depth':o['niche_depth'],'Mode':o.get('cabinet_mode','nicho'),'Leaves':o['leaves'],'Operation':o['operation']}
        if o.get('cabinet_mode')!='adosado':el['psets']['ARQ_Armario']['NicheDepth']=o['niche_depth']
        el['params'].update(cabinet=True,niche_depth=o['niche_depth'],cabinet_mode=o.get('cabinet_mode','nicho'))
        el['params'].update({clave: o.get(clave) for clave in (
            'tamano_hoja', 'forzar_par', 'tramo_armario', 'longitud_maxima',
            'maletero', 'altura_division')})
    el["host"] = wall_id
    el["params"].update({k: o.get(k) for k in ("offset", "width", "sill", "leaves", "leaf", "leaf2",
                                              "side", "hinge", "face", "setback", "setback_from", "frame_width", "frame_depth",
                                              "sill_kind", "chord", "operation", "leaf_thickness",
                                              "frame_material", "leaf_material", "glass_material")})
    el["params"].update({clave: o[clave] for clave in (
        "main_leaf", "handles_mode", "handles", "handle_height", "handle_material",
    )})
    if o.get('tapajuntas_ancho', 0):
        el['params'].update({clave: o.get(clave) for clave in (
            'tapajuntas_ancho', 'tapajuntas_espesor', 'tapajuntas_caras')})
    if OP.FJ.tiene(o):
        el["params"].update({clave: o[clave] for clave in OP.FJ.CLAVES if clave in o})
        el["psets"]["ARQ_IngeCAD"]["Fijos"] = OP.FJ.descripcion(o)
    # the canonical opening type, not a translated word (audit R10, S3)
    el["params"]["operation"] = OP.normalise(o)["operation"]
    common = el["psets"].setdefault(PSET[cls], {})
    common["IsExternal"] = bool(wall_meta.get("_external"))
    arq = el["psets"]["ARQ_IngeCAD"]
    arq.update(CurveMode=o.get('curve_mode','plana'),ReferenceArcWidth=float(o['width']),
               WidthReference=o.get('width_reference','cuerda'))
    for k in ("Thickness", "Reference"):
        arq.pop(k, None)
    arq["Host"] = wall_id
    arq["FramePositionMode"] = o.get("face", "interior")
    arq["FrameSetback"] = float(o.get("setback", 0.0))
    arq["FrameSetbackReference"] = o.get("setback_from", "exterior")
    arq["FrameReferenceIsGeographic"] = False
    arq["Apertura"] = OP.OPERATION_NAMES.get(o.get("operation"), "")
    arq["Ajuste"] = {"centrada": "medio"}.get(o.get("face"), o.get("face"))
    if o["type"] == "door" and not o.get('cabinet'):
        frame, opened = OP.clear_width(o)
        arq.update({"PasoLibreMarco": frame, "PasoLibreAbierta": opened,
                    "ItinerarioAccesibleSUA": OP.sua_accessible(o)})
        arq.update({"Hojas": o["leaves"], "Hoja": o["leaf"],
                    "Cerco": float(o["frame_width"])})
        if o["leaves"] == 2:
            arq["Hoja2"] = o["leaf2"]
    elif o['type']=='window':
        arq.update({"Hojas": o["leaves"], "Antepecho": float(o["sill"]),
                    "Remate": o.get("sill_kind") or ""})
    el["quantities"] = {"Height": z1 - z0, "Width": s1 - s0, "Area": (s1 - s0) * (z1 - z0)}
    el["footprint"] = []
    return el

# Alias interno conservado para los módulos que aún usan este nombre.
_filling = crear_relleno


def _wall_prism(spec, outline, holes, p, q):
    """Closed solid of a figure drawn in the wall's own vertical plane
    (``outline``, ``holes``: loops of (s, z)), across the wall from offset
    ``p`` to ``q``: faces [(outer, [holes])], every normal outward."""
    a, u, n = spec.a, spec.u, spec.n

    def w(sz, o):
        s_, z = sz
        return (a[0] + u[0] * s_ + n[0] * o, a[1] + u[1] * s_ + n[1] * o, z)

    def ccw(loop):
        return list(loop) if P.area(loop) > 0 else list(reversed(loop))

    def newell(loop):
        x = y = z = 0.0
        for i, c in enumerate(loop):
            d = loop[(i + 1) % len(loop)]
            x += (c[1] - d[1]) * (c[2] + d[2])
            y += (c[2] - d[2]) * (c[0] + d[0])
            z += (c[0] - d[0]) * (c[1] + d[1])
        return (x, y, z)

    def facing(loop, want):
        nv = newell(loop)
        return loop if nv[0] * want[0] + nv[1] * want[1] + nv[2] * want[2] > 0 else list(reversed(loop))

    outer = ccw(outline)
    inner = [ccw(h) for h in holes]
    faces = []
    for o, sign in ((p, -1.0), (q, 1.0)):
        want = (n[0] * sign, n[1] * sign, 0.0)
        back = (-want[0], -want[1], 0.0)
        faces.append((facing([w(v, o) for v in outer], want),
                      [facing([w(v, o) for v in h], back) for h in inner]))

    def solid_at(pt):
        return P.point_in_polygon(pt, outer) and not any(P.point_in_polygon(pt, h) for h in inner)
    for loop in [outer] + inner:
        for i, c in enumerate(loop):
            d = loop[(i + 1) % len(loop)]
            ds, dz = d[0] - c[0], d[1] - c[1]
            ln = math.hypot(ds, dz)
            if ln < 1e-12:
                continue
            ps, pz = dz / ln, -ds / ln                       # a perpendicular in (s, z)
            mid = ((c[0] + d[0]) / 2, (c[1] + d[1]) / 2)
            if solid_at((mid[0] + ps * 1e-6, mid[1] + pz * 1e-6)):
                ps, pz = -ps, -pz                            # point out of the solid
            want = (u[0] * ps, u[1] * ps, pz)
            faces.append((facing([w(c, p), w(d, p), w(d, q), w(c, q)], want), []))
    return faces


def crear_elemento(ident, cls, m, faces, volume, plan_area, level):
    """Crear elemento; comparte la implementación usada por las órdenes."""
    name = m.get("name") or {"IfcWall": "Muro", "IfcColumn": "Pilar", "IfcSpace": "Recinto",
                             "IfcRailing": "Barandilla",
                             "IfcCovering": "Revestimiento", "IfcDoor": "Puerta",
                             "IfcWindow": "Ventana"}.get(cls, cls)
    material = m.get("material") or ""
    type_name = m.get("type_name") or ""
    psets = {PSET[cls]: {"Reference": type_name or None, "LoadBearing": None, "IsExternal": None}}
    psets["ARQ_IngeCAD"] = {"SourceId": ident, "Thickness": m.get("thickness"),
                            "Height": m.get("height"), "Base": m.get("base", 0.0),
                            "Reference": m.get("reference"), "Material": material or None}
    psets = {k: {p: v for p, v in d.items() if v is not None} for k, d in psets.items()}
    return {
        "id": ident, "guid": ifc_guid(ident), "ifc_class": cls, "name": name,
        "type_name": type_name, "material": material, "level": level,
        "params": {"height": float(m["height"]), "base": float(m.get("base", 0.0))},
        "psets": {k: v for k, v in psets.items() if v},
        "volume": volume, "plan_area": plan_area,
        "faces": _faces_json(faces),
    }

# Alias interno conservado para los módulos que aún usan este nombre.
_element = crear_elemento


def comprobar_estanqueidad(data):
    """Antes de escribir: cada sólido (y cada hueco) es estanco con el mismo criterio
    que el validador de IngeTrazo. Así el fallo se ve en IngeCAD, con el elemento
    nombrado, y no como un rechazo del contrato completo al importarlo."""
    from .geom.soldadura import es_estanco

    malos = []
    for el in data.get('elements', []):
        quien = f"{el.get('ifc_class')} {el.get('name') or el.get('id')}"
        for nombre, caras in [(quien, el.get('faces') or [])] + [
                ('Hueco de ' + quien, op.get('faces') or []) for op in el.get('openings', [])]:
            if not caras:
                continue
            cerrado, aristas = es_estanco(caras)
            if not cerrado:
                malos.append(f'{nombre} ({aristas} aristas)')
    if malos:
        raise ValueError('Sólidos no estancos; no se exporta: ' + '; '.join(malos[:5])
                         + (f' y {len(malos) - 5} más' if len(malos) > 5 else '')
                         + '. ARQVALIDAR localiza los elementos.')


@con_indice
def write(drawing, path, *, exigir_elementos=False, ifc=None, familias=None, ifc_energia=False, **kw):
    """Escribe el ``.arqbim`` en ``path`` y el IFC en ``ifc``; cualquiera puede ser None.
    ``familias``: solo esas (``familias_exportacion``), para una revisión parcial.

    Los dos salen del mismo contrato. El IFC se prepara antes de tocar el disco:
    si el modelo no se puede escribir, no queda un fichero nuevo y otro viejo."""
    from .escritura import abrir_atomico

    cuerpos = {} if ifc is not None else None
    data = build(drawing, cuerpos=cuerpos, **kw) if ifc is not None else build(drawing, **kw)
    from .partidas_ifc import incorporar

    incorporar(drawing, data)
    if ifc_energia:
        if ifc is None:
            raise ValueError('Los límites energéticos requieren una salida IFC')
        from .familias_exportacion import CLAVES

        if familias is not None and set(familias) != set(CLAVES):
            raise ValueError('IFC energético: exporte todas las familias para conservar sus límites')
        from .ifc_energia import preparar

        preparar(drawing, data)
    if familias is not None:
        from .familias_exportacion import filtrar

        data = filtrar(data, familias)
    if exigir_elementos and not data['elements']:
        raise ValueError('No hay muros ni pilares BIM que exportar.')
    comprobar_estanqueidad(data)
    contenido = None
    if ifc is not None:
        from pathlib import Path

        from . import version_actual
        from .expediente import huella
        from .ifc_directo import texto

        contenido, avisos = texto(data, cuerpos, version=version_actual(), nombre=Path(ifc).name,
                                 huella_modelo=huella(drawing))
        data['ifc_avisos'] = avisos
    if path is not None:
        with abrir_atomico(path, modo_json=True) as fichero:
            json.dump({k: v for k, v in data.items() if k != 'ifc_avisos'}, fichero, ensure_ascii=False, separators=(",", ":"))
    if contenido is not None:
        with abrir_atomico(ifc, modo_json=True) as fichero:
            fichero.write(contenido)
    return data


# API compartida: un solo algoritmo; el nombre privado se conserva
# temporalmente para las llamadas internas y las pruebas existentes.
crear_proteccion = _proteccion
crear_sombras_fijas = _sombras_fijas
