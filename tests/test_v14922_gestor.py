# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: gestor y variantes por texto comparten acciones, sin perder notas ni abrir ventanas con guion.
from copy import deepcopy

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialogButtonBox

from tests.escenarios_r27 import modulo
from tests.test_ingecad_integration import plugin
from tests.test_r29b_fichas_perfil import qapp
from tests.test_v14922_recintos import escenario
from tests.test_vistas_arq import _anclas, _detalles


def test_variante_textual_crea_serie_sin_fichas_ni_selector(plugin, monkeypatch):
    sesion, _contexto, recinto = escenario(plugin)
    monkeypatch.setattr(sesion.services, 'pick_entity', lambda _p: recinto)

    def prohibido(*_args, **_kwargs):
        raise AssertionError('La orden con guion no abre ventanas')

    monkeypatch.setattr(modulo(plugin, 'vistas_recinto_ficha'), 'formulario', prohibido)
    monkeypatch.setattr(modulo(plugin, 'vistas_gestor'), 'formulario', prohibido)
    herramienta = sesion.tool('-ALZADOSRECINTO')
    herramienta.on_point((3, 2))
    herramienta.on_option('1;3')
    herramienta.on_enter()
    herramienta.on_enter()
    assert not _anclas(sesion)
    assert herramienta.preview_segments((12, 0))
    herramienta.on_point((12, 0))
    assert len(_anclas(sesion)) == 2
    gestor = sesion.tool('-VISTASARQ')
    gestor.on_option('1')
    gestor.on_option('Actualizar')
    assert len(_anclas(sesion)) == 2


def test_gestor_elimina_solo_su_vista_y_restaura_grupos_en_deshacer(plugin):
    sesion, contexto, recinto = escenario(plugin)
    modulo(plugin, 'vistas_recinto').generar(contexto, recinto, (12, 0))
    gestor = modulo(plugin, 'vistas_gestor')
    filas = gestor.inventario(contexto)
    identidad = filas[0]['id']
    grupos = {g: list(sesion.document.doc.groups.get(g))
              for g in ('ARQVISTA_' + identidad, 'ARQGUIA_' + identidad)}
    nota = sesion.document.doc.modelspace().add_text('Nota independiente')
    grupo_usuario = sesion.document.doc.groups.new('Grupo_del_usuario')
    grupo_usuario.set_data([nota, filas[0]['ancla']])
    historial = sesion.history.depth
    gestor.actuar(contexto, identidad, 'eliminar')
    assert len(_anclas(sesion)) == 3 and not _detalles(sesion, identidad) and nota.is_alive
    assert sesion.history.depth == historial + 1
    assert list(grupo_usuario) == [nota]
    sesion.history.undo()
    assert len(_anclas(sesion)) == 4 and nota.is_alive
    assert list(grupo_usuario) == [nota, filas[0]['ancla']]
    assert all(list(sesion.document.doc.groups.get(g)) == entidades for g, entidades in grupos.items())
    sesion.history.redo()
    assert len(_anclas(sesion)) == 3 and nota.is_alive


def test_gestor_rechaza_bloqueo_y_duplicado(plugin):
    sesion, contexto, recinto = escenario(plugin)
    cambio = modulo(plugin, 'vistas_recinto').generar(contexto, recinto, (12, 0))[0]
    gestor = modulo(plugin, 'vistas_gestor')
    identidad = sesion.meta(cambio.ancla)['id']
    capa = sesion.document.doc.layers.get(cambio.ancla.dxf.layer)
    capa.lock()
    with pytest.raises(ValueError, match='bloqueada'):
        gestor.actuar(contexto, identidad, 'eliminar')
    capa.unlock()
    sesion.document.doc.modelspace().add_entity(cambio.ancla.copy())
    with pytest.raises(ValueError, match='duplicada'):
        gestor.actuar(contexto, identidad, 'actualizar')


def test_ficha_recinto_cancelar_no_escribe_y_seleccion_de_tramos(plugin, qapp):
    sesion, contexto, recinto = escenario(plugin)
    historial = sesion.history.depth
    cuadro, leer = modulo(plugin, 'vistas_recinto_ficha').formulario(contexto, recinto)
    assert leer()['indices'] == [0, 1, 2, 3]
    cuadro._arq['tramos'].item(1).setCheckState(Qt.Unchecked)
    cuadro._arq['distancia'].setText('0')
    cuadro.findChild(QDialogButtonBox).button(QDialogButtonBox.Ok).click()
    assert cuadro._arq['aviso'].text() and not cuadro.result()
    cuadro.reject()
    assert sesion.history.depth == historial and not _anclas(sesion)
    cuadro.deleteLater()


def test_gestor_filtra_y_no_preselecciona_una_vista(plugin, qapp):
    sesion, contexto, recinto = escenario(plugin)
    modulo(plugin, 'vistas_recinto').generar(contexto, recinto, (12, 0))
    antes = deepcopy([m for _a, m in _anclas(sesion)])
    cuadro = modulo(plugin, 'vistas_gestor').formulario(contexto)
    assert cuadro._arq['tabla'].rowCount() == 4
    assert not cuadro._arq['eliminar'].isEnabled()
    cuadro._arq['tabla'].setCurrentCell(0, 0)
    assert cuadro._arq['actualizar'].isEnabled()
    cuadro._arq['buscar'].setText('no existe esta vista')
    assert cuadro._arq['tabla'].rowCount() == 0
    assert not cuadro._arq['eliminar'].isEnabled()
    cuadro.reject()
    assert [m for _a, m in _anclas(sesion)] == antes
    cuadro.deleteLater()
