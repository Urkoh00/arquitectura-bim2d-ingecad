# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: cámaras exterior e interior, vista previa, actualización y reapertura desde disco.
import json
import os
import sys
import time
import traceback
from copy import deepcopy
from pathlib import Path

raiz = Path(__file__).resolve().parents[1]
salida = Path(sys.argv[1]).resolve()
salida.mkdir(parents=True, exist_ok=True)
sys.path[:0] = [os.environ['INGECAD_SRC'], str(raiz)]
from core.plugins import load_plugin
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from views.main_window import MainWindow
from tests.escenarios_r27 import modulo

app = QApplication([])
errores = []


def registrar(tipo, error, traza):
    errores.append(''.join(traceback.format_exception(tipo, error, traza)))
    sys.stderr.write(errores[-1])


sys.excepthook = registrar
cargado = load_plugin(Path(os.environ.get('ARQ_PRUEBA_PLUGIN', raiz / 'arquitectura_ingecad')),
                      bundled=False)
assert cargado.available, cargado.reason
spec = cargado.spec
ventana = MainWindow()
ventana.plugins.loaded[spec.id] = cargado
assert ventana.plugins.activate(spec.id)
ventana.new_document()
ventana.resize(1800, 1100)
ventana.show()
assert QTest.qWaitForWindowExposed(ventana, 10000)
ventana.activateWindow()
QTest.qWait(100)
assert ventana.viewport.isValid()
ctx = ventana.plugins.context()
meta = modulo(spec, 'architectural').metadata
api = modulo(spec, 'architectural_v10')
transacciones = modulo(spec, 'transactions')


def esperar():
    limite = time.monotonic() + 40
    while time.monotonic() < limite:
        app.processEvents()
        temporizador = getattr(ventana.tools, '_regen_timer', None)
        if (getattr(ventana, '_regen_worker', None) is None
                and not (temporizador is not None and temporizador.isActive())
                and not ventana.tools.caches_warming()):
            QTest.qWait(60)
            assert not errores, errores
            return
        QTest.qWait(20)
    raise AssertionError('No termina la regeneración nativa')


def escribir(texto):
    entrada = ventana.command_line.input
    entrada.setFocus()
    QTest.keyClicks(entrada, texto)
    QTest.keyClick(entrada, Qt.Key_Return)
    esperar()


def capturar(nombre):
    assert app.primaryScreen().grabWindow(ventana.winId()).save(str(salida / nombre))


modelo = modulo(spec, 'cotas_seleccion_modelo')
interfaz = modulo(spec, 'cotas_seleccion')
paredes = []
for a, b in (((0, 0), (6, 0)), ((6, 0), (6, 4)), ((6, 4), (0, 4)), ((0, 4), (0, 0))):
    cambio = api.create_wall(a, b, .2, 3, 0, 'eje')
    transacciones.apply_architectural_change(ctx, cambio)
    paredes.append(cambio.entity)
cambio = api.create_opening(paredes[0], 1, .9, 0, 2.1, kind='door')
transacciones.apply_architectural_change(ctx, cambio, kind='opening')
puerta = cambio.entity
cambio = api.create_opening(paredes[0], 3.8, 1, .9, 1.2, kind='window')
transacciones.apply_architectural_change(ctx, cambio, kind='opening')
ventana_fuente = cambio.entity
esperar()
ventana.viewport.view.zoom_extents(-.8, -1.5, 6.8, 4.5)
ventana.regen_in_memory()
esperar()


def seleccionar(fuente):
    identificador = meta(fuente)['id']
    trazos = [e for e in ventana.document.doc.modelspace()
              if (meta(e) or {}).get('kind') == 'opening_symbol'
              and (meta(e) or {}).get('opening_id') == identificador]
    assert trazos and ctx.select(trazos)
    QTest.qWait(250)
    controlador = interfaz.instalar(ctx)
    assert controlador.datos and controlador.datos['id'] == identificador
    return controlador


def editar(controlador, rol, texto, tecla=Qt.Key_Return):
    boton = controlador.botones[rol]
    assert boton.isVisible()
    QTest.mouseClick(boton, Qt.LeftButton)
    QTest.qWait(50)
    assert controlador.editor.isVisible() and controlador.editor.hasFocus(), (
        controlador.rol, app.focusWidget(), ventana.isActiveWindow())
    QTest.keyClick(controlador.editor, Qt.Key_A, Qt.ControlModifier)
    QTest.keyClicks(controlador.editor, texto)
    QTest.keyClick(controlador.editor, tecla)
    esperar()
    QTest.qWait(250)


