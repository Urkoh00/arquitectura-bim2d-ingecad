# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: Lectura y escritura de los datos BIM de una entidad en XDATA (metadata, _xdata) y
#   comprobación de un muro con sus huecos (validate_wall). Base de todos los elementos.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Architectural wall/opening entities for IngeCAD.

DXF is authoritative; app-specific data lives in XDATA under ARQINGECAD.
Opening markers are explicit DXF POINTs so they remain editable/undoable.
All dimensions are in metres in this experimental version.
"""
from __future__ import annotations

import copy
import json
import math
import re
import uuid
from pathlib import Path

from .geom.soldadura import TOLERANCIA

APPID = 'ARQINGECAD'
WALL_LAYER = 'ARQ-MUROS3D'
OPENING_LAYER = 'ARQ-HUECOS3D'


def finite(value, positive=False):
    if isinstance(value, bool):
        raise ValueError('Medida no válida')
    try:
        n = float(value)
    except (TypeError, ValueError):
        raise ValueError('Medida no válida') from None
    if not math.isfinite(n) or (positive and n <= 0):
        raise ValueError('Se requiere una medida finita y positiva' if positive else 'Medida no válida')
    return n


def reenlazar(espacio, entidad):
    """Devuelve al espacio una entidad retirada con ``unlink_entity``. Si
    sigue enlazada (una transacción falló antes de retirarla), no hace nada:
    ezdxf la añadiría dos veces sin avisar (revisión del 24-11)."""
    if entidad is not None and entidad.is_alive and entidad.dxf.owner is None:
        espacio.add_entity(entidad)


#: Bytes del JSON de un elemento que caben en su XDATA. Lo que pasa de ahí
#: (la estructura de una cubierta con sus barras) sigue en un XRECORD del
#: diccionario de extensión de la propia entidad, con la misma APPID.
MAX_XDATA = 15000
#: Código XDATA con el número total de fragmentos cuando el dato continúa.
_CODIGO_TOTAL = 1071


def _continuacion(entity, partes):
    """Escribe (o retira, si ``partes`` está vacío) el XRECORD de continuación."""
    if entity.has_extension_dict:
        diccionario = entity.get_extension_dict()
        if APPID in diccionario:
            diccionario.discard(APPID)
        if not partes and len(diccionario) == 0:
            # Sin continuación ni datos de otros: la entidad vuelve a ser como
            # antes de crecer (el Deshacer la deja idéntica).
            entity.discard_extension_dict()
    if partes:
        diccionario = (entity.get_extension_dict() if entity.has_extension_dict
                       else entity.new_extension_dict())
        diccionario.add_xrecord(APPID).reset([(1, parte) for parte in partes])


def _partes_continuacion(entity):
    if not entity.has_extension_dict:
        return []
    registro = entity.get_extension_dict().get(APPID)
    return [] if registro is None else [t.value for t in registro.tags if t.code == 1]


def guardar_datos_bim(msp, entity, obj):
    """Guardar datos bim; comparte la implementación usada por las órdenes."""
    doc = msp.doc
    if not entity.has_xdata(APPID):
        from .levels import bind
        obj=bind(doc,obj)
    if APPID not in doc.appids:
        doc.appids.new(APPID)
    # El grupo 1000 permite como máximo 255 bytes. ensure_ascii mantiene
    # cada fragmento en ASCII (también cuando hay nombres con acentos).
    payload = json.dumps(obj, ensure_ascii=True, separators=(',', ':'))
    parts = [payload[i:i+200] for i in range(0, len(payload), 200)]
    # Límite DXF de XDATA por entidad (~16 KiB, todas las APPID): margen para
    # ARQMARCO. El resto del JSON continúa en el diccionario de extensión.
    en_xdata = parts[:MAX_XDATA // 200]
    resto = parts[len(en_xdata):]
    target=None
    if obj.get('kind')=='wall' and obj.get('wall_category'):
        # Capa de destino antes de escribir nada: si el catálogo de niveles es
        # inválido, load() falla sin dejar el XDATA escrito a medias (TAREA 1, M5).
        from .wall_categories import category,layer_name
        target=layer_name(category(obj),doc.layers)
        from .levels import load
        if load(doc).get('layer_managed') and obj.get('level_id'):
            from .level_layers import capa_de_nivel
            catalogo=load(doc)
            if any(v['id']==obj['level_id'] for v in catalogo['levels']):
                target=capa_de_nivel(doc.layers,catalogo,target,obj['level_id']) or target
    etiquetas = [(1000, part) for part in en_xdata]
    if resto:
        etiquetas.append((_CODIGO_TOTAL, len(parts)))
    _continuacion(entity, resto)
    entity.set_xdata(APPID, etiquetas)
    if target is not None:
        if target in doc.layers:entity.dxf.layer=target
        if entity.dxftype()=='LWPOLYLINE' and not entity.closed:
            entity.dxf.invisible=1
    if isinstance(obj, dict) and obj.get('kind') in ('wall', 'column', 'opening', 'space','slab', 'roof', 'furniture', 'stair', 'ramp', 'elevator', 'drain'):
        # the data is current: reset the frame that records IngeCAD's own
        # transformations of the element (frame.py)
        from .frame import set_frame
        set_frame(entity)
    return entity

# Alias interno conservado para los módulos que aún usan este nombre.
_xdata = guardar_datos_bim


# NaN, Infinity o un exponente de tres cifras: lo único que puede dar un número no finito.
_SOSPECHA = re.compile(r'NaN|Infinity|[0-9][eE][+]?[0-9]{3}')


def _rechazar_constante(texto):
    raise ValueError(f'Número no finito: {texto}')


def _numero_finito(texto):
    valor = float(texto)
    if not math.isfinite(valor):
        raise ValueError(f'Número no finito: {texto}')
    return valor


def _json_finito(texto):
    """``json.loads`` que no admite NaN, infinitos ni ``1e999``.

    Un solo muro con un espesor NaN impedía regenerar todo el dibujo. La
    lectura estricta es más lenta y solo se usa si el texto puede necesitarla."""
    if _SOSPECHA.search(texto):
        return json.loads(texto, parse_constant=_rechazar_constante, parse_float=_numero_finito)
    return json.loads(texto)


def metadata(entity):
    try:
        tags = entity.get_xdata(APPID)
        parts = [tag.value for tag in tags if tag.code == 1000]
        total = next((tag.value for tag in tags if tag.code == _CODIGO_TOTAL), None)
        if total is not None:
            parts += _partes_continuacion(entity)
            if len(parts) != total:
                return None     # continuación perdida o ajena: dato ilegible
        if parts:
            # Lectura retrocompatible: acepta JSON anterior en un único 1000
            # y JSON fragmentado en varios registros consecutivos.
            value = _json_finito(''.join(parts))
            return value if isinstance(value, dict) else None
    except (ValueError, TypeError, KeyError):  # sin XDATA o con JSON ilegible se devuelve None; ilegible distingue ambos casos
        pass
    return None


def ilegible(entity):
    """True si la entidad lleva XDATA ARQINGECAD que no se puede interpretar.
    Distingue «dato dañado» de «entidad CAD sin datos BIM» (TAREA 1, A1)."""
    try:
        return bool(entity.has_xdata(APPID)) and metadata(entity) is None
    except (AttributeError, TypeError):
        return False


def nombre_ilegible(entity):
    """«muro 3f2a… (entidad 4B, capa X)»: el elemento de unos datos dañados. El tipo
    y la identidad se leen aunque alguna medida no sea un número finito."""
    tipo, identidad = 'elemento', ''
    try:
        datos = json.loads(''.join(t.value for t in entity.get_xdata(APPID) if t.code == 1000))
        tipo = {'wall': 'muro', 'column': 'pilar', 'opening': 'carpintería', 'space': 'recinto',
                'slab': 'forjado', 'roof': 'cubierta', 'furniture': 'mueble',
                'stair': 'escalera', 'ramp': 'rampa', 'elevator': 'ascensor', 'drain': 'bajante'}.get(datos.get('kind'), tipo)
        identidad = str(datos.get('id') or '')
    except (ValueError, TypeError, AttributeError):  # JSON cortado: se identifica la entidad por su handle y capa
        pass
    return ' '.join(p for p in (tipo, identidad, f'(entidad {entity.dxf.handle}, '
                                f'capa {entity.dxf.layer})') if p)


def marco_guardado(entity):
    """Copia del marco ARQMARCO de la entidad (o None), para restaurarlo al deshacer."""
    from .frame import FRAME_APPID
    try:
        return [(t.code, copy.deepcopy(t.value)) for t in entity.get_xdata(FRAME_APPID)] \
            if entity.has_xdata(FRAME_APPID) else None
    except (AttributeError, TypeError):
        return None


def restaurar_marco(entity, marco):
    """Deja el marco ARQMARCO exactamente como ``marco_guardado`` lo copió."""
    from .frame import FRAME_APPID
    if marco is None:
        if entity.has_xdata(FRAME_APPID):
            entity.discard_xdata(FRAME_APPID)
    else:
        entity.set_xdata(FRAME_APPID, marco)


def collect(document):
    """Read only real tagged entities; never infer walls from ordinary lines."""
    drawing=getattr(document,'doc',document)
    walls={}; openings=[]; columns={}
    for ent in drawing.modelspace():
        dat=metadata(ent)
        if not dat: continue
        if dat.get('kind')=='wall' and ent.dxftype() in ('POINT','LWPOLYLINE'):
            if dat['id'] in walls: raise ValueError('Identificador de muro duplicado: '+dat['id'])
            walls[dat['id']]=dat
        elif dat.get('kind')=='column' and ent.dxftype()=='LWPOLYLINE':
            if dat['id'] in columns:raise ValueError('Identificador de pilar duplicado: '+dat['id'])
            columns[dat['id']]=dat
        elif dat.get('kind')=='opening' and ent.dxftype() in ('POINT','LWPOLYLINE'):
            openings.append(dat)
    for opening in openings:
        if opening['wall_id'] not in walls:
            raise ValueError('Hueco huérfano: '+opening['id'])
    output=[]
    for ident,wall in walls.items():
        w={**wall,'openings':sorted((o for o in openings if o['wall_id']==ident),key=lambda x:x['offset'])}
        validate_wall(w)
        output.append(w)
    return {'schema':1,'units':'m','walls':output,'columns':list(columns.values())}


def validate_wall(w):
    from .capas_envolvente import validar_orden_y_cara
    validar_orden_y_cara(w)
    length=math.dist(w['a'],w['b']); prev=0.0
    bulge=float(w.get('bulge') or 0.0)
    if bulge:                       # a curved wall: the length along its arc
        sweep=4*math.atan(bulge)
        length=length/(2*math.sin(abs(sweep)/2))*abs(sweep)
    finite(w['thickness'],True); finite(w['height'],True)
    from . import defensas
    defensas.validate(w)           # una defensa no admite huecos
    existing=[]
    for o in w.get('openings',[]):
        # Primero las medidas: un None o un NaN se rechaza con su mensaje y no se compara.
        x=finite(o['offset']); width=finite(o['width'],True)
        sill=finite(o['sill']); height=finite(o['height'],True)
        for prev_o in existing:
            if not(o.get('cabinet_mode')=='adosado' or prev_o.get('cabinet_mode')=='adosado'):continue
            if o.get('cabinet_mode')==prev_o.get('cabinet_mode')=='adosado' and o.get('side')!=prev_o.get('side'):continue
            overlap=min(o['offset']+o['width'],prev_o['offset']+prev_o['width'])-max(o['offset'],prev_o['offset'])
            vertical=min(o['sill']+o['height'],prev_o['sill']+prev_o['height'])-max(o['sill'],prev_o['sill'])
            if overlap>TOLERANCIA and vertical>TOLERANCIA:raise ValueError('Armario solapado con otra carpintería o armario')
        existing.append(o)
        furniture=o.get('cabinet_mode')=='adosado'
        if (not furniture and x < prev-TOLERANCIA) or x < -TOLERANCIA or x+width>length+TOLERANCIA:
            raise ValueError('Huecos solapados o fuera del muro '+str(w['id']))
        if sill < -TOLERANCIA or sill+height>w['height']+TOLERANCIA:
            raise ValueError('Hueco fuera de altura '+str(o['id']))
        if not furniture:prev=x+width


def ensure_arch_layers(ctx):
    """Crea las capas básicas de muros y carpinterías si faltan (orden deshacible)."""
    from core.layers import NewLayerCommand
    from .compat import require_document
    doc = require_document(ctx)
    for name, color in ((WALL_LAYER, 8), (OPENING_LAYER, 3)):
        if name not in doc.doc.layers:
            ctx.execute(NewLayerCommand(name, color=color))
