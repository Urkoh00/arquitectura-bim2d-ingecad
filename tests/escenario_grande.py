# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: edificio sintético determinista de seis plantas, cuatro viviendas y dos zonas comunes por planta.
"""Banco de medida, no proyecto ni justificación normativa.

Cada planta contiene 100 muros, 52 carpinterías y 42 recintos. Los recintos
se obtienen del motor por las caras interiores, nunca por los ejes. Las dos
escaleras son arranques representativos entre las dos primeras plantas; este
banco no pretende resolver la evacuación completa del edificio de seis plantas.
"""
from copy import deepcopy
from dataclasses import dataclass
import math
from types import SimpleNamespace
import uuid
from unittest.mock import patch

from core.commands import History
from core.document import Document

from arquitectura_ingecad import architectural as MD
from arquitectura_ingecad import architectural_v10 as A
from arquitectura_ingecad import cubiertas, cubiertas_cad, escaleras, escalera_tools
from arquitectura_ingecad import levels, parameters_arq, slabs, tipologias, wall_tools
from arquitectura_ingecad.exchange import read_model
from arquitectura_ingecad.geom import bands, spaces

NAMESPACE = uuid.UUID('c5ce6a5a-838f-48d0-8641-6bcd527638b8')
ALTO_PLANTA = 3.0
VIVIENDAS = ((0, 0), (14, 0), (0, 15), (14, 15))


@dataclass
class Edificio:
    documento: object
    contexto: object
    recintos: list
    fuentes: dict


class _Identidades:
    def __init__(self):
        self.contador = 0

    def __call__(self):
        self.contador += 1
        return uuid.uuid5(NAMESPACE, f'elemento-{self.contador}')


def nombre_de_planta(numero):
    return 'Planta baja' if numero == 0 else f'Planta {numero}'


def _segmentos():
    segmentos = {}

    def anadir(a, b):
        clave = tuple(sorted((a, b)))
        segmentos.setdefault(clave, {'a': clave[0], 'b': clave[1]})

    for x, y in VIVIENDAS:
        for dx in (0, 4, 8):
            for fila in range(5):
                anadir((x + dx, y + 3 * fila), (x + dx, y + 3 * (fila + 1)))
        for dy in (0, 15):
            for columna in range(2):
                anadir((x + 4 * columna, y + dy), (x + 4 * (columna + 1), y + dy))
        for fila in range(1, 5):
            anadir((x, y + 3 * fila), (x + 8, y + 3 * fila))
    for y in (0, 15, 30):
        anadir((8, y), (14, y))
    # Se subdividen nueve tramos largos en un encuentro real ya existente.
    # No se superponen muros para alcanzar una cifra de elementos.
    divididos = 0
    salida = []
    for segmento in segmentos.values():
        a, b = segmento['a'], segmento['b']
        if a[1] == b[1] and b[0] - a[0] == 8 and divididos < 9:
            medio = ((a[0] + b[0]) / 2, a[1])
            salida.extend(({'a': a, 'b': medio}, {'a': medio, 'b': b}))
            divididos += 1
        else:
            salida.append(segmento)
    if len(salida) != 100:
        raise ValueError('El patrón de la planta debe contener cien tramos sin duplicados')
    return salida


def _tipo_de_segmento(a, b):
    if a[0] == b[0] and a[0] in (0, 22) or a[1] == b[1] and a[1] in (0, 30):
        return 'Fachada sintética', 0.3, 'fachada'
    if a[0] == b[0] and a[0] in (8, 14) or a[1] == b[1] and a[1] == 15:
        return 'Separación sintética', 0.2, 'particion'
    return 'Partición sintética', 0.1, 'particion'