controlador = seleccionar(puerta)
antes = deepcopy(meta(puerta))
profundidad = ventana.history.depth
assert controlador.botones['hoja'].isVisible()
assert controlador.botones['hueco'].isVisible()
capturar('01_puerta_cotas_temporales.png')
editar(controlador, 'inicio', '140cm')
assert abs(meta(puerta)['offset'] - 1.5) < 1e-8  # esquina interior en 0,1 m
assert ventana.history.depth == profundidad + 1
assert meta(puerta)['id'] == antes['id'] and meta(puerta)['wall_id'] == antes['wall_id']
assert controlador.datos and controlador.botones['hoja'].isVisible()
escribir('U')
assert meta(puerta) == antes
escribir('REDO')
assert abs(meta(puerta)['offset'] - 1.5) < 1e-8
controlador = seleccionar(puerta)
editar(controlador, 'hoja', '88,5cm')
assert abs(meta(puerta)['leaf'] - .885) < 1e-9
assert abs(meta(puerta)['width'] - .885 - 2 * meta(puerta)['frame_width']) < 1e-9
profundidad = ventana.history.depth
editar(controlador, 'hoja', '0,885')
assert ventana.history.depth == profundidad
editar(controlador, 'inicio', '2', Qt.Key_Escape)
assert ventana.history.depth == profundidad
editar(controlador, 'hoja', '9')
assert ventana.history.depth == profundidad and controlador.editor.isVisible(), (
    ventana.history.depth, profundidad, controlador.rol, app.focusWidget(),
    ventana.command_line.history.toPlainText()[-1500:])
capturar('02_rechazo_sin_modificar.png')
QTest.keyClick(controlador.editor, Qt.Key_Escape)
controlador = seleccionar(ventana_fuente)
assert not controlador.botones['hoja'].isVisible()
editar(controlador, 'hueco', '120cm')
assert abs(meta(ventana_fuente)['width'] - 1.2) < 1e-9
assert meta(ventana_fuente)['offset'] == 3.8
capturar('03_ventana_editada.png')
# Zoom: las etiquetas cambian de posición sin mutar el dibujo.
profundidad = ventana.history.depth
posicion = controlador.botones['hueco'].pos()
ventana.viewport.view.zoom_extents(-1, -2, 8, 6)
ventana.viewport.update()
QTest.qWait(350)
assert controlador.botones['hueco'].pos() != posicion
assert ventana.history.depth == profundidad
ctx.select([])
QTest.qWait(250)
assert controlador.datos is None and not controlador.editor.isVisible()
seleccionar(puerta)
escribir('LINE')
QTest.qWait(250)
assert controlador.datos is None
QTest.keyClick(ventana.viewport, Qt.Key_Escape)
esperar()
# Los datos se reabren desde disco, con otro Document y símbolos regenerados.
ventana.document.save_as(salida / 'cotas_seleccion.dxf')
anterior = ventana.document
assert ventana.close_document()
ventana.open_path(salida / 'cotas_seleccion.dxf')
limite = time.monotonic() + 40
while getattr(ventana, '_open_thread', None) is not None:
    app.processEvents()
    QTest.qWait(20)
    assert time.monotonic() < limite
esperar()
assert ventana.document is not anterior
puerta = next(e for e in ventana.document.doc.modelspace()
              if (meta(e) or {}).get('id') == antes['id'])
seleccionar(puerta)
capturar('04_dxf_reabierto.png')
resultado = {'version': spec.version, 'perfil': os.environ['ARQ_PERFIL'],
             'qt': app.platformName(), 'opengl_valido': ventana.viewport.isValid(),
             'clics_en_cotas': True, 'ancho_hoja_distinto_hueco': True,
             'un_deshacer_rehacer': True, 'identidades_conservadas': True,
             'escape_sin_cambios': True, 'rechazo_sin_cambios': True,
             'zoom_y_seleccion': True, 'dxf_documento_distinto': True,
             'errores_qt': errores}
(salida / 'cotas_seleccion.arqbim').write_text(json.dumps(
    modulo(spec, 'exchange').build(ventana.document.doc), ensure_ascii=False))
(salida / 'CONSOLA.txt').write_text(ventana.command_line.history.toPlainText())
(salida / 'RESULTADO.json').write_text(json.dumps(resultado, ensure_ascii=False, indent=2))
ventana.document.dirty = False
ventana.close()
app.processEvents()
assert not errores, errores
print(json.dumps(resultado, ensure_ascii=False))
