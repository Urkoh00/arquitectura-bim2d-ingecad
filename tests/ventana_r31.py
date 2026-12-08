# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: verifica copias, selección por cara y borrado en una ventana nativa de Planos 2D.
import faulthandler
import json
import os
import sys
import time
import traceback
from pathlib import Path

faulthandler.dump_traceback_later(120, exit=True)
RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [os.environ['INGECAD_SRC'], str(RAIZ)]
from core.plugins import load_plugin
from PySide6.QtCore import QPoint, Qt, qVersion
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from views.main_window import MainWindow

from tests.test_r31_copias_grupos import comprobar_grupos, modelo

salida = Path(sys.argv[1])
operacion = sys.argv[2]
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
sesion, original, seleccion = modelo(cargado.spec)
original_id = sesion.meta(original)['id']
ventana = MainWindow()
ventana.plugins.loaded[cargado.spec.id] = cargado
assert ventana.plugins.activate(cargado.spec.id)
ventana.new_document('Modelo sintético R31: ' + operacion)
ventana.document = sesion.document
ventana.tools.attach_document(ventana.document)
ventana.plugins.document_opened(ventana.document)
ventana.show()
QTest.qWaitForWindowExposed(ventana, 5000)


def esperar():
    limite = time.monotonic() + 20
    while time.monotonic() < limite:
        app.processEvents()
        temporizador = getattr(ventana.tools, '_regen_timer', None)
        pendiente = temporizador is not None and temporizador.isActive()
        if getattr(ventana, '_regen_worker', None) is None and not pendiente:
            QTest.qWait(40)
            if not ventana.tools.caches_warming():
                return
        QTest.qWait(15)
    raise AssertionError('No termina la regeneración nativa')


def escribir(texto):
    linea = ventana.command_line.input
    linea.setFocus()
    QTest.keyClicks(linea, texto)
    QTest.keyClick(linea, Qt.Key_Return)
    esperar()
    assert not fallos, fallos


def captura(nombre):
    esperar()
    imagen = ventana.screen().grabWindow(ventana.winId())
    assert not imagen.isNull()
    assert imagen.save(str(salida / (nombre + '.png')))


def picar(x, y):
    ventana.tools.clear_selection()
    px, py = ventana.viewport.view.world_to_screen(x, y)
    ventana.viewport.setFocus()
    QTest.mouseClick(ventana.viewport, Qt.LeftButton, pos=QPoint(int(px), int(py)))
    esperar()
    return {e.dxf.handle for e in ventana.tools.selected_entities()}


ventana.viewport.view.zoom_extents(-1, -1, 11, 5)
ventana.regen_in_memory()
esperar()
captura('01_antes')
assert original.dxf.handle in picar(2, 0)
profundidad = ventana.history.depth
if operacion == 'copia':
    respuestas = ('COPY', '0,0', '0,4', '')
elif operacion == 'simetria':
    respuestas = ('MIRROR', '0,2', '4,2', '')
else:
    respuestas = ('ARRAY', '_Rectangular', '2', '2', '4', '6')
for respuesta in respuestas:
    escribir(respuesta)
ids = comprobar_grupos(sesion)
assert len(ids) == (4 if operacion == 'matriz' else 2)
assert ventana.history.depth == profundidad + 1
captura('02_despues')
escribir('U')
assert comprobar_grupos(sesion) == {original_id}
escribir('REDO')
assert comprobar_grupos(sesion) == ids
captura('03_rehacer')
copia = next(e for e in sesion.walls().values() if sesion.meta(e)['id'] != original_id
             and sesion.meta(e)['a'][1] > 3)
seleccionados = picar(2, 4)
assert copia.dxf.handle in seleccionados
captura('04_cara_seleccionada')
escribir('ERASE')
assert sesion.meta(copia)['id'] not in comprobar_grupos(sesion)
assert ventana.history.depth == profundidad + 2
captura('05_borrado')
escribir('U')
assert comprobar_grupos(sesion) == ids
captura('06_borrado_deshecho')
escribir('REDO')
assert len(comprobar_grupos(sesion)) == len(ids) - 1
ventana.document.save_as(salida / 'sintetico.dxf')
resultado = {'operacion': operacion, 'perfil': os.environ['ARQ_PERFIL'],
             'plataforma': app.platformName(), 'qt': qVersion(),
             'identidades': sorted(ids), 'eje_seleccionado_al_picar_cara': True,
             'copiar_un_paso': True, 'borrar_un_paso': True,
             'deshacer_rehacer': True, 'excepciones': fallos}
(salida / 'RESULTADO.json').write_text(json.dumps(resultado, ensure_ascii=False, indent=2) + '\n')
(salida / 'ORDENES.txt').write_text(ventana.command_line.history.toPlainText())
ventana.document.dirty = False
ventana.close()
print(json.dumps(resultado, ensure_ascii=False))
