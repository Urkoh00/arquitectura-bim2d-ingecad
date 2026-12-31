# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: ARMARIOBIM: frentes en partición, armarios adosados o empotrados como nicho, con sus
#   frentes como puertas.
#   (Guía del código: docs/GUIA_DEL_CODIGO.md)
"""Partial wall niches using the existing opening and door pipeline."""

from .geom.tolerancias import (
    PRECISION_ARMARIOS,
)
from .indice_orden import entidades as entidades_de_orden
from . import openings as OP


def valores_iniciales(registro=None):
    valores = {
        'cabinet_mode': 'tabique', 'body_material': 'Madera', 'width': 1.2,
        'niche_depth': 0.6, 'height': 2.1, 'sill': 0.0, 'leaves': 2,
        'operation': 'SLIDING', 'mark': '', 'tamano_hoja': 0.4,
        'forzar_par': False, 'tramo_armario': 'designado', 'maletero': False,
        'altura_division': 2.1, 'longitud_maxima': 1.2,
    }
    if registro:
        valores.update(registro)
        # Un registro anterior conserva su modo; no se migra al frente nuevo.
        valores['cabinet_mode'] = registro.get('cabinet_mode', 'nicho')
        if registro.get('maletero'):
            valores['height'] = registro.get('altura_puertas', registro['height'])
    return valores


def validar_opciones(registro):
    import math

    claves = ('tamano_hoja', 'forzar_par', 'tramo_armario', 'maletero', 'altura_division', 'longitud_maxima')
    valores = {clave: registro.get(clave, valores_iniciales()[clave]) for clave in claves}
    for clave in ('tamano_hoja', 'altura_division', 'longitud_maxima'):
        valor = float(valores[clave])
        if not math.isfinite(valor) or valor <= 0:
            raise ValueError('El tamaño de hoja y la división deben ser positivos y finitos')
        valores[clave] = valor
    for clave in ('forzar_par', 'maletero'):
        if type(valores[clave]) is not bool:
            raise ValueError('Las opciones de par y maletero deben ser sí o no')
    if valores['tramo_armario'] not in ('designado', 'maxima'):
        raise ValueError('Tramo de armario no válido')
    return valores


def ajustar_frente(especificacion, registro, segmentos, altura_muro, *, dibujo=None, muro=None):
    """La misma resolución sirve al insertar y al regenerar; no crea entidades."""
    valores = {**registro, **validar_opciones(registro)}
    valores.setdefault('altura_puertas', float(registro['height']))
    if valores.get('cabinet_mode') == 'tabique':
        estacion = float(valores.get('tramo_posicion', 0.5)) * especificacion.length
        _cara, _opuesta, usable = OP.free_span(
            especificacion, segmentos, estacion, int(valores.get('side', 1))
        )
        if usable and valores['tramo_armario'] == 'maxima':
            inicio, final = usable
            ancho = min(final - inicio, valores['longitud_maxima'])
            usable = (inicio, inicio + ancho) if estacion <= (inicio + final) / 2 else (final - ancho, final)
        frente = frente_en_tramo(usable, valores['tamano_hoja'], valores['forzar_par'])
        if frente is None:
            raise ValueError('No cabe una hoja del armario (o dos si se exige número par)')
        valores['offset'], valores['width'], valores['leaves'] = frente
    if valores['maletero']:
        if dibujo is not None and muro is not None:
            altura_muro = altura_hasta_techo(dibujo, muro, especificacion, valores)
        valores['height'] = float(altura_muro) - float(valores.get('sill', 0))
        division = valores['altura_division']
        if not 0.06 < division < valores['height'] - 0.06:
            raise ValueError('La división del maletero debe quedar entre las puertas y el techo')
    else:
        valores['height'] = valores['altura_puertas']
    return valores


