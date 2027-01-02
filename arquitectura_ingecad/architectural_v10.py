# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: Crear y editar muros y carpinterías como órdenes deshacibles de IngeCAD (create_wall,
#   edit_wall, create_opening, edit_opening). Es el núcleo actual de los elementos, pese al
#   «v10» del nombre.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Extend IngeCAD architectural entities with reference faces, safe editing and join diagnostics.

DXF is authoritative; all edits are undoable through the official IngeCAD Command interface.
No third-party proprietary code is used.
"""
from __future__ import annotations

from .geom.tolerancias import (
    EJE_CREACION_MURO,
    ENCAJE_HUECO_MURO,
)

import copy
import math
from .architectural import (APPID, WALL_LAYER, OPENING_LAYER, finite,
                             metadata, guardar_datos_bim as _xdata, validate_wall)

REFERENCE = ('eje', 'izquierda', 'derecha')


def wall_corners(a, b, thickness, reference='eje'):
    thickness = finite(thickness, True)
    if reference not in REFERENCE:
        raise ValueError('Referencia desconocida: eje/izquierda/derecha')
    ax, ay = float(a[0]), float(a[1]); bx, by = float(b[0]), float(b[1])
    length=math.hypot(bx-ax, by-ay)
    if length < EJE_CREACION_MURO:
        raise ValueError('Los extremos del muro deben ser diferentes')
    nx, ny = -(by-ay)/length, (bx-ax)/length
    if reference == 'eje': lo, hi = -thickness/2, thickness/2
    elif reference == 'izquierda': lo, hi = 0.0, thickness
    else: lo, hi = -thickness, 0.0
    return [(ax+nx*hi,ay+ny*hi),(bx+nx*hi,by+ny*hi),
            (bx+nx*lo,by+ny*lo),(ax+nx*lo,ay+ny*lo)]


def axis_points(rec):
    """Vertices (x, y, bulge) of a wall's CAD axis: a curved wall keeps its
    curve as the polyline's own bulge, so the drawing shows a true arc."""
    bulge=float(rec.get('bulge') or 0.0)
    return [(float(rec['a'][0]),float(rec['a'][1]),bulge),(float(rec['b'][0]),float(rec['b'][1]),0.0)]


def check_curve(rec):
    """Raise ValueError if the wall's curve cannot be built (too tight for
    its thickness, more than half a circle)."""
    if float(rec.get('bulge') or 0.0):
        from .geom import junctions as J
        J.walls_from_records([(rec.get('id') or 'muro',rec)])


def create_wall(a, b, thickness=0.15, height=3.0, base=0.0, reference='eje', bulge=0.0, **bim):
    from core.actions import AddEntityCommand
    import uuid
    # Conserva la validación del eje y de su referencia antes de crear la orden.
    wall_corners(a,b,thickness,reference)
    height=finite(height,True);base=finite(base)
    rec={'kind':'wall','schema':2,'id':uuid.uuid4().hex,'a':list(map(float,a[:2])),
         'b':list(map(float,b[:2])),'thickness':float(thickness),
         'height':height,'base':base,'reference':reference,
         'ifc_class':'IfcWall', **{k: v for k, v in bim.items() if k in (
             'name', 'type_name', 'material', 'level', 'layers', 'wall_role', 'wall_category',
             'height_constraint', 'top_level_id', 'top_offset', 'base_offset', 'level_id',
             'defense_type', 'void_ratio', 'coping', 'coping_overhang', 'orden_capas', 'cara_exterior', 'roof_id',
             'top_reference', 'top_slab_id', 'tipologia', 'fase', 'resistencia_fuego')}}
    from .capas_envolvente import validar_orden_y_cara
    validar_orden_y_cara(rec)
    from .wall_categories import category
    rec['wall_category']=category(rec)
    rec.setdefault('height_constraint','fixed')
    if rec['wall_category']=='defensa':
        # barandilla, balaustrada o antepecho: sus datos propios (defensas.py)
        from . import defensas
        rec['defense_type']=defensas.defense_type(rec);rec['void_ratio']=defensas.void_ratio(rec)
        if defensas.coping(rec)=='ninguna':rec.pop('coping',None);rec.pop('coping_overhang',None)
        else:defensas.overhang(rec)
        defensas.validate(rec)
    else:
        rec.pop('defense_type',None);rec.pop('void_ratio',None);rec.pop('coping',None);rec.pop('coping_overhang',None)
    if abs(finite(bulge))>1e-9:
        rec['bulge']=float(bulge)
        check_curve(rec)
    def factory(msp):
        # Native CAD axis (as in Carreteras): single authoritative, open
        # polyline (with its bulge when curved). The visible wall footprint
        # is derived, never a second independent source footprint.
        from .wall_constraints import resolve
        from .levels import load
        from .levels import bind
        resolved=resolve(bind(msp.doc,rec),load(msp.doc),msp.doc)
        e=msp.add_lwpolyline(axis_points(resolved),format='xyb')
        return _xdata(msp,e,resolved)
    from .wall_categories import layer_name
    from .level_layers import tagged
    return tagged(AddEntityCommand('ARQ MURO',factory,layer=layer_name(rec['wall_category'])),rec)


