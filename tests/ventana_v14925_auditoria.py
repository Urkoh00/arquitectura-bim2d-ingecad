# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: prueba ventanas reales de entrada de desnivel, medidas SOLAR y cambio de dibujo del panel.
# ruff: noqa: E402
# El anfitrión y sus módulos Qt se importan después de configurar sus rutas y directorios de prueba.
import faulthandler
import json
import os
import sys
import time
from pathlib import Path

faulthandler.dump_traceback_later(180, exit=True)
raiz = Path(__file__).resolve().parents[1]
sys.path[:0] = [os.environ['INGECAD_SRC'], str(raiz)]
salida = Path(sys.argv[1]).resolve()
salida.mkdir(parents=True, exist_ok=True)
os.environ.setdefault('XDG_CONFIG_HOME', str(salida / 'config'))
os.environ.setdefault('XDG_DATA_HOME', str(salida / 'datos'))
from core.actions import AddEntityCommand
from core.plugins import PluginContext, load_plugin
from PySide6.QtCore import Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialogButtonBox, QInputDialog, QTreeWidget
from views.main_window import MainWindow

from tests.escenarios_r27 import modulo

app = QApplication([])
cargado = load_plugin(raiz / 'arquitectura_ingecad', bundled=False)
assert cargado.available, cargado.reason
ventana = MainWindow()
ventana.plugins.loaded[cargado.spec.id] = cargado
assert ventana.plugins.activate(cargado.spec.id)
ventana.resize(1700, 1050)
ventana.new_document()
ventana.show()
assert QTest.qWaitForWindowExposed(ventana, 10000)
assert ventana.viewport.isValid()
contexto = PluginContext(host=ventana, echo=ventana.command_line.echo)
meta = modulo(cargado.spec, 'architectural').metadata
errores = []
excepcion_original = sys.excepthook

def registrar_excepcion(tipo, error, traza):
    errores.append(str(error))
    excepcion_original(tipo, error, traza)

sys.excepthook = registrar_excepcion


def esperar():
    limite = time.monotonic() + 20
    while time.monotonic() < limite:
        app.processEvents()
        timer = getattr(ventana.tools, '_regen_timer', None)
        if (getattr(ventana, '_regen_worker', None) is None
                and not (timer is not None and timer.isActive())):
            QTest.qWait(80)
            if not ventana.tools.caches_warming():
                return
        QTest.qWait(20)
    raise AssertionError('No terminó de regenerar la ventana')


def responder_dialogo(texto=None, captura=None):
    limite = time.monotonic() + 10

    def responder():
        dialogo = QApplication.activeModalWidget()
        if dialogo is None:
            assert time.monotonic() < limite, 'No apareció la ficha esperada'
            QTimer.singleShot(30, responder)
            return
        if texto is not None:
            assert isinstance(dialogo, QInputDialog), type(dialogo)
            dialogo.setTextValue(texto)
        if captura:
            assert dialogo.grab().save(str(salida / captura))
        botones = dialogo.findChild(QDialogButtonBox)
        assert botones is not None
        QTest.mouseClick(botones.button(QDialogButtonBox.Ok), Qt.LeftButton)

    QTimer.singleShot(70, responder)


responder_dialogo()
contexto.run_command('ESCALERAARQ')
herramienta = ventana.tools.tool
contexto.run_command('3,5')
ante = dict(herramienta.values)
responder_dialogo('-2', '01_desnivel_invalido.png')
contexto.run_command('Desnivel')
assert herramienta.values == ante and herramienta.arranque == (3, 5)
assert ventana.tools.tool is herramienta
responder_dialogo('3,15')
contexto.run_command('Desnivel', '8,5')
escaleras = [e for e in ventana.document.doc.modelspace() if (meta(e) or {}).get('kind') == 'stair']
assert len(escaleras) == 1 and abs(meta(escaleras[0])['rise'] - 3.15) < 1e-8
assert meta(escaleras[0])['risers'] == 18
contexto.regen()
esperar()
ventana.viewport.view.zoom_extents(-1, -1, 10, 7)
ventana.viewport.update()
QTest.qWait(150)
assert ventana.grab().save(str(salida / '02_escalera_recuperada.png'))

