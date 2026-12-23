# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: lee el contrato por ejes y separa los registros válidos de los avisos.
"""Validación sin modificar el dibujo ni depender del generador de plantas."""
import json
import math
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from .geom.soldadura import TOLERANCIA

SECCIONES = ('muros', 'huecos', 'recintos', 'separaciones_virtuales')
TIPOS = {
    'muro_exterior': ('fachada', 'Muro exterior'),
    'muro_medianero': ('medianera', 'Muro medianero'),
    # El muro de patio es envolvente (da al aire del patio): categoría de motor
    # «fachada» (IsExternal). La capa específica 02_MUROS_PATIO la lleva el
    # productor; el motor no tiene una categoría «patio» propia.
    'muro_patio': ('fachada', 'Muro de patio'),
    'tabique_interior': ('particion', 'Partición interior'),
    'tabique_ligero': ('particion', 'Partición ligera'),
    'tabique_acustico': ('particion', 'Partición acústica'),
    'tabique_humedo': ('particion', 'Partición de local húmedo'),
}
USOS = {'salon': 'Salón', 'cocina': 'Cocina', 'dormitorio': 'Dormitorio',
        'bano': 'Baño', 'aseo': 'Aseo', 'pasillo': 'Pasillo', 'garaje': 'Garaje',
        'estudio': 'Estudio', 'trastero': 'Trastero', 'estancia': 'Estancia',
        'patio': 'Patio'}


@dataclass
class Lectura:
    valido: bool = False
    cabecera: dict = field(default_factory=dict)
    muros: list = field(default_factory=list)
    huecos: list = field(default_factory=list)
    recintos: list = field(default_factory=list)
    separaciones_virtuales: list = field(default_factory=list)
    avisos: list = field(default_factory=list)
    omitidos: dict = field(default_factory=lambda: dict.fromkeys(SECCIONES, 0))


def texto(valor, campo):
    if (not isinstance(valor, str) or not valor.strip() or len(valor) > 120
            or any(ord(letra) < 32 for letra in valor)):
        raise ValueError(campo + ': texto vacío o no válido')
    return valor.strip()


def numero(valor, campo, factor=1.0, *, positivo=False):
    if type(valor) not in (int, float):
        raise ValueError(campo + ': se necesita un número finito')
    try:
        resultado = float(valor) * factor
    except OverflowError:
        raise ValueError(campo + ': se necesita un número finito') from None
    if not math.isfinite(resultado) or (positivo and resultado <= TOLERANCIA):
        raise ValueError(campo + ': medida no válida')
    return resultado


def objeto(valor, campo):
    if not isinstance(valor, dict):
        raise TypeError(campo + ': se necesita un objeto JSON')
    return valor


def eje(valor, campo, factor):
    valores = objeto(valor, campo)
    resultado = {clave: numero(valores.get(clave), campo + '.' + clave, factor)
                 for clave in ('x1', 'y1', 'x2', 'y2')}
    if math.dist((resultado['x1'], resultado['y1']),
                 (resultado['x2'], resultado['y2'])) <= TOLERANCIA:
        raise ValueError(campo + ': sus extremos coinciden')
    return resultado


def opcion(valor, opciones, campo):
    if not isinstance(valor, str) or valor not in opciones:
        raise ValueError(campo + ': valor desconocido')
    return valor


def logico(registro, campo, defecto=False):
    valor = registro.get(campo, defecto)
    if type(valor) is not bool:
        raise ValueError(campo + ': se necesita verdadero o falso')
    return valor


