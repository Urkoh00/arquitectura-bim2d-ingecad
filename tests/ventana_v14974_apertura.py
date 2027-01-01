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

    def registrar_etapa(etapa):
        # Un cierre nativo puede no dejar traceback: se conserva el último paso
        # alcanzado sin alterar la apertura ni la edición que estamos ensayando.
        opciones.salida.with_suffix('.progreso.json').write_text(
            json.dumps({'etapa': etapa, 'archivo': opciones.archivo.name}, ensure_ascii=False),
            encoding='utf-8',
        )
        print('APERTURA ' + etapa, flush=True)

    registrar_etapa('preparacion')
    # Es la preparación que main.py solicita antes de construir la ventana.
    ahead.start([str(opciones.archivo)])
    preparacion_paralela = ahead.running()
    QCoreApplication.setApplicationName('IngeCAD')
    QCoreApplication.setOrganizationName('IngeCAD')
    # El temporizador del ensayo debe poder registrar y cerrar cualquier aviso.
    QApplication.setAttribute(Qt.AA_DontUseNativeDialogs)
    aplicacion = QApplication.instance() or QApplication([])
    theme.apply(aplicacion)
    registrar_etapa('construir_ventana')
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
        registrar_etapa('abrir')
        ventana.open_path(opciones.archivo)
        limite = QElapsedTimer()
        limite.start()
        while ventana._open_thread is not None:
            assert limite.elapsed() < 60000, ('La apertura no termina', dialogos)
            QTest.qWait(5)
        procesar(aplicacion)
        assert not dialogos, dialogos
        assert ventana.document.path.resolve() == opciones.archivo.resolve()
        registrar_etapa('modelo_abierto')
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
        registrar_etapa('mover')
        ventana.tools._execute(actions.move_entities([muro], 1.25, 0.0))
        procesar(aplicacion)
        despues = architectural.metadata(fuente(ventana.document.doc, identidad))
        assert despues['id'] == identidad
        assert abs(despues['a'][0] - antes['a'][0] - 1.25) < 1e-9
        assert ventana.history.depth == pasos + 1
        registrar_etapa('deshacer')
        ventana._cmd_undo()
        procesar(aplicacion)
        assert architectural.metadata(fuente(ventana.document.doc, identidad)) == antes
        registrar_etapa('rehacer')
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
            'pantalla': {
                'plataforma': aplicacion.platformName(),
                'contexto_gl_valido': ventana.viewport.isValid(),
            },
        }, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        registrar_etapa('datos_guardados')
    finally:
        temporizador.stop()
        ahead.drop()
        if ventana._open_thread is not None:
            assert ventana._open_thread.wait(30000)
        if ventana.document is not None:
            ventana.document.dirty = False
        registrar_etapa('cerrar')
        ventana.close()
        procesar(aplicacion)
        registrar_etapa('cerrada')


if __name__ == '__main__':
    main()