contexto.run_command('SOLAR', 'Nueva', '0,0', '2+2', '', '2,5+2,5', '1,5*2')
solar = ventana.tools.tool
assert solar.fase == 'lado' and solar.l1 == 5 and solar.l2 == 3
profundidad = ventana.history.depth
contexto.run_command('4,3')
assert abs(solar._total() - 6) < 1e-8
assert ventana.history.depth == profundidad + 1
assert len(list(ventana.document.doc.modelspace().query('LINE'))) == 3
ventana.history.undo()
assert len(list(ventana.document.doc.modelspace().query('LINE'))) == 0
ventana.history.redo()
assert len(list(ventana.document.doc.modelspace().query('LINE'))) == 3
ventana.tools.cancel()
contexto.regen()
esperar()
ventana.viewport.view.zoom_extents(-1, -1, 10, 7)
ventana.viewport.update()
QTest.qWait(150)
assert ventana.grab().save(str(salida / '03_solar_medidas_compuestas.png'))
ventana.document.save_as(salida / 'primero.dxf')
primero = ventana.document
orden = AddEntityCommand('Punto de prueba', lambda m: m.add_point((20, 20)))
contexto.execute(orden)
identificador = orden.entity.dxf.handle

# Se aísla aquí la interfaz de contexto: estas filas no son un cálculo normativo.
panel_modulo = modulo(cargado.spec, 'cumplimiento_tools')
evaluar_original = panel_modulo.C.evaluar


def evaluar_contexto(documento):
    nombre = 'Primero' if documento is primero else 'Segundo'
    return [{'clave': 'contexto', 'exigencia': nombre, 'estado': 'NO COMPROBADO',
             'semaforo': 'gris', 'valor': 'Ensayo de contexto, sin cálculo normativo',
             'limite': '', 'articulo': '', 'ayuda': False, 'alcance': 'Solo interfaz de prueba',
             'detalle': [{'texto': 'Punto de ' + nombre, 'estado': 'NO COMPROBADO',
                          'handles': [identificador]}]}]


panel_modulo.C.evaluar = evaluar_contexto
cuadro = panel_modulo.panel(contexto)
cuadro.move(500, 140)
arbol = cuadro.findChild(QTreeWidget)
arbol.expandAll()
QTest.qWait(100)
ventana.new_document()
segundo = ventana.document
assert identificador not in segundo.doc.entitydb
orden2 = AddEntityCommand('Punto distinto', lambda m: m.add_point((9, 9), dxfattribs={'handle': identificador}))
contexto.execute(orden2)
assert orden2.entity.dxf.handle == identificador
contexto.regen()
esperar()
ventana.document.save_as(salida / 'segundo.dxf')
cuadro.raise_()
assert QTest.qWaitForWindowExposed(cuadro, 5000)
contexto.select([])
QTest.qWait(100)
detalle = arbol.topLevelItem(0).child(0)
QTest.mouseClick(arbol.viewport(), Qt.LeftButton, pos=arbol.visualItemRect(detalle).center())
QTest.mouseDClick(arbol.viewport(), Qt.LeftButton, pos=arbol.visualItemRect(detalle).center())
app.processEvents()
assert arbol.topLevelItem(0).text(0) == 'Segundo'
assert not ventana.tools.selected_entities()
arbol.expandAll()
detalle_actual = arbol.topLevelItem(0).child(0)
QTest.qWait(100)
QTest.mouseClick(arbol.viewport(), Qt.LeftButton, pos=arbol.visualItemRect(detalle_actual).center())
QTest.mouseDClick(arbol.viewport(), Qt.LeftButton, pos=arbol.visualItemRect(detalle_actual).center())
app.processEvents()
assert orden2.entity in ventana.tools.selected_entities()
arbol.setColumnWidth(0, 170)
QTest.qWait(120)
assert cuadro.grab().save(str(salida / '04_panel_dibujo_actual.png'))
assert app.primaryScreen().grabWindow(0).save(str(salida / '05_ventana_y_panel.png'))
cuadro.close()
panel_modulo.C.evaluar = evaluar_original
assert errores == [], errores
(salida / 'RESULTADO_NATIVE.json').write_text(json.dumps({
    'version': cargado.spec.version, 'perfil': os.environ['ARQ_PERFIL'],
    'ventana_visible': True, 'opengl': ventana.viewport.isValid(),
    'desnivel_invalido_controlado': True, 'arranque_conservado': True,
    'desnivel_valido_m': 3.15, 'contrahuellas': 18,
    'solar_area_analitica_m2': 6, 'solar_deshacer_rehacer': True,
    'panel_evaluador_simulado_para_aislar_contexto': True,
    'cambio_pestana_sin_seleccion_de_handle_ajeno': True,
    'doble_clic_posterior_selecciona_el_punto_del_dibujo_actual': True,
    'excepciones_qt': errores,
}, ensure_ascii=False, indent=2))
ventana.hide()
app.processEvents()
faulthandler.cancel_dump_traceback_later()