def altura_hasta_techo(dibujo, muro, especificacion, registro):
    """Consulta los límites horizontales existentes; no añade un techo al modelo."""
    from .architectural import metadata
    from .geom import polygon as P
    from .space_envelope import boundaries

    base = float(muro.get('base', 0))
    superior = base + float(muro['height'])
    inferior = base + float(registro.get('sill', 0))
    huella = footprint(especificacion, dict(registro, cabinet=True))
    for limite in boundaries(dibujo):
        cota = float(limite['base'])
        if cota > inferior + 1e-7 and P.overlap_area([huella], limite['pieces']) > 1e-7:
            superior = min(superior, cota)
    estacion = float(registro['offset']) + float(registro['width']) / 2
    lado = int(registro.get('side', 1))
    cara = especificacion.hi if lado > 0 else especificacion.lo
    acceso = especificacion.point(estacion, cara + lado * 0.02)
    for entidad in dibujo.modelspace():
        recinto = metadata(entidad) or {}
        if (recinto.get('kind') != 'space' or not recinto.get('ceiling')
                or entidad.dxftype() != 'LWPOLYLINE'):
            continue
        if recinto.get('level_id') and muro.get('level_id') and recinto['level_id'] != muro['level_id']:
            continue
        if P.point_in_polygon(acceso, list(entidad.get_points('xy'))):
            cota = float(recinto.get('base', 0)) + float(recinto['height'])
            if cota > inferior + 1e-7:
                superior = min(superior, cota)
    return superior - base


def hojas_en_tabique(ancho_libre, tamano_hoja, par=False):
    """Nº de hojas y su ancho real al llenar un frente de armario en tabique.

    El tamaño de hoja elegido es un OBJETIVO: fija cuántas hojas caben,
    ``n = piso(ancho_libre / tamano_hoja)``. Con ``par`` se baja n al par
    inmediato inferior (útil en correderas). Las hojas se reparten luego
    IGUALES en el ancho libre, sin resto: ``ancho_real = ancho_libre / n``.
    Criterio fijado por la dirección a falta del ejemplo de referencia: se
    ajusta el ancho de hoja, no se deja un resto, de modo que el frente llene
    el tramo de mocheta a mocheta.

    Devuelve ``(0, 0.0)`` si no cabe ni una hoja (ni dos en modo par): el
    llamante avisa y no dibuja nada. No se usa ``round()``.
    """
    if ancho_libre <= 0.0 or tamano_hoja <= 0.0:
        return 0, 0.0
    n = int(ancho_libre / tamano_hoja + 1e-9)   # piso con tolerancia de conteo
    if par:
        n -= n % 2
    if n < 1:
        return 0, 0.0
    return n, ancho_libre / n


def frente_en_tramo(usable, tamano_hoja, par=False):
    """Coloca el frente de armario llenando el tramo libre entre mochetas.

    ``usable`` es el intervalo ``(u0, u1)`` que devuelve ``openings.free_span``
    (el tramo libre de mocheta a mocheta, como la «longitud máxima» de las
    ventanas). Devuelve ``(offset, ancho, n_hojas)`` para llenarlo con hojas
    iguales, o ``None`` si no cabe ni una hoja (ni dos en modo par): entonces el
    llamante avisa y no dibuja nada, como la referencia.
    """
    if not usable:
        return None
    u0, u1 = usable
    ancho_libre = u1 - u0
    n, _ancho_hoja = hojas_en_tabique(ancho_libre, tamano_hoja, par)
    if n < 1:
        return None
    return u0, ancho_libre, n


def fronts(spec,rec):
    OP.cut_band(spec,rec)
    n=int(rec['leaves']);fw=float(rec['frame_width']);step=(rec['width']-2*fw)/n
    if step<=.06:raise ValueError('Ancho insuficiente para las hojas del armario')
    holgura = 0.0 if rec.get('cabinet_mode') == 'tabique' else 0.002
    for i in range(n):
        yield {**rec,'cabinet':False,'_cabinet_front':True,'offset':rec['offset']+fw+i*step+holgura,'width':step-2*holgura,
               'leaves':1,'hinge':i%2,'face':'distancia','setback_from':'interior',
               'setback':0.,'frame_depth':min(.05,rec['niche_depth']),
               'frame_width':0.,'leaf':step-2*holgura,'leaf2':0.,
               '_track':rec['side']*.03*(i%2)if rec['operation']=='SLIDING'else 0.}


