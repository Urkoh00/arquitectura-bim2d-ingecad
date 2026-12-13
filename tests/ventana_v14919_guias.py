# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: recorre selección, agarres, ficha y persistencia de guías en la ventana nativa.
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
from PySide6.QtCore import QPoint, Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QLineEdit
from views.main_window import MainWindow
from tests.escenarios_r27 import modulo

aplicacion = QApplication([])
errores = []


def registrar(tipo, error, traza):
    errores.append(''.join(traceback.format_exception(tipo, error, traza)))
    sys.stderr.write(errores[-1])


sys.excepthook = registrar
complemento = load_plugin(raiz / 'arquitectura_ingecad', bundled=False)
assert complemento.available, complemento.reason
ventana = MainWindow()
ventana.plugins.loaded[complemento.spec.id] = complemento
assert ventana.plugins.activate(complemento.spec.id)
ventana.new_document()
ventana.resize(1800, 1100)
ventana.show()
assert QTest.qWaitForWindowExposed(ventana, 10000)
assert ventana.viewport.isValid()
contexto = ventana.plugins.context()
api = modulo(complemento.spec, 'architectural_v10')
transacciones = modulo(complemento.spec, 'transactions')
meta = modulo(complemento.spec, 'architectural').metadata
vistas = modulo(complemento.spec, 'vistas_arq')


def esperar():
    limite = time.monotonic() + 40
    while time.monotonic() < limite:
        aplicacion.processEvents()
        temporizador = getattr(ventana.tools, '_regen_timer', None)
        if (getattr(ventana, '_regen_worker', None) is None
                and not (temporizador is not None and temporizador.isActive())
                and not ventana.tools.caches_warming()):
            QTest.qWait(60)
            assert not errores, errores
            return
        QTest.qWait(20)
    raise AssertionError('No termina la regeneración nativa')


def capturar(nombre):
    esperar()
    assert aplicacion.primaryScreen().grabWindow(ventana.winId()).save(str(salida / nombre))


for inicial, final in (((0, 0), (6, 0)), ((6, 0), (6, 4)),
                       ((6, 4), (0, 4)), ((0, 4), (0, 0))):
    cambio = api.create_wall(inicial, final, .3, 3, 0, 'eje')
    transacciones.apply_architectural_change(contexto, cambio)
    if inicial == (0, 0):
        puerta = api.create_opening(cambio.entity, 1, .9, 0, 2.1, kind='door')
        transacciones.apply_architectural_change(contexto, puerta)
        ventana_casa = api.create_opening(cambio.entity, 3.5, 1.2, .9, 1.2, kind='window')
        transacciones.apply_architectural_change(contexto, ventana_casa)
esperar()
modelo = modulo(complemento.spec, 'exchange').build(ventana.document.doc)
datos = {'tipo': 'seccion', 'nombre': 'Patio', 'p': [-1, 2], 'q': [7, 2],
         'lado': [3, 3], 'profundidad': 2, 'insert': [10, 0]}
cambio = vistas.generar(contexto, datos)
ancla = cambio.ancla
identidad = meta(ancla)['id']
esperar()
ventana.viewport.view.zoom_extents(-2, -2, 20, 7)
ventana.regen_in_memory()
esperar()
ventana.toggle_properties_panel()


def seleccionar():
    guia = next(e for e in ventana.document.doc.modelspace()
                if (d := meta(e) or {}).get('view_id') == identidad and d.get('role') == 'guia')
    ventana.tools.clear_selection()
    # Clic real: el anfitrión expande el grupo, incluidos flechas y rótulos.
    x, y = ventana.viewport.view.world_to_screen(1, 2)
    QTest.mouseClick(ventana.viewport, Qt.LeftButton, Qt.NoModifier, QPoint(int(x), int(y)))
    esperar()
    assert guia in contexto.selection and len(contexto.selection) > 1
    agarres = ventana.tools.grip_points()
    assert len(agarres) == 5, agarres
    return agarres


agarres = seleccionar()
capturar('01_guia_y_paleta.png')
anterior = deepcopy(meta(ancla))
agarre = next(g for g in agarres if g[2] == 'arq_vista_profundidad')
ventana.tools.begin_grip_drag(agarre)
ventana.tools.update_grip_drag(3, 3.6)
capturar('02_profundidad_previa.png')
ventana.tools.cancel()
esperar()
assert meta(ancla) == anterior
agarre = next(g for g in seleccionar() if g[2] == 'arq_vista_profundidad')
historial = ventana.history.depth
ventana.tools.begin_grip_drag(agarre)
ventana.tools.update_grip_drag(3, 3.6)
ventana.tools.finish_grip_drag(3, 3.6)
esperar()
assert abs(meta(ancla)['profundidad'] - 1.6) < 1e-8
assert ventana.history.depth == historial + 1
posterior = deepcopy(meta(ancla))
ventana.history.undo()
esperar()
assert meta(ancla) == anterior
ventana.history.redo()
esperar()
assert meta(ancla) == posterior
seleccionar()
panel = ventana._properties_panel
control = None
for i in range(panel.tree.topLevelItemCount()):
    cabecera = panel.tree.topLevelItem(i)
    if not cabecera.text(0).startswith('Arquitectura'):
        continue
    for j in range(cabecera.childCount()):
        item = cabecera.child(j)
        if item.text(0) == 'Nombre':
            control = panel.tree.itemWidget(item, 1)
assert isinstance(control, QLineEdit)
control.setFocus()
control.selectAll()
QTest.keyClicks(control, 'Patio editado')
QTest.keyClick(control, Qt.Key_Return)
esperar()
assert meta(ancla)['nombre'] == 'Patio editado'
capturar('03_guia_editada.png')
assert modulo(complemento.spec, 'exchange').build(ventana.document.doc) == modelo
historial = ventana.history.depth
registro_previo = deepcopy(meta(ancla))


def cancelar_ficha():
    cuadro = aplicacion.activeModalWidget()
    if cuadro is None:
        errores.append('El doble clic no abre la ficha de vista')
        return
    try:
        assert cuadro._arq['nombre'].text() == 'Patio editado'
        assert aplicacion.primaryScreen().grabWindow(ventana.winId()).save(
            str(salida / '04_ficha_de_vista.png'))
    finally:
        cuadro.reject()


guia = next(e for e in contexto.selection if (meta(e) or {}).get('role') == 'guia')
QTimer.singleShot(350, cancelar_ficha)
assert ventana.plugins.double_click(guia)
esperar()
assert ventana.history.depth == historial and meta(ancla) == registro_previo
archivo = salida / 'casa_guia_editable.dxf'
ventana.document.save_as(archivo)
from core.document import Document

reabierto = Document.load(archivo)
assert not reabierto.doc.audit().has_errors
ancla_nueva, registro = vistas.vistas(reabierto.doc)[0]
assert registro['id'] == identidad and registro['nombre'] == 'Patio editado'
assert registro['profundidad'] == 1.6
assert not reabierto.doc.layers.get('ARQ-VISTA-GUIAS').dxf.plot
assert not errores, errores
resultado = {'ventana_opengl_valida': True, 'seleccion_cinco_agarres': True,
             'cancelar_sin_cambio': True, 'profundidad_agarre': True,
             'un_deshacer_rehacer': True, 'nombre_desde_paleta': True,
             'doble_clic_ficha_cancelable': True,
             'modelo_sin_cambio': True, 'dxf_reabierto': True,
             'guia_no_imprimible': True, 'errores': errores}
(salida / 'RESULTADO.json').write_text(json.dumps(resultado, indent=2) + '\n')
print(json.dumps(resultado), flush=True)
ventana.close()
