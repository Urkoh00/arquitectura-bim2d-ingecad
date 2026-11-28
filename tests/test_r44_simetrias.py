# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la simetría nativa debe conmutar con la regeneración de planta y bandas.
import json
import math
from copy import deepcopy

import pytest
from core import actions, commands
from ezdxf.math import Matrix44
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union

from tests.aceptacion_planos2d import Sesion, cargar_perfil, estado, modulo

SPEC = cargar_perfil()


@pytest.fixture
def reactor():
    for elemento in SPEC.reactors:
        commands.register_reactor(elemento, 'r44-simetrias')
    yield
    commands.unregister_reactors('r44-simetrias')


def reflexion(nombre):
    centro = (2.0, 1.0)
    angulo = {'horizontal': 0.0, 'vertical': math.pi / 2,
              '37grados': math.radians(37), 'propio': math.atan2(2, 4),
              'perpendicular': math.atan2(2, 4) + math.pi / 2}[nombre]
    extremo = (centro[0] + math.cos(angulo), centro[1] + math.sin(angulo))
    matriz = Matrix44.chain(
        Matrix44.translate(-centro[0], -centro[1], 0), Matrix44.z_rotate(-angulo),
        Matrix44.scale(1, -1, 1), Matrix44.z_rotate(angulo),
        Matrix44.translate(*centro, 0),
    )
    return centro, extremo, matriz


def transformar(punto, matriz):
    return tuple(matriz.transform((*punto[:2], 0)))[:2]


def contornos(sesion, matriz=None):
    lineas = []
    for entidad in sesion.document.doc.modelspace():
        if (sesion.datos(entidad) or {}).get('kind') not in ('junction_edge', 'opening_symbol'):
            continue
        if entidad.dxftype() == 'LINE':
            puntos = [tuple(entidad.dxf.start)[:2], tuple(entidad.dxf.end)[:2]]
        elif entidad.dxftype() == 'ARC':
            inicio = math.radians(entidad.dxf.start_angle)
            barrido = math.radians((entidad.dxf.end_angle - entidad.dxf.start_angle) % 360)
            puntos = [(entidad.dxf.center.x + entidad.dxf.radius * math.cos(inicio + barrido * i / 128),
                       entidad.dxf.center.y + entidad.dxf.radius * math.sin(inicio + barrido * i / 128))
                      for i in range(129)]
        elif entidad.dxftype() == 'LWPOLYLINE':
            puntos = list(entidad.get_points('xy'))
            if entidad.closed:
                puntos.append(puntos[0])
        else:
            continue
        if matriz is not None:
            puntos = [transformar(punto, matriz) for punto in puntos]
        lineas.append(LineString(puntos))
    return unary_union(lineas)


def bandas(sesion, matriz=None):
    registros = [(sesion.datos(entidad)['id'], sesion.datos(entidad))
                 for entidad in sesion.entidades('wall')]
    resultado = modulo('geom.bands').solve_records(registros, [])
    franjas = {}
    for identificador, geometria in resultado.walls.items():
        for inferior, superior, franja in geometria['bands']:
            piezas = franja['pieces']
            if matriz is not None:
                piezas = [[transformar(punto, matriz) for punto in pieza] for pieza in piezas]
            poligonos = [Polygon(pieza) for pieza in piezas]
            union = unary_union(poligonos)
            assert sum(poligono.area for poligono in poligonos) - union.area < 1e-8
            franjas[identificador, inferior, superior] = union
    for inferior, superior in {(clave[1], clave[2]) for clave in franjas}:
        piezas = [poligono for clave, poligono in franjas.items()
                  if clave[1:] == (inferior, superior)]
        assert sum(p.area for p in piezas) - unary_union(piezas).area < 1e-8
    return franjas


def modelo_3d(sesion, matriz=None):
    contrato = modulo('exchange').build(sesion.document.doc)
    resultado = {}
    for elemento in contrato['elements']:
        vertices = [punto for cara in elemento['faces']
                    for contorno in [cara['outer'], *cara['holes']] for punto in contorno]
        if matriz is not None:
            vertices = [tuple(matriz.transform(punto)) for punto in vertices]
        resultado[elemento['id']] = (elemento['ifc_class'], elemento['volume'], vertices)
    return resultado


def comparar_solidos(actual, esperado):
    assert actual.keys() == esperado.keys()
    for identificador, (clase, volumen, vertices) in esperado.items():
        nueva_clase, nuevo_volumen, nuevos_vertices = actual[identificador]
        assert nueva_clase == clase
        assert nuevo_volumen == pytest.approx(volumen, abs=1e-8, rel=0)
        assert vertices and nuevos_vertices
        # Dos sentidos evitan aceptar una pieza perdida o una cara añadida.
        for primera, segunda in ((vertices, nuevos_vertices), (nuevos_vertices, vertices)):
            assert max(min(math.dist(punto, otro) for otro in segunda)
                       for punto in primera) < 1e-7


def comparar_estado(actual, esperado):
    """XDATA y recursos exactos; coordenadas nativas con tolerancia, sin cuantizarlas."""
    def entidad_igual(primera, segunda):
        etiquetas_a = json.loads(primera)
        etiquetas_b = json.loads(segunda)
        if len(etiquetas_a) != len(etiquetas_b):
            return False
        for (codigo_a, valor_a), (codigo_b, valor_b) in zip(etiquetas_a, etiquetas_b):
            if codigo_a != codigo_b:
                return False
            if valor_a == valor_b:
                continue
            if not 10 <= codigo_a <= 59:
                return False
            if not math.isclose(float(valor_a), float(valor_b), abs_tol=1e-9, rel_tol=0):
                return False
        return True

    def mismas_entidades(primera, segunda):
        pendientes = list(segunda)
        assert len(primera) == len(pendientes)
        for entidad in primera:
            indice = next((i for i, otra in enumerate(pendientes)
                           if entidad_igual(entidad, otra)), None)
            assert indice is not None, entidad
            pendientes.pop(indice)

    mismas_entidades(actual['entidades'], esperado['entidades'])
    assert len(actual['grupos']) == len(esperado['grupos'])
    for grupo_a, grupo_b in zip(actual['grupos'], esperado['grupos']):
        assert grupo_a[:2] == grupo_b[:2]
        mismas_entidades(grupo_a[2], grupo_b[2])
    for clave in actual.keys() - {'entidades', 'grupos'}:
        assert actual[clave] == esperado[clave]