def huecos_del_muro(drawing, wall_id):
    """Huecos del muro; comparte la implementación usada por las órdenes."""
    return [metadata(e) for e in drawing.modelspace()
            if e.dxftype() in ('POINT','LWPOLYLINE') and (metadata(e) or {}).get('wall_id')==wall_id]

# Alias interno conservado para los módulos que aún usan este nombre.
_find_openings = huecos_del_muro


def opening_record(wall, offset, width, sill, height, kind, existing=None, **bim):
    meta=metadata(wall)
    if not meta or meta.get('kind')!='wall':
        raise ValueError('Seleccione un muro arquitectónico (MURO)')
    if meta.get('height_constraint') in ('level', 'roof'):
        from .wall_constraints import resolve
        from .levels import load
        meta=resolve(meta,load(wall.doc),wall.doc)
    kind=str(kind).lower()
    from . import openings as OP
    typ=OP.kind_of(kind)
    if typ is None:
        raise ValueError('Tipo de carpintería no admitido')
    from .geom import junctions as J
    spec=J.walls_from_records([(meta['id'],meta)])[0]
    length=spec.length
    offset=finite(offset);width=finite(width,True)
    sill=finite(sill);height=finite(height,True)
    if offset < -ENCAJE_HUECO_MURO or offset+width>length+ENCAJE_HUECO_MURO:
        raise ValueError('El hueco sobresale de la longitud del muro')
    if sill < -ENCAJE_HUECO_MURO or sill+height>meta['height']+ENCAJE_HUECO_MURO:
        raise ValueError('El hueco sobresale de la altura del muro')
    import uuid
    rec={'kind':'opening','schema':2,'id':existing or uuid.uuid4().hex,
         'wall_id':meta['id'],'offset':offset,'width':width,'sill':sill,
         'height':height,'type':typ,
         **{k:v for k,v in bim.items() if k in ('name','type_name','material','operation')+OP.V3_KEYS}}
    if spec.curved:
        rec['chord']=OP.chord_of(spec,width)    # the planar carpentry between its jambs
    else:
        rec.pop('chord',None)
    bad=OP.dimension_problems(rec)
    if bad:raise ValueError('Carpintería con medidas no válidas: '+'; '.join(bad))
    if existing is None and rec.get('mark'):
        rec['mark_manual'] = True
    rec=OP.normalise(rec)
    OP.cut_band(spec,rec)
    if typ != "gap" and rec.get("cabinet_mode")!="adosado":
        band_spec,band_rec=OP.proxy(spec,rec)
        OP.frame_band(band_spec,band_rec)
        if spec.curved and rec.get("curve_mode")=="curva":
            OP.carpentry_parts(spec,rec,float(meta.get("base",0.)))
        OP.PT.piezas(spec,rec,0.0)              # la protección cabe en este muro, o se dice por qué no
        if OP.DB.tiene(OP.normalise(rec)):
            OP.DB.comprobar_sitio(spec,OP.normalise(rec))
    drawing=wall.doc
    openings=[p for p in _find_openings(drawing,meta['id']) if p.get('id')!=rec['id']]
    validate_wall({**meta,'openings':sorted(openings+[rec],key=lambda o:o['offset'])})
    pt=spec.point(offset+width/2,0.0)
    return rec,pt


