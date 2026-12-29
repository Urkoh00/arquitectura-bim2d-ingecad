# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la cámara se previsualiza sin escritura y comparte edición entre ficha, paleta y texto.
from copy import deepcopy

import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QSignalSpy, QTest
from PySide6.QtWidgets import QDialogButtonBox

from tests.escenarios_r27 import modulo
from tests.test_ingecad_integration import plugin
from tests.test_r29b_fichas_perfil import qapp
from tests.test_v14920_camara import escenario
from tests.test_vistas_arq import _detalles


@pytest.mark.parametrize('perfil', ['planos', 'bim', 'termico'])
def test_ficha_navega_sin_escribir_y_cancelar_conserva_camara(plugin, qapp, monkeypatch, perfil):
    monkeypatch.setenv('ARQ_PERFIL', perfil)
    sesion, contexto, ancla = escenario(plugin)
    antes = deepcopy(sesion.meta(ancla))
    historial = sesion.history.depth
    cuadro, leer = modulo(plugin, 'vistas_ficha').formulario(contexto, ancla)
    assert leer() == {'accion': 'conservar'}
    assert not cuadro._arq['ojo_x'].isReadOnly()
    previa = cuadro._arq['previa']
    assert previa.segmentos

    def prohibido(*_args, **_kwargs):
        raise AssertionError('Navegar no debe reconstruir el modelo')

    monkeypatch.setattr(modulo(plugin, 'exchange'), 'build', prohibido)
    for _i in range(10):
        QTest.keyClick(previa, Qt.Key_W)
    QTest.qWait(120)
    assert not cuadro._arq['error'].text()
    assert leer()['accion'] == 'editar'
    assert float(leer()['ojo_x']) > antes['lado'][0]
    assert sesion.meta(ancla) == antes and sesion.history.depth == historial
    cuadro.reject()
    assert sesion.meta(ancla) == antes and sesion.history.depth == historial
    cuadro.deleteLater()


@pytest.mark.parametrize('retardo_ms', [70, 250])
def test_ficha_rechaza_invalido_y_aplica_recorrido_en_un_deshacer(plugin, qapp, retardo_ms):
    sesion, contexto, ancla = escenario(plugin)
    ficha = modulo(plugin, 'vistas_ficha')
    antes = deepcopy(sesion.meta(ancla))
    cuadro, leer = ficha.formulario(contexto, ancla)
    # El retardo mayor reproduce una respuesta tardía del bucle de eventos bajo carga.
    cuadro._arq['temporizador'].setInterval(retardo_ms)
    validacion = QSignalSpy(cuadro._arq['temporizador'].timeout)
    cuadro._arq['angulo'].setText('200')
    # Se espera la validación real, sin suponer cuándo entregará Windows el temporizador.
    assert validacion.wait(5000), 'La ficha no emitió su validación dentro del límite'
    assert cuadro._arq['error'].text()
    botones = cuadro.findChild(QDialogButtonBox)
    assert not botones.button(QDialogButtonBox.Ok).isEnabled()
    validacion = QSignalSpy(cuadro._arq['temporizador'].timeout)
    cuadro._arq['angulo'].setText('75')
    QTest.keyClick(cuadro._arq['previa'], Qt.Key_W)
    assert validacion.wait(5000), 'La ficha no terminó de validar la cámara corregida'
    assert botones.button(QDialogButtonBox.Ok).isEnabled()
    historial = sesion.history.depth
    ficha.aplicar(contexto, ancla, leer())
    assert sesion.history.depth == historial + 1
    assert sesion.meta(ancla)['lado'] != antes['lado']
    assert sesion.meta(ancla)['perspectiva']['angulo'] == 75
    sesion.history.undo()
    assert sesion.meta(ancla) == antes
    cuadro.close()
    cuadro.deleteLater()


def test_paleta_y_texto_editan_la_misma_camara_sin_dialogos(plugin, monkeypatch):
    sesion, contexto, ancla = escenario(plugin)
    guia, = _detalles(sesion, sesion.meta(ancla)['id'], 'guia_camara')
    secciones = modulo(plugin, 'paleta_arq').secciones(contexto, [guia])
    filas = {fila.label: fila for _nombre, grupo in secciones for fila in grupo}
    assert filas['Altura del observador (m)'].apply(1.75)
    assert sesion.meta(ancla)['perspectiva']['altura_ojo'] == 1.75
    assert not filas['Campo visual horizontal (°)'].apply(150)
    guia, = _detalles(sesion, sesion.meta(ancla)['id'], 'guia_camara')
    monkeypatch.setattr(sesion.services, 'pick_entity', lambda _p: guia)

    def prohibido(*_args, **_kwargs):
        raise AssertionError('La variante textual no abre diálogos')

    monkeypatch.setattr(modulo(plugin, 'vistas_ficha'), 'formulario', prohibido)
    herramienta = sesion.tool('-PROPIEDADESARQ')
    herramienta.on_point((-8, -8))
    herramienta.on_option('Editar cámara')
    while herramienta._campos_texto is not None:
        campo = herramienta._campos_texto[herramienta._indice_texto].clave
        if campo == 'altura_ojo':
            herramienta.on_option('180 cm')
        else:
            herramienta.on_enter()
    assert sesion.meta(ancla)['perspectiva']['altura_ojo'] == 1.8


def test_rueda_vertical_y_arrastre_orientan_sin_escritura_y_rueda_horizontal_no_mueve(plugin, qapp):
    from PySide6.QtCore import QPoint, QPointF
    from PySide6.QtGui import QMouseEvent, QWheelEvent

    sesion, contexto, ancla = escenario(plugin)
    anterior = deepcopy(sesion.meta(ancla))
    cuadro, leer = modulo(plugin, 'vistas_ficha').formulario(contexto, ancla)
    previa = cuadro._arq['previa']
    pos = QPointF(100, 100)
    horizontal = QWheelEvent(pos, pos, QPoint(), QPoint(120, 0), Qt.NoButton,
                            Qt.NoModifier, Qt.NoScrollPhase, False)
    previa.wheelEvent(horizontal)
    assert leer() == {'accion': 'conservar'}
    vertical = QWheelEvent(pos, pos, QPoint(), QPoint(0, 120), Qt.NoButton,
                          Qt.NoModifier, Qt.NoScrollPhase, False)
    previa.wheelEvent(vertical)
    tras_rueda = dict(leer())
    assert float(tras_rueda['ojo_x']) > anterior['lado'][0]
    previa.mousePressEvent(QMouseEvent(QMouseEvent.MouseButtonPress, pos, pos, Qt.LeftButton,
                                      Qt.LeftButton, Qt.NoModifier))
    destino = QPointF(120, 100)
    previa.mouseMoveEvent(QMouseEvent(QMouseEvent.MouseMove, destino, destino, Qt.NoButton,
                                     Qt.LeftButton, Qt.NoModifier))
    assert leer()['objetivo_x'] != tras_rueda['objetivo_x']
    assert leer()['ojo_x'] == tras_rueda['ojo_x']
    assert sesion.meta(ancla) == anterior
    cuadro.reject()
    cuadro.deleteLater()