@pytest.mark.parametrize('referencia', ('eje', 'izquierda', 'derecha'))
@pytest.mark.parametrize('curvo', (False, True))
@pytest.mark.parametrize('con_hueco', (False, True))
@pytest.mark.parametrize('esquina', (False, True))
@pytest.mark.parametrize('eje', ('horizontal', 'vertical', '37grados', 'propio', 'perpendicular'))
def test_120_simetrias_conservan_modelo_y_deshacer(
    referencia, curvo, con_hueco, esquina, eje, reactor
):
    sesion = Sesion(SPEC)
    muro = sesion.muro((0, 0), (4, 2), reference=referencia,
                       bulge=0.18 if curvo else 0.0, cara_exterior='izquierda')
    if esquina:
        sesion.muro((4, 2), (7, -1), reference=referencia, height=2.5)
    hueco = sesion.hueco(muro, 1.1) if con_hueco else None
    anterior = deepcopy(sesion.datos(muro))
    anterior_hueco = deepcopy(sesion.datos(hueco)) if hueco is not None else None
    origen, extremo, matriz = reflexion(eje)
    esperado = contornos(sesion, matriz)
    esperadas = bandas(sesion, matriz)
    solidos_esperados = modelo_3d(sesion, matriz)
    inicial = estado(sesion)
    profundidad = sesion.history.depth
    entidades = list(sesion.document.doc.modelspace())
    sesion.history.execute(actions.mirror_entities(entidades, origen, extremo, keep_source=False))
    assert sesion.history.depth == profundidad + 1
    nuevo = sesion.datos(muro)
    assert nuevo['id'] == anterior['id']
    assert nuevo['reference'] == {'izquierda': 'derecha', 'derecha': 'izquierda'}.get(
        referencia, referencia)
    assert nuevo['cara_exterior'] == 'derecha'
    assert nuevo.get('bulge', 0.0) == pytest.approx(-anterior.get('bulge', 0.0))
    assert nuevo['a'] == pytest.approx(transformar(anterior['a'], matriz))
    assert nuevo['b'] == pytest.approx(transformar(anterior['b'], matriz))
    if hueco is not None:
        reflejado = sesion.datos(hueco)
        assert reflejado['id'] == anterior_hueco['id']
        assert reflejado['wall_id'] == anterior_hueco['wall_id']
        assert reflejado['offset'] == pytest.approx(anterior_hueco['offset'])
        assert reflejado['side'] == -anterior_hueco['side']
        assert reflejado.get('hinge') == anterior_hueco.get('hinge')
    assert contornos(sesion).hausdorff_distance(esperado) < 1e-7
    actuales = bandas(sesion)
    assert actuales.keys() == esperadas.keys()
    for clave, esperada in esperadas.items():
        assert actuales[clave].symmetric_difference(esperada).area < 1e-8
    comparar_solidos(modelo_3d(sesion), solidos_esperados)
    final = estado(sesion)
    for _vuelta in range(3):
        sesion.history.undo()
        comparar_estado(estado(sesion), inicial)
        sesion.history.redo()
        comparar_estado(estado(sesion), final)


@pytest.mark.parametrize('referencia', ('eje', 'izquierda', 'derecha'))
@pytest.mark.parametrize('eje', ('horizontal', 'vertical', '37grados', 'propio', 'perpendicular'))
def test_copia_reflejada_conserva_original_vinculo_y_ids_al_rehacer(referencia, eje, reactor):
    sesion = Sesion(SPEC)
    muro = sesion.muro((0, 0), (4, 2), reference=referencia, bulge=0.18)
    hueco = sesion.hueco(muro, 1.1)
    original_muro = deepcopy(sesion.datos(muro))
    original_hueco = deepcopy(sesion.datos(hueco))
    antes = estado(sesion)
    profundidad = sesion.history.depth
    origen, extremo, _matriz = reflexion(eje)
    sesion.history.execute(actions.mirror_entities(
        list(sesion.document.doc.modelspace()), origen, extremo, keep_source=True))
    assert sesion.history.depth == profundidad + 1
    copias = {dato['copied_from']: dato for entidad in sesion.document.doc.modelspace()
              if (dato := sesion.datos(entidad) or {}).get('copied_from')}
    assert set(copias) == {original_muro['id'], original_hueco['id']}
    assert len({dato['id'] for dato in copias.values()}) == 2
    for identidad, copia in copias.items():
        assert copia['id'] != identidad
    assert copias[original_hueco['id']]['wall_id'] == copias[original_muro['id']]['id']
    for _vuelta in range(3):
        assert sesion.datos(muro) == original_muro
        assert sesion.datos(hueco) == original_hueco
        sesion.history.undo()
        comparar_estado(estado(sesion), antes)
        sesion.history.redo()
        rehechas = {dato['copied_from']: dato for entidad in sesion.document.doc.modelspace()
                    if (dato := sesion.datos(entidad) or {}).get('copied_from')}
        assert rehechas == copias
