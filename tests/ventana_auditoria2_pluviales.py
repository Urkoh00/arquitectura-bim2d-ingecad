# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: documenta la aceptación del reparto en la ventana nativa de IngeCAD.
import faulthandler
import json
import os
import subprocess
import sys
import time
import traceback
from pathlib import Path

faulthandler.dump_traceback_later(180, exit=True)
raiz = Path(sys.argv[1]).resolve()
salida = Path(sys.argv[2]).resolve()
salida.mkdir(parents=True, exist_ok=True)
sys.path[:0] = [os.environ['INGECAD_SRC'], str(raiz)]
from core.plugins import PluginContext, load_plugin
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from views.main_window import MainWindow

from tests.escenarios_r27 import modulo

app = QApplication([])
fallos = []
def registrar(tipo, error, traza):
    fallos.append(''.join(traceback.format_exception(tipo, error, traza)))
    sys.stderr.write(fallos[-1])
sys.excepthook = registrar
cargado = load_plugin(raiz / 'arquitectura_ingecad', bundled=False)
assert cargado.available, cargado.reason
ventana = MainWindow()
ventana.plugins.loaded[cargado.spec.id] = cargado
assert ventana.plugins.activate(cargado.spec.id)
ventana.new_document()
ventana.resize(1800, 1200)
ventana.show()
assert QTest.qWaitForWindowExposed(ventana, 5000)
assert ventana.viewport.isValid()
ctx = PluginContext(host=ventana, echo=lambda texto: None)
mod = lambda nombre: modulo(cargado.spec, nombre)
L, T, A, S = [mod(n) for n in ('levels', 'transactions', 'architectural_v10', 'slabs')]
meta = mod('architectural').metadata

def esperar():
    limite = time.monotonic() + 30
    while time.monotonic() < limite:
        app.processEvents()
        temporizador = getattr(ventana.tools, '_regen_timer', None)
        if (getattr(ventana, '_regen_worker', None) is None
                and not (temporizador is not None and temporizador.isActive())):
            QTest.qWait(40)
            if not ventana.tools.caches_warming():
                return
        QTest.qWait(15)
    raise AssertionError('No termina la regeneración nativa')

def ejecutar(cambio, clase=None):
    T.apply_architectural_change(ctx, cambio, kind=clase)
    esperar()
    return getattr(cambio, "entity", None)

def capturar(dialogo, nombre):
    dialogo.show()
    assert QTest.qWaitForWindowExposed(dialogo, 5000)
    QTest.qWait(120)
    assert dialogo.grab().save(str(salida / nombre))

C, CAD, P = [mod(n) for n in ('cubiertas', 'cubiertas_cad', 'cubiertas_pluviales')]
niveles = L.load(ventana.document)
modelo = C.crear_fuente([(0, 0), (8, 0), (8, 6), (0, 6)],
                       nivel_id=niveles['active'], desfase=3, pendiente=.5)
modelo['drainage'] = {**P.configuracion(), 'intensity': 10000,
                     'table_insert': [10, 6], 'table_include_bim': True}
techo = ejecutar(CAD.crear(modelo), 'roof')
modelo = CAD.leer(techo)
assert P.medir(modelo)['estado'] == 'pendiente'
dialogo, leer = mod('cubiertas_pluviales_tools').formulario(ctx, modelo)
assert not dialogo._arq['accept_distribution'].currentData()
capturar(dialogo, '01_propuesta_sin_aceptar.png')
dialogo._arq['accept_distribution'].setCurrentIndex(
    dialogo._arq['accept_distribution'].findData(True))
valores = leer()
capturar(dialogo, '02_propuesta_aceptada.png')
dialogo.accept()
antes = mod('exchange').build(ventana.document.doc)
profundidad = ventana.history.depth
ventana.tools.start_tool('PLUVIALCUBIERTA')
herramienta = ventana.tools.tool
herramienta.entidad = techo
herramienta.modelo = modelo
herramienta._aceptar(valores)
esperar()
assert ventana.history.depth == profundidad + 1
despues = mod('exchange').build(ventana.document.doc)
assert P.medir(CAD.leer(techo))['estado'] == 'resuelto'
ventana.history.undo()
esperar()
assert mod('exchange').build(ventana.document.doc) == antes
ventana.history.redo()
esperar()
assert mod('exchange').build(ventana.document.doc) == despues
ventana.viewport.view.zoom_extents(-2, -2, 26, 12)
ventana.regen_in_memory()
esperar()
ventana.viewport.update()
QTest.qWait(250)
assert ventana.screen().grabWindow(ventana.winId()).save(str(salida / '03_reparto_y_cuadro.png'))
ventana.document.save_as(salida / 'reparto_aceptado.dxf')
mod('exchange').write(ventana.document.doc, salida / 'reparto_aceptado.arqbim')
mod('cubiertas_pluviales_cad').escribir_csv(CAD.leer(techo), salida / 'reparto.csv')
resultado = {'ventana_nativa': True, 'OpenGL_valido': ventana.viewport.isValid(),
             'sin_aceptar_pendiente': True, 'aceptacion_explicita': True,
             'un_deshacer_rehacer': True, 'resumen': P.medir(CAD.leer(techo)),
             'fuentes_commit': subprocess.check_output(
                 ['git', '-C', str(raiz), 'rev-parse', 'HEAD'], text=True, encoding="utf-8").strip(),
             'errores_qt': fallos}
(salida / 'RESULTADO_INGECAD.json').write_text(
    json.dumps(resultado, indent=2, ensure_ascii=False) + '\n')
assert not fallos
ventana.close()
app.processEvents()
faulthandler.cancel_dump_traceback_later()
