# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: Forjados horizontales: el sombreado nativo de IngeCAD es su geometría.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Horizontal slabs: native HATCH boundaries are the authoritative geometry."""
from __future__ import annotations
from .indice_orden import entidades as entidades_de_orden
import copy,math,uuid
from core.commands import Command
from core.actions import AddEntityCommand
from .architectural import metadata,guardar_datos_bim as _xdata
from .geom import solids as S
from .incidencias_ejecucion import primero

LAYER='ARQ-FORJADOS'

# Clase del forjado (v1.34): decide su tipo IFC y si da al exterior o al
# terreno, que es lo que leen los programas de cálculo energético.
#   clave -> (nombre visible, PredefinedType, IsExternal, contacto con el terreno)
KINDS={'forjado':('Forjado entre plantas','FLOOR',False,False),
       'solera':('Solera (apoyada en el terreno)','BASESLAB',True,True),
       'cubierta':('Cubierta plana','ROOF',True,False),
       'balcon':('Balcón o voladizo','FLOOR',True,False)}
DEFAULT_KIND='forjado'
# Borde de cada lado del contorno exterior (v1.49.51): ``edges`` = {"índice": datos}.
#   recto       canto vertical (lo habitual; no se guarda)
#   escalonado  el canto se retranquea ``retranqueo`` m en cada uno de sus ``escalones``,
#               de arriba abajo, como una cornisa
#   descolgado  un descuelgue (zuncho o frente) de ``descuelgue`` m bajo la cara inferior y
#               ``retranqueo`` m de ancho hacia dentro
BORDES={'recto':'Canto recto','escalonado':'Canto escalonado','descolgado':'Con descuelgue'}
#: nombre corto de cada clase, para el tipo IFC por defecto
SHORT={'forjado':'Forjado','solera':'Solera','cubierta':'Cubierta plana','balcon':'Balcón'}


from .geom import regiones

_crosses = regiones.segmentos_se_cruzan
ring = regiones.ring
region = regiones.region


def validate(record):
    record=copy.deepcopy(record)
    record.setdefault('slab_kind',DEFAULT_KIND)
    if record['slab_kind']not in KINDS:raise ValueError('Clase de forjado no válida: '+str(record['slab_kind']))
    for key in ('base','thickness'):
        record[key]=float(record[key])
        if not math.isfinite(record[key])or(key=='thickness'and record[key]<=0):raise ValueError('Cota finita y espesor positivo requeridos')
    region(record['outer'],record.get('holes',[]))
    record.setdefault('hole_ids',[]);ids=record['hole_ids']
    if len(ids)!=len(record.get('holes',[])):
        record['hole_ids']=[uuid.uuid5(uuid.NAMESPACE_URL,record['id']+':hole:'+str(i)).hex for i in range(len(record.get('holes',[])))]
    elif len(set(ids))!=len(ids)or not all(isinstance(v,str)and v for v in ids):raise ValueError('Identidades de hueco no válidas')
    bordes=bordes_validos(record.get('edges'),len(ring(record['outer'])))
    if bordes:record['edges']=bordes
    else:record.pop('edges',None)
    return record


def borde(datos):
    """Un borde completo y comprobado: tipo, escalones, retranqueo y descuelgue."""
    datos={'tipo':'recto','escalones':1,'retranqueo':0.05,'descuelgue':0.0,**(datos or{})}
    if datos['tipo']not in BORDES:raise ValueError('Tipo de borde de forjado no válido: '+str(datos['tipo']))
    escalones=datos['escalones']
    if isinstance(escalones,bool)or float(escalones)!=int(escalones)or not 1<=int(escalones)<=10:
        raise ValueError('Borde de forjado: entre 1 y 10 escalones')
    datos['escalones']=int(escalones)
    for clave in ('retranqueo','descuelgue'):
        datos[clave]=float(datos[clave])
        if not math.isfinite(datos[clave])or datos[clave]<0:raise ValueError('Borde de forjado: medidas finitas y no negativas')
    if datos['tipo']=='escalonado'and datos['retranqueo']<=0:raise ValueError('Borde escalonado: el retranqueo ha de ser positivo')
    if datos['tipo']=='descolgado'and(datos['descuelgue']<=0 or datos['retranqueo']<=0):
        raise ValueError('Borde con descuelgue: su altura y su ancho han de ser positivos')
    return datos


