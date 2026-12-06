# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: cotas del muro completo mediante la misma edición que paleta y agarres.
from copy import deepcopy
from itertools import combinations
import json
import math

from .architectural import metadata
from .compat import require_document
from .geom import junctions as J
from .geom.soldadura import TOLERANCIA
from .level_layers import require_unlocked
from .muros_agarres import disponible
from .paleta_arq import preparar_cambio, validar_conjunto
from . import temp_dims as TD
from .transactions import ArchitecturalRegeneration, SafeArchitecturalCommand
from .validacion_fuentes import exigir


def representantes(dibujo, identidad):
    """Solo contornos de propietario inequívoco, nunca el eje BIM oculto."""
    return [e for e in dibujo.modelspace()
            if (m := metadata(e) or {}).get('kind') == 'junction_edge'
            and m.get('wall_ids') == [identidad]
            and not e.dxf.get('invisible', 0)
            and not dibujo.layers.get(e.dxf.layer).is_off()
            and not dibujo.layers.get(e.dxf.layer).is_frozen()]


def _seccion(spec, contornos):
    """Busca dos caras físicas enfrentadas: evita cotar espesor dentro de un vano."""
    caras = {spec.lo: [], spec.hi: []}
    for entidad in contornos:
        if entidad.dxftype() != 'LINE':
            continue
        s0, lateral0 = spec.local(entidad.dxf.start)
        s1, lateral1 = spec.local(entidad.dxf.end)
        for lateral in caras:
            if (abs(lateral0 - lateral) <= TOLERANCIA
                    and abs(lateral1 - lateral) <= TOLERANCIA):
                caras[lateral].append((max(0., min(s0, s1)), min(spec.length, max(s0, s1))))
    comunes = [(max(a, c), min(b, d)) for a, b in caras[spec.lo]
               for c, d in caras[spec.hi] if min(b, d) - max(a, c) > TOLERANCIA]
    if not comunes:
        return None
    a, b = max(comunes, key=lambda par: par[1] - par[0])
    return (a + b) / 2


def medir(ctx, entidad):
    documento = require_document(ctx)
    dibujo = documento.doc
    if (not entidad.is_alive or entidad.doc is not dibujo
            or entidad.dxf.owner != dibujo.modelspace().block_record_handle):
        raise ValueError('El muro ya no pertenece al dibujo activo')
    registro = deepcopy(exigir(metadata(entidad), entidad=entidad.dxf.handle))
    if registro.get('kind') != 'wall' or registro.get('bulge'):
        raise ValueError('Estas cotas de muro requieren una línea de referencia recta')
    if not disponible(entidad):
        raise ValueError('El muro pertenece a una capa o planta no editable')
    require_unlocked(documento, entidad)
    contornos = representantes(dibujo, registro['id'])
    if not contornos:
        raise ValueError('El muro no tiene contorno visible de propietario inequívoco')
    muros = []
    identidades = set()
    for elemento in dibujo.modelspace():
        muro = metadata(elemento) or {}
        if muro.get('kind') != 'wall':
            continue
        # Validar antes de restar cotas evita fallos Qt repetidos con una fuente dañada.
        exigir(muro, entidad=elemento.dxf.handle)
        if muro['id'] in identidades:
            raise ValueError('Hay una identidad de muro duplicada; revise con ARQVALIDAR')
        identidades.add(muro['id'])
        # Un vecino que gira también puede ser pasante y tener contactos más arriba.
        muros.append(deepcopy(muro))
    spec = J.walls_from_records([(registro['id'], registro)])[0]
    seccion = _seccion(spec, contornos)
    valores = {'longitud': spec.length}
    editables = ['longitud']
    motivos = {}
    if seccion is not None:
        valores['espesor'] = spec.thickness
        if not registro.get('layers'):
            editables.append('espesor')
        else:
            motivos['espesor'] = ('Espesor definido por capas; '
                                  'cambie el tipo desde la ficha o paleta')
    firma = json.dumps({'muros': muros, 'registro': registro, 'seccion': seccion},
                       sort_keys=True, allow_nan=False, ensure_ascii=False)
    return {'familia': 'wall', 'id': registro['id'], 'entidad': entidad,
            'documento': documento, 'revision': documento.revision, 'registro': registro,
            'spec': spec, 'muros': muros, 'seccion': seccion, 'valores': valores,
            'editables': tuple(editables), 'motivos': motivos, 'firma': firma}


