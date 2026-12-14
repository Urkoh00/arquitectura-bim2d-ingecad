# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: SOLAR conserva la coma decimal al recorrer la entrada pública del anfitrión.
from types import SimpleNamespace

import pytest
from core.calc import expand_input

from tests import test_ingecad_integration as integracion
from tests.test_v14914_utilidades import _herramienta
from tests.test_wall_tools import Session

plugin = integracion.plugin


def entrada(sesion, herramienta, texto):
    from core.plugins import CONSUMED, InputState, PluginContext
    host = SimpleNamespace(tools=SimpleNamespace(tool=herramienta))
    contexto = PluginContext(host=host, echo=sesion.out.append)
    estado = InputState(tool=herramienta.name)
    # El filtro público actúa antes de expand_input, igual que en MainWindow.
    for filtro in sesion.plugin.input_filters:
        salida = filtro(contexto, texto, estado)
        if salida is CONSUMED:
            return True
        if isinstance(salida, str):
            texto = salida
    recibido = texto if herramienta.wants_raw_text() else expand_input(texto)
    return herramienta.on_option(recibido)


@pytest.mark.parametrize('expresion,medida', [
    ('2,5+3,10', 5.6), ('2.5+3.1', 5.6), ('(2,5 + 0,5)*2', 6),
    ('12/2', 6), ('2^2', 4),
])
def test_distancia_escalar_con_operaciones_y_coma(plugin, expresion, medida):
    sesion = Session(plugin)
    herramienta = _herramienta(sesion, 'SOLAR')
    assert herramienta.on_option('Nueva')
    herramienta.on_point((0, 0))
    assert herramienta.fase == 'largo'
    assert entrada(sesion, herramienta, expresion)
    assert herramienta.largo == pytest.approx(medida)
    assert herramienta.fase == 'direccion'
    assert not herramienta.wants_raw_text()


def test_triangulo_analitico_de_medidas_compuestas_y_deshacer(plugin):
    sesion = Session(plugin)
    herramienta = _herramienta(sesion, 'SOLAR')
    herramienta.on_option('Nueva')
    assert not herramienta.wants_raw_text()
    herramienta.on_point((0, 0))
    assert entrada(sesion, herramienta, '2+2')
    herramienta.on_enter()
    assert entrada(sesion, herramienta, '2,5+2,5')
    assert entrada(sesion, herramienta, '1,5*2')
    profundidad = sesion.history.depth
    herramienta.on_point((4, 3))
    assert herramienta._total() == pytest.approx(6)
    assert sesion.history.depth == profundidad + 1
    lineas = list(sesion.document.doc.modelspace().query('LINE'))
    sesion.history.undo()
    assert not any(e.is_alive and e.dxf.owner for e in lineas)
    sesion.history.redo()
    assert len(list(sesion.document.doc.modelspace().query('LINE'))) == 3


@pytest.mark.parametrize('texto', ['1/0', '2**1000000000', '1e308*1e308',
                                  '__import__("os").system("false")', 'True', '(-1)**0.5'])
def test_expresion_invalida_no_dibuja_ni_cambia_fase(plugin, texto):
    sesion = Session(plugin)
    herramienta = _herramienta(sesion, 'SOLAR')
    herramienta.on_option('Nueva')
    herramienta.on_point((0, 0))
    profundidad = sesion.history.depth
    entrada(sesion, herramienta, texto)
    assert herramienta.fase == 'largo'
    assert sesion.history.depth == profundidad


@pytest.mark.parametrize('texto', ['', '\x1b', "'ZOOM", "'PAN"])
def test_filtro_respeta_intro_escape_y_ordenes_transparentes(plugin, texto):
    from core.plugins import InputState, PluginContext
    sesion = Session(plugin)
    herramienta = _herramienta(sesion, 'SOLAR')
    herramienta.fase = 'l1'
    contexto = PluginContext(host=SimpleNamespace(tools=SimpleNamespace(tool=herramienta)),
                             echo=sesion.out.append)
    assert len(plugin.input_filters) == 1
    assert plugin.input_filters[0](contexto, texto, InputState(tool='SOLAR')) is None
    assert not herramienta.wants_raw_text()