def _niche_symbols(spec,rec):
    result=[];fw=float(rec['frame_width'])
    full={**rec,'cabinet':False,'leaves':1,'face':'interior','frame_depth':min(.05,rec['niche_depth'])}
    lo,hi=OP.frame_band(spec,full);h=hi if rec['side']>0 else lo
    if fw:result.extend(OP.jambas_en_planta(spec.point,rec['offset'],rec['offset']+rec['width'],fw,lo,hi,h,float(rec.get('leaf_thickness')or OP.LEAF_THICKNESS)))
    for front in fronts(spec,rec):
        shift=front['_track']
        def pt(p,shift=shift):return(p[0]+spec.n[0]*shift,p[1]+spec.n[1]*shift)
        for g in OP.plan_symbol(spec,front):
            if g[0]=='poly':result.append(('poly',[pt(p)for p in g[1]],g[2]))
            elif g[0]=='line':result.append(('line',pt(g[1]),pt(g[2])))
            else:result.append(('arc',pt(g[1]),*g[2:]))
    return result


def _niche_parts(spec,rec,base):
    full={**rec,'cabinet':False,'leaves':1,'face':'interior','frame_depth':min(.05,rec['niche_depth'])}
    result=[p for p in OP.carpentry_parts(spec,full,base)if p['role']=='frame']
    for i,front in enumerate(fronts(spec,rec)):
        for piece in OP.carpentry_parts(spec,front,base):
            piece=dict(piece);a,b,lo,hi,z0,z1=piece['box'];shift=front['_track']
            nombre = piece['name'] if piece['name'].startswith('Maletero:') else (
                'Tirador' if piece['role'] == 'handle' else OP.PART_NAMES[piece['role']])
            piece['box'] = (a, b, lo + shift, hi + shift, z0, z1)
            if 'boxes' in piece:
                piece['boxes'] = [(a, b, p + shift, q + shift, z0, z1)
                                  for a, b, p, q, z0, z1 in piece['boxes']]
                piece['axis'] = tuple((s, fondo + shift) for s, fondo in piece['axis'])
                if 'axis3' in piece:
                    piece['axis3'] = tuple((s, fondo + shift, z) for s, fondo, z in piece['axis3'])
            piece['name'] = nombre + f' {i+1}'
            result.append(piece)
    return result


def create(wall,offset,width,depth,height,leaves=2,operation='SLIDING',side=1,base=0.,mode='nicho',body_material='Madera',mark='',**opciones):
    from .architectural_v10 import create_opening
    command=create_opening(wall,offset,width,base,height,kind='door',cabinet=True,
        niche_depth=depth,cabinet_mode=mode,body_material=body_material,leaves=leaves,operation=operation,side=side,
        name='Armario',type_name='ARMARIO',mark=mark,frame_width=0. if mode=='tabique' else .02,frame_depth=min(.05,depth),**opciones)
    from .architectural import metadata
    from .geom.junctions import walls_from_records
    m=metadata(wall);spec=walls_from_records([(m['id'],m)])[0]
    parts(spec,command.arq_record,float(m.get('base',0)))
    return command


#: categorías de muro en las que un armario empotrado (nicho) quita espesor a
#: la envolvente: debilita su aislamiento térmico y acústico (propietario,
#: 19-11-2026; por la misma razón ya no se empotran radiadores)
_ENVOLVENTE = ('fachada', 'medianera', 'sotano')


def niche_warning(wall_record, mode):
    """Aviso para un armario empotrado en un muro de la envolvente, o None."""
    if mode != 'nicho':
        return None
    from .wall_categories import category
    try:
        cat = category(wall_record)
    except ValueError:
        return None
    if cat not in _ENVOLVENTE:
        return None
    return (f'armario empotrado en un muro de {cat}: el nicho reduce el espesor y debilita '
            'su aislamiento térmico y acústico; considere un armario adosado')


