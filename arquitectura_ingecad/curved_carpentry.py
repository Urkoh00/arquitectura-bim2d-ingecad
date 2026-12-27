# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: Carpintería curva para muros curvos, a partir de la misma definición que la recta.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Circular carpentry from the existing straight piece definition.

The common station list is used by both plan sections and closed 3D cells.
No generator is invoked in the receiving application.
"""

from .geom.tolerancias import (
    PRECISION_CARPINTERIA_CURVA,
)
import math
from .geom import polygon as P,solids as S
from .geom.junctions import Wall

def validate(rec):
    mode=rec.get('curve_mode','plana')
    if mode not in ('plana','curva'):raise ValueError('Modo de carpintería no válido')
    ref=rec.get('width_reference','cuerda' if mode=='plana' else 'eje')
    if ref not in ('cuerda','eje','interior','exterior'):raise ValueError('Referencia de ancho no válida')
    if mode=='curva' and ref=='cuerda':raise ValueError('Seleccione una referencia de arco para carpintería curva')
    sag=float(rec.get('facet_sagitta',.005))
    if not math.isfinite(sag) or not .0001<=sag<=.02:
        raise ValueError('Flecha de facetado entre 0,0001 y 0,02 m')
    if mode=='curva' and rec['type']!='gap' and rec.get('operation') not in ('FIXED','SLIDING'):
        raise ValueError('Carpintería curva: use fija o corredera; hojas abatibles planas en polígono pendientes')

def pieces(spec,rec,base):
    from . import openings as O
    validate(rec)
    fake=Wall(spec.id,(0.,0.),(spec.length,0.),spec.thickness,spec.reference)
    plain={**rec,'curve_mode':'plana','chord':float(rec['width'])}
    template=O.carpentry_parts(fake,plain,base)
    # A sill flush with the exterior frame would touch it along an edge:
    # two closed pieces then produce valence four in the single mesh.
    # Preserve the existing assembly gap, also in the developed preview.
    for part in template:
        if part['role']=='sill' and 'box' in part:
            a,b,p,q,z0,z1=part['box']
            part['box']=(a,b,p,q,z0-O.PART_GAP,z1-O.PART_GAP)
    boxes=[]
    for part in template:
        if 'boxes' in part:
            boxes.append(part['boxes'])
            continue
        if 'box' in part:
            boxes.append([part['box']]);continue
        outer,holes,lo,hi=part['prism']
        a,b=min(x for x,z in outer),max(x for x,z in outer)
        z0,z1=min(z for x,z in outer),max(z for x,z in outer)
        if not holes:boxes.append([(a,b,lo,hi,z0,z1)]);continue
        inner=holes[0];c,d=min(x for x,z in inner),max(x for x,z in inner)
        p,q=min(z for x,z in inner),max(z for x,z in inner)
        boxes.append([(a,c,lo,hi,z0,z1),(d,b,lo,hi,z0,z1),
                      (c,d,lo,hi,z0,p),(c,d,lo,hi,q,z1)])
    offsets=[x for group in boxes for a,b,p,q,z0,z1 in group for x in (p,q)]
    rmax=max([spec.r]+[spec.r-spec.d*x for x in offsets])
    if min([spec.r]+[spec.r-spec.d*x for x in offsets])<=1e-6:
        raise ValueError('Radio insuficiente para las piezas de carpintería')
    edges=sorted({x for group in boxes for a,b,p,q,z0,z1 in group for x in (a,b)})
    from .geom.curves import CHORD
    # La misma flecha que el muro (CHORD): las caras del cerco y del muro coinciden en IFC.
    sag=min(float(rec.get('facet_sagitta',.005)),CHORD)
    step=2*math.acos(max(-1.,1-sag/rmax))*spec.r
    if not step>1e-12:
        # radio tan grande que la flecha no se distingue: un tramo por pieza
        step=math.inf
    if len(edges)>1000 or (edges and (edges[-1]-edges[0])/step>10000):
        raise ValueError('Facetado excesivo; aumente la flecha')
    stations=[]
    for a,b in zip(edges,edges[1:]):
        n=max(1,math.ceil((b-a)/step))
        stations.extend(a+(b-a)*i/n for i in range(n))
    if edges:stations.append(edges[-1])
    def manilla_plana(fuente):
        # La hoja sigue la curva; el herraje conserva su L rígida en la tangente.
        abscisa, fondo = fuente['axis'][-1]
        origen = spec.point(abscisa, fondo)
        tangente = spec.tangent(abscisa)
        normal = (-tangente[1], tangente[0])

        def punto(s, off):
            return tuple(origen[i] + (s - abscisa) * tangente[i] + (off - fondo) * normal[i]
                         for i in range(2))

        celdas = []
        volumen = 0.0
        for a, b, p, q, z0, z1 in fuente['boxes']:
            poligono = P.ccw([punto(a, p), punto(b, p), punto(b, q), punto(a, q)])
            celdas.append((poligono, (z0, z1)))
            volumen += (b - a) * (q - p) * (z1 - z0)
        from .manillas import solido
        caras = solido(fuente['boxes'], punto)
        secciones = [{'polygon': poligono, 'base': cotas[0], 'height': cotas[1] - cotas[0]}
                     for poligono, cotas in celdas]
        if len({cotas for _poligono, cotas in celdas}) == 1:
            # Un eje horizontal tiene una sola sección en L, sin las esquinas
            # internas de las cajas que la unión ha eliminado del sólido.
            z0, z1 = celdas[0][1]
            secciones = [{'polygon': [(p[0], p[1]) for p in exterior],
                          'base': z0, 'height': z1 - z0}
                         for exterior, _patios in caras
                         if all(abs(p[2] - z0) < PRECISION_CARPINTERIA_CURVA for p in exterior)]
        return {'name': fuente['name'], 'role': fuente['role'], 'material': fuente['material'],
                'faces': caras, 'volume': volumen, 'sections': secciones,
                'axis': tuple(punto(*p) for p in fuente['axis']),
                'axis3': tuple((*punto(s, fondo), z) for s, fondo, z in fuente.get('axis3', ())),
                'stations': stations, 'unrolled': fuente}

    result=[]
    for source,group in zip(template,boxes):
        if source['role'] == 'handle' and 'boxes' in source:
            result.append(manilla_plana(source))
            continue
        cells=[];sections=[]
        for a,b,p,q,z0,z1 in group:
            if min(b-a,q-p,z1-z0)<=1e-8:continue
            ss=[s for s in stations if a-PRECISION_CARPINTERIA_CURVA<=s<=b+PRECISION_CARPINTERIA_CURVA]
            polygon=P.ccw([spec.point(s,p) for s in ss]+[spec.point(s,q) for s in reversed(ss)])
            sections.append({'polygon':polygon,'base':z0,'height':z1-z0})
            for x,y in zip(ss,ss[1:]):
                quad=P.ccw([spec.point(x,p),spec.point(y,p),spec.point(y,q),spec.point(x,q)])
                cells.append((quad,(z0,z1)))
        faces=S.boundary(cells)
        volume=math.fsum(P.area(poly)*(z1-z0) for poly,(z0,z1) in cells)
        result.append({'name':source['name'],'role':source['role'],'material':source['material'],
                       'faces':faces,'volume':volume,'sections':sections,
                       'stations':stations,'unrolled':source})
    return result

def symbol(spec,rec):
    base=0.;z=float(rec['sill'])+float(rec['height'])/2
    out=[]
    for part in pieces(spec,rec,base):
        for section in part['sections']:
            if section['base']-PRECISION_CARPINTERIA_CURVA<=z<=section['base']+section['height']+PRECISION_CARPINTERIA_CURVA:
                out.append(('poly',section['polygon'],True))
    return out
