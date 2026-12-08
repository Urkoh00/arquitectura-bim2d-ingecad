# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: selecciona las 25 órdenes en AYUDAARQ mediante la ventana real y guarda sus esquemas.
import faulthandler
import json
import os
from pathlib import Path
import sys
import time
import traceback

faulthandler.dump_traceback_later(120, exit=True)
RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [os.environ['INGECAD_SRC'], str(RAIZ)]
from PySide6.QtCore import QPoint, QPointF, Qt, QTimer, qVersion
from PySide6.QtGui import QWheelEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialogButtonBox
from core.plugins import load_plugin
from views.main_window import MainWindow
from tests.escenarios_r27 import modulo
from tests.test_r29_h_diagnostico import modelo, estado_lectura
from tests.test_r29_i_ayuda_esquemas import OBLIGATORIAS

salida = Path(sys.argv[1])
salida.mkdir(parents=True, exist_ok=True)
app = QApplication([])
excepciones = []


def registrar_excepcion(tipo, error, traza):
    texto = ''.join(traceback.format_exception(tipo, error, traza))
    excepciones.append(texto)
    sys.stderr.write(texto)


sys.excepthook = registrar_excepcion
cargado = load_plugin(RAIZ / 'arquitectura_ingecad', bundled=False)
assert cargado.available, cargado.reason
sesion = modelo(cargado.spec)
ventana = MainWindow()
ventana.plugins.loaded[cargado.spec.id] = cargado
assert ventana.plugins.activate(cargado.spec.id)
ventana.new_document('Modelo sintético R29: ayuda')
ventana.document = sesion.document
ventana.tools.attach_document(ventana.document)
ventana.plugins.document_opened(ventana.document)
ventana.show()
QTest.qWaitForWindowExposed(ventana, 5000)
recorrido = []
cuadros = []


def esperar_regeneracion():
    limite = time.monotonic() + 15
    while time.monotonic() < limite:
        app.processEvents()
        temporizador = getattr(ventana.tools, '_regen_timer', None)
        pendiente = temporizador is not None and temporizador.isActive()
        if getattr(ventana, '_regen_worker', None) is None and not pendiente:
            QTest.qWait(30)
            if not ventana.tools.caches_warming():
                return
        QTest.qWait(15)
    raise AssertionError('No termina la regeneración')


def atender_cuadro():
    cuadro = app.activeModalWidget()
    if cuadro is None:
        return
    temporizador.stop()
    cuadros.append(cuadro.windowTitle())
    try:
        assert hasattr(cuadro, 'esquema'), cuadro.windowTitle()
        hojas = {cuadro.arbol.topLevelItem(i).child(j).text(0):
                 cuadro.arbol.topLevelItem(i).child(j)
                 for i in range(cuadro.arbol.topLevelItemCount())
                 for j in range(cuadro.arbol.topLevelItem(i).childCount())}
        for orden in OBLIGATORIAS:
            hoja = hojas[orden]
            cuadro.arbol.scrollToItem(hoja)
            app.processEvents()
            rectangulo = cuadro.arbol.visualItemRect(hoja)
            assert rectangulo.isValid()
            QTest.mouseClick(cuadro.arbol.viewport(), Qt.LeftButton,
                             pos=rectangulo.center())
            QTest.qWait(25)
            datos = cuadro.esquema.datos
            assert datos is not None and datos.orden == orden, (orden, cuadro.esquema.error)
            assert datos.trazos and datos.clics and cuadro.esquema.lienzo.isVisible()
            assert cuadro.esquema.error is None
            captura = cuadro.screen().grabWindow(cuadro.winId())
            if captura.isNull():
                captura = cuadro.grab()
            assert not captura.isNull()
            assert captura.save(str(salida / (orden + '.png')))
            recorrido.append({'orden': orden, 'trazos': len(datos.trazos),
                              'textos': len(datos.textos), 'clics': len(datos.clics),
                              'resultado': datos.resultado, 'captura': orden + '.png'})
            if orden == 'MEMORIACARP':
                lienzo = cuadro.esquema.lienzo
                rueda = QWheelEvent(QPointF(145, 235), QPointF(145, 235),
                                    QPoint(), QPoint(0, 720), Qt.NoButton, Qt.NoModifier,
                                    Qt.NoScrollPhase, False)
                app.sendEvent(lienzo, rueda)
                QTest.qWait(25)
                assert lienzo.aumento > 2
                ampliacion = cuadro.screen().grabWindow(cuadro.winId())
                if ampliacion.isNull():
                    ampliacion = cuadro.grab()
                assert ampliacion.save(str(salida / 'MEMORIACARP_ampliada.png'))
                QTest.mouseDClick(lienzo, Qt.LeftButton)
                assert lienzo.aumento == 1
    finally:
        cuadro.findChild(QDialogButtonBox).button(QDialogButtonBox.Close).click()


ventana.regen_in_memory()
esperar_regeneracion()
ventana.viewport.zoom_extents()
esperar_regeneracion()
antes = estado_lectura(cargado.spec, ventana.document)
profundidad = ventana.history.depth
sucio = ventana.document.dirty
preselecciones = modulo(cargado.spec, 'double_click')._PRESETS.copy()
distancia = modulo(cargado.spec, 'wall_tools').MuroParaleloTool._last_distance
temporizador = QTimer()
temporizador.timeout.connect(atender_cuadro)
temporizador.start(50)
linea = ventana.command_line.input
linea.setFocus()
QTest.keyClicks(linea, 'AYUDAARQ')
QTest.keyClick(linea, Qt.Key_Return)
esperar_regeneracion()
assert len(cuadros) == 1 and len(recorrido) == len(OBLIGATORIAS)
assert estado_lectura(cargado.spec, ventana.document) == antes
assert ventana.history.depth == profundidad and ventana.document.dirty == sucio
assert modulo(cargado.spec, 'double_click')._PRESETS == preselecciones
assert modulo(cargado.spec, 'wall_tools').MuroParaleloTool._last_distance == distancia
assert not excepciones
resultado = {'plataforma': app.platformName(), 'perfil': os.environ['ARQ_PERFIL'],
             'qt': qVersion(), 'python': sys.version.split()[0],
             'cuadros': cuadros, 'recorrido': recorrido, 'modelo_igual': True,
             'historial_igual': True, 'marca_modificado_igual': True,
             'preselecciones_iguales': True, 'excepciones': excepciones}
(salida / 'RESULTADO.json').write_text(json.dumps(resultado, ensure_ascii=False, indent=2) + '\n')
ventana.document.dirty = False
ventana.close()
print('RESULTADO ' + json.dumps(resultado, ensure_ascii=False))