def form(ctx,record=None):
    from PySide6.QtWidgets import (
        QCheckBox,
        QComboBox,
        QDoubleSpinBox,
        QFormLayout,
        QLabel,
        QLineEdit,
        QSpinBox,
    )

    from .architectural import metadata
    from .bim_dialogs import crear_dialogo as _dialog, carpentry_preview
    from .compat import document_of
    from .linea_campos import numero
    from .linea_fichas import campos_armario
    from .parameters_arq import DEFAULTS, load_defaults

    datos = valores_iniciales(record)
    documento = document_of(ctx)
    altura_muro = load_defaults(documento)['wall']['height'] if documento is not None else DEFAULTS['wall']['height']
    for entidad in documento.doc.modelspace() if documento is not None else ():
        anfitrion = metadata(entidad) or {}
        if record and record.get('wall_id') and anfitrion.get('kind') == 'wall' and anfitrion.get('id') == record['wall_id']:
            from .geom.junctions import walls_from_records
            especificacion = walls_from_records([(anfitrion['id'], anfitrion)])[0]
            altura_muro = altura_hasta_techo(documento.doc, anfitrion, especificacion, record)
            break
    datos.setdefault('accion_armario', 'insertar')
    ficha, disposicion, botones = _dialog(
        ctx, 'ARQBIM-CTEX — Armario',
        'Frente en partición: llena el tramo entre mochetas. El maletero llega al techo disponible.'
    )
    ficha.resize(820, 900)
    formulario = QFormLayout()
    controles = {}
    campos = campos_armario(datos)
    for campo in campos:
        valor = datos.get(campo.clave, '')
        if campo.clave == 'tamano_hoja':
            control = QComboBox()
            control.setEditable(True)
            for cantidad in range(3, 9):
                control.addItem(f'{cantidad / 10:.2f}')
            control.setCurrentText(str(valor))
        elif campo.tipo == 'opcion':
            control = QComboBox()
            for etiqueta, contenido in campo.opciones:
                control.addItem(etiqueta, contenido)
            control.setCurrentIndex(max(0, control.findData(valor)))
        elif campo.tipo == 'logico':
            control = QCheckBox()
            control.setChecked(bool(valor))
        elif campo.tipo in ('numero', 'real', 'entero'):
            control = QSpinBox() if campo.tipo == 'entero' else QDoubleSpinBox()
            if campo.tipo != 'entero':
                control.setDecimals(6)
            control.setRange(campo.minimo or 0, campo.maximo or 1000)
            control.setValue(valor)
        else:
            control = QLineEdit(str(valor))
        controles[campo.clave] = control
        formulario.addRow(campo.titulo, control)

    def leer():
        valores = dict(datos)
        for campo in campos:
            control = controles[campo.clave]
            if campo.clave == 'tamano_hoja':
                valor = numero(control.currentText())
            elif campo.tipo == 'opcion':
                valor = control.currentData()
            elif campo.tipo == 'logico':
                valor = control.isChecked()
            elif campo.tipo in ('numero', 'real', 'entero'):
                valor = control.value()
            else:
                valor = control.text().strip()
            valores[campo.clave] = valor
        valores.update(validar_opciones(valores))
        if valores['cabinet_mode'] == 'tabique' or valores['maletero'] or 'altura_puertas' in datos:
            valores['altura_puertas'] = valores['height']
        valores['mark'] = valores['mark'].upper()
        return valores

    def muestra():
        valores = leer()
        if valores.get('maletero'):
            valores['height'] = altura_muro - valores.get('sill', 0)
        if valores['cabinet_mode'] == 'tabique':
            cantidad, _ancho = hojas_en_tabique(valores['width'], valores['tamano_hoja'], valores['forzar_par'])
            valores['leaves'] = max(1, cantidad)
        return {**OP.DEFAULTS['door'], **valores, 'type': 'door', 'cabinet': True,
                'side': datos.get('side', 1), 'frame_width': 0.0 if valores['cabinet_mode'] == 'tabique' else 0.02,
                'frame_depth': 0.05}

    vista = carpentry_preview(muestra, float(datos.get('_wall_thickness', 0.1)))

    def actualizar():
        try:
            valores = leer()
        except ValueError:
            return
        for campo in campos:
            visible = campo.visible(valores)
            if campo.clave in ('width', 'leaves') and valores['cabinet_mode'] == 'tabique':
                visible = False
            controles[campo.clave].setVisible(visible)
            etiqueta = formulario.labelForField(controles[campo.clave])
            if etiqueta is not None:
                etiqueta.setVisible(visible)
        vista.update()

    for control in controles.values():
        for nombre in ('currentIndexChanged', 'editTextChanged', 'valueChanged', 'toggled', 'textChanged'):
            senal = getattr(control, nombre, None)
            if senal is not None:
                senal.connect(actualizar)
    disposicion.addLayout(formulario)
    disposicion.addWidget(QLabel('Vista previa con la altura prevista del muro; al designar se usa su altura real.'))
    disposicion.addWidget(vista)
    disposicion.addWidget(botones)
    ficha._arq = {**controles, 'preview': vista}
    from PySide6.QtWidgets import QMessageBox

    def aceptar():
        try:
            leer()
        except ValueError as error:
            QMessageBox.warning(ficha, 'Armario', str(error))
            return
        ficha.accept()

    botones.accepted.disconnect()
    botones.accepted.connect(aceptar)
    actualizar()
    return ficha, leer


