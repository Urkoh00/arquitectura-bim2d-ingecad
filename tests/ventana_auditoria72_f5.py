# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: comprueba la leyenda desde su botón real y captura una miniatura incompleta con aviso.
import faulthandler
import json
import os
import sys
import time
from pathlib import Path

faulthandler.dump_traceback_later(180, exit=True)
raiz = Path(__file__).resolve().parents[1]
salida = Path(sys.argv[1]).resolve()
salida.mkdir(parents=True, exist_ok=True)
sys.path[:0] = [os.environ['INGECAD_SRC'], str(raiz)]
from core.plugins import load_plugin
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QLabel, QToolBar
from views.main_window import MainWindow

from tests.escenarios_r27 import modulo
from tests.test_wall_tools import Session

app = QApplication([])


def esperar():
    limite = time.monotonic() + 30
    while time.monotonic() < limite:
        app.processEvents()
        temporizador = getattr(ventana.tools, '_regen_timer', None)
        if (getattr(ventana, '_regen_worker', None) is None
                and not (temporizador is not None and temporizador.isActive())
                and not ventana.tools.caches_warming()):
            QTest.qWait(50)
            return
        QTest.qWait(20)
    raise AssertionError('No termina la regeneración nativa')

cargado = load_plugin(raiz / 'arquitectura_ingecad', bundled=False)
assert cargado.available, cargado.reason
sesion = Session(cargado.spec)
herramienta = sesion.tool('MURO')
herramienta.on_point((0, 0))
herramienta.on_point((5, 0))
herramienta.on_enter()
ruta = salida / 'origen.dxf'
sesion.document.save_as(ruta)
ventana = MainWindow()
ventana.plugins.loaded[cargado.spec.id] = cargado
assert ventana.plugins.activate(cargado.spec.id)
ventana.plugins.set_toolbar_enabled(cargado.spec.id, True)
ventana.new_document()
ventana.resize(1800, 1100)
ventana.show()
assert QTest.qWaitForWindowExposed(ventana, 10000)
assert ventana.viewport.isValid()
ventana.open_path(ruta)
limite = time.monotonic() + 40
while time.monotonic() < limite:
    app.processEvents()
    if ventana.document is not None and ventana.document.path == ruta:
        break
    QTest.qWait(20)
else:
    raise AssertionError('No termina la apertura nativa')
esperar()
meta = modulo(cargado.spec, 'architectural').metadata
huella = modulo(cargado.spec, 'conversion_plan').fingerprint
anterior = huella(ventana.document.doc)
profundidad = ventana.history.depth
acciones = [accion for barra in ventana.findChildren(QToolBar)
            for accion in barra.actions() if accion.toolTip().endswith('(LEYENDAARQ)')]
assert len(acciones) == 1 and not acciones[0].icon().isNull()
acciones[0].trigger()
linea = ventana.command_line.input
linea.setFocus()
QTest.keyClicks(linea, '7,0')
QTest.keyClick(linea, Qt.Key_Return)
esperar()
textos = [e for e in ventana.document.doc.modelspace()
          if (meta(e) or {}).get('kind') == 'layer_legend']
assert textos and ventana.history.depth == profundidad + 1
assert any(e.dxftype() == 'TEXT' and 'ARQ-MUROS' in e.dxf.text for e in textos)
ventana.history.undo()
esperar()
assert huella(ventana.document.doc) == anterior
ventana.history.redo()
esperar()
assert len([e for e in ventana.document.doc.modelspace()
            if (meta(e) or {}).get('kind') == 'layer_legend']) == len(textos)
ventana.viewport.view.zoom_extents(-0.4, -5, 22, 3)
ventana.regen_in_memory()
esperar()
assert ventana.grab().save(str(salida / '01_leyenda_desde_barra.png'))
ventana.document.save_as(salida / 'leyenda.dxf')
# Se induce solo una salida incompleta del proyector; los datos del dibujo no cambian.
vistas = modulo(cargado.spec, 'muebles_vistas')
original = vistas.proyectar
try:
    vistas.proyectar = lambda *_: []
    imagen = modulo(cargado.spec, 'muebles_miniaturas')._pixmap(
        modulo(cargado.spec, 'muebles_catalogo').definicion('sofa_2'))
finally:
    vistas.proyectar = original
assert imagen._arq_aviso == 'Geometría no disponible'
etiqueta = QLabel()
etiqueta.setPixmap(imagen)
etiqueta.show()
QTest.qWait(100)
assert etiqueta.grab().save(str(salida / '02_miniatura_incompleta.png'))
assert not ventana.document.doc.audit().has_errors
(salida / 'RESULTADO.json').write_text(json.dumps({
    'ventana_nativa': True, 'perfil': os.environ['ARQ_PERFIL'], 'OpenGL_valido': True,
    'boton_leyenda_real': True, 'leyenda_dibujada': True,
    'un_deshacer_y_rehacer': True, 'miniatura_incompleta_con_aviso': True,
    'DXF_sin_errores': True}, indent=2) + '\n', encoding='utf-8')
esperar()
ventana.document.dirty = False
ventana.hide()
etiqueta.hide()
app.processEvents()
faulthandler.cancel_dump_traceback_later()
