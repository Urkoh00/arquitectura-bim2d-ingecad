# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la elección de propietarios es explícita y la variante textual comparte el cambio de fuente y vista.
from copy import deepcopy

import pytest

from tests.escenarios_r27 import modulo
from tests.test_ingecad_integration import plugin
from tests.test_v14921_modelo import pieza
from tests.test_v14921_origenes import escenario
from tests.test_vistas_arq import _anclas, _detalles
from tests.test_wall_tools import Session


def compartida(plugin):
    sesion = Session(plugin)
    contexto = sesion.tool('MURO').ctx
    arquitectura = modulo(plugin, 'architectural_v10')
    transacciones = modulo(plugin, 'transactions')
    muros = []
    for inicial, final in (((0, 0), (3, 0)), ((3, 0), (6, 0))):
        cambio = arquitectura.create_wall(inicial, final, .3, 3, 0, 'eje')
        transacciones.apply_architectural_change(contexto, cambio)
        muros.append(cambio.entity)
    herramienta = sesion.tool('ALZADOARQ')
    for punto in ((-1, -3), (7, -3), (3, 0), (12, 0)):
        herramienta.on_point(punto)
    ancla, datos = _anclas(sesion)[0]
    detalle = next(e for e in _detalles(sesion, datos['id'], 'visto')
                   if len(sesion.meta(e).get('source_ids', [])) == 2)
    return sesion, herramienta.ctx, ancla, muros, detalle


def test_linea_compartida_no_elige_fuente_por_orden_y_cancelar_no_escribe(plugin, monkeypatch):
    sesion, contexto, ancla, muros, detalle = compartida(plugin)
    modelo = modulo(plugin, 'vistas_modelo')
    historial = sesion.history.depth
    anteriores = [deepcopy(sesion.meta(e)) for e in muros]
    monkeypatch.setattr(modelo, 'elegir', lambda _ctx, fuentes: None)
    assert modelo.editar(contexto, detalle)
    assert sesion.history.depth == historial and [sesion.meta(e) for e in muros] == anteriores
    with pytest.raises(ValueError, match='expresamente'):
        modelo.contexto_para(contexto, detalle)
    filas = modulo(plugin, 'paleta_arq').secciones(contexto, [detalle])
    assert any('compartida' in fila.get(None) for _titulo, grupo in filas for fila in grupo)


def test_texto_edita_puerta_original_y_su_alzado_sin_dialogos(plugin, monkeypatch):
    sesion, contexto, ancla, puerta = escenario(plugin)
    detalle = pieza(sesion, ancla, puerta)
    monkeypatch.setattr(sesion.services, 'pick_entity', lambda _p: detalle)

    def prohibido(*_args, **_kwargs):
        raise AssertionError('La variante textual no abre diálogos')

    monkeypatch.setattr(modulo(plugin, 'vistas_modelo'), 'elegir', prohibido)
    monkeypatch.setattr(modulo(plugin, 'arq_properties'), 'editar_propiedades', prohibido)
    antes = deepcopy(sesion.meta(puerta))
    historial = sesion.history.depth
    herramienta = sesion.tool('-PROPIEDADESARQ')
    herramienta.on_point((13, 1))
    for _i in range(300):
        if herramienta._campos_texto is None:
            break
        clave = herramienta._campos_texto[herramienta._indice_texto].clave
        if clave == 'height':
            herramienta.on_option('220 cm')
        else:
            herramienta.on_enter()
    assert herramienta._campos_texto is None
    assert sesion.meta(puerta)['height'] == 2.2
    assert sesion.history.depth == historial + 1
    assert modulo(plugin, 'vistas_estado').estado(sesion.document.doc, sesion.meta(ancla))['estado'] == 'al día'
    sesion.history.undo()
    assert sesion.meta(puerta) == antes


def test_texto_pide_propietario_y_enter_cancela_sin_ventana(plugin, monkeypatch):
    sesion, _contexto, _ancla, muros, detalle = compartida(plugin)
    monkeypatch.setattr(sesion.services, 'pick_entity', lambda _p: detalle)
    historial = sesion.history.depth
    anteriores = [deepcopy(sesion.meta(e)) for e in muros]
    herramienta = sesion.tool('-PROPIEDADESARQ')
    herramienta.on_point((12, 3))
    assert herramienta._campos_texto[0].clave == 'fuente'
    herramienta.on_enter()
    assert herramienta._campos_texto is None
    assert sesion.history.depth == historial and [sesion.meta(e) for e in muros] == anteriores


def test_texto_edita_solo_el_propietario_elegido_de_linea_compartida(plugin, monkeypatch):
    sesion, _contexto, ancla, muros, detalle = compartida(plugin)
    monkeypatch.setattr(sesion.services, 'pick_entity', lambda _p: detalle)
    anteriores = {sesion.meta(e)['id']: deepcopy(sesion.meta(e)) for e in muros}
    historial = sesion.history.depth
    herramienta = sesion.tool('-PROPIEDADESARQ')
    herramienta.on_point((12, 3))
    herramienta.on_option('2')
    elegida = sesion.meta(herramienta.entity)['id']
    for _i in range(300):
        if herramienta._campos_texto is None:
            break
        clave = herramienta._campos_texto[herramienta._indice_texto].clave
        if clave == 'height':
            herramienta.on_option('3.2')
        else:
            herramienta.on_enter()
    assert herramienta._campos_texto is None
    assert sesion.history.depth == historial + 1
    for muro in muros:
        actual = sesion.meta(muro)
        if actual['id'] == elegida:
            assert actual['height'] == 3.2
        else:
            assert actual == anteriores[actual['id']]
    assert modulo(plugin, 'vistas_estado').estado(sesion.document.doc, sesion.meta(ancla))['estado'] == 'al día'


def test_texto_edita_escalera_desde_alzado_con_campos_de_su_orden(plugin, monkeypatch):
    sesion = Session(plugin)
    contexto = sesion.tool('MURO').ctx
    orden = modulo(plugin, 'escalera_tools').insertar(contexto, (0, 0), 0, {'stair_type': 'recta'})
    escalera = orden.entity
    alzado = sesion.tool('ALZADOARQ')
    for punto in ((-1, -3), (7, -3), (3, 0), (12, 0)):
        alzado.on_point(punto)
    ancla, _datos = _anclas(sesion)[0]
    detalle = pieza(sesion, ancla, escalera)
    monkeypatch.setattr(sesion.services, 'pick_entity', lambda _p: detalle)
    monkeypatch.setattr(modulo(plugin, 'escaleras_ficha'), 'formulario',
                        lambda *_a, **_k: pytest.fail('Abrió la ficha de escalera'))
    anterior = deepcopy(sesion.meta(escalera))
    historial = sesion.history.depth
    herramienta = sesion.tool('-PROPIEDADESARQ')
    herramienta.on_point((12, 1))
    for _i in range(100):
        if herramienta._campos_texto is None:
            break
        clave = herramienta._campos_texto[herramienta._indice_texto].clave
        if clave == 'width':
            herramienta.on_option('1.2')
        else:
            herramienta.on_enter()
    assert herramienta._campos_texto is None
    assert sesion.meta(escalera)['width'] == 1.2 and sesion.history.depth == historial + 1
    sesion.history.undo()
    assert sesion.meta(escalera) == anterior