def _front_record(spec, rec):
    return {**rec, 'cabinet':False, 'cabinet_mode':'nicho', 'niche_depth':.05}


def symbols(spec, rec):
    if rec.get('cabinet_mode')!='adosado': return _niche_symbols(spec,rec)
    lo,hi=OP.cut_band(spec,rec);delta=rec['side']*rec['niche_depth']
    def moved(p):return (p[0]+spec.n[0]*delta,p[1]+spec.n[1]*delta)
    out=[('poly',footprint(spec,rec),True)]
    for g in _niche_symbols(spec,_front_record(spec,rec)):
        if g[0]=='line':out.append(('line',moved(g[1]),moved(g[2])))
        elif g[0]=='poly':out.append(('poly',[moved(p) for p in g[1]],g[2]))
        else:out.append(('arc',moved(g[1]),*g[2:]))
    return out


def parts(spec, rec, base):
    if rec.get('cabinet_mode')!='adosado':return _niche_parts(spec,rec,base)
    OP.cut_band(spec,rec)
    delta=rec['side']*rec['niche_depth'];out=[]
    for part in _niche_parts(spec,_front_record(spec,rec),base):
        if 'prism' in part:
            outer,holes,p,q=part['prism']
            out.append({**part,'prism':(outer,holes,p+delta,q+delta)})
        else:
            a,b,p,q,z0,z1=part['box']
            trasladada = {**part, 'box': (a, b, p + delta, q + delta, z0, z1)}
            if 'boxes' in part:
                trasladada['boxes'] = [(a, b, p + delta, q + delta, z0, z1)
                                       for a, b, p, q, z0, z1 in part['boxes']]
                trasladada['axis'] = tuple((s, fondo + delta) for s, fondo in part['axis'])
                if 'axis3' in part:
                    trasladada['axis3'] = tuple((s, fondo + delta, z) for s, fondo, z in part['axis3'])
            out.append(trasladada)
    return out


def piezas_con_maletero(especificacion, registro, base):
    """Dos filas alineadas de un mismo frente; el travesaño no solapa las hojas."""
    division = float(registro['altura_division'])
    altura = float(registro['height'])
    if not 0.06 < division < altura - 0.06:
        raise ValueError('La división del maletero no cabe en el frente')
    inferior = dict(registro, maletero=False, height=division - 0.01)
    superior = dict(registro, maletero=False, _pull_horizontal=True, height=altura - division - 0.01,
                    sill=float(registro['sill']) + division + 0.01)
    piezas = OP.carpentry_parts(especificacion, inferior, base)
    altas = OP.carpentry_parts(especificacion, superior, base)
    for pieza in altas:
        pieza['name'] = 'Maletero: ' + pieza['name']
    piezas.extend(altas)
    ancho0 = float(registro['offset'])
    ancho1 = ancho0 + float(registro['width'])
    fondo0, fondo1 = OP.frame_band(especificacion, inferior)
    cota = float(base) + float(registro['sill']) + division
    piezas.append({'name': 'División del maletero', 'role': 'frame',
                   'material': OP.part_material(registro, 'frame'),
                   'box': (ancho0, ancho1, fondo0, fondo1, cota - 0.01, cota + 0.01)})
    return piezas