def opening_symbol(wall,record):
    """Points of the DXF entity carrying an opening record: since schema 3
    the 2-point carrier along the middle of the wall (the drawn symbol is
    derived by UNIONESARQ); older records kept a simplified symbol."""
    meta=metadata(wall)
    if int(record.get('schema') or 2)>=3:
        from .geom import junctions as J
        from . import openings as OP
        spec=J.walls_from_records([(meta['id'],meta)])[0]
        return OP.carrier_points(spec,record)
    a,b=meta['a'],meta['b']
    length=math.dist(a,b)
    ux,uy=(b[0]-a[0])/length,(b[1]-a[1])/length
    nx,ny=-uy,ux
    t=meta['thickness'];s=record['offset'];w=record['width']
    start=(a[0]+ux*s,a[1]+uy*s)
    end=(start[0]+ux*w,start[1]+uy*w)
    def off(p,dist):return (p[0]+nx*dist,p[1]+ny*dist)
    if record['type']=='door':
        # Door leaf shown perpendicular to wall, as a simplified CAD symbol.
        return [off(start,-t/2),start,off(start,w),start,end,off(end,t/2)]
    # Window glazing represented by two parallel inner mullion lines.
    return [off(start,-t/3),off(end,-t/3),off(end,t/3),off(start,t/3)]


def create_opening(wall,offset,width=0.8,sill=0.0,height=2.1,kind='puerta',**bim):
    from core.actions import AddEntityCommand
    rec,pt=opening_record(wall,offset,width,sill,height,kind,**bim)
    def factory(msp):
        return _xdata(msp,msp.add_lwpolyline(opening_symbol(wall,rec)),rec)
    from .level_layers import tagged
    return tagged(AddEntityCommand('ARQ '+kind.upper(),factory,layer=OPENING_LAYER),rec)


class EditArchitecturalCommand:
    """Undoable edit for tagged wall/opening, keeping its DXF handle stable."""
    name='EDITARARQ'
    def __init__(self,entity,record,points=None,position=None):
        self.entity=entity
        self.new_record=copy.deepcopy(record)
        self.new_points=copy.deepcopy(points)
        self.new_position=position
        self.old_record=copy.deepcopy(metadata(entity))
        from .architectural import marco_guardado
        self.old_frame=marco_guardado(entity)     # _xdata lo sustituye: se restaura al deshacer
        self.old_layer=entity.dxf.layer
        self.old_invisible = entity.dxf.get('invisible') if entity.dxf.hasattr('invisible') else None
        if self.old_record is None:raise ValueError('Entidad sin datos ARQ')
        self.old_points=list(entity.get_points('xyb')) if entity.dxftype()=='LWPOLYLINE' else None
        self.old_position=tuple(entity.dxf.location) if entity.dxftype()=='POINT' else None
        self.old_insert_z = entity.dxf.insert.z if entity.dxftype() == 'INSERT' else None
    def _apply(self,document,record,points,position):
        from .architectural import guardar_datos_bim as _xdata
        if record.get('kind') in ('furniture', 'stair', 'ramp', 'elevator', 'drain') and self.entity.dxftype() == 'INSERT':
            # El nivel mueve la referencia nativa; XY, escala y giro no se tocan. Solo sube el
            # suelo del nivel: el desfase ya está en el marco de la entidad.
            from ezdxf.math import Vec3

            anterior = self.entity.ocs().to_wcs(self.entity.dxf.insert)
            self.entity.dxf.insert = self.entity.ocs().from_wcs(Vec3(anterior.x, anterior.y, record['base'] - record.get('level_offset', 0)))
        if points is not None:
            pts=[tuple(p) for p in points]
            fmt='xyb' if any(len(p)>2 for p in pts) else 'xy'
            self.entity.set_points([p if fmt=='xy' or len(p)>2 else (*p[:2],0.0) for p in pts],format=fmt)
        if position is not None:self.entity.dxf.location=position
        _xdata(document.doc.modelspace(),self.entity,record)
        document.dirty=True
    def do(self,document):
        from .level_layers import require_unlocked
        require_unlocked(document,self.entity)
        completado=False
        try:
            self._apply(document,self.new_record,self.new_points,self.new_position)
            completado=True
        finally:
            if not completado:
                # Todo o nada: un fallo a medias no tiene paso de Deshacer que lo retire.
                self.undo(document)
    def undo(self,document):
        from .architectural import restaurar_marco
        self._apply(document,self.old_record,self.old_points,self.old_position)
        restaurar_marco(self.entity,self.old_frame)
        if self.old_insert_z is not None:
            self.entity.dxf.insert = (self.entity.dxf.insert.x, self.entity.dxf.insert.y, self.old_insert_z)
        self.entity.dxf.layer=self.old_layer
        if self.old_invisible is None:
            self.entity.dxf.discard('invisible')
        else:
            self.entity.dxf.invisible = self.old_invisible


