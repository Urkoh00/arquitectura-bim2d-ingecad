# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: ARQVALIDAR: auditoría de solo lectura de la coherencia CAD/BIM.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Read-only CAD/BIM integrity audit; no geometric edits, no new dependencies."""
from __future__ import annotations

from .geom.tolerancias import (
    AJUSTE_CAD_AUDITORIA,
)
from .indice_orden import entidades, con_indice
import math
from collections import Counter
from .architectural import metadata, WALL_LAYER, APPID
from .incidencias_ejecucion import ERRORES_ORDEN


@con_indice
def audit_architecture(document):
    """Return a structured report of the actual drawing without altering it."""
    drawing = getattr(document, 'doc', document)
    msp = entidades(drawing)
    records = [(e, metadata(e)) for e in msp]
    sources = [(e, d) for e, d in records if d and d.get('kind') == 'wall']
    columns = [(e, d) for e, d in records if d and d.get('kind') == 'column']
    outlines = [(e, d) for e, d in records if d and d.get('kind') == 'junction_edge']
    openings = [(e, d) for e, d in records if d and d.get('kind') == 'opening']
    from .integrity import audit

    problemas_integridad = audit(drawing)
    catalogo_valido = not any(p['code'] == 'catalogo' for p in problemas_integridad)
    issues = []
    # Avisos que se pueden localizar: además del texto, el handle de la entidad
    # (para ir a ella y seleccionarla) y su id BIM. No sustituye a `issues`.
    locs = []

    def localizar(texto, entidades=(), ids=()):
        issues.append(texto)
        locs.append({'text': texto,
                     'handles': [e.dxf.handle for e in entidades if e is not None],
                     'ids': [i for i in ids if i]})
    _revisar_vistas(drawing, records, catalogo_valido, issues, localizar)
    _revisar_cubiertas(drawing, records, sources, catalogo_valido, localizar)
    _revisar_xdata(records, localizar)
    # Auditoría informativa: no cambiar ids ni reconstruir geometría por sorpresa.
    # identities, unreadable data, orphan and misfit openings: the same
    # check EXPORTARBIM runs before exporting (integrity.audit)
    for p in problemas_integridad:
        issues.append(p['text'])
        locs.append({'text': p['text'], 'handles': list(p['handles']), 'ids': list(p['ids'])})
    _revisar_geometria(sources, columns, outlines, localizar, issues)
    if catalogo_valido:
        issues += _outline_issues(drawing, sources, outlines)
    from .perfiles import TERMICO, incluye, perfil_activo
    if catalogo_valido and incluye(perfil_activo(), TERMICO):
        # cara exterior y orden de capas solo importan al modelo térmico
        issues += _avisos_capas(drawing, sources)
    if catalogo_valido:
        issues += _space_issues(drawing)
    from .memoria_plano import avisos
    issues += avisos(drawing)
    from .protecciones import choques as choques_proteccion
    for texto, ident in choques_proteccion([d for _e, d in sources], [d for _e, d in openings]):
        localizar(texto, [e for e, d in openings if d.get('id') == ident], [ident])
    if any(e.dxftype()=='LWPOLYLINE' and e.closed for e,_ in sources):
        issues.append('Hay muros de versiones antiguas (contorno cerrado): se leen, pero conviene redibujarlos con MURO')
    if sources and not outlines:
        issues.append('Hay muros BIM, pero no existe contorno regenerado visible')
    if sources and WALL_LAYER in drawing.layers and drawing.layers.get(WALL_LAYER).is_off() and not outlines:
        issues.append('ALERTA: capa de muros fuente apagada sin contorno regenerado')
    if drawing.header.get('$INSUNITS', 0) not in (0, 6):
        issues.append('Unidades DXF distintas de metros: el plugin trabaja en metros; normalice el dibujo')
    if drawing.header.get('$INSUNITS', 0) == 0:
        issues.append('Unidades DXF sin declarar: el modelo arquitectónico presupone metros')
    _revisar_recubrimientos(drawing, catalogo_valido, columns, issues)
    interferencias = _revisar_interferencias(
        drawing, catalogo_valido, problemas_integridad, records, issues, localizar)
    return {'muros': len(sources), 'pilares': len(columns), 'huecos': len(openings),
            'interferencias': interferencias,
            'segmentos': len(outlines), 'incidencias': sorted(set(issues)),
            'localizables': _dedup_localizables(locs)}