def bordes_validos(bordes,lados):
    """{"i": borde} de los lados que existen y no son rectos."""
    salida={}
    for clave,datos in sorted((bordes or{}).items(),key=lambda kv:int(kv[0])):
        i=int(clave)
        if not 0<=i<lados:continue
        datos=borde(datos)
        if datos['tipo']!='recto':salida[str(i)]=datos
    return salida


def _franja_borde(outer,i,ancho):
    """Rectángulo de ``ancho`` m hacia dentro desde el lado i del contorno (antihorario)."""
    from .geom import polygon as P
    a,b=outer[i],outer[(i+1)%len(outer)]
    largo=math.dist(a,b);n=(-(b[1]-a[1])/largo,(b[0]-a[0])/largo)
    pol=[a,b,(b[0]+n[0]*ancho,b[1]+n[1]*ancho),(a[0]+n[0]*ancho,a[1]+n[1]*ancho)]
    return pol if P.area(pol)>0 else pol[::-1]


def solido_con_bordes(geo,m):
    """(caras, volumen) del forjado con sus bordes escalonados o descolgados.

    El canto se parte en bandas por los escalones de todos sus lados; en cada banda
    se quita a las piezas la franja retranqueada de cada lado escalonado. Los
    descuelgues son prismas bajo la cara inferior. Todo es una sola unión de celdas."""
    from .geom import polygon as P
    base,canto=m['base'],m['thickness'];cima=base+canto
    bordes={int(k):v for k,v in m.get('edges',{}).items()}
    outer=geo['outer']
    cortes={base,cima}
    for v in bordes.values():
        if v['tipo']=='escalonado':cortes|={cima-canto*j/v['escalones']for j in range(1,v['escalones'])}
    cortes=sorted(cortes);celdas=[]
    for z0,z1 in zip(cortes,cortes[1:]):
        piezas=[list(p)for p in geo['pieces']]
        for i,v in bordes.items():
            if v['tipo']!='escalonado':continue
            # escalón k (0 arriba): las bandas por debajo de k/n del canto se retranquean k veces
            k=int(math.floor((cima-z1)/(canto/v['escalones'])+1e-9))
            if k>0:piezas=P.subtract(piezas,_franja_borde(outer,i,v['retranqueo']*k))
        celdas+=[(P.ccw(pz),(z0,z1))for pz in piezas if P.area(pz)>1e-12]
    for i,v in bordes.items():
        if v['tipo']=='descolgado':
            franja=[_franja_borde(outer,i,v['retranqueo'])]
            for h in geo['holes']:franja=P.subtract(franja,h)
            celdas+=[(P.ccw(pz),(base-v['descuelgue'],base))for pz in franja if P.area(pz)>1e-12]
    if not celdas:raise ValueError('Los retranqueos del borde se comen el forjado')
    celdas=S.soldar_celdas(celdas)
    return S.boundary(celdas),math.fsum(P.area(pz)*(z1-z0)for pz,(z0,z1)in celdas)