class _Validador:
    def __init__(self, cabecera, factor):
        self.cabecera = cabecera
        self.factor = factor
        self.muros = {}
        self.recintos = {}
        self.intervalos = {}

    def medida(self, registro, campo, defecto=None, positivo=False):
        if campo not in registro and defecto is not None:
            return defecto
        return numero(registro.get(campo), campo, self.factor, positivo=positivo)

    def nivel(self, registro):
        return texto(registro.get('nivel', self.cabecera['nivel_por_defecto']), 'nivel')

    def muro(self, registro):
        tipo = opcion(registro.get('tipo'), TIPOS, 'tipo')
        resultado = {
            'id': registro['id'], 'eje': eje(registro.get('eje'), 'eje', self.factor),
            'espesor': self.medida(registro, 'espesor', positivo=True), 'tipo': tipo,
            'referencia': opcion(registro.get('referencia', 'eje'),
                                 ('eje', 'izquierda', 'derecha'), 'referencia'),
            'cara_exterior': logico(registro, 'cara_exterior', tipo.startswith('muro_')),
            'altura': self.medida(registro, 'altura', self.cabecera['altura_muro_m'], True),
            'cota_base': self.medida(registro, 'cota_base', self.cabecera['cota_nivel_m']),
            'nivel': self.nivel(registro),
        }
        self.muros[resultado['id']] = resultado
        return resultado

    def hueco(self, registro):
        anfitrion = texto(registro.get('muro_id'), 'muro_id')
        if not isinstance(anfitrion, str) or anfitrion not in self.muros:
            raise ValueError('muro_id inexistente o muro omitido: ' + str(anfitrion))
        muro = self.muros[anfitrion]
        clase = opcion(registro.get('clase'), ('puerta', 'ventana'), 'clase')
        centro = self.medida(registro, 'center_s')
        ancho = self.medida(registro, 'ancho', positivo=True)
        alto = self.medida(registro, 'alto', positivo=True)
        contorno = muro['eje']
        longitud = math.hypot(contorno['x2'] - contorno['x1'], contorno['y2'] - contorno['y1'])
        inicio = centro - ancho / 2
        final = centro + ancho / 2
        if centro < 0 or centro > longitud or inicio < 0 or final > longitud:
            raise ValueError('center_s ± ancho/2 fuera del tramo de muro')
        antepecho = 0.0
        if clase == 'ventana':
            campo = 'sill' if 'sill' in registro else 'alfizar'
            antepecho = self.medida(registro, campo, 0.9)
        if antepecho < 0 or antepecho + alto > muro['altura'] + TOLERANCIA:
            raise ValueError('alto y antepecho fuera de la altura del muro')
        ocupados = self.intervalos.setdefault(anfitrion, [])
        if any(inicio < b - TOLERANCIA and final > a + TOLERANCIA for a, b in ocupados):
            raise ValueError('hueco solapado con otro del mismo muro')
        mano = opcion(registro.get('mano', 'izquierda'), ('izquierda', 'derecha'), 'mano')
        sentido = opcion(registro.get('sentido_apertura', 'hacia_dentro'),
                         ('hacia_dentro', 'hacia_fuera'), 'sentido_apertura')
        ocupados.append((inicio, final))
        return {'id': registro['id'], 'clase': clase, 'muro_id': anfitrion,
                'center_s': centro, 'offset': inicio, 'ancho': ancho, 'alto': alto,
                'sill': antepecho, 'mano': mano, 'sentido_apertura': sentido}

    def recinto(self, registro):
        semilla = objeto(registro.get('semilla'), 'semilla')
        resultado = {
            'id': registro['id'], 'uso': opcion(registro.get('uso'), USOS, 'uso'),
            'semilla': {clave: numero(semilla.get(clave), 'semilla.' + clave, self.factor)
                        for clave in ('x', 'y')},
            'cota': self.medida(registro, 'cota', self.cabecera['cota_nivel_m']),
            'altura': self.medida(registro, 'altura', self.cabecera['altura_muro_m'], True),
            'nivel': self.nivel(registro), 'humedo': logico(registro, 'humedo'),
            'requiere_ventana': logico(registro, 'requiere_ventana'),
        }
        if 'area_m2' in registro:
            resultado['area_m2'] = numero(registro['area_m2'], 'area_m2', self.factor ** 2,
                                         positivo=True)
        self.recintos[resultado['id']] = resultado
        return resultado

    def separacion(self, registro):
        primero = texto(registro.get('recinto_a'), 'recinto_a')
        segundo = texto(registro.get('recinto_b'), 'recinto_b')
        if (not isinstance(primero, str) or not isinstance(segundo, str)
                or primero not in self.recintos or segundo not in self.recintos
                or primero == segundo):
            raise ValueError('recinto_a o recinto_b inexistente, omitido o repetido')
        a, b = self.recintos[primero], self.recintos[segundo]
        if a['nivel'] != b['nivel'] or abs(a['cota'] - b['cota']) > TOLERANCIA:
            raise ValueError('los recintos de la separación pertenecen a cotas o niveles distintos')
        return {'id': registro['id'], 'recinto_a': primero, 'recinto_b': segundo,
                'linea': eje(registro.get('linea'), 'linea', self.factor),
                'cota': a['cota'], 'altura': min(a['altura'], b['altura']), 'nivel': a['nivel']}


