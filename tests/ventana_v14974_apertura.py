# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: abre un dibujo como el doble clic, carga el plugin y comprueba edición y Deshacer reales.
import argparse
import json
import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [os.environ['INGECAD_SRC'], str(RAIZ)]

from core import actions, ahead, native
from core.plugins import load_plugin
from core.version import __version__ as version_anfitrion
from PySide6.QtCore import QCoreApplication, QElapsedTimer, QEvent, Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialog
from views import theme
from views.main_window import MainWindow

from arquitectura_ingecad import architectural, expediente


def procesar(aplicacion):
    aplicacion.processEvents()
    aplicacion.sendPostedEvents(None, QEvent.DeferredDelete)


def fuente(dibujo, identidad):
    return next(entidad for entidad in dibujo.modelspace()
                if (architectural.metadata(entidad) or {}).get('id') == identidad)


def main():
    argumentos = argparse.ArgumentParser()
    argumentos.add_argument('--archivo', type=Path, required=True)
    argumentos.add_argument('--salida', type=Path, required=True)
    opciones = argumentos.parse_args()
    # Es la preparación que main.py solicita antes de construir la ventana.
    ahead.start([str(opciones.archivo)])
    preparacion_paralela = ahead.running()
    QCoreApplication.setApplicationName('IngeCAD')
    QCoreApplication.setOrganizationName('IngeCAD')
    aplicacion = QApplication.instance() or QApplication([])
    theme.apply(aplicacion)
    ventana = MainWindow()
    cargado = load_plugin(RAIZ / 'arquitectura_ingecad', bundled=False)
    assert cargado.available, cargado.reason
    ventana.plugins.loaded[cargado.spec.id] = cargado
    assert ventana.plugins.activate(cargado.spec.id)
    dialogos = []

    def cerrar_aviso():
        cuadro = aplicacion.activeModalWidget()
        if isinstance(cuadro, QDialog):
            dialogos.append(cuadro.windowTitle())
            cuadro.reject()

    temporizador = QTimer()
    temporizador.timeout.connect(cerrar_aviso)
    temporizador.start(10)
    ventana.resize(1100, 800)
    ventana.show()
    try:
        ventana.open_path(opciones.archivo)
        limite = QElapsedTimer()
        limite.start()
        while ventana._open_thread is not None:
            assert limite.elapsed() < 60000, ('La apertura no termina', dialogos)
            QTest.qWait(5)
        procesar(aplicacion)
        assert not dialogos, dialogos
        assert ventana.document.path.resolve() == opciones.archivo.resolve()
        huella_inicial = expediente.huella(ventana.document.doc)
        entrada = ventana.command_line.input
        entrada.setText('-MURO')
        QTest.keyClick(entrada, Qt.Key_Return)
        procesar(aplicacion)
        herramienta = ventana.tools.tool
        assert herramienta is not None
        assert 'arquitectura' in type(herramienta).__module__
        assert herramienta._arq_aviso_preparado
        ventana.tools.cancel()
        muro = next(entidad for entidad in ventana.document.doc.modelspace()
                    if (architectural.metadata(entidad) or {}).get('kind') == 'wall')
        antes = architectural.metadata(muro)
        identidad = antes['id']
        pasos = ventana.history.depth
        ventana.tools._execute(actions.move_entities([muro], 1.25, 0.0))
        procesar(aplicacion)
        despues = architectural.metadata(fuente(ventana.document.doc, identidad))
        assert despues['id'] == identidad
        assert abs(despues['a'][0] - antes['a'][0] - 1.25) < 1e-9
        assert ventana.history.depth == pasos + 1
        ventana._cmd_undo()
        procesar(aplicacion)
        assert architectural.metadata(fuente(ventana.document.doc, identidad)) == antes
        ventana._cmd_redo()
        procesar(aplicacion)
        assert architectural.metadata(fuente(ventana.document.doc, identidad)) == despues
        assert not dialogos, dialogos
        opciones.salida.write_text(json.dumps({
            'anfitrion': version_anfitrion,
            'archivo': opciones.archivo.name,
            'nativo': native.library() is not None,
            'preparacion_paralela_iniciada': preparacion_paralela,
            'huella_inicial': huella_inicial,
            'plugin_activo': cargado.spec.id,
            'reactor_actualiza': True,
            'deshacer_rehacer': True,
            'dialogos': dialogos,
        }, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    finally:
        temporizador.stop()
        ahead.drop()
        if ventana._open_thread is not None:
            assert ventana._open_thread.wait(30000)
        if ventana.document is not None:
            ventana.document.dirty = False
        ventana.close()
        procesar(aplicacion)


if __name__ == '__main__':
    main()