def _revisar_vistas(drawing, records, catalogo_valido, issues, localizar):
    """Revisa vistas y cotas derivadas conservando el orden de sus avisos."""
    from .validacion_fuentes import problemas as problemas_fuente
    for entidad, datos in records:
        if datos and datos.get('kind') == 'arq_view':
            errores = problemas_fuente(datos)
            if errores:
                localizar('Vista: ' + '; '.join(errores), [entidad], [datos.get('id')])
    from .vistas_estado import estados as estados_vistas
    diagnosticos = estados_vistas(drawing) if catalogo_valido else []
    obsoletas = [estado for _entidad, _datos, estado in diagnosticos
                if estado['estado'] == 'obsoleta']
    if obsoletas:
        issues.append(f'{len(obsoletas)} vistas obsoletas (Actualizar)')
        issues.extend(sorted({estado['motivo'] for estado in obsoletas if estado['motivo']}))
    if catalogo_valido:
        from . import proyecciones as PR
        for ancla, datos in PR.conjuntos(drawing):
            if PR.estado(drawing, datos) == 'obsoleta':
                localizar('Proyecciones de plantas obsoletas: use PROYECCIONESARQ Actualizar',
                          [ancla], [datos['id']])
        from . import cotas_pendiente as CP
        pendientes = [e for e, m in records if m and m.get('kind') == CP.KIND]
        if pendientes:
            from .exchange import build
            try:
                modelo_pendientes = build(drawing)
                for entidad in pendientes:
                    if CP.estado(drawing, entidad, modelo_pendientes) == 'obsoleta':
                        localizar('Cota de pendiente obsoleta: use COTAPENDIENTE Actualizar', [entidad])
            except ERRORES_ORDEN as error:
                localizar('No se pudieron comprobar las cotas de pendiente: ' + str(error), pendientes)


def _revisar_cubiertas(drawing, records, sources, catalogo_valido, localizar):
    """Comprueba cubiertas y muros vinculados sin actualizar sus datos."""
    from .cubiertas_cad import leer as leer_cubierta
    for entidad, datos in records:
        if catalogo_valido and datos and datos.get('kind') == 'roof':
            try:
                leer_cubierta(entidad)
            except (ValueError, KeyError, TypeError) as error:
                localizar(f'Cubierta {datos.get("id", "sin ID")}: {error}',
                          [entidad], [datos.get("id")])
    if catalogo_valido:
        from .cubiertas_cad import avisos_pluviales
        for entidad, texto in avisos_pluviales(drawing):
            localizar(texto, [entidad], [metadata(entidad)['id']])
        from .cubiertas_huecos_cad import avisos_dibujo as avisos_tejado
        for entidad, texto in avisos_tejado(drawing):
            localizar(texto, [entidad], [metadata(entidad)['id']])
    for _entidad, datos in sources:
        if catalogo_valido and datos.get('height_constraint') == 'roof':
            from .levels import load
            from .wall_constraints import resolve
            try:
                resuelto = resolve(datos, load(drawing), drawing)
                if abs(resuelto['height'] - datos['height']) > 1e-7:
                    localizar(f'Muro {datos["id"]}: altura hasta cubierta desactualizada',
                              [_entidad], [datos.get("id")])
            except (ValueError, KeyError, TypeError) as error:
                localizar(f'Muro {datos.get("id", "sin ID")}: {error}',
                          [_entidad], [datos.get("id")])


def _revisar_xdata(records, localizar):
    """Informa del límite de bytes de XDATA sin regrabar atributos."""
    # Los grupos 1000 tienen un límite de 255 bytes; informar también cuando
    # el JSON legado está truncado y ya no se reconoce como dato arquitectónico.
    for entity, _ in records:
        try:
            tags = entity.get_xdata(APPID)
        except (ValueError, KeyError):
            continue
        chunks = [t.value for t in tags if t.code == 1000]
        if any(len(str(v).encode('utf-8')) > 255 for v in chunks):
            localizar(f'XDATA >255 bytes en entidad {entity.dxf.handle}: es necesario regrabar los atributos',
                      [entity])