def edit_wall(entity, *, thickness=None, height=None, base=None, reference=None,
              name=None, type_name=None, material=None, level=None, layers=None,
              wall_category=None, height_constraint=None, top_level_id=None, top_offset=None,
              base_offset=None, level_id=None, defense_type=None, void_ratio=None, coping=None,
              coping_overhang=None,
              orden_capas=None, cara_exterior=None, roof_id=None,
              top_reference=None, top_slab_id=None, tipologia=None):
    d=metadata(entity)
    if not d or d.get('kind')!='wall':raise ValueError('Entidad no es un muro ARQ')
    from .frame import reconcile
    d=copy.deepcopy(reconcile(entity,d))      # un DESPLAZA pendiente no se revierte (TAREA 1, A2)
    from .capas_envolvente import validar_orden_y_cara
    if cara_exterior is not None:
        d['cara_exterior'] = cara_exterior
    if orden_capas == '':                 # el tipo nuevo no declara orden: se retira
        d.pop('orden_capas', None)
    elif orden_capas is not None:
        d['orden_capas'] = orden_capas
    validar_orden_y_cara(d)
    for key, value in (
        ('height_constraint', height_constraint), ('top_level_id', top_level_id),
        ('top_offset', top_offset), ('base_offset', base_offset), ('level_id', level_id),
        ('roof_id', roof_id), ('top_reference', top_reference), ('top_slab_id', top_slab_id),
    ):
        if value is not None:
            d[key] = value
    if wall_category is not None:
        from .wall_categories import category
        d['wall_category']=category({'wall_category':wall_category})
    # datos de una defensa (defensas.py); se quitan si deja de serlo
    if defense_type is not None:d['defense_type']=defense_type
    if void_ratio is not None:d['void_ratio']=float(void_ratio)
    if coping is not None:d['coping']=coping
    if coping_overhang is not None:d['coping_overhang']=float(coping_overhang)
    if d.get('wall_category')=='defensa':
        from . import defensas
        d['defense_type']=defensas.defense_type(d);d['void_ratio']=defensas.void_ratio(d)
        if d.get('defense_type')!='antepecho' or defensas.coping(d)=='ninguna':
            d.pop('coping',None);d.pop('coping_overhang',None)
        else:defensas.overhang(d)
    from .esquemas_modelo import limpiar
    d = limpiar(d)
    if thickness is not None:d['thickness']=finite(thickness,True)
    if height is not None:d['height']=finite(height,True)
    if base is not None:d['base']=finite(base)
    if reference is not None:d['reference']=reference
    for k,v in (('name',name),('type_name',type_name),('material',material),('level',level)):
        if v is not None:d[k]=str(v)
    if tipologia is not None:
        # vínculo con la tipología (tipologias.py); '' lo retira
        if tipologia:d['tipologia']=str(tipologia)
        else:d.pop('tipologia',None)
    if layers is not None:
        # a wall type's layers ([] = a generic wall: none)
        if layers:d['layers']=[[float(t),str(m)] for t,m in layers]
        else:d.pop('layers',None)
    if d.get('layers') and abs(sum(float(t) for t,_m in d['layers'])-float(d['thickness']))>5e-4:
        d.pop('layers',None)            # the thickness changed by hand: the type's layers no longer fit
    from .wall_constraints import resolve
    from .levels import load
    d=resolve(d,load(entity.doc),entity.doc)
    pts=wall_corners(d['a'],d['b'],d['thickness'],d.get('reference','eje'))
    check_curve(d)
    from .geom import junctions as J
    from . import openings as OP
    candidate_spec=J.walls_from_records([(d['id'],d)])[0]
    for hole in _find_openings(entity.doc,d['id']):
        validate_wall({**d,'openings':[hole]})
        OP.cut_band(candidate_spec,hole)
    if entity.dxftype() == 'POINT':
        cambio = EditArchitecturalCommand(entity, d)
    else:
        cambio = EditArchitecturalCommand(entity, d, points=axis_points(d) if (entity.dxftype() == 'LWPOLYLINE' and not entity.closed and len(entity) == 2) else pts)
    cambio.avisos = []
    if cambio.old_record.get('layers') and not d.get('layers') and layers is None:
        import logging

        aviso = 'Se retiran las capas del muro porque no suman el nuevo espesor'
        cambio.avisos.append(aviso)
        logging.getLogger(__name__).warning('%s (%s)', aviso, d['id'])
    return cambio


