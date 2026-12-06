# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: el mismo editor sobre el muro y después sobre la puerta, sin controles residuales.
import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from tests import test_usabilidad6_interfaz as soporte
from tests.escenarios_r27 import modulo

caso = soporte.caso
plugin = soporte.plugin


def seleccionar_muro(caso):
    s, ctx, muro, puerta, interfaz, controlador = caso
    ctx.select(modulo(plugin_de(controlador), 'cotas_seleccion_modelo').representantes(ctx, muro))
    controlador.refrescar()
    return s, ctx, muro, puerta, interfaz, controlador


def plugin_de(controlador):
    return controlador.host().plugins.active_specs()[0]


def test_editor_de_muro_aplica_y_cambia_a_puerta_sin_etiquetas_residuales(caso):
    s, ctx, muro, puerta, interfaz, controlador = seleccionar_muro(caso)
    assert controlador.botones['longitud'].isVisible()
    assert controlador.botones['espesor'].isVisible()
    assert not controlador.botones['hoja'].isVisible()
    profundidad = s.history.depth
    QTest.mouseClick(controlador.botones['longitud'], Qt.LeftButton)
    controlador.editor.setText('7')
    QTest.keyClick(controlador.editor, Qt.Key_Return)
    assert s.meta(muro)['b'] == [7, 0] and s.history.depth == profundidad + 1
    assert controlador.datos['id'] == s.meta(muro)['id']
    ctx.select([puerta])
    controlador.refrescar()
    assert controlador.botones['hoja'].isVisible()
    assert not controlador.botones['longitud'].isVisible()
    assert not controlador.botones['espesor'].isVisible()
    assert interfaz.instalar(ctx) is controlador


def test_cota_de_espesor_cancelada_no_modifica_muro(caso):
    s, _ctx, muro, _puerta, _interfaz, controlador = seleccionar_muro(caso)
    profundidad = s.history.depth
    controlador.editar('espesor')
    controlador.editor.setText('50cm')
    QTest.keyClick(controlador.editor, Qt.Key_Escape)
    assert s.meta(muro)['thickness'] == .2 and s.history.depth == profundidad


def test_zoom_no_reanaliza_el_muro(caso, monkeypatch):
    s, ctx, _muro, _puerta, interfaz, controlador = seleccionar_muro(caso)
    profundidad = s.history.depth
    monkeypatch.setattr(interfaz.modelo, 'seleccion',
                        lambda *_: pytest.fail('El zoom solo reproyecta el muro ya medido'))
    ctx.host.viewport.view.world_to_screen = lambda x, y: (300 + 110*x, 600 - 110*y)
    controlador.refrescar()
    assert controlador.botones['longitud'].isVisible()
    assert s.history.depth == profundidad