def read(entity, *, vincular=True):
    m=metadata(entity)or{}
    if m.get('kind')!='slab'or entity.dxftype()!='HATCH':raise ValueError('Seleccione un forjado BIM')
    from . import frame as FR
    frame=FR.read_frame(entity)
    if frame is not None and frame[3][2]<=1e-12:raise ValueError('Escala/reflexión vertical no admitida para el forjado')
    m=FR.reconcile(entity,m)
    loops=[];zs=[]
    for path in entity.paths:
        if not hasattr(path,'vertices')or any(abs(p[2])>1e-10 for p in path.vertices):raise ValueError('Forjado horizontal: no se admiten bordes curvos')
        pts=[]
        for x,y,b in path.vertices:
            p=entity.ocs().to_wcs((x,y,entity.dxf.elevation.z));pts.append((p.x,p.y));zs.append(p.z)
        loops.append(pts)
    if not loops or not zs or max(zs)-min(zs)>1e-7:raise ValueError('Forjado inclinado no admitido en esta etapa')
    geo=region(loops[0],loops[1:]);out={**m,'outer':geo['outer'],'holes':geo['holes'],'base':zs[0]-float(m['thickness'])}
    # Identidad por geometría soldada, no por la posición del contorno en el sombreado.
    out['hole_ids']=_heredar_huecos(m.get('holes',[]),m.get('hole_ids',[]),geo['holes'],m.get('id'))
    from .levels import bind
    registro = validate(out)
    return bind(entity.doc, registro) if vincular else registro


def _heredar_huecos(anteriores, ids, nuevos, base=None):
    """Cada contorno conserva el id del contorno idéntico (soldado); los demás, id nuevo:
    determinista (uuid5 del forjado y su posición) si se da ``base``, para que dos lecturas
    del mismo sombreado sin guardar den el mismo GlobalId."""
    from .geom.soldadura import Soldador
    soldador = Soldador()
    def clave(h):
        return frozenset(soldador.indice((float(x), float(y), 0.0)) for x, y in h)
    previos = {clave(h): i for h, i in zip(anteriores, ids)} if len(anteriores) == len(ids) else {}
    usados = set(previos.values())
    def nuevo(i):
        if base is None:
            return uuid.uuid4().hex
        ident = uuid.uuid5(uuid.NAMESPACE_URL, base + ':hole:' + str(i)).hex
        return ident if ident not in usados else uuid.uuid4().hex
    return [previos.pop(clave(h), None) or nuevo(i) for i, h in enumerate(nuevos)]


def geometria_forjado(entity,record):
    """Geometria forjado; comparte la implementación usada por las órdenes."""
    entity.paths.clear()
    entity.dxf.extrusion=(0,0,1);entity.dxf.elevation=(0,0,record['base']+record['thickness'])
    entity.paths.add_polyline_path(record['outer'],is_closed=True,flags=1)
    for h in record.get('holes',[]):entity.paths.add_polyline_path(h,is_closed=True,flags=0)

# Alias interno conservado para los módulos que aún usan este nombre.
_geometry = geometria_forjado


def create(outer,holes=(),*,thickness=.2,top=0.,level_id=None,level=None,name='Forjado',material='Sin definir',slab_kind=DEFAULT_KIND):
    geo=region(outer,holes)
    record=validate({'kind':'slab','schema':1,'id':uuid.uuid4().hex,'ifc_class':'IfcSlab','name':name,'slab_kind':slab_kind,
        'material':material,'outer':geo['outer'],'holes':geo['holes'],'thickness':thickness,'base':float(top)-float(thickness),
        **({'level_id':level_id}if level_id else{}),**({'level':level}if level else{})})
    def factory(msp):
        e=msp.add_hatch(color=8);e.transparency=.85;_geometry(e,record);return _xdata(msp,e,record)
    from .level_layers import tagged
    return tagged(AddEntityCommand('ARQ FORJADO',factory,layer=LAYER),record)


class EditSlab(Command):
    name='ARQ EDITAR FORJADO';needs_regen=True
    def __init__(self,entity,record):
        from .architectural import marco_guardado
        self.entity=entity;self.before=read(entity);self.old_metadata=copy.deepcopy(metadata(entity));record=copy.deepcopy(record)
        self.old_frame=marco_guardado(entity)
        if len(record.get('hole_ids',[]))!=len(record.get('holes',[])):
            record['hole_ids']=_heredar_huecos(self.before['holes'],self.before['hole_ids'],record.get('holes',[]))
        self.after=validate(record)
        self.after['id']=self.before['id']
    def do(self,document):
        from .level_layers import require_unlocked
        require_unlocked(document,self.entity)
        from .levels import bind
        _geometry(self.entity,self.after);_xdata(document.doc.modelspace(),self.entity,bind(document.doc,self.after));document.dirty=True
    def undo(self,document):
        from .architectural import restaurar_marco
        _geometry(self.entity,self.before);_xdata(document.doc.modelspace(),self.entity,self.old_metadata)
        restaurar_marco(self.entity,self.old_frame);document.dirty=True


