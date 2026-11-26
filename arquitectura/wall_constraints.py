# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: Altura de un muro de nivel a nivel (restricción superior); todos reciben el mismo registro
#   resuelto.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Wall vertical constraints; every consumer receives the same resolved record."""
import math

KEYS = ('height_constraint','top_level_id','top_offset','base_offset','level_id','roof_id')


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
    bottom=float(record.get('base_offset',0));top=float(record.get('top_offset',0))
    if not all(math.isfinite(v)for v in (bottom,top)):raise ValueError('Desfases de muro no finitos')
    base=low['elevation']+bottom;height=high['elevation']+top-base
    if height<=1e-8 or not math.isfinite(height):raise ValueError('La restricción superior no deja una altura positiva')
    return {**record,'base':base,'height':height,'level':low['name'],'level_offset':bottom}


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