def validar(datos):
    resultado = Lectura()
    try:
        cabecera = objeto(objeto(datos, 'raíz').get('cabecera'), 'cabecera')
        if cabecera.get('schema') != 'plantagen_bim_bridge':
            raise ValueError('schema desconocido')
        version_esquema = cabecera.get('schema_version')
        if version_esquema not in ('1.0.0', '1.1.0'):
            raise ValueError('schema_version desconocida')
        unidades = opcion(cabecera.get('unidades'), ('m', 'mm'), 'unidades')
        factor = 0.001 if unidades == 'mm' else 1.0
        variante = cabecera.get('variante', 'sin_variante')
        if type(variante) not in (int, str) or (isinstance(variante, str) and len(variante) > 120):
            raise ValueError('variante no válida')
        resultado.cabecera = {
            'schema': 'plantagen_bim_bridge', 'schema_version': version_esquema, 'unidades': 'm',
            'altura_muro_m': numero(cabecera.get('altura_muro_m', 2.7 / factor),
                                   'altura_muro_m', factor, positivo=True),
            'cota_nivel_m': numero(cabecera.get('cota_nivel_m', 0), 'cota_nivel_m', factor),
            'nivel_por_defecto': texto(cabecera.get('nivel_por_defecto', 'planta_baja'), 'nivel'),
            'variante': variante,
        }
    except (TypeError, ValueError) as error:
        resultado.avisos.append('Cabecera: ' + str(error))
        return resultado
    resultado.valido = True
    if unidades == 'mm':
        resultado.avisos.append('Unidades mm declaradas: todas las longitudes se convierten a m.')
    listas = {}
    for seccion in SECCIONES:
        lista = datos.get(seccion, [])
        if not isinstance(lista, list):
            resultado.avisos.append(seccion + ': se necesita una lista de registros')
            lista = []
        listas[seccion] = lista
    identidades = Counter(r['id'].strip() for lista in listas.values() for r in lista
                          if isinstance(r, dict) and isinstance(r.get('id'), str))
    validador = _Validador(resultado.cabecera, factor)
    funciones = (validador.muro, validador.hueco, validador.recinto, validador.separacion)
    for seccion, normalizar in zip(SECCIONES, funciones):
        for indice, entrada in enumerate(listas[seccion], 1):
            identidad = str(entrada.get('id', indice)) if isinstance(entrada, dict) else str(indice)
            try:
                registro = dict(objeto(entrada, seccion))
                registro['id'] = texto(registro.get('id'), 'id')
                if identidades[registro['id']] > 1:
                    raise ValueError('id duplicado; se omiten todas sus apariciones')
                getattr(resultado, seccion).append(normalizar(registro))
            except (TypeError, ValueError) as error:
                resultado.omitidos[seccion] += 1
                resultado.avisos.append(f'{seccion} {identidad}: {error}')
    return resultado


def _objeto_sin_duplicados(pares):
    resultado = {}
    for clave, valor in pares:
        if clave in resultado:
            raise ValueError('Clave JSON duplicada: ' + clave)
        resultado[clave] = valor
    return resultado


def _constante_no_valida(_valor):
    raise ValueError('El JSON contiene un número no finito')


#: Tope del JSON de una planta generada.
MAXIMO_JSON = 32 * 1024 * 1024


def leer(ruta):
    from .lectura_acotada import leer_fichero

    try:
        texto = leer_fichero(ruta, MAXIMO_JSON, 'El JSON').decode('utf-8-sig')
        datos = json.loads(texto, object_pairs_hook=_objeto_sin_duplicados,
                           parse_constant=_constante_no_valida)
    except RecursionError:
        return Lectura(avisos=['No se pudo leer el JSON: está anidado en exceso'])
    except (OSError, UnicodeError, ValueError) as error:
        return Lectura(avisos=['No se pudo leer el JSON: ' + str(error)])
    return validar(datos)
