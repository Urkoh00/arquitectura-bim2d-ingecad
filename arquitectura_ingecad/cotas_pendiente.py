# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: cotas porcentuales de superficies reales del contrato, con huella de su fuente.
import math
import uuid

from core.actions import AddDimensionCommand, EraseCommand

from .architectural import guardar_datos_bim as _xdata, metadata
from .compat import require_document
from .geom.dominio_cubierta import contiene
from .geom.soldadura import TOLERANCIA
from .geom.vistas import normal_vista as _normal
from .incidencias_ejecucion import ERRORES_DATOS, primero
from .proyecciones import huella

KIND = 'arq_slope_dimension'


def medir(dibujo, fuente_id, punto, modelo=None):
    """El porcentaje sale de la cara superior situada bajo el punto, no del símbolo CAD."""
    from .exchange import build
    modelo = build(dibujo) if modelo is None else modelo
    elemento = primero((e for e in modelo['elements']
                        if e['id'] == fuente_id and e['ifc_class'] in ('IfcRoof', 'IfcRamp')),
                       'La fuente de pendiente no es una cubierta o rampa válida')
    candidatos = []
    for cara in elemento['faces']:
        exterior, patios = cara['outer'], cara['holes']
        if (not contiene(punto, [v[:2] for v in exterior])
                or any(contiene(punto, [v[:2] for v in h]) for h in patios)):
            continue
        origen = exterior[0]
        normal = _normal([[v[i] - origen[i] for i in range(3)] for v in exterior])
        if normal is None or normal[2] <= TOLERANCIA:
            continue
        gradiente = [-normal[i] / normal[2] for i in range(2)]
        cota = origen[2] + sum(gradiente[i] * (punto[i] - origen[i]) for i in range(2))
        candidatos.append((cota, gradiente))
    if not candidatos:
        raise ValueError('Designe un punto interior de la superficie, fuera de sus huecos')
    cima = max(c[0] for c in candidatos)
    superiores = [g for z, g in candidatos if abs(z - cima) <= TOLERANCIA]
    gradiente = superiores[0]
    if any(math.dist(g, gradiente) > TOLERANCIA for g in superiores):
        raise ValueError('El punto está entre dos pendientes; elija el interior de un faldón')
    magnitud = math.hypot(*gradiente)
    direccion = [-g / magnitud for g in gradiente] if magnitud > TOLERANCIA else [1.0, 0.0]
    return {'porcentaje': magnitud * 100, 'direccion': direccion,
            'input_fingerprint': huella({'id': fuente_id, 'caras': elemento['faces']})}


def estado(dibujo, cota, modelo=None):
    registro = metadata(cota) or {}
    try:
        actual = medir(dibujo, registro['source_id'], registro['punto_modelo'], modelo)
        return 'al día' if actual['input_fingerprint'] == registro.get('input_fingerprint') else 'obsoleta'
    except ERRORES_DATOS:
        return 'obsoleta'


def _comando(dibujo, fuente, punto, ubicacion, *, identidad=None, modelo=None):
    from .cotas import DIM_STYLE
    from .presentacion import anulaciones_cota
    info = medir(dibujo, fuente, punto, modelo)
    registro = {'kind': KIND, 'schema': 1, 'id': identidad or uuid.uuid4().hex,
                'source_id': fuente, 'punto_modelo': list(punto), **info}
    final = [ubicacion[i] + info['direccion'][i] for i in range(2)]
    texto = f"{info['porcentaje']:.2f}".replace('.', ',') + ' %'

    def crear(espacio, documento):
        cota = espacio.add_aligned_dim(p1=ubicacion, p2=final, distance=0,
                                      dimstyle=DIM_STYLE, text=texto,
                                      override=anulaciones_cota(documento))
        _xdata(espacio, cota.dimension, registro)
        return cota

    comando = AddDimensionCommand(crear)
    from .cotas import DIM_LAYER, capa_de
    origen = primero((metadata(e) for e in dibujo.modelspace()
                      if (metadata(e) or {}).get('id') == fuente))
    comando.layer = capa_de(dibujo, origen.get('level_id'), DIM_LAYER)
    from .capas_dxf import bloqueada
    if bloqueada(dibujo, comando.layer):
        raise ValueError('La capa de la cota de pendiente está bloqueada')
    return comando


def crear(ctx, fuente_id, punto, ubicacion):
    from .cotas import EstablecerEstiloCotas as _StyleCommand
    from .transactions import SafeArchitecturalCommand
    comando = _comando(require_document(ctx).doc, fuente_id, punto, ubicacion)
    ctx.execute(SafeArchitecturalCommand('ARQ cota de pendiente', [_StyleCommand(0.20, comando.layer), comando]))
    return comando


def actualizar(ctx):
    from .cotas import EstablecerEstiloCotas as _StyleCommand
    from .transactions import SafeArchitecturalCommand
    dibujo = require_document(ctx).doc
    pendientes = [e for e in dibujo.modelspace().query('DIMENSION')
                  if (metadata(e) or {}).get('kind') == KIND]
    if not pendientes:
        return 0
    from .exchange import build
    modelo = build(dibujo)
    pasos = []
    for entidad in pendientes:
        registro = metadata(entidad) or {}
        if estado(dibujo, entidad, modelo) != 'obsoleta':
            continue
        from .level_layers import require_unlocked
        require_unlocked(require_document(ctx), entidad)
        comando = _comando(dibujo, registro['source_id'], registro['punto_modelo'],
                           tuple(entidad.dxf.defpoint2)[:2], identidad=registro['id'], modelo=modelo)
        pasos.extend((_StyleCommand(0.20, comando.layer), EraseCommand([entidad]), comando))
    if pasos:
        ctx.execute(SafeArchitecturalCommand('ARQ actualizar pendientes', pasos))
    return len(pasos) // 3

guardar_datos_bim = _xdata

normal_vista = _normal
