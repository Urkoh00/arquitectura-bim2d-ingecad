# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: ciclo de selección, edición y cancelación de controles Qt sin modificar el CAD.
from copy import deepcopy
from types import SimpleNamespace

import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QWidget
from core.plugins import PluginContext
from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo
from tests.test_usabilidad1_agarres import escenario

plugin = integracion.plugin


@pytest.fixture
def caso(plugin):
    app = QApplication.instance() or QApplication([])
    s, _ctx, muro, puerta = escenario(plugin)
    host = QWidget()
    host.document = s.document
    host.viewport = QWidget(host)
    host.resize(1200, 900)
    host.viewport.resize(1200, 900)
    host.viewport.view = SimpleNamespace(world_to_screen=lambda x, y: (200 + 100*x, 500 - 100*y))
    seleccion = [puerta]
    host.tools = SimpleNamespace(
        selected_entities=lambda: [e for e in seleccion if e.is_alive],
        select_entities=lambda entidades: seleccion.__setitem__(slice(None), entidades),
        tool=None, grip_hot=lambda: False, px_to_space=lambda px: .01*px,
        _execute=s.history.execute,
    )
    host.plugins = SimpleNamespace(active_specs=lambda: [plugin])
    host.echo = s.out.append
    ctx = PluginContext(host=host, echo=host.echo)
    host.show()
    host.activateWindow()
    app.processEvents()
    interfaz = modulo(plugin, 'cotas_seleccion')
    controlador = interfaz.instalar(ctx)
    yield s, ctx, muro, puerta, interfaz, controlador
    controlador.cerrar()
    host.close()
    app.processEvents()


def test_lectura_y_zoom_no_miden_de_nuevo_ni_crean_historial(caso, monkeypatch):
    s, ctx, _muro, _puerta, interfaz, controlador = caso
    profundidad = s.history.depth
    inicial = controlador.botones['hueco'].pos()
    monkeypatch.setattr(interfaz.modelo, 'seleccion',
                        lambda *_: pytest.fail('El zoom no analiza de nuevo el modelo'))
    for _ in range(5):
        controlador.refrescar()
    ctx.host.viewport.view.world_to_screen = lambda x, y: (220 + 100*x, 550 - 100*y)
    controlador.refrescar()
    assert controlador.botones['hueco'].pos() != inicial
    assert s.history.depth == profundidad
    assert interfaz.instalar(ctx) is controlador


@pytest.mark.parametrize('tecla', [Qt.Key_Escape, Qt.Key_Return])
def test_escape_o_valor_igual_no_cambia_historial(caso, tecla):
    s, ctx, _muro, puerta, _interfaz, controlador = caso
    antes = deepcopy(s.meta(puerta))
    profundidad = s.history.depth
    QTest.mouseClick(controlador.botones['hoja'], Qt.LeftButton)
    assert controlador.editor.isVisible()
    if tecla == Qt.Key_Escape:
        controlador.editor.setText('9')
    QTest.keyClick(controlador.editor, tecla)
    assert not controlador.editor.isVisible()
    assert s.meta(puerta) == antes and s.history.depth == profundidad
    assert ctx.host.tools.tool is None


def test_enter_edita_una_vez_y_rechazo_permanece_en_editor(caso):
    s, _ctx, _muro, puerta, _interfaz, controlador = caso
    profundidad = s.history.depth
    controlador.editar('hoja')
    controlador.editor.setText('95cm')
    QTest.keyClick(controlador.editor, Qt.Key_Return)
    assert s.meta(puerta)['leaf'] == pytest.approx(.95)
    assert s.history.depth == profundidad + 1
    controlador.editar('hoja')
    controlador.editor.setText('9')
    QTest.keyClick(controlador.editor, Qt.Key_Return)
    assert controlador.editor.isVisible() and controlador.rol == 'hoja'
    assert s.meta(puerta)['leaf'] == pytest.approx(.95)
    assert s.history.depth == profundidad + 1


@pytest.mark.parametrize('motivo', ['seleccion', 'herramienta', 'documento', 'perfil_desactivado'])
def test_cambio_de_contexto_cancela_sin_aplicar(caso, motivo):
    s, ctx, _muro, puerta, _interfaz, controlador = caso
    controlador.editar('inicio')
    controlador.editor.setText('1')
    antes = deepcopy(s.meta(puerta))
    profundidad = s.history.depth
    if motivo == 'seleccion':
        ctx.select([])
    elif motivo == 'herramienta':
        ctx.host.tools.tool = object()
    elif motivo == 'documento':
        ctx.host.document = None
    else:
        ctx.host.plugins.active_specs = lambda: []
    controlador.refrescar()
    assert not controlador.editor.isVisible() and controlador.datos is None
    assert s.meta(puerta) == antes and s.history.depth == profundidad
