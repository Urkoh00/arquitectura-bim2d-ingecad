# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: Altura de un muro de nivel a nivel (restricción superior); todos reciben el mismo registro
#   resuelto.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Wall vertical constraints; every consumer receives the same resolved record."""
import math

KEYS = (
    'height_constraint', 'top_level_id', 'top_offset', 'base_offset', 'level_id',
    'roof_id', 'top_reference', 'top_slab_id',
)


def resolve(record, catalog, drawing=None):
    mode=record.get('height_constraint','fixed')
    if mode=='fixed': return dict(record)
    if mode == 'roof':
        if record.get('wall_category') == 'defensa':
            raise ValueError('Las defensas conservan su altura propia; no admiten límite por cubierta')
        from .cubiertas_cad import encontrar, nivel
        from .cubiertas_muros import altura_derivada
        if drawing is None:
            raise ValueError('El muro hasta cubierta necesita su dibujo para resolver la altura')
        modelo = encontrar(drawing, record.get('roof_id'), catalog)
        nuevo = dict(record)
        if record.get('level_id'):
            base = next((n for n in catalog['levels'] if n['id'] == record['level_id']), None)
            if base is None:
                raise ValueError('Nivel base del muro inexistente')
            nuevo['base'] = base['elevation'] + float(record.get('base_offset', record.get('level_offset', 0.)))
        nuevo['height'] = altura_derivada(nuevo, modelo, nivel(modelo, catalog)['elevation'])
        return nuevo
    if mode!='level': raise ValueError('Restricción de altura del muro no válida')
    levels={lv['id']:lv for lv in catalog['levels']}
    low=levels.get(record.get('level_id'));high=levels.get(record.get('top_level_id'))
    if low is None or high is None:raise ValueError('El muro referencia un nivel base o superior inexistente')
    referencia = record.get('top_reference', 'level')
    if referencia not in ('level', 'slab_underside'):
        raise ValueError('Referencia superior no válida')
    coronacion = high['elevation']
    if referencia == 'slab_underside':
        coronacion = forjado_superior(record, catalog, drawing)['base']
    bottom=float(record.get('base_offset',0));top=float(record.get('top_offset',0))
    if not all(math.isfinite(v)for v in (bottom,top)):raise ValueError('Desfases de muro no finitos')
    base=low['elevation']+bottom;height=coronacion+top-base
    if height<=1e-8 or not math.isfinite(height):raise ValueError('La restricción superior no deja una altura positiva')
    resuelto = {**record, 'base': base, 'height': height,
                'level': low['name'], 'level_offset': bottom}
    if referencia == 'level':
        resuelto.pop('top_slab_id', None)
    return resuelto


def openings_by_wall(drawing):
    """{wall_id: [opening records]} in one pass over the drawing: a loop
    over every wall must not scan the whole drawing once per wall."""
    from .architectural import metadata
    out={}
    for e in drawing.modelspace():
        m=metadata(e)or{}
        if m.get('kind')=='opening':out.setdefault(m.get('wall_id'),[]).append(m)
    return out


def validate_openings(drawing, record, index=None):
    from .architectural import validate_wall
    if index is None:index=openings_by_wall(drawing)
    holes=index.get(record['id'],[])
    validate_wall({**record,'openings':sorted(holes,key=lambda o:o['offset'])})


def forjado_superior(registro, catalogo, dibujo):
    """La identidad elegida y el HATCH real fijan la cara inferior; nunca un espesor supuesto."""
    from .architectural import metadata
    from .levels import load
    from .slabs import read

    if dibujo is None:
        raise ValueError('El forjado superior necesita el dibujo para resolver su cara inferior')
    identificador = registro.get('top_slab_id')
    fuentes = [e for e in dibujo.modelspace()
               if (metadata(e) or {}).get('kind') == 'slab'
               and metadata(e).get('id') == identificador]
    if not identificador or len(fuentes) != 1:
        raise ValueError('Forjado superior inexistente o con identidad duplicada; elija uno real')
    forjado = read(fuentes[0])
    if forjado.get('level_id') != registro.get('top_level_id'):
        raise ValueError('El forjado seleccionado no pertenece al nivel superior elegido')
    actuales = {n['id']: n for n in load(dibujo)['levels']}
    propuestos = {n['id']: n for n in catalogo['levels']}
    nivel_id = forjado['level_id']
    if nivel_id not in actuales or nivel_id not in propuestos:
        raise ValueError('El forjado referencia un nivel inexistente')
    # NIVELES prepara todas las ediciones antes de aplicarlas. En esa preparación
    # se traslada la cara real con su nivel propuesto; después, la diferencia es cero.
    delta = propuestos[nivel_id]['elevation'] - actuales[nivel_id]['elevation']
    base = forjado['base'] + delta
    propuestos = catalogo.get('_forjados_espesores', {})
    if identificador in propuestos:
        espesor = float(propuestos[identificador])
        if not math.isfinite(espesor) or espesor <= 0:
            raise ValueError('El espesor propuesto del forjado debe ser positivo y finito')
        superior = base + forjado['thickness']
        return {**forjado, 'base': superior - espesor, 'thickness': espesor}
    return {**forjado, 'base': base}
