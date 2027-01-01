# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: impide que crezcan las excepciones de capas, lecturas, privacidad y perfiles.
import ast
import hashlib
import json
from pathlib import Path
import warnings

import pytest

from tests.excepciones_arquitectura_v14977 import RESUELTAS
from tests import guardas_arquitectura as G

INICIAL = Path(__file__).with_name('datos') / 'v14977_guardas_iniciales.json'
SHA_INICIAL = '30f97aa71a296a290e990dddf22e511bffc0d5b237021273aef67169badcb884'


@pytest.fixture(scope='module')
def excepciones_iniciales():
    datos = INICIAL.read_bytes()
    assert hashlib.sha256(datos).hexdigest() == SHA_INICIAL, (
        'El inventario inicial no se regenera para admitir una dependencia nueva')
    return json.loads(datos)


@pytest.fixture(scope='module')
def inventario_actual():
    return G.inventario()


@pytest.mark.parametrize('clase', ('capas', 'privados', 'lecturas'))
def test_solo_menguan_las_excepciones(clase, excepciones_iniciales, inventario_actual):
    entradas = excepciones_iniciales[clase]
    iniciales = {tuple(entrada['clave']) for entrada in entradas}
    assert len(entradas) == len(iniciales)
    assert all(entrada['motivo'].strip() for entrada in entradas)
    assert RESUELTAS[clase] <= iniciales, 'No se puede inventar una excepción resuelta'
    permitidas = iniciales - RESUELTAS[clase]
    actuales = inventario_actual[clase]
    nuevas = actuales - permitidas
    assert not nuevas, f'{clase}: dependencias nuevas: {sorted(nuevas)}'
    assert not permitidas - actuales, (
        f'{clase}: retire de las excepciones lo ya saneado: {sorted(permitidas - actuales)}')


@pytest.mark.parametrize('texto', (
    'from ..superior import ejecutar',
    'from arquitectura_ingecad.superior import ejecutar',
    'import arquitectura_ingecad.superior as servicio',
    'from .. import superior',
))
def test_una_importacion_superior_nueva_se_detecta(texto):
    actual = G.dependencias_superiores(
        ast.parse(texto), 'arquitectura_ingecad/geom/prueba.py',
        {'arquitectura_ingecad.superior', 'arquitectura_ingecad.geom'})
    assert actual == {('arquitectura_ingecad/geom/prueba.py', 'arquitectura_ingecad.superior')}


def test_los_modulos_geometricos_pueden_importarse_entre_si():
    arbol = ast.parse('from .polygon import area\nfrom .. import geom')
    assert not G.dependencias_superiores(
        arbol, 'arquitectura_ingecad/geom/prueba.py',
        {'arquitectura_ingecad.geom', 'arquitectura_ingecad.geom.polygon'})


@pytest.mark.parametrize('texto', (
    'from .motor import _interno',
    'from .motor import _interno as ejecutar',
    'from . import motor as m\nm._interno()',
    'import arquitectura_ingecad.motor as m\nm._interno()',
))
def test_el_acceso_privado_se_detecta_tambien_con_alias(texto):
    assert G.simbolos_privados(ast.parse(texto), 'arquitectura_ingecad/cliente.py',
                              {'arquitectura_ingecad.motor'}) == {
        ('arquitectura_ingecad/cliente.py', 'arquitectura_ingecad.motor', '_interno')}


def test_los_alias_locales_de_funciones_publicas_no_son_acceso_privado():
    arbol = ast.parse('from .motor import ejecutar as _local\n_local()')
    assert not G.simbolos_privados(arbol, 'arquitectura_ingecad/cliente.py',
                                  {'arquitectura_ingecad.motor'})