def apply_new(ctx,outer,holes=(),**values):
    from .levels import load,catalog_steps
    from .compat import require_document
    from .transactions import SafeArchitecturalCommand,apply_architectural_change
    from core.layers import NewLayerCommand
    doc=require_document(ctx)
    if int(doc.doc.header.get('$INSUNITS',0))not in (0,6):raise ValueError('FORJADO exige metros; convierta las unidades del dibujo explícitamente')
    catalog=load(doc);lv=primero((v for v in catalog['levels']if v['id']==catalog['active']), "el nivel no figura en el catálogo de niveles")
    offset=float(values.pop('top_offset',0));values.pop('level_id',None);values.pop('level',None)
    cmd=create(outer,holes,top=lv['elevation']+offset,level_id=lv['id'],level=lv['name'],**values)
    steps=[*catalog_steps(doc,catalog),NewLayerCommand(LAYER,color=8),cmd]
    apply_architectural_change(ctx,SafeArchitecturalCommand('ARQ forjado y niveles',steps))
    return cmd


def elements(drawing,skip=()):
    from .exchange import ifc_guid,caras_a_json as _faces_json
    out=[]
    for e in entidades_de_orden(drawing):
        if e.dxf.handle in skip or(metadata(e)or{}).get('kind')!='slab':continue
        m=read(e);geo=region(m['outer'],m['holes'])
        if m.get('edges'):faces,volume=solido_con_bordes(geo,m)
        else:faces,volume=S.wall_solid(geo['pieces'],(0,0),(1,0),m['base'],m['thickness'])
        openings=[]
        for h,ident in zip(geo['holes'],m['hole_ids']):
            faces_h,vol_h=S.prism_solid(h,m['base'],m['thickness'])
            openings.append({'id':ident,'guid':ifc_guid(ident),'name':'Hueco de '+m['name'],'kind':'void',
                'params':{'base':m['base'],'height':m['thickness']},'faces':_faces_json(faces_h)})
        label,predefined,external,ground=KINDS[m.get('slab_kind',DEFAULT_KIND)]
        # tipo IFC del forjado: el generador del modelo analítico agrupa por
        # tipo y lo exige en todos los elementos; si el registro no trae uno,
        # se nombra por su clase y su canto («Solera 20 cm»)
        type_name=m.get('type_name') or f"{SHORT[m.get('slab_kind',DEFAULT_KIND)]} {m['thickness']*100:.0f} cm"
        out.append({'id':m['id'],'guid':ifc_guid(m['id']),'ifc_class':'IfcSlab','name':m['name'],'material':m.get('material',''),
          'type_name':type_name,
          'level':m.get('level','Planta baja'),'level_id':m.get('level_id'),'params':{'base':m['base'],'height':m['thickness'],'thickness':m['thickness']},
          'enums':{'PredefinedType':predefined},'faces':_faces_json(faces),'volume':volume,'plan_area':geo['area'],
          'psets':{'Pset_SlabCommon':{'Reference':m['name'],'IsExternal':external},
                   'ARQ_Forjado':{'SourceId':m['id'],'HoleCount':len(geo['holes']),'Tipo':label,'ContactoTerreno':ground,
                                  **({'Bordes':'; '.join(f"lado {int(i)+1}: {BORDES[v['tipo']].lower()}"
                                                         for i,v in sorted(m['edges'].items(),key=lambda kv:int(kv[0])))}
                                     if m.get('edges')else{})}},
          'quantities':{'GrossArea':geo['gross_area'],'NetArea':geo['area'],'Width':m['thickness'],'NetVolume':volume},
          'footprint':[[geo['outer'],geo['holes']]],'openings':openings})
    return out

guardar_datos_bim = _xdata