def footprint(spec, rec):
    from .geom import polygon as P
    lo,hi=banda_cuerpo(spec,rec);s=rec['offset'];end=s+rec['width']
    return P.ccw([spec.point(s,lo),spec.point(end,lo),spec.point(end,hi),spec.point(s,hi)])


def body_parts(spec,rec,base):
    """Five disjoint panels; fronts are separate IfcDoor geometry."""
    lo,hi=banda_cuerpo(spec,rec);t=min(.018,rec['width']/8,rec['height']/8)
    if rec['side']>0: hi-=.05
    else:lo+=.05
    a,b=rec['offset'],rec['offset']+rec['width'];z0=base+rec['sill'];z1=z0+rec['height']
    back=(lo,lo+t) if rec['side']>0 else (hi-t,hi)
    return [(a,a+t,lo,hi,z0,z1),(b-t,b,lo,hi,z0,z1),
            (a+t,b-t,lo,hi,z0,z0+t),(a+t,b-t,lo,hi,z1-t,z1),
            (a+t,b-t,*back,z0+t,z1-t)]


def body_element(spec, rec, wall, level):
    from .exchange import crear_elemento as _element
    from .geom import polygon as P
    from .geom import solids as S
    cells=[];volume=0.;base=float(wall.get('base',0))
    for a,b,lo,hi,z0,z1 in body_parts(spec,rec,base):
        poly=P.ccw([spec.point(a,lo),spec.point(b,lo),spec.point(b,hi),spec.point(a,hi)])
        cells.append((poly,(z0,z1)));volume+=(b-a)*(hi-lo)*(z1-z0)
    faces=S.boundary(cells)
    m={'name':'Cuerpo de '+(rec.get('name')or'Armario fijo'), 'base':base+rec['sill'],
       'height':rec['height'],'material':rec.get('body_material')or'Madera'}
    area=abs(P.area(footprint(spec,rec)))
    el=_element(rec['id']+'-cuerpo','IfcBuildingElementProxy',m,faces,volume,area,level)
    el.update(host=wall['id'],enums={'PredefinedType':'USERDEFINED'},attributes={'ObjectType':'ARMARIO_FIJO'})
    el['params'].update(cabinet_id=rec['id'],cabinet_mode=rec.get('cabinet_mode','adosado'),width=rec['width'],depth=rec['niche_depth'])
    el['psets']['ARQ_Armario']={'ArmarioFijo':True,'Muro':wall['id'],'SourceId':rec['id'],'SuperficieOcupada':area}
    el['quantities']={'NetVolume':volume,'Height':rec['height'],'NetFloorArea':area}
    el['footprint']=[[footprint(spec,rec),[]]]
    return el


def placed(drawing,skip=()):
    from .architectural import metadata
    if not any((metadata(e)or{}).get('cabinet_mode')in('adosado','tabique') for e in entidades_de_orden(drawing)):return []
    from .exchange import read_model
    from .geom.junctions import walls_from_records
    walls,_,openings,_=read_model(drawing,skip=skip,strict=False)
    records=dict(walls);specs={w.id:w for w in walls_from_records(walls)};out=[]
    for rec in openings:
        if rec.get('cabinet_mode')not in('adosado','tabique') or rec['wall_id']not in specs:continue
        wall=records[rec['wall_id']];poly=footprint(specs[rec['wall_id']],rec)
        z0=float(wall.get('base',0))+rec['sill']
        out.append((poly,z0,z0+rec['height'],rec['id']))
    return out


