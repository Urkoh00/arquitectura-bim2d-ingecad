# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: editar y recorrer una cámara conserva su fuente, el modelo y un único Deshacer.
from copy import deepcopy
import math

import pytest

from tests.escenarios_r27 import modulo
from tests.test_ingecad_integration import plugin
from tests.test_vistas_arq import casa, _detalles
from tests.test_usabilidad5_perspectiva import definir


def escenario(plugin):
    sesion = casa(plugin)
    contexto = sesion.tool('PERSPECTIVAARQ').ctx
    datos = dict(definir(sesion), nombre='Acceso', insert=[20, 0])
    ancla = modulo(plugin, 'vistas_arq').generar(contexto, datos).ancla
    return sesion, contexto, ancla


def test_editar_camara_existente_conserva_id_modelo_notas_y_un_deshacer(plugin):
    sesion, contexto, ancla = escenario(plugin)
    anterior = deepcopy(sesion.meta(ancla))
    modelo = modulo(plugin, 'exchange').build(sesion.document.doc)
    nota = sesion.document.doc.modelspace().add_text('Nota independiente')
    historial = sesion.history.depth
    modulo(plugin, 'vistas_edicion').aplicar(contexto, ancla, {
        'accion': 'editar', 'ojo_x': '-6 m', 'altura_ojo': '170 cm', 'angulo': '75°'})
    posterior = sesion.meta(ancla)
    assert posterior['id'] == anterior['id'] and posterior['insert'] == anterior['insert']
    assert posterior['lado'] == [-6, -8]
    assert posterior['perspectiva']['altura_ojo'] == pytest.approx(1.7)
    assert posterior['perspectiva']['angulo'] == 75
    assert nota.is_alive and sesion.history.depth == historial + 1
    assert modulo(plugin, 'exchange').build(sesion.document.doc) == modelo
    sesion.history.undo()
    assert sesion.meta(ancla) == anterior
    sesion.history.redo()
    assert sesion.meta(ancla) == posterior


def test_camara_tiene_agarres_de_observador_objetivo_y_traslado(plugin):
    sesion, contexto, ancla = escenario(plugin)
    datos = sesion.meta(ancla)
    guia, = _detalles(sesion, datos['id'], 'guia_camara')
    proveedor = sesion.plugin.grip_handlers['LWPOLYLINE']
    agarres = proveedor.grips(guia)
    assert {g[2] for g in agarres} == {'arq_camara_ojo', 'arq_camara_objetivo', 'arq_camara_centro'}
    indice, agarre = next((i, g) for i, g in enumerate(agarres) if g[2] == 'arq_camara_ojo')
    sesion.history.execute(proveedor.drop(contexto, guia, indice, agarre[2], (-6, -7)))
    actual = sesion.meta(ancla)
    assert actual['lado'] == [-6, -7]
    assert actual['perspectiva']['objetivo_xy'] == datos['perspectiva']['objetivo_xy']
    sesion.history.undo()
    assert sesion.meta(ancla) == datos


@pytest.mark.parametrize('valores', [
    {'ojo_x': 3, 'ojo_y': 2}, {'altura_ojo': 0}, {'altura_objetivo': -1},
    {'angulo': 121}, {'ancho_marco': 0}, {'cercano': 101}, {'alcance': 'nan'},
    {'level_id': 'no existe'}, {'angulo': '60 cm'},
])
def test_camara_invalida_se_rechaza_sin_modificar_modelo(plugin, valores):
    sesion, contexto, ancla = escenario(plugin)
    anterior = deepcopy(sesion.meta(ancla))
    historial = sesion.history.depth
    with pytest.raises(ValueError):
        modulo(plugin, 'vistas_edicion').aplicar(contexto, ancla, {'accion': 'editar', **valores})
    assert sesion.meta(ancla) == anterior and sesion.history.depth == historial


def test_recorrido_mueve_observador_y_objetivo_sin_escribir_el_dibujo(plugin):
    sesion, _contexto, ancla = escenario(plugin)
    datos = deepcopy(sesion.meta(ancla))
    api = modulo(plugin, 'perspectiva_edicion')
    cambios = api.recorrido(datos, 'avanzar', paso=.5)
    nuevos = api.normalizar(ancla, cambios)
    assert math.dist(datos['lado'], nuevos['lado']) == pytest.approx(.5)
    assert math.dist(datos['perspectiva']['objetivo_xy'], nuevos['perspectiva']['objetivo_xy']) == pytest.approx(.5)
    assert sesion.meta(ancla) == datos


def test_mover_y_reflejar_guia_nativamente_conserva_alturas_y_un_deshacer(plugin):
    from core.actions import TransformCommand
    from core.commands import register_reactor, unregister_reactors
    from ezdxf.math import Matrix44

    sesion, _contexto, ancla = escenario(plugin)
    antes = deepcopy(sesion.meta(ancla))
    grupo = list(sesion.document.doc.groups.get('ARQGUIA_' + antes['id']))
    register_reactor(modulo(plugin, 'vistas_reactor').GuiasReactor(), 'prueba_camara')
    try:
        sesion.history.execute(TransformCommand('espejo', grupo, Matrix44.scale(-1, 1, 1)))
        actual = deepcopy(sesion.meta(ancla))
        assert actual['lado'] == [8, -8]
        assert actual['perspectiva']['objetivo_xy'] == [-3, 2]
        assert actual['perspectiva']['altura_ojo'] == antes['perspectiva']['altura_ojo']
        assert actual['insert'] == antes['insert']
        sesion.history.undo()
        assert sesion.meta(ancla) == antes
        sesion.history.redo()
        assert sesion.meta(ancla) == actual
    finally:
        unregister_reactors('prueba_camara')