#: datos declarados de un elemento que no dependen de su geometría
DECLARADOS = ('fase', 'resistencia_fuego', 'clase_vidrio', 'clase_suelo', 'iluminacion')


def conservar_declarados(nuevo, anterior):
    """Un registro rehecho al editar no pierde la fase ni las clases declaradas."""
    for campo in DECLARADOS:
        if campo in anterior and campo not in nuevo:
            nuevo[campo] = anterior[campo]
    return nuevo


def edit_opening(entity,*,offset=None,width=None,sill=None,height=None,
                 name=None,type_name=None,material=None,operation=None,**v3):
    from . import openings as OP
    from .frame import reconcile
    d=metadata(entity)
    d=reconcile(entity,d) if d else d
    if 'mark' in v3 and v3['mark'] != (d or {}).get('mark', ''):
        v3['mark_manual'] = bool(v3['mark'])
    if not d or d.get('kind')!='opening':raise ValueError('Entidad no es una carpintería ARQ')
    if v3.get('proteccion')=='ninguna' and OP.PT.tipo(d)!='ninguna' and v3.get('he_proteccion') in (None,d.get('he_proteccion')):
        v3['he_proteccion']='ninguna'           # el dato térmico era el del elemento que se quita
    if d.get('cabinet') and 'type' in v3 and not v3.get('cabinet'):
        # Una sustitución genérica no convierte un armario ni hereda sus
        # banderas; su edición explícita sigue usando la misma API.
        raise ValueError('Edite el armario con ARMARIOBIM o PROPIEDADESARQ')
    wall=next((e for e in entity.doc.modelspace() if (metadata(e) or {}).get('id')==d['wall_id']),None)
    if wall is None:raise ValueError('No se encuentra el muro asociado')
    rec,pt=opening_record(wall,offset if offset is not None else d['offset'],
                          width if width is not None else d['width'],
                          sill if sill is not None else d['sill'],
                          height if height is not None else d['height'],
                          v3.get('type') or d['type'],existing=d['id'],
                          **{k:(v if v is not None else d.get(k,''))
            for k,v in (('name',name),('type_name',type_name),('material',material),('operation',operation))},
                          **{k:(v3[k] if k in v3 and (k in OP.CLAVES_HE or v3[k] is not None)
                                else d.get(k)) for k in OP.V3_KEYS
                             if k!='operation' and (
                                 (k in OP.CLAVES_HE and (k in v3 or k in d))
                                 or v3.get(k) is not None or d.get(k) is not None)})
    conservar_declarados(rec, d)
    if entity.dxftype()=='LWPOLYLINE':
        return EditArchitecturalCommand(entity,rec,points=opening_symbol(wall,rec))
    return EditArchitecturalCommand(entity,rec,position=(pt[0],pt[1],0.0))


def junction_report(walls,tol=1e-7):
    """Detect centre-line L/T/X junctions, without claiming a full boolean union."""
    def cross(a,b):return a[0]*b[1]-a[1]*b[0]
    result=[]
    for i,a in enumerate(walls):
        for b in walls[i+1:]:
            p=a['a'];r=(a['b'][0]-p[0],a['b'][1]-p[1]);q=b['a'];s=(b['b'][0]-q[0],b['b'][1]-q[1])
            den=cross(r,s)
            if abs(den)<tol:continue
            qp=(q[0]-p[0],q[1]-p[1]);t=cross(qp,s)/den;u=cross(qp,r)/den
            if not -tol<=t<=1+tol or not -tol<=u<=1+tol:continue
            aend=(abs(t)<tol or abs(t-1)<tol);bend=(abs(u)<tol or abs(u-1)<tol)
            typ='L' if aend and bend else 'T' if aend or bend else 'X'
            result.append({'a':a['id'],'b':b['id'],'type':typ,
                           'point':[p[0]+t*r[0],p[1]+t*r[1]]})
    return result

guardar_datos_bim = _xdata
