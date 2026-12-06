# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: mide caras y jambas actuales y edita una carpintería con la operación de la paleta.
"""La medida gráfica es del hueco; Hoja es un parámetro nominal independiente.

La firma solo vive durante la edición. No se guarda otro modelo ni se añaden
entidades de cota al DXF. Una revisión distinta obliga a volver a medir.
"""
from copy import deepcopy
import json
import math

from .architectural import metadata
from .compat import require_document
from .geom.soldadura import TOLERANCIA
from . import openings as OP
from . import temp_dims as TD
from .level_layers import require_unlocked
from .paleta_arq import fuentes, preparar_cambio, validar_conjunto
from .transactions import ArchitecturalRegeneration, SafeArchitecturalCommand
from .validacion_fuentes import exigir


def _numero(valor, nombre):
    if (isinstance(valor, bool) or not isinstance(valor, (int, float))
            or not math.isfinite(valor)):
        raise ValueError(f'{nombre}: se requiere una medida finita')
    return float(valor)


def seleccion(ctx, entidades):
    propietarios = fuentes(ctx, entidades)
    if len(propietarios) != 1:
        return None
    registro = metadata(propietarios[0]) or {}
    if registro.get('kind') == 'wall':
        return medir(ctx, propietarios[0])
    if registro.get('kind') != 'opening' or registro.get('type') not in ('door', 'window'):
        return None
    if registro.get('cabinet'):
        return None
    return medir(ctx, propietarios[0])


def medir(ctx, entidad):
    if (metadata(entidad) or {}).get('kind') == 'wall':
        from .cotas_muro_modelo import medir as medir_muro
        return medir_muro(ctx, entidad)
    documento = require_document(ctx)
    dibujo = documento.doc
    if (not entidad.is_alive or entidad.doc is not dibujo
            or entidad.dxf.owner != dibujo.modelspace().block_record_handle):
        raise ValueError('La carpintería ya no pertenece al dibujo activo')
    registro = deepcopy(exigir(metadata(entidad), entidad=entidad.dxf.handle))
    if registro.get('type') not in ('door', 'window') or registro.get('cabinet'):
        raise ValueError('Las cotas directas son para puertas y ventanas')
    muros = [e for e in dibujo.modelspace() if (metadata(e) or {}).get('kind') == 'wall'
             and (metadata(e) or {}).get('id') == registro['wall_id']]
    if len(muros) != 1:
        raise ValueError('El muro anfitrión no existe o su identidad está duplicada')
    muro = muros[0]
    datos_muro = exigir(metadata(muro), entidad=muro.dxf.handle)
    require_unlocked(documento, entidad)
    require_unlocked(documento, muro)
    # La fuente BIM vive oculta: se comprueban sus símbolos visibles, no esa capa.
    representaciones = [e for e in dibujo.modelspace()
                        if (metadata(e) or {}).get('kind') == 'opening_symbol'
                        and (metadata(e) or {}).get('opening_id') == registro['id']]
    if not any(not dibujo.layers.get(e.dxf.layer).is_off()
               and not dibujo.layers.get(e.dxf.layer).is_frozen()
               and not e.dxf.get('invisible', 0) for e in representaciones):
        raise ValueError('La carpintería no tiene representación visible en planta')
    if datos_muro.get('bulge'):
        raise ValueError('En muros curvos use la paleta o MOVERCARP; '
                         'estas cotas miden paramentos rectos')
    from .opening_tools import analyse
    especificaciones, segmentos, _registros = analyse(dibujo)
    spec = especificaciones.get(registro['wall_id'])
    if spec is None:
        raise ValueError('El muro no está disponible en la planta activa')
    inicio = _numero(registro['offset'], 'Posición')
    ancho = _numero(registro['width'], 'Ancho de hueco')
    lado = int(registro.get('side', 1))
    cara, _opuesta, util = OP.free_span(spec, segmentos.get(spec.id, []), inicio + ancho / 2, lado)
    if (cara is None or util is None or inicio < cara[0] - TOLERANCIA
            or inicio + ancho > cara[1] + TOLERANCIA):
        raise ValueError('El hueco cruza un encuentro; revise su paramento')
    otros = [m for e in dibujo.modelspace() if (m := metadata(e) or {}).get('kind') == 'opening']
    jambas = TD.opening_jambs(otros, spec.id, registro['id'])
    izquierda, derecha = TD.references(cara, jambas, inicio, inicio + ancho)
    valores = {'inicio': inicio - izquierda, 'fin': derecha - inicio - ancho, 'hueco': ancho}
    editables = ['inicio', 'fin']
    if registro['type'] == 'door':
        hoja = _numero(registro.get('leaf'), 'Ancho de hoja')
        cerco = _numero(registro.get('frame_width'), 'Ancho del cerco')
        if hoja <= 0 or cerco < 0 or registro.get('leaves') not in (1, 2):
            raise ValueError('Revise las medidas de hoja y cerco en la ficha')
        if registro['leaves'] == 2:
            _numero(registro.get('leaf2'), 'Segunda hoja')
        valores['hoja'] = hoja
        editables.append('hoja')
    else:
        editables.append('hueco')
    firma = json.dumps({'registro': registro, 'muro': datos_muro,
                        'referencias': [izquierda, derecha], 'cara': cara, 'util': util},
                       sort_keys=True, allow_nan=False, ensure_ascii=False)
    return {'id': registro['id'], 'entidad': entidad, 'documento': documento,
            'revision': documento.revision, 'registro': registro, 'spec': spec,
            'referencias': (izquierda, derecha), 'util': util, 'valores': valores,
            'editables': tuple(editables), 'firma': firma}