def banda_cuerpo(especificacion, registro):
    """El vano atraviesa el muro; el cuerpo ocupa el fondo tras la cara de acceso."""
    if registro.get('cabinet_mode') != 'tabique':
        return OP.cut_band(especificacion, registro)
    fondo = float(registro['niche_depth'])
    if registro.get('side', 1) > 0:
        return especificacion.hi - fondo, especificacion.hi
    return especificacion.lo, especificacion.lo + fondo


def red_recintos(resultado, dibujo):
    """Solo la detección de recintos ve el paso del frente; los sólidos no cambian."""
    from .architectural import metadata

    from .indice_orden import actual

    indice = actual(dibujo)
    frentes = (indice.frentes if indice is not None else
               [metadata(e) for e in dibujo.modelspace()
                if (metadata(e) or {}).get('cabinet_mode') == 'tabique'])
    return red_recintos_desde_registros(resultado, frentes)


def red_recintos_desde_registros(resultado, frentes):
    """El mismo paso de los frentes para lectores sin un documento del editor."""
    from copy import copy
    from .geom import polygon as P

    if not frentes:
        return resultado
    if getattr(resultado, 'local', None) is not None:
        # El paso se recorta junto al origen local: su registro va referido al muro.
        from .geom.origen_local import entregar
        return entregar(red_recintos_desde_registros(resultado.local, frentes), resultado.origen,
                        resultado.specs, getattr(resultado, 'virtual_partitions', None))
    salida = copy(resultado)
    salida.walls = dict(resultado.walls)
    for registro in frentes:
        identidad = registro['wall_id']
        if identidad not in salida.walls or identidad not in resultado.specs:
            continue
        geometria = dict(salida.walls[identidad])
        piezas = geometria['pieces']
        for recorte in P.convex_parts(OP.cut_polygon(resultado.specs[identidad], registro)):
            piezas = [parte for pieza in piezas for parte in P.convex_difference(pieza, recorte)]
        geometria.update(pieces=piezas, loops=P.merge(piezas), area=sum(P.area(p) for p in piezas))
        salida.walls[identidad] = geometria
    if hasattr(resultado, '_components'):
        del salida._components
    redes = getattr(resultado, 'vertical_networks', None)
    if redes is not None:
        salida.vertical_networks = [(cotas, red_recintos_desde_registros(red, frentes)) for cotas, red in redes]
    return salida


def aplicar_tabla(contexto, filas):
    """Los cambios de la tabla usan la misma edición que la ficha y la selección."""
    from .architectural import metadata
    from .arq_properties import opening_change
    from .transactions import SafeArchitecturalCommand, apply_architectural_change

    cambios = []
    anfitriones = None
    for entidad, opciones in filas:
        registro = metadata(entidad)
        if all(registro.get(k) == v or (k == 'altura_division' and isinstance(v, (int, float))
                                         and abs(v - float(registro.get(k) or 0)) <= 5e-7)
               for k, v in opciones.items()):
            continue            # fila sin cambios: no se reescribe ni se reajusta su frente (TAREA 4, B3)
        valores = dict(registro)
        for clave in ('operation', 'maletero', 'altura_division'):
            if clave in opciones:
                valores[clave] = opciones[clave]
        if not registro.get('cabinet'):
            raise ValueError('La tabla solo modifica armarios')
        if registro.get('cabinet_mode') != 'tabique':
            from .exchange import read_model
            from .geom.junctions import walls_from_records

            if anfitriones is None:
                registros, _pilares, _huecos, _avisos = read_model(entidad.doc, strict=False)
                anfitriones = {identidad: (datos, especificacion)
                               for (identidad, datos), especificacion
                               in zip(registros, walls_from_records(registros))}
            if registro['wall_id'] not in anfitriones:
                raise ValueError('No se encuentra el muro del armario')
            muro, especificacion = anfitriones[registro['wall_id']]
            # La tabla cambia opciones, no la altura manual de las puertas.
            # Usa el mismo límite real que la ficha antes de preparar la edición.
            valores = ajustar_frente(especificacion, valores, (), muro['height'],
                                     dibujo=entidad.doc, muro=muro)
        cambios.append(opening_change(
            entidad, valores, altura_resuelta=registro.get('cabinet_mode') != 'tabique'
        ))
    if cambios:
        apply_architectural_change(
            contexto, SafeArchitecturalCommand('ARQ tabla de armarios', cambios), kind='opening'
        )


