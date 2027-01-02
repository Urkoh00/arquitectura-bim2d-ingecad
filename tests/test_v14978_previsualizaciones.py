# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: las previsualizaciones reutilizan la lectura y se invalidan al editar, deshacer o rehacer.
from unittest.mock import patch

from tests import test_ingecad_integration
from tests.test_carpinteria import _openings
from tests.test_recintos import _vivienda
from tests.test_tabulador_cotas import _door
from tests.test_wall_tools import Session, _plugin_module

plugin = test_ingecad_integration.plugin


def test_pilar_no_recorre_el_dibujo_en_cada_movimiento_y_respeta_el_historial(plugin):
    sesion = Session(plugin)
    _vivienda(sesion)
    herramienta = sesion.tool('PILAR')
    datos_bim = _plugin_module(plugin, 'architectural')
    with patch.object(datos_bim, 'metadata', wraps=datos_bim.metadata) as leer:
        esquina = herramienta._wall_corner((-0.15, -0.15))
        assert esquina is not None
        iniciales = leer.call_count
        assert herramienta._wall_corner((-0.15, -0.15)) == esquina
        assert herramienta._wall_corner((0.15, 0.15)) is None
        assert leer.call_count == iniciales
        sesion.history.undo()
        herramienta._wall_corner((-0.15, -0.15))
        assert leer.call_count > iniciales
        sesion.history.redo()
        assert herramienta._wall_corner((-0.15, -0.15)) == esquina


def test_movercarp_resuelve_una_vez_por_revision_no_por_cota_o_escala(plugin):
    sesion = Session(plugin)
    _vivienda(sesion)
    puerta, _ancho = _door(sesion)
    puerta.preview_entities((1.0, 0.15))
    puerta.on_option('1,00')
    herramienta = sesion.tool('MOVERCARP')
    herramienta.entity, = _openings(sesion)
    modulo = _plugin_module(plugin, 'opening_tools')
    with patch.object(modulo, 'analyse', wraps=modulo.analyse) as analizar:
        assert herramienta._dims()
        herramienta.dim_active = 'right'
        assert herramienta._dims()
        herramienta.dim_axis = True
        assert herramienta._dims()
        assert analizar.call_count == 1
        herramienta.on_tab('0,40')
        assert herramienta._dims()
        tras_mover = analizar.call_count
        assert tras_mover > 1
        herramienta._dims()
        assert analizar.call_count == tras_mover
        sesion.history.undo()
        herramienta._dims()
        assert analizar.call_count > tras_mover


def test_un_estado_invalido_de_previsualizacion_se_reintenta_solo_al_cambiar_revision(plugin):
    sesion = Session(plugin)
    _vivienda(sesion)
    puerta, _ancho = _door(sesion)
    puerta.preview_entities((1.0, 0.15))
    puerta.on_option('1,00')
    herramienta = sesion.tool('MOVERCARP')
    herramienta.entity, = _openings(sesion)
    modulo = _plugin_module(plugin, 'opening_tools')
    with patch.object(modulo, 'analyse', side_effect=ValueError('fallo sintético')) as analizar:
        assert herramienta._dims() == herramienta._dims() == []
        assert analizar.call_count == 1
        sesion.document.dirty = True
        assert herramienta._dims() == []
        assert analizar.call_count == 2