def _revisar_geometria(sources, columns, outlines, localizar, issues):
    """Contrasta ejes, centros y propietarios con los datos CAD de autoridad."""
    geometry_tolerance = AJUSTE_CAD_AUDITORIA
    def distant(a, b):
        return math.dist(tuple(map(float,a[:2])), tuple(map(float,b[:2]))) > geometry_tolerance
    wall_ids = {d.get('id') for _, d in sources}
    for ent, d in sources:
        try:
            a, b = d['a'], d['b']
            if not all(math.isfinite(float(n)) for n in (*a, *b)):
                raise ValueError('coordenada no finita')
            if math.dist(a,b) <= AJUSTE_CAD_AUDITORIA or float(d['thickness']) <= 0 or float(d['height']) <= 0:
                raise ValueError('dimensión no positiva')
            if ent.dxftype() not in ('LWPOLYLINE', 'POINT'):
                raise ValueError('registro BIM de muro inesperado')
            if ent.dxftype() == 'LWPOLYLINE' and not ent.closed and len(ent) == 2:
                vertices = list(ent.get_points('xy'))
                if distant(vertices[0], a) or distant(vertices[1], b):
                    localizar(f'Muro {d.get("id", "sin ID")}: eje CAD diferente de a/b en XDATA (posible MOVE/ROTATE/MIRROR)',
                              [ent], [d.get("id")])
        except (ValueError, TypeError, KeyError) as exc:
            localizar(f'Muro {d.get("id", "sin ID")}: parámetros incorrectos ({exc})',
                      [ent], [d.get("id")])
    for ent, d in columns:
        if ent.dxftype() != 'LWPOLYLINE':
            issues.append(f'Pilar {d.get("id", "sin ID")}: sección no poligonal')
        else:
            try:
                # Secciones regulares del plugin: la media de vértices es el centro.
                vertices = list(ent.get_points('xy'))
                if vertices:
                    center = (sum(v[0] for v in vertices)/len(vertices),
                              sum(v[1] for v in vertices)/len(vertices))
                    if distant(center, d['center']):
                        localizar(f'Pilar {d.get("id", "sin ID")}: centro CAD diferente de XDATA (posible MOVE/ROTATE/MIRROR)',
                                  [ent], [d.get("id")])
            except (KeyError, ValueError, TypeError, ZeroDivisionError):
                localizar(f'Pilar {d.get("id", "sin ID")}: centro BIM no válido',
                          [ent], [d.get("id")])
    for _, d in outlines:
        owners = d.get('wall_ids') or []
        if not owners:
            issues.append('Contorno sin origen BIM')
        for ident in owners:
            if ident not in wall_ids:
                issues.append(f'Contorno referido a muro inexistente: {ident}')


def _revisar_recubrimientos(drawing, catalogo_valido, columns, issues):
    """Reúne los avisos del recubrimiento según el perfil, sin modificarlo."""
    from .perfiles import TERMICO, incluye, perfil_activo
    if catalogo_valido and columns:
        from .exchange import read_model
        from .recubrimientos_pilar import avisos_ocultos_por_perfil
        try:
            notas_recubrimiento = []
            _muros, calculadas, _huecos, avisos = read_model(
                drawing, strict=False, avisos_recubrimiento=notas_recubrimiento)
            termico = incluye(perfil_activo(), TERMICO)
            ocultos = avisos_ocultos_por_perfil(notas_recubrimiento)
            issues.extend(aviso for aviso in avisos if aviso.startswith('Pilar ')
                          and aviso not in ocultos)
            originales = {registro['id']: registro for _entidad, registro in columns}
            for identificador, calculada in calculadas:
                anterior = originales.get(identificador, {})
                if termico and calculada.get('insulation_bands') != anterior.get('insulation_bands'):
                    issues.append(f'Pilar {identificador}: recubrimiento desactualizado; ejecute UNIONESARQ')
        except (ValueError, TypeError, KeyError) as error:
            issues.append(f'No se pudieron revisar los recubrimientos: {error}')


def _revisar_interferencias(drawing, catalogo_valido, problemas_integridad, records, issues, localizar):
    """Devuelve el número de interferencias y localiza sus elementos."""
    interferencias = 0
    if catalogo_valido:
        from .exchange import build
        from .interferencias import detectar
        try:
            choques = detectar(build(drawing, problems=problemas_integridad))
        except ERRORES_ORDEN as error:
            # ARQVALIDAR es de solo lectura: un modelo que no se exporta se informa, no se rompe.
            issues.append(f'No se pudieron revisar las interferencias: {error}')
            choques = []
        por_id = {d['id']: e for e, d in records if d and d.get('id')}
        for choque in choques:
            localizar(choque['texto'], [por_id.get(i) for i in choque['ids']], choque['ids'])
        interferencias = len(choques)
    return interferencias