def dimensiones(datos, unidades_por_pixel, documento):
    if datos.get('familia') == 'wall':
        from .cotas_muro_modelo import dimensiones as dimensiones_muro
        return dimensiones_muro(datos, unidades_por_pixel, documento)
    registro = datos['registro']
    inicio, fin = datos['referencias']
    dimensiones = TD.carpentry_dims(datos['spec'], registro.get('side', 1), registro['offset'],
                                   registro['width'], inicio, fin, unidades_por_pixel,
                                   documento=documento)
    nombres = {'left': 'inicio', 'right': 'fin', 'width': 'hueco'}
    return {nombres[d.role]: d for d in dimensiones}


def aplicar(ctx, anterior, rol, texto):
    if anterior.get('familia') == 'wall':
        from .cotas_muro_modelo import aplicar as aplicar_muro
        return aplicar_muro(ctx, anterior, rol, texto)
    documento = require_document(ctx)
    if documento is not anterior['documento'] or documento.revision != anterior['revision']:
        raise ValueError('El dibujo ha cambiado; vuelva a seleccionar la cota')
    actual = medir(ctx, anterior['entidad'])
    if actual['firma'] != anterior['firma']:
        raise ValueError('La referencia ha cambiado; vuelva a seleccionar la cota')
    if rol not in actual['editables']:
        raise ValueError('Esa medida es informativa; edite la hoja de la puerta')
    valor = TD.parse_length(texto)
    if abs(valor - actual['valores'][rol]) <= TOLERANCIA:
        return False
    campo = {'hoja': 'leaf', 'hueco': 'width', 'inicio': 'offset', 'fin': 'offset'}[rol]
    if rol in ('inicio', 'fin'):
        valor = TD.placement_from_distance('left' if rol == 'inicio' else 'right', valor,
                                           *actual['referencias'], actual['registro']['width'])
    comandos = preparar_cambio(actual['entidad'], campo, valor, ctx)
    for comando in comandos:
        nuevo = comando.new_record
        limite0, limite1 = actual['util']
        if (nuevo['offset'] < limite0 - TOLERANCIA
                or nuevo['offset'] + nuevo['width'] > limite1 + TOLERANCIA):
            raise ValueError('El hueco invade el encuentro de una de las caras del muro')
    validar_conjunto(documento, comandos)
    ctx.execute(SafeArchitecturalCommand('ARQ cota de selección',
                                        [*comandos, ArchitecturalRegeneration()]))
    return True


def representantes(ctx, fuente):
    datos = metadata(fuente)
    if datos.get('kind') == 'wall':
        from .cotas_muro_modelo import representantes as contornos
        return contornos(require_document(ctx).doc, datos['id'])
    return [e for e in require_document(ctx).doc.modelspace()
            if (metadata(e) or {}).get('kind') == 'opening_symbol'
            and (metadata(e) or {}).get('opening_id') == datos['id']]
