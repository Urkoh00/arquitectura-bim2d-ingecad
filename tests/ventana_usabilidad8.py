# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: coloca muebles desde clics reales en caras, deshace y reabre el mismo modelo.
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


from PySide6.QtCore import QPoint


def clic(punto):
    x, y = ventana.viewport.view.world_to_screen(*punto)
    QTest.mouseClick(ventana.viewport, Qt.LeftButton, Qt.NoModifier, QPoint(int(x), int(y)))
    esperar()


paredes = []
for a, b in (((0, 0), (6, 0)), ((6, 0), (6, 4)), ((6, 4), (0, 4)), ((0, 4), (0, 0))):
    cambio = api.create_wall(a, b, .2, 3, 0, 'eje')
    transacciones.apply_architectural_change(ctx, cambio)
    paredes.append(cambio.entity)
cambio = api.create_opening(paredes[0], .7, .9, 0, 2.1, kind='door')
transacciones.apply_architectural_change(ctx, cambio, kind='opening')
puerta = cambio.entity
cambio = api.create_opening(paredes[2], 1, 1.2, .9, 1.2, kind='window')
transacciones.apply_architectural_change(ctx, cambio, kind='opening')
vidriera = cambio.entity
assert meta(vidriera)['angle'] == 0
ventana.viewport.view.zoom_extents(-.8, -1.5, 6.8, 4.8)
ventana.regen_in_memory()
esperar()
ficha, leer = modulo(spec, 'muebles_ficha').formulario(ctx, modulo(spec, 'muebles_catalogo').definicion('modulo_bajo'))
ficha._arq['modo_pared'].setCurrentIndex(1)
ficha._arq['separacion_pared'].setValue(.02)
ficha.show()
assert QTest.qWaitForWindowExposed(ficha, 10000)
app.processEvents()
assert ficha._arq['modo_pared'].isVisible()
assert app.primaryScreen().grabWindow(ficha.winId()).save(str(salida/'01_biblioteca_por_cara.png'))
ficha.reject()
escribir('-BLOQUE')
escribir('modulo_bajo')
escribir('cara')
clic((3, .1))
herramienta = ventana.tools.tool
assert herramienta.por_cara and herramienta.guia_pared
assert herramienta.preview_segments((3, 2))
profundidad = ventana.history.depth
clic((3, 2))
fuentes = [e for e in ventana.document.doc.modelspace() if (meta(e) or {}).get('kind') == 'furniture']
assert len(fuentes) == 1 and ventana.history.depth == profundidad + 1
mueble = fuentes[0]
datos = deepcopy(meta(mueble))
assert abs(datos['rotation'] - 180) < 1e-8
huella = modulo(spec, 'muebles').puntos_planta(datos, modulo(spec, 'muebles_catalogo').contorno(datos))
assert abs(min(p[1] for p in huella) - .1) < 1e-8
capturar('02_mueble_ajustado.png')
escribir('U')
assert not any((meta(e) or {}).get('kind') == 'furniture' for e in ventana.document.doc.modelspace())
escribir('REDO')
assert meta(mueble) == datos
escribir('-BLOQUE')
escribir('modulo_bajo')
escribir('cara')
clic((3, .1))
antes = modulo(spec, 'conversion_plan').fingerprint(ventana.document.doc)
profundidad = ventana.history.depth
clic((.2, 2))
assert ventana.history.depth == profundidad
assert modulo(spec, 'conversion_plan').fingerprint(ventana.document.doc) == antes
QTest.keyClick(ventana.viewport, Qt.Key_Escape)
esperar()
assert modulo(spec, 'conversion_plan').fingerprint(ventana.document.doc) == antes
# Una ventana cerrada lleva la palanca vertical; la ficha comparte el ángulo.
formulario, leer = modulo(spec, 'bim_dialogs').carpentry_form(ctx, meta(vidriera), editing=True)
assert formulario._arq['angle'].value() == 0
formulario.show()
assert QTest.qWaitForWindowExposed(formulario, 10000)
app.processEvents()
assert app.primaryScreen().grabWindow(formulario.winId()).save(str(salida/'03_ventana_cerrada.png'))
formulario.reject()
# El alzado usa el mismo sólido que el contrato, sin símbolos de manilla añadidos.
vistas = modulo(spec, 'vistas_arq')
vistas.generar(ctx, dict(tipo='alzado', nombre='Mobiliario y herrajes', p=[6, 1], q=[0, 1],
                        lado=[3, 0], profundidad=2, insert=[10, 0]))
esperar()
vistas.generar(ctx, dict(tipo='alzado', nombre='Ventana cerrada', p=[0, 3], q=[6, 3],
                        lado=[3, 4], profundidad=2, insert=[18, 0]))
esperar()
ventana.viewport.view.zoom_extents(-1, -2, 25, 5)
ventana.regen_in_memory()
esperar()
capturar('04_planta_y_alzado.png')
contrato = modulo(spec, 'exchange').build(ventana.document.doc)
ruta = salida / 'muebles_pared.dxf'
guardado = ventana.document
ventana.document.save_as(ruta)
assert ventana.close_document()
ventana.open_path(ruta)
limite = time.monotonic() + 40
while getattr(ventana, '_open_thread', None) is not None:
    app.processEvents()
    QTest.qWait(20)
    assert time.monotonic() < limite
esperar()
assert ventana.document is not guardado
assert modulo(spec, 'exchange').build(ventana.document.doc) == contrato
capturar('05_dxf_reabierto.png')
(salida / 'muebles_pared.arqbim').write_text(json.dumps(contrato, ensure_ascii=False))
(salida / 'CONSOLA.txt').write_text(ventana.command_line.history.toPlainText())
resultado = {'version': spec.version, 'perfil': os.environ['ARQ_PERFIL'], 'qt': app.platformName(),
             'opengl_valido': ventana.viewport.isValid(), 'clics_reales_en_cara': True,
             'trasera_en_cara_fisica': True, 'un_deshacer_rehacer': True,
             'rechazo_sin_cambios': True, 'escape_sin_cambios': True, 'alzado_desde_solido': True,
             'ficha_ventana_cerrada': True, 'dxf_documento_distinto': True,
             'contrato_persistente': True, 'errores_qt': errores}
assert not errores, errores
(salida / 'RESULTADO.json').write_text(json.dumps(resultado, ensure_ascii=False, indent=2)+'\n')
ventana.document.dirty = False
ventana.close()
app.processEvents()
print(json.dumps(resultado, ensure_ascii=False))