def test_detecta_el_metodo_privado_de_un_objeto_construido_en_otro_modulo():
    ruta = 'arquitectura_ingecad/cliente.py'
    arbol = ast.parse('from .motor import Camara\nobjeto = Camara()\nobjeto._imagen()')
    actual = G.simbolos_privados(arbol, ruta, {'arquitectura_ingecad.motor'},
                                 {'arquitectura_ingecad.motor.Camara'})
    assert actual == {(ruta, 'arquitectura_ingecad.motor.Camara', '_imagen')}


@pytest.mark.parametrize('texto', (
    'def leer(ruta):\n return ruta.read_bytes()',
    'def leer(ruta):\n return ruta.read_text(encoding="utf-8")',
    'def leer(ruta):\n return open(ruta).read()',
    'def leer(ruta):\n with open(ruta) as f:\n  return f.read()',
    'import json as j\ndef leer(ruta):\n return j.load(ruta)',
    'from json import loads as parse\ndef leer(ruta):\n return parse(ruta.read_text())',
))
def test_una_lectura_sin_tope_nueva_se_detecta(texto):
    assert G.lecturas_externas(ast.parse(texto), 'arquitectura_ingecad/lector.py')


def test_una_copia_json_en_memoria_no_se_confunde_con_una_ruta():
    arbol = ast.parse('import json\ndef copiar(origen):\n return json.loads(json.dumps(origen))')
    assert not G.lecturas_externas(arbol, 'arquitectura_ingecad/copia.py')


def _literal(archivo, constante):
    arbol = ast.parse((G.RAIZ / 'arquitectura_ingecad' / archivo).read_text(encoding='utf-8'))
    for nodo in arbol.body:
        if isinstance(nodo, ast.Assign):
            if any(isinstance(t, ast.Name) and t.id == constante for t in nodo.targets):
                return ast.literal_eval(nodo.value)
    raise AssertionError('No se encuentra ' + constante + ' en ' + archivo)


def test_las_tres_tablas_normativas_tienen_las_mismas_provincias():
    zonas = _literal('zonas_climaticas.py', 'TABLA')
    mensual = _literal('clima_mensual.py', 'MENSUAL')
    agua = _literal('acs_he4.py', 'AGUA_FRIA')
    assert set(zonas) == set(mensual) == set(agua)
    assert all(len(valores[2]) == len(valores[3]) == 12 for valores in mensual.values())
    assert all(len(valores[1]) == 12 for valores in agua.values())


def test_cada_orden_tiene_una_decision_explicita_de_perfil(excepciones_iniciales):
    from arquitectura_ingecad import perfiles
    from scripts.inventario_ordenes import generar

    ordenes = {dato['orden'].lstrip('-') for dato in generar()['ordenes']}
    planos = set(excepciones_iniciales['ordenes_2d'])
    assert not planos & perfiles.MINIMO.keys()
    assert not ordenes - (planos | perfiles.MINIMO.keys()), 'Hay órdenes sin perfil decidido'
    assert not planos - ordenes, 'Retire de la lista las órdenes que ya no se registran'


def avisar_firmas(actuales, iniciales):
    for clave, cantidad in sorted(actuales.items()):
        if cantidad > iniciales.get(clave, 12):
            warnings.warn(f'Firma larga: {clave}, {cantidad} parámetros; agrupe un contexto',
                          UserWarning, stacklevel=2)


def test_las_firmas_largas_nuevas_avisan_sin_bloquear(
    excepciones_iniciales, inventario_actual,
):
    permitidas = {tuple(dato['clave']): dato['parametros']
                 for dato in excepciones_iniciales['firmas']}
    avisar_firmas(inventario_actual['firmas'], permitidas)


def test_el_aviso_de_firma_no_se_pierde_por_la_lista_de_excepciones():
    clave = ('modulo.py', 'funcion')
    with pytest.warns(UserWarning, match='13 parámetros'):
        avisar_firmas({clave: 13}, {})
    with pytest.warns(UserWarning, match='15 parámetros'):
        avisar_firmas({clave: 15}, {clave: 14})