def _parametros(documento):
    valores = deepcopy(parameters_arq.load_defaults(documento))
    muros = [
        {'name': nombre, 'wall_category': categoria, 'layers': [[espesor, 'Material sintético']],
         'acustica': {'sistema': 'fabrica', 'masa_kg_m2': masa, 'RA_dBA': aislamiento,
                      'RA_tr_dBA': aislamiento, 'referencia': 'Dato sintético, sin valor de proyecto'}}
        for nombre, espesor, categoria, masa, aislamiento in (
            ('Fachada sintética', 0.3, 'fachada', 300.0, 50.0),
            ('Separación sintética', 0.2, 'particion', 220.0, 48.0),
            ('Partición sintética', 0.1, 'particion', 90.0, 38.0))]
    valores['wall_types'] = [tipologias.normalizar('muro', tipo) for tipo in muros]
    valores['opening_types'] = [tipologias.normalizar('hueco', {
        'name': nombre, 'type': clase, 'values': {},
        'acustica': {clave: 32.0, 'referencia': 'Dato sintético, sin valor de proyecto'}})
        for nombre, clase, clave in (('Puerta sintética', 'door', 'RA_dBA'),
                                    ('Ventana sintética', 'window', 'RA_tr_dBA'))]
    valores['slab_types'] = [tipologias.normalizar('forjado', {
        'name': 'Forjado sintético', 'thickness': 0.3,
        'acustica': {'masa_kg_m2': 320.0, 'RA_dBA': 54.0, 'mejora_Lw_dB': 22.0}})]
    valores['roof_types'] = [tipologias.normalizar('cubierta', {
        'name': 'Cubierta sintética', 'thickness': 0.3, 'acustica': {'RA_tr_dBA': 50.0}})]
    valores['usos'].update(tipo_edificio_cee='BloqueDeViviendaCompleto',
                          uso_dbsi='Residencial Vivienda')
    parameters_arq.SetArchitecturalDefaults(valores).do(documento)
    return valores


def _poner(documento, orden):
    orden.do(documento)
    return orden.entity


def _hueco(documento, muros, punto, clase):
    for a, b, entidad in muros:
        vertical = a[0] == b[0] == punto[0] and a[1] < punto[1] < b[1]
        horizontal = a[1] == b[1] == punto[1] and a[0] < punto[0] < b[0]
        if not (vertical or horizontal):
            continue
        ancho = 0.82 if clase == 'door' else 1.2
        orden = A.create_opening(entidad, math.dist(a, punto) - ancho / 2, ancho,
                                 0.0 if clase == 'door' else 0.9,
                                 2.1 if clase == 'door' else 1.2, kind=clase,
                                 type_name='Puerta sintética' if clase == 'door' else 'Ventana sintética')
        creada = _poner(documento, orden)
        from arquitectura_ingecad.level_layers import opening_level
        registro = MD.metadata(creada)
        nivel = opening_level(documento.doc, registro, MD.metadata(entidad))
        # El contrato hereda la planta del anfitrión; el caso la declara también en la fuente.
        registro.update(level_id=nivel['id'], level=nivel['name'])
        MD._xdata(documento.doc.modelspace(), creada, registro)
        return creada
    raise ValueError(f'No hay un tramo que aloje el hueco sintético en {punto}')


def _planta(documento, numero):
    nombre = nombre_de_planta(numero)
    cota = ALTO_PLANTA * numero
    muros = []
    for segmento in _segmentos():
        a, b = segmento['a'], segmento['b']
        tipo, espesor, categoria = _tipo_de_segmento(a, b)
        entidad = _poner(documento, A.create_wall(a, b, espesor, 2.7, base=cota,
                          level=nombre, wall_category=categoria, type_name=tipo, reference='eje'))
        muros.append((a, b, entidad))
    for x, y in VIVIENDAS:
        for fila in range(5):
            _hueco(documento, muros, (x + 4, y + 3 * fila + 1.5), 'door')
        for fila in range(1, 5):
            _hueco(documento, muros, (x + 2, y + 3 * fila), 'door')
        _hueco(documento, muros, (8 if x == 0 else 14, y + 7.5), 'door')
        for dy in (1.5, 13.5):
            _hueco(documento, muros, (0 if x == 0 else 22, y + dy), 'window')
        _hueco(documento, muros, (x + 6, 0 if y == 0 else 30), 'window')