def tabla_armarios(contexto, entidades):
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import (
        QCheckBox,
        QComboBox,
        QDoubleSpinBox,
        QTableWidget,
        QTableWidgetItem,
    )

    from .architectural import metadata
    from .bim_dialogs import crear_dialogo as _dialog

    ficha, disposicion, botones = _dialog(
        contexto, 'ARQBIM-CTEX — Tabla de armarios',
        'Cambiar apertura o maletero conserva el frente y su identidad. Actualice después la memoria.'
    )
    tabla = QTableWidget(len(entidades), 4)
    tabla.setHorizontalHeaderLabels(['Marca del frente', 'Apertura', 'Maletero', 'División (m)'])
    controles = []
    for indice, entidad in enumerate(entidades):
        registro = metadata(entidad)
        nombre = QTableWidgetItem(registro.get('mark') or registro.get('name') or 'Armario')
        nombre.setFlags(nombre.flags() & ~Qt.ItemIsEditable)
        tabla.setItem(indice, 0, nombre)
        apertura = QComboBox()
        apertura.addItem('Abatible', 'SWINGING')
        apertura.addItem('Corredera', 'SLIDING')
        apertura.setCurrentIndex(max(0, apertura.findData(registro['operation'])))
        maletero = QCheckBox()
        maletero.setChecked(registro.get('maletero', False))
        division = QDoubleSpinBox()
        division.setDecimals(6)
        division.setRange(0.06, 1000)
        division.setValue(registro.get('altura_division', 2.1))
        for columna, control in enumerate((apertura, maletero, division), 1):
            tabla.setCellWidget(indice, columna, control)
        controles.append((entidad, apertura, maletero, division))
    disposicion.addWidget(tabla)
    disposicion.addWidget(botones)
    ficha.resize(750, 430)

    def leer():
        return [(entidad, {'operation': apertura.currentData(), 'maletero': maletero.isChecked(),
                           'altura_division': division.value()})
                for entidad, apertura, maletero, division in controles]

    ficha._arq = {'tabla': tabla, 'filas': controles}
    return ficha, leer


def obstacles(drawing,record,room,items=None):
    """Fixed furniture occupying this space, in absolute coordinates."""
    from .geom import polygon as P
    items=placed(drawing) if items is None else items
    out=[]
    for poly,z0,z1,ident in items:
        if z1<=float(record.get('base',0))+1e-8 or z0>=float(record.get('base',0))+float(record['height'])-1e-8:continue
        if P.overlap_area(room['pieces'],[poly])>PRECISION_ARMARIOS:out.append((poly,z0,z1,ident))
    return out


def useful_room(room, obstacles):
    """Subtract a union, so adjoining/overlapping cabinets never double count."""
    from .geom import polygon as P
    if not obstacles:return room
    pieces=room['pieces']
    for poly,*_ in obstacles:pieces=P.subtract(pieces,poly)
    from .geom.spaces import perimetro as _perimeter
    perimeter=sum(_perimeter(loop)for outer,holes in P.merge(pieces)for loop in [outer,*holes])
    return {**room,'pieces':pieces,'area':sum(P.area(p)for p in pieces),'perimeter':perimeter}


def useful_by_criterion(room, obstacles, criterio):
    """La superficie útil del recinto según el criterio del proyecto
    (PARAMETROSARQ > General): sin la planta de los armarios si
    «descuentan», entera si «computan»."""
    return room if criterio == 'computan' else useful_room(room, obstacles)


def occupied_area(room, obstacles):
    """Planta de los armarios dentro del recinto (m²), sin contar dos veces
    los que se tocan o se solapan."""
    return room['area'] - useful_room(room, obstacles)['area'] if obstacles else 0.0


def __getattr__(name):
    if name=="CabinetTool":
        from .cabinet_tools import CabinetTool
        return CabinetTool
    raise AttributeError(name)
