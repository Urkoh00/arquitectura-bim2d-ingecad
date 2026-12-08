# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: abre ARQDIAG real, copia el informe y comprueba la paridad sin cuadros de -ARQDIAG.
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
from PySide6.QtCore import Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialogButtonBox, QFileDialog, QPlainTextEdit, QPushButton
from core.plugins import load_plugin
from views.main_window import MainWindow
from tests.escenarios_r27 import modulo
from tests.test_r29_h_diagnostico import modelo, estado_lectura
from tests.test_r28a_plano import generar

salida = Path(sys.argv[1])
salida.mkdir(parents=True, exist_ok=True)
app = QApplication([])
fallos = []


def registrar_excepcion(tipo, error, traza):
    texto = ''.join(traceback.format_exception(tipo, error, traza))
    fallos.append(texto)
    sys.stderr.write(texto)


sys.excepthook = registrar_excepcion
cargado = load_plugin(RAIZ / 'arquitectura_ingecad', bundled=False)
assert cargado.available, cargado.reason
sesion = modelo(cargado.spec)
muro = next(iter(sesion.walls().values()))
cambio = modulo(cargado.spec, 'architectural_v10').create_opening(
    muro, 1, 0.885, 0, 2.1, kind='door')
modulo(cargado.spec, 'transactions').apply_architectural_change(
    sesion.tool('CARPINTERIA').ctx, cambio, kind='opening')
generar(sesion, cargado.spec)
ventana = MainWindow()
ventana.plugins.loaded[cargado.spec.id] = cargado
assert ventana.plugins.activate(cargado.spec.id)
ventana.new_document('Modelo sintético R29: diagnóstico')
ventana.document = sesion.document
ventana.tools.attach_document(ventana.document)
ventana.plugins.document_opened(ventana.document)
ventana.show()
QTest.qWaitForWindowExposed(ventana, 5000)
cuadros = []
contenido_gui = []


def esperar_regeneracion():
    limite = time.monotonic() + 15
    while time.monotonic() < limite:
        app.processEvents()
        temporizador = getattr(ventana.tools, '_regen_timer', None)
        pendiente = temporizador is not None and temporizador.isActive()
        if getattr(ventana, '_regen_worker', None) is None and not pendiente:
            QTest.qWait(40)
            if not ventana.tools.caches_warming():
                return
        QTest.qWait(15)
    raise AssertionError('No termina la regeneración')


def escribir(texto):
    ventana.activateWindow()
    app.processEvents()
    linea = ventana.command_line.input
    linea.setFocus()
    QTest.keyClicks(linea, texto)
    QTest.keyClick(linea, Qt.Key_Return)
    esperar_regeneracion()


def atender_cuadro():
    cuadro = app.activeModalWidget()
    if cuadro is None or id(cuadro) in cuadros:
        return
    cuadros.append(id(cuadro))
    assert not isinstance(cuadro, QFileDialog), 'El diagnóstico no necesita un selector de archivos'
    assert cuadro.windowTitle() == 'Arquitectura — Diagnóstico'
    editor = cuadro.findChild(QPlainTextEdit, 'informe_arq')
    assert editor.isReadOnly()
    contenido_gui.append(editor.toPlainText())
    cuadro.findChild(QPushButton, 'copiar_informe').click()
    QTest.qWait(80)
    captura = cuadro.screen().grabWindow(cuadro.winId())
    if captura.isNull():
        captura = cuadro.grab()
    captura.save(str(salida / 'diagnostico.png'))
    cuadro.findChild(QDialogButtonBox).button(QDialogButtonBox.Close).click()


temporizador = QTimer()
temporizador.timeout.connect(atender_cuadro)
temporizador.start(50)
ventana.regen_in_memory()
esperar_regeneracion()
ventana.viewport.zoom_extents()
esperar_regeneracion()
antes = estado_lectura(cargado.spec, ventana.document)
profundidad = ventana.history.depth
sucio = ventana.document.dirty
escribir('ARQDIAG')
assert len(cuadros) == 1 and len(contenido_gui) == 1
assert app.clipboard().text() == contenido_gui[0]
(salida / 'COPIA_FICHA.txt').write_text(app.clipboard().text(), encoding='utf-8')
assert estado_lectura(cargado.spec, ventana.document) == antes
escribir('-ARQDIAG')
assert len(cuadros) == 1
escribir('-ARQDIAG copiar')
assert len(cuadros) == 1
assert app.clipboard().text() == contenido_gui[0]
assert estado_lectura(cargado.spec, ventana.document) == antes
assert ventana.history.depth == profundidad
assert ventana.document.dirty == sucio
assert not fallos
(salida / 'COPIA_TEXTO.txt').write_text(app.clipboard().text(), encoding='utf-8')
ventana.document.save_as(salida / 'modelo.dxf')
captura = ventana.screen().grabWindow(ventana.winId())
if captura.isNull():
    captura = ventana.grab()
captura.save(str(salida / 'plano.png'))
resultado = {'plataforma': app.platformName(), 'perfil': os.environ['ARQ_PERFIL'],
             'cuadros_ficha': len(cuadros), 'cuadros_variantes': 0,
             'copias_iguales': True, 'modelo_igual': True,
             'historial_igual': True, 'marca_modificado_igual': True, 'excepciones': fallos}
(salida / 'RESULTADO.json').write_text(json.dumps(resultado, ensure_ascii=False, indent=2) + '\n')
ventana.document.dirty = False
ventana.close()
print('RESULTADO ' + json.dumps(resultado, ensure_ascii=False))