def _dedup_localizables(locs):
    """Une por texto los avisos localizables, acumulando sus handles e ids sin
    repetir y conservando el orden de aparición; ordenados por texto para que la
    lista sea estable (no se redondea nada: handles e ids son identidades)."""
    unidos = {}
    for loc in locs:
        reg = unidos.setdefault(loc['text'], {'text': loc['text'], 'handles': [], 'ids': []})
        for h in loc['handles']:
            if h not in reg['handles']:
                reg['handles'].append(h)
        for i in loc['ids']:
            if i not in reg['ids']:
                reg['ids'].append(i)
    return [unidos[t] for t in sorted(unidos)]


def localizar_incidencia(ctx, report, indice):
    """Va a la incidencia localizable ``indice`` (0-based) y la **selecciona** en
    el dibujo; IngeCAD la encuadra (``integrity.highlight``). Devuelve ``True`` si
    había al menos una entidad que seleccionar."""
    locs = report.get('localizables', [])
    if not (0 <= indice < len(locs)):
        return False
    from .integrity import highlight
    return bool(highlight(ctx, locs[indice]['handles']))


def validar_arq(ctx, *args):
    report = audit_architecture(ctx.document)
    locs = report['localizables']
    # ARQVALIDAR N: ir a la incidencia localizable Nª (1-based) y seleccionarla.
    if args:
        try:
            n = int(str(args[0]).strip())
        except (TypeError, ValueError):
            n = 0
        if 1 <= n <= len(locs):
            ok = localizar_incidencia(ctx, report, n - 1)
            estado = 'seleccionada y encuadrada' if ok else 'no se pudo seleccionar (sin ventana o entidad borrada)'
            ctx.echo(f'ARQVALIDAR {n}: {estado} — {locs[n - 1]["text"]}')
            return report
        ctx.echo(f'ARQVALIDAR: no hay incidencia localizable número {args[0]} (hay {len(locs)}).')
        return report
    ctx.echo('ARQVALIDAR — lectura del DXF sin modificar el dibujo')
    ctx.echo('Muros: {muros}; pilares: {pilares}; huecos: {huecos}; segmentos: {segmentos}; '
             'interferencias: {interferencias}'.format(**report))
    if report['incidencias']:
        for issue in report['incidencias']:
            ctx.echo('  AVISO: ' + issue)
    else:
        ctx.echo('No se detectaron incidencias en las comprobaciones implementadas.')
    if locs:
        ctx.echo(f'Incidencias localizables ({len(locs)}); escriba ARQVALIDAR N para ir a una y seleccionarla:')
        for i, loc in enumerate(locs, 1):
            marca = f' [{len(loc["handles"])} ent.]' if loc['handles'] else ''
            ctx.echo(f'  [{i}] {loc["text"]}{marca}')
    ctx.echo('La ausencia de avisos no acredita geometría 3D ni IFC válido.')
    return report


def _segment_key(a, b, soldador):
    """Los dos sentidos de una arista comparten representantes, sin redondeo."""
    primero = soldador.indice((float(a[0]), float(a[1]), 0.0))
    segundo = soldador.indice((float(b[0]), float(b[1]), 0.0))
    return tuple(sorted((primero, segundo)))


def _arc_key(cx, cy, radio, inicio, fin, soldador):
    """El punto medio distingue las dos semicircunferencias con iguales extremos."""
    barrido = (fin - inicio) % 360.0
    puntos = [(cx + radio * math.cos(math.radians(angulo)),
               cy + radio * math.sin(math.radians(angulo)))
              for angulo in (inicio, inicio + barrido / 2, fin)]
    centro = soldador.indice((cx, cy, 0.0))
    medida = soldador.indice((radio, 0.0, 0.0))
    medio = soldador.indice((*puntos[1], 0.0))
    return ('arc', centro, medida, medio, *_segment_key(puntos[0], puntos[2], soldador))


def _item_key(elemento, soldador):
    if elemento[0] == 'arc':
        _tipo, centro, radio, inicio, fin = elemento[:5]
        return _arc_key(centro[0], centro[1], radio, inicio, fin, soldador)
    return _segment_key(elemento[1], elemento[2], soldador)