def _recintos(documento, catalogo):
    registros, pilares, _huecos, _avisos = read_model(documento.doc)
    red = bands.solve_records(registros, pilares)
    salida = []
    for nivel in catalogo['levels']:
        cota = nivel['elevation']
        planta = spaces.network_at(red, cota)
        for indice, (x, y) in enumerate(VIVIENDAS):
            for fila in range(5):
                for columna in range(2):
                    punto = (x + 2 + 4 * columna, y + 1.5 + 3 * fila)
                    sala, motivo = spaces.space_at(planta, punto)
                    if sala is None:
                        raise ValueError(f'Recinto sintético {punto}, {nivel["name"]}: {motivo}')
                    nombre = 'Salón' if fila == 0 else 'Dormitorio' if fila == 1 else 'Estancia'
                    orden, registro = wall_tools.create_space(punto, sala, name=nombre,
                        number=len(salida) + 1, height=2.7, base=cota, level=nivel['name'])
                    registro.update(unidad_tipo='vivienda',
                                    unidad_uso=f'{nivel["name"]}, vivienda {indice + 1}')
                    _poner(documento, orden)
                    salida.append(MD.metadata(orden.entity))
        for y in (7.5, 22.5):
            sala, motivo = spaces.space_at(planta, (11, y))
            if sala is None:
                raise ValueError('Zona común sintética: ' + motivo)
            orden, registro = wall_tools.create_space((11, y), sala, name='Rellano',
                number=len(salida) + 1, height=2.7, base=cota, level=nivel['name'])
            registro.update(unidad_tipo='comun', unidad_uso='Zonas comunes')
            _poner(documento, orden)
            salida.append(MD.metadata(orden.entity))
    return salida


def crear_edificio(plantas=6, *, planta_inicial=0, regenerar=False):
    """Una planta en pruebas normales; seis solo en la medida o con la marca lenta."""
    if isinstance(plantas, bool) or not isinstance(plantas, int) or not 1 <= plantas <= 6:
        raise ValueError('Entre una y seis plantas enteras')
    with patch('uuid.uuid4', _Identidades()):
        documento = Document.new()
        documento.doc.units = 6
        documento.doc.header['$FINGERPRINTGUID'] = '{' + str(NAMESPACE).upper() + '}'
        documento.doc.header['$VERSIONGUID'] = '{' + str(NAMESPACE).upper() + '}'
        niveles = [{'id': uuid.uuid5(NAMESPACE, f'planta-{n}').hex,
                    'name': nombre_de_planta(n), 'elevation': ALTO_PLANTA * n}
                   for n in range(planta_inicial, planta_inicial + plantas)]
        catalogo = levels.validate({'schema': 1, 'active': niveles[0]['id'], 'levels': niveles})
        levels.StoreCatalog(catalogo).do(documento)
        valores = _parametros(documento)
        for numero in range(planta_inicial, planta_inicial + plantas):
            _planta(documento, numero)
        recintos = _recintos(documento, catalogo)
        contorno = [(-0.15, -0.15), (22.15, -0.15), (22.15, 30.15), (-0.15, 30.15)]
        for nivel in catalogo['levels']:
            entidad = _poner(documento, slabs.create(contorno, thickness=0.3,
                top=nivel['elevation'], level=nivel['name'], name='Forjado sintético'))
            registro = MD.metadata(entidad)
            registro['tipologia'] = valores['slab_types'][0]['id']
            MD._xdata(documento.doc.modelspace(), entidad, registro)
        ultimo = catalogo['levels'][-1]
        cubierta = cubiertas.crear_fuente(contorno, nivel_id=ultimo['id'], desfase=3.0,
                                          modo='flat', pendiente=0.0)
        cubierta['tipologia'] = valores['roof_types'][0]['id']
        _poner(documento, cubiertas_cad.crear(cubierta))
        primero = catalogo['levels'][0]
        for y in (3.0, 18.0):
            datos = escaleras.registro((9, y), 0, {'stair_type': 'u', 'rise': 3.0,
                'risers': 18, 'base': primero['elevation']})
            datos.update(level_id=primero['id'], level=primero['name'])
            _poner(documento, escalera_tools.CrearEscalera(datos))
        historial = History(documento)
        contexto = SimpleNamespace(document=documento, execute=historial.execute, echo=lambda _texto: None)
        from arquitectura_ingecad.level_layers import RouteLevels
        # La construcción por lotes aplica el mismo enrutado que las órdenes interactivas.
        RouteLevels().do(documento)
        if regenerar:
            from arquitectura_ingecad.wall_network import RegenerateContoursCommand
            historial.execute(RegenerateContoursCommand())
        fuentes = {}
        for entidad in documento.doc.modelspace():
            registro = MD.metadata(entidad) or {}
            if registro.get('id'):
                fuentes[registro['id']] = entidad
        recintos = [MD.metadata(entidad) for entidad in fuentes.values()
                    if MD.metadata(entidad)['kind'] == 'space']
        return Edificio(documento, contexto, recintos, fuentes)