def dimensiones(datos, pixel, documento):
    spec = datos['spec']
    cotas = {'longitud': TD.Dim(spec.a, spec.b, spec.n, spec.hi + 65 * pixel,
                               TD.fmt(spec.length, documento), role='longitud')}
    if datos['seccion'] is not None:
        posicion = datos['seccion']
        cotas['espesor'] = TD.Dim(spec.point(posicion, spec.lo), spec.point(posicion, spec.hi),
                                 spec.u, 35 * pixel, TD.fmt(spec.thickness, documento),
                                 role='espesor')
    return cotas


def _enlaces(registros, afectados=None):
    """Resuelve cada banda física; las plantas no son un filtro de contacto."""
    specs = {w.id: w for w in J.walls_from_records([(m['id'], m) for m in registros])}
    cotas = sorted({z for m in registros for z in (m['base'], m['base'] + m['height'])})
    resueltas = set()
    enlaces = set()
    for inferior, superior in zip(cotas, cotas[1:]):
        if superior - inferior <= TOLERANCIA:
            continue
        altura = (inferior + superior) / 2
        activos = tuple(m['id'] for m in registros
                        if m['base'] < altura < m['base'] + m['height'])
        if afectados is not None and not afectados.intersection(activos):
            continue
        if len(activos) < 2 or activos in resueltas:
            continue
        # Mismo conjunto de muros, mismo resultado: no repetir por cada cota auxiliar.
        resueltas.add(activos)
        resultado = J.solve([specs[identidad] for identidad in activos])
        for nodo in resultado.nodes:
            enlaces.update(frozenset(par) for par in combinations(nodo['walls'], 2))
        for encuentro in resultado.tees:
            enlaces.add(frozenset((encuentro['wall'], encuentro['host'])))
        for cruce in resultado.clips:
            enlaces.add(frozenset((cruce['loser'], cruce['winner'])))
    return enlaces


def _conservar_encuentros(actual, comandos):
    nuevos = {c.new_record['id']: c.new_record for c in comandos
              if hasattr(c, 'new_record') and c.new_record.get('kind') == 'wall'}
    registros = actual['muros']
    propuestos = [nuevos.get(m['id'], m) for m in registros]
    afectados = set(nuevos)
    perdidos = _enlaces(registros, afectados) - _enlaces(propuestos, afectados)
    if any(par.intersection(nuevos) for par in perdidos):
        raise ValueError('La medida desconectaría un encuentro existente; ajuste primero sus muros')


def aplicar(ctx, anterior, rol, texto):
    documento = require_document(ctx)
    if documento is not anterior['documento'] or documento.revision != anterior['revision']:
        raise ValueError('El dibujo ha cambiado; vuelva a seleccionar la cota')
    actual = medir(ctx, anterior['entidad'])
    if actual['firma'] != anterior['firma']:
        raise ValueError('El muro o sus encuentros han cambiado; vuelva a seleccionar la cota')
    if rol not in actual['editables']:
        raise ValueError(actual['motivos'].get(rol, 'Esa cota no es editable'))
    valor = TD.parse_length(texto)
    if not math.isfinite(valor) or valor <= TOLERANCIA:
        raise ValueError('La medida debe ser positiva')
    if abs(valor - actual['valores'][rol]) <= TOLERANCIA:
        return False
    campo = 'thickness' if rol == 'espesor' else 'longitud'
    comandos = preparar_cambio(actual['entidad'], campo, valor, ctx)
    _conservar_encuentros(actual, comandos)
    validar_conjunto(documento, comandos)
    ctx.execute(SafeArchitecturalCommand('ARQ cota de muro',
                                        [*comandos, ArchitecturalRegeneration()]))
    return True
