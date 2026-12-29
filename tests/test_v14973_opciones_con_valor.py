# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: las opciones que necesitan un valor lo piden y reutilizan su validación.
import pytest

from tests import test_ingecad_integration
from tests.test_wall_tools import Session

plugin = test_ingecad_integration.plugin


@pytest.mark.parametrize('orden', ['EJES', 'REJILLA'])
@pytest.mark.parametrize('opcion, valor, clave, esperado', [
    ('x', '2x3', 'x', '2x3'), ('y', '1x4', 'y', '1x4'),
    ('angulo', '30', 'angle', 30),
])
def test_intervalo_y_angulo_se_pueden_pedir_sin_argumento(plugin, orden, opcion, valor, clave, esperado):
    sesion = Session(plugin)
    herramienta = sesion.tool(orden)
    assert herramienta.on_option(opcion)
    assert herramienta.on_option('invalido')
    assert clave not in herramienta.values
    assert herramienta.on_option(valor)
    assert herramienta.values[clave] == esperado


def test_editar_eje_ofrece_opciones_despues_de_designarlo_y_pide_numero(plugin):
    sesion = Session(plugin)
    rejilla = sesion.tool('EJES')
    rejilla.on_option('x 2x3')
    rejilla.on_option('y 1x4')
    rejilla.on_point((0., 0.))
    herramienta = sesion.tool('EDITAREJE')
    assert '[' not in sesion.out[-1]
    herramienta.on_point((0., 1.))
    assert herramienta.on_option('renumerar')
    assert herramienta.on_option('2')
    assert sesion.meta(herramienta.entity)['label'] == '2'


def test_fin_del_armario_usa_el_mismo_cierre_que_intro(plugin):
    sesion = Session(plugin)
    herramienta = sesion.tool('ARMARIOBIM')
    assert herramienta.on_option('fin')
    assert not herramienta.active
    assert sesion.out[-1] == '<fin>'


def test_dividemuro_pide_el_numero_y_reutiliza_su_rango(plugin):
    sesion = Session(plugin)
    herramienta = sesion.tool('DIVIDEMURO')
    assert herramienta.on_option('número de partes')
    assert herramienta.on_option('1')
    assert any('al menos 2' in str(texto) for texto in sesion.out)
    assert herramienta.on_option('número de partes')
    assert herramienta.on_option('5')
    assert herramienta.parts == 5


def test_distancia_de_muros_paralelos_pide_valor_y_rechaza_invalidos(plugin, monkeypatch):
    sesion = Session(plugin)
    herramienta = sesion.tool('MUROPARALELO')
    # La orden recuerda la distancia entre usos, pero la prueba no deja preferencias a otras pruebas.
    monkeypatch.setattr(type(herramienta), '_last_distance', type(herramienta)._last_distance)
    anterior = herramienta.distance
    assert herramienta.on_option('distancia')
    for entrada in ('-1', 'nan', 'inf', 'texto'):
        assert herramienta.on_option(entrada)
        assert herramienta.distance == anterior
        assert herramienta.stage == 'distance'
    assert herramienta.on_option('2,5')
    assert herramienta.distance == 2.5
    assert herramienta.stage == 'face'
    assert sesion.history.depth == 0
