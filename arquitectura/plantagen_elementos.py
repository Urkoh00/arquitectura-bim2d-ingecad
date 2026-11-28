# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: huecos, separaciones y recintos reutilizan los lectores y motores arquitectónicos.
import math

from . import particiones_virtuales as virtuales
from .architectural import metadata
from .architectural_v10 import create_opening
from .capas_envolvente import lados_del_modelo
from .exchange import read_model, read_spaces
from .geom import bands, spaces
from .geom.soldadura import TOLERANCIA
from .plantagen_lectura import USOS
from .plantagen_modelo import ElementoConOrigen
from .space_envelope import boundaries, outline, resolve
from .wall_tools import create_space


def red_del_documento(contexto):
    if contexto.red is None:
        dibujo = contexto.documento.doc
        muros, pilares, _huecos, _avisos = read_model(dibujo, strict=False)
        resultado = bands.solve_records(muros, pilares, virtuales.read(dibujo))
        from .cabinets import red_recintos
        contexto.red = red_recintos(resultado, dibujo)
    return contexto.red


def preparar_separaciones(contexto):
    ordenes = []
    for registro in contexto.datos.separaciones_virtuales:
        eje = registro['linea']
        orden = virtuales.create([(eje['x1'], eje['y1']), (eje['x2'], eje['y2'])],
                                 name='Separación virtual')
        propiedades = contexto.propiedades(registro, base=registro['cota'])
        propiedades['height'] = registro['altura']
        ordenes.append(ElementoConOrigen(orden, propiedades))
    return ordenes


def _apertura(registro, muro, lados):
    if muro.get('wall_category') in ('fachada', 'medianera'):
        exterior = lados.get(muro['id'])
        if exterior not in ('izquierda', 'derecha'):
            raise ValueError('la geometría no determina la cara interior del muro; revise el hueco')
        interior = -1 if exterior == 'izquierda' else 1
    else:
        # El contrato no identifica el recinto interior de una partición: se
        # conserva una convención explícita respecto al eje, nunca una cara inferida.
        interior = 1
    lado = interior if registro['sentido_apertura'] == 'hacia_dentro' else -interior
    bisagra = 0 if registro['mano'] == 'izquierda' else 1
    return lado, bisagra


def preparar_huecos(contexto):
    ordenes = []
    dibujo = contexto.documento.doc
    anfitriones = {datos['id']: entidad for entidad in dibujo.modelspace()
                  if (datos := metadata(entidad) or {}).get('kind') == 'wall'}
    lados = lados_del_modelo(red_del_documento(contexto), read_spaces(dibujo))
    por_id = {registro['id']: registro for registro in contexto.datos.muros}
    for registro in contexto.datos.huecos:
        anfitrion = anfitriones.get('PG-' + registro['muro_id'])
        if anfitrion is None:
            contexto.informe.omitir('huecos', registro, 'el muro no se pudo crear')
            continue
        try:
            datos_muro = metadata(anfitrion)
            lado, bisagra = _apertura(registro, datos_muro, lados)
            nombre = 'Puerta' if registro['clase'] == 'puerta' else 'Ventana'
            orden = create_opening(anfitrion, offset=registro['offset'], width=registro['ancho'],
                                   sill=registro['sill'], height=registro['alto'],
                                   kind=registro['clase'], side=lado, hinge=bisagra,
                                   name=nombre, type_name=nombre + ' genérica', material='Genérico')
        except ValueError as error:
            contexto.informe.omitir('huecos', registro, str(error))
            continue
        propiedades = contexto.propiedades(registro, nivel=por_id[registro['muro_id']]['nivel'])
        propiedades.update(mano_origen=registro['mano'], sentido_origen=registro['sentido_apertura'])
        ordenes.append(ElementoConOrigen(orden, propiedades))
    return ordenes


def _mismo_anillo(primero, segundo):
    if len(primero) != len(segundo):
        return False
    for puntos in (list(segundo), list(reversed(segundo))):
        for inicio in range(len(puntos)):
            if all(math.dist(punto, puntos[(inicio + indice) % len(puntos)]) <= TOLERANCIA
                   for indice, punto in enumerate(primero)):
                return True
    return False


def _mismo_recinto(primero, segundo):
    if (not _mismo_anillo(primero['outer'], segundo['outer'])
            or len(primero['holes']) != len(segundo['holes'])):
        return False
    restantes = list(segundo['holes'])
    for hueco in primero['holes']:
        indice = next((i for i, otro in enumerate(restantes) if _mismo_anillo(hueco, otro)), None)
        if indice is None:
            return False
        restantes.pop(indice)
    return True


def preparar_recintos(contexto):
    ordenes = []
    resultado = red_del_documento(contexto)
    dibujo = contexto.documento.doc
    limites = boundaries(dibujo)
    ocupados = []
    for entidad in dibujo.modelspace():
        datos = metadata(entidad) or {}
        if datos.get('kind') == 'space':
            try:
                region, _motivo = outline(datos, resultado, entidad)
            except ValueError:
                continue
            if region is not None:
                ocupados.append((float(datos.get('base', 0)), region))
    for registro in contexto.datos.recintos:
        semilla = (registro['semilla']['x'], registro['semilla']['y'])
        try:
            region, motivo = spaces.space_at(
                spaces.network_at(resultado, registro['cota']), semilla,
                partitions=virtuales.segments_at(resultado.virtual_partitions, registro['cota']))
            if region is None:
                if motivo == 'muro':
                    raise ValueError('la semilla está dentro de un muro o pilar')
                raise ValueError('la semilla no pertenece a una estancia cerrada')
            if any(abs(cota - registro['cota']) <= TOLERANCIA and _mismo_recinto(region, otra)
                   for cota, otra in ocupados):
                raise ValueError('la semilla pertenece a un recinto ya existente')
            nivel = contexto.niveles[registro['nivel']]
            orden, datos = create_space(
                semilla, region, name=USOS[registro['uso']], number=registro['id'],
                height=registro['altura'], base=registro['cota'], use=registro['uso'],
                level=nivel['name'], level_id=nivel['id'], height_mode='auto', boundary_mode='walls')
            resolve(datos, region, limites)
        except ValueError as error:
            contexto.informe.omitir('recintos', registro, str(error))
            continue
        propiedades = contexto.propiedades(registro, base=registro['cota'])
        propiedades.update(humedo=registro['humedo'], requiere_ventana=registro['requiere_ventana'])
        if 'area_m2' in registro:
            propiedades['area_origen_m2'] = registro['area_m2']
        ordenes.append(ElementoConOrigen(orden, propiedades))
        ocupados.append((registro['cota'], region))
    return ordenes