def _entity_key(entidad, soldador):
    if entidad.dxftype() == 'ARC':
        centro = entidad.dxf.center
        return _arc_key(centro.x, centro.y, float(entidad.dxf.radius),
                        float(entidad.dxf.start_angle), float(entidad.dxf.end_angle), soldador)
    return _segment_key(entidad.dxf.start, entidad.dxf.end, soldador)


def _anillo_key(puntos, soldador):
    """Un contorno cerrado no depende del vértice inicial ni del sentido de recorrido."""
    indices = [soldador.indice((float(x), float(y), 0.0)) for x, y in puntos]
    if len(indices) > 1 and indices[0] == indices[-1]:
        indices.pop()
    if not indices:
        return ()
    candidatos = []
    for recorrido in (indices, indices[::-1]):
        posicion = recorrido.index(min(recorrido))
        candidatos.append(tuple(recorrido[posicion:] + recorrido[:posicion]))
    return min(candidatos)


def _outline_issues(drawing, sources, outlines):
    """Compare the plan lines in the drawing with the outline the current
    walls produce. Lines left over are what a COPY/MOVE of the visible lines
    alone leaves behind (a "phantom room": drawn, but no BIM wall)."""
    if not sources or not outlines:
        return []
    from .exchange import read_model
    from .geom import junctions as J
    from . import sync as SY
    from .geom.soldadura import Soldador

    # Esperado y dibujado deben usar el mismo soldador: dos claves independientes
    # no permitirían comparar sus representantes en fronteras decimales.
    soldador = Soldador()
    try:
        from .openings import opening_cuts
        records, columns, ops, _issues = read_model(drawing, strict=False)
        specs = J.walls_from_records(records)
        from .geom.bands import solve_records
        from . import particiones_virtuales as particiones
        # La planta se obtiene por bandas de altura. Un cálculo plano atribuiría
        # a muros inexistentes las aristas visibles sobre los muros más bajos.
        result = solve_records(records, columns, particiones.read(drawing))
        cuts = opening_cuts({w.id: w for w in specs}, ops)
        from .levels import load as load_levels
        catalog = load_levels(drawing)
        managed = bool(catalog.get('layer_managed'))
        if managed:
            from .geom.spaces import network_at
            expected = {
                (level['id'], _item_key(item, soldador))
                for level in catalog['levels']
                for item in J.plan_items(network_at(result, level['elevation'] + 1e-7), cuts)
            }
        else:
            expected = {(None, _item_key(item, soldador)) for item in J.plan_items(result, cuts)}
    except ERRORES_ORDEN as exc:
        return [f'No se pudo comprobar el contorno ({type(exc).__name__}: {exc})']
    present = {}
    no_validos = []
    for e, _d in outlines:
        # Una arista de cada planta no es una copia duplicada en la misma planta.
        try:
            k = (_d.get('display_level_id') if managed else None, _entity_key(e, soldador))
        except (ValueError, OverflowError, TypeError, AttributeError):
            # Una arista derivada dañada no debe impedir revisar las demás.
            no_validos.append(f'Contorno {e.dxf.handle}: geometría no válida; ejecute UNIONESARQ')
            continue
        present[k] = present.get(k, 0) + 1
    extra = sum(n for k, n in present.items() if k not in expected) + \
        sum(n - 1 for k, n in present.items() if k in expected and n > 1)
    missing = len(expected - set(present))
    out = list(no_validos)
    if extra:
        out.append(f'Contorno con {extra} línea(s) sin muro BIM (copiadas o desplazadas sin su muro): '
                   'ejecute UNIONESARQ para eliminarlas')
    if missing:
        out.append(f'Contorno desactualizado: faltan {missing} línea(s): ejecute UNIONESARQ')
    grouped = set()
    for _name, g in SY.arq_groups(drawing):
        grouped |= {e.dxf.handle for e in g if e.is_alive}
    loose = sum(1 for e, _d in sources if e.dxf.handle not in grouped)
    if loose:
        out.append(f'{loose} muro(s) sin grupo de selección (al pinchar su contorno no se selecciona el muro): '
                   'ejecute UNIONESARQ')
    return out