@pytest.mark.parametrize('accion,opuesta', [
    ('avanzar', 'retroceder'), ('izquierda', 'derecha'),
    ('girar_izquierda', 'girar_derecha'), ('mirar_arriba', 'mirar_abajo'),
])
def test_recorrido_inverso_recupera_pose_y_no_cambia_marco_ni_planta(plugin, accion, opuesta):
    sesion, _contexto, ancla = escenario(plugin)
    anterior = deepcopy(sesion.meta(ancla))
    api = modulo(plugin, 'perspectiva_edicion')
    ida = api.normalizar(ancla, api.recorrido(anterior, accion))
    cambios = {**api.valores(ida), **api.recorrido(ida, opuesta)}
    vuelta = api.normalizar(ancla, cambios)
    assert vuelta['lado'] == pytest.approx(anterior['lado'])
    assert vuelta['perspectiva']['objetivo_xy'] == pytest.approx(anterior['perspectiva']['objetivo_xy'])
    assert vuelta['perspectiva']['altura_objetivo'] == pytest.approx(anterior['perspectiva']['altura_objetivo'])
    for clave in ('ancho_marco', 'alto_marco', 'level_id'):
        assert vuelta['perspectiva'][clave] == anterior['perspectiva'][clave]
    assert sesion.meta(ancla) == anterior


def test_giro_vertical_es_angular_tambien_con_camara_ya_inclinada(plugin):
    sesion, _contexto, ancla = escenario(plugin)
    api = modulo(plugin, 'perspectiva_edicion')
    datos = api.normalizar(ancla, {'altura_ojo': 6})
    nuevos = api.recorrido(datos, 'mirar_arriba', grados=10)
    largo = math.dist(datos['lado'], datos['perspectiva']['objetivo_xy'])
    anterior = math.atan2(datos['perspectiva']['altura_objetivo'] - 6, largo)
    posterior = math.atan2(nuevos['altura_objetivo'] - 6, largo)
    assert math.degrees(posterior - anterior) == pytest.approx(10)


def test_previa_suelda_aristas_compartidas_y_proyecta_cubo_sin_reconstruirlo(plugin):
    from tests.test_vistas_geometria import caja

    sesion, _contexto, ancla = escenario(plugin)
    elementos = [caja('cubo', 0, 0, 0, 1, 1, 1)]
    anteriores = deepcopy(elementos)
    escena = modulo(plugin, 'perspectiva_edicion').EscenaPrevia(elementos)
    assert len(escena.vertices) == 8 and len(escena.aristas) == 12
    assert len(escena.segmentos(sesion.meta(ancla))) == 12
    assert elementos == anteriores


def test_previa_recorta_antes_del_polo_y_no_inventa_bordes_del_encuadre(plugin):
    from tests.test_vistas_geometria import caja

    sesion, _contexto, ancla = escenario(plugin)
    datos = dict(modulo(plugin, 'perspectiva_modelo').definir(
        sesion.document.doc, (0, 0), (0, 10)), nombre='prueba')
    elementos = [caja('cerca', -.1, -.1, 1.5, .1, 1, 1.7),
                 caja('detras', -1, -3, 0, 1, -2, 2)]
    escena = modulo(plugin, 'perspectiva_edicion').EscenaPrevia(elementos)
    segmentos = escena.segmentos(datos)
    assert segmentos
    for inicial, final in segmentos:
        for x, y in (inicial, final):
            assert math.isfinite(x) and math.isfinite(y)
            assert -1e-6 <= x <= 10 + 1e-6 and -1e-6 <= y <= 7.5 + 1e-6
    # Una cara enorme que tapa la pantalla no tiene aristas físicas dentro.
    # El borde del marco no debe hacerse pasar por una arista del edificio.
    plano = [{'id': 'plano', 'ifc_class': 'IfcWall', 'faces': [
        {'outer': [(-100, 1, -100), (100, 1, -100), (100, 1, 100), (-100, 1, 100)], 'holes': []}]}]
    assert not modulo(plugin, 'perspectiva_edicion').EscenaPrevia(plano).segmentos(datos)


def test_primera_camara_se_crea_y_deshace_con_reactor_activo(plugin):
    from core.commands import register_reactor, unregister_reactors

    sesion = casa(plugin)
    reactor = modulo(plugin, 'vistas_reactor').GuiasReactor()
    register_reactor(reactor, 'prueba_primera_camara')
    try:
        contexto = sesion.tool('PERSPECTIVAARQ').ctx
        datos = dict(definir(sesion), nombre='Primera', insert=[20, 0])
        ancla = modulo(plugin, 'vistas_arq').generar(contexto, datos).ancla
        identidad = sesion.meta(ancla)['id']
        assert _detalles(sesion, identidad, 'guia_camara')
        sesion.history.undo()
        assert not modulo(plugin, 'vistas_arq').vistas(sesion.document.doc)
        sesion.history.redo()
        assert sesion.meta(ancla)['id'] == identidad
        assert _detalles(sesion, identidad, 'guia_camara')
    finally:
        unregister_reactors('prueba_primera_camara')