def _space_issues(drawing):
    """Spaces whose seed no longer lies in a closed room, or whose outline is
    out of date with the walls (UNIONESARQ recomputes them)."""
    spaces = [(e, d) for e in entidades(drawing)
              if (d := metadata(e)) and d.get('kind') == 'space']
    if not spaces:
        return []
    from .exchange import read_model
    from .geom import junctions as J
    from .geom import spaces as SP
    try:
        records, columns, _ops, _issues = read_model(drawing, strict=False)
        from .geom.bands import column_inputs
        from .geom.bands import solve_records
        from . import particiones_virtuales as VP
        result = solve_records(records, columns, VP.read(drawing))
        SP.components(result)      # fails here, not halfway through the rooms
    except ERRORES_ORDEN as exc:
        return [f'No se pudieron comprobar los recintos ({type(exc).__name__}: {exc})']
    out, seen = [], {}
    from .geom.soldadura import Soldador
    soldador = Soldador()
    cotas = Soldador()
    from . import space_envelope as SE
    for e, d in spaces:
        name = d.get('name') or 'Recinto'
        # Un recinto defectuoso (p. ej. su polilínea sin cerrar) no debe
        # interrumpir ARQVALIDAR: se informa y se sigue con los demás.
        try:
            room, why = SE.outline(d, result, e)
        except ERRORES_ORDEN as exc:
            out.append(f'Recinto {name}: no se pudo comprobar '
                       f'({type(exc).__name__}: {exc})')
            continue
        if room is None:
            out.append(f'Recinto {name}: ' + ('su punto interior queda dentro de un muro o pilar'
                       if why == 'muro' else 'no está cerrado (falta un muro o una separación)'))
            continue
        key = (cotas.indice((float(d.get('base', 0)), 0.0, 0.0)),
               _anillo_key(room['outer'], soldador),
               tuple(sorted(_anillo_key(patio, soldador) for patio in room.get('holes', []))))
        if key in seen:
            out.append(f'Recintos {seen[key]} y {name} ocupan la misma estancia')
        seen.setdefault(key, name)
        want = _anillo_key(room['outer'], soldador)
        now = _anillo_key(list(e.get_points('xy')), soldador)
        if now != want or abs(float(d.get('area', 0)) - room['area']) > 1e-6:
            out.append(f'Recinto {name}: contorno o superficie desactualizados: ejecute UNIONESARQ')
    return out


def _avisos_capas(drawing, sources):
    """Comprueba el orden y el exterior sin modificar ni regrabar el modelo."""
    from .capas_envolvente import es_de_envolvente
    if not any(registro.get('layers') or (registro.get('kind') == 'wall' and es_de_envolvente(registro))
               for _entidad, registro in sources):
        return []
    try:
        from .exchange import read_model, read_spaces
        from .geom.bands import solve_records
        from .geom.junctions import walls_from_records
        from .capas_envolvente import colocar, diagnostico_lados, lados_para_capas
        from .particiones_virtuales import read

        muros, pilares, _huecos, _avisos = read_model(drawing, strict=False)
        resultado = solve_records(muros, pilares, read(drawing))
        recintos = read_spaces(drawing)
        diagnostico = diagnostico_lados(resultado, recintos, muros)
        lados = lados_para_capas(resultado, recintos, muros, diagnostico)
        especificaciones = {muro.id: muro for muro in walls_from_records(muros)}
        avisos = []
        sin_resolver = set()
        # Solo es incidencia si el muro tiene capas que colocar; los demás los lista
        # CARAEXTERIOR y los cuenta PROYECTOARQ (MURO da «fachada» por omisión).
        exigibles = {identificador for identificador, registro in muros if registro.get('layers')}
        for identificador, fila in diagnostico.items():
            if fila['lado'] is None and identificador in exigibles:
                sin_resolver.add(identificador)
                avisos.append(f"Muro {identificador}: cara exterior indeterminada ({fila['motivo']}); "
                              "fíjela con CARAEXTERIOR")
        for identificador, registro in muros:
            _capas, problemas = colocar(registro, especificaciones[identificador], lados)
            # El diagnóstico ya explica por qué no se resuelve: no se repite el aviso genérico.
            avisos.extend(p for p in problemas
                          if not (identificador in sin_resolver and 'cara exterior indeterminada' in p))
        return list(dict.fromkeys(avisos))
    except (ValueError, TypeError, KeyError) as error:
        return ['No se pudo comprobar el orden de capas: ' + str(error)]
