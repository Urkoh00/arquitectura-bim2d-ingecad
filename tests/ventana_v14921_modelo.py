# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: edita una puerta desde su alzado en la ventana nativa y verifica fuente, vista e historial.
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
datos = {'tipo': 'alzado', 'nombre': 'Sur', 'p': [-1, -3], 'q': [7, -3],
         'lado': [3, 0], 'profundidad': None, 'insert': [12, 0]}
ancla = vistas.generar(contexto, datos).ancla
identidad = meta(ancla)['id']
puerta_id = meta(puerta.entity)['id']
nota = ventana.document.doc.modelspace().add_text('Nota conservada', dxfattribs={'insert': (13, -2)})
esperar()
ventana.viewport.view.zoom_extents(12, -.5, 20, 3.8)
ventana.regen_in_memory()
esperar()
ventana.toggle_properties_panel()


def pieza_puerta():
    piezas = [e for e in ventana.document.doc.modelspace()
              if (m := meta(e) or {}).get('view_id') == identidad
              and m.get('source_ids') == [puerta_id] and e.dxftype() == 'LINE']
    return max(piezas, key=lambda e: e.dxf.start.distance(e.dxf.end))


detalle = pieza_puerta()
contexto.select([detalle])
esperar()
filas = complemento.spec.properties_sections(contexto, contexto.selection)
assert any(f.label == 'Altura (m)' for _t, grupo in filas for f in grupo)
capturar('01_puerta_desde_alzado.png')
anterior = deepcopy(meta(puerta.entity))
vista_anterior = deepcopy(meta(ancla))
historial = ventana.history.depth
from PySide6.QtWidgets import QDialogButtonBox


def editar_puerta():
    cuadro = aplicacion.activeModalWidget()
    if cuadro is None:
        errores.append('No se abrió la ficha de la fuente por doble clic')
        return
    try:
        altura = cuadro._arq['height']
        assert abs(altura.value() - 2.1) < 1e-7
        altura.setValue(2.2)
        assert meta(puerta.entity) == anterior
        assert aplicacion.primaryScreen().grabWindow(ventana.winId()).save(
            str(salida / '02_ficha_original.png'))
        cuadro.findChild(QDialogButtonBox).button(QDialogButtonBox.Ok).click()
    except BaseException:
        cuadro.reject()
        raise


p = detalle.dxf.start.lerp(detalle.dxf.end, .37)
x, y = ventana.viewport.view.world_to_screen(p.x, p.y)
QTimer.singleShot(400, editar_puerta)
QTest.mouseDClick(ventana.viewport, Qt.LeftButton, Qt.NoModifier, QPoint(int(x), int(y)))
QTest.qWait(500)
esperar()
assert not errores, errores
assert meta(puerta.entity)['height'] == 2.2 and meta(puerta.entity)['id'] == puerta_id
assert ventana.history.depth == historial + 1 and nota.is_alive
estado = modulo(complemento.spec, 'vistas_estado').estado
assert estado(ventana.document.doc, meta(ancla))['estado'] == 'al día'
posterior = deepcopy(meta(puerta.entity))
vista_posterior = deepcopy(meta(ancla))
capturar('03_alzado_actualizado.png')
ventana.history.undo()
esperar()
assert meta(puerta.entity) == anterior and meta(ancla) == vista_anterior and nota.is_alive
ventana.history.redo()
esperar()
assert meta(puerta.entity) == posterior and meta(ancla) == vista_posterior and nota.is_alive
contexto.select([pieza_puerta()])
esperar()
panel = ventana._properties_panel
control = None
for i in range(panel.tree.topLevelItemCount()):
    cabecera = panel.tree.topLevelItem(i)
    if not cabecera.text(0).startswith('Arquitectura'):
        continue
    for j in range(cabecera.childCount()):
        item = cabecera.child(j)
        if item.text(0) == 'Altura (m)':
            control = panel.tree.itemWidget(item, 1)
assert control is not None
historial = ventana.history.depth
antes_paleta = deepcopy(meta(puerta.entity))
control.setFocus()
control.selectAll()
QTest.keyClicks(control, '2.3')
QTest.keyClick(control, Qt.Key_Return)
esperar()
assert meta(puerta.entity)['height'] == 2.3 and ventana.history.depth == historial + 1
despues_paleta = deepcopy(meta(puerta.entity))
ventana.history.undo()
esperar()
assert meta(puerta.entity) == antes_paleta
ventana.history.redo()
esperar()
assert meta(puerta.entity) == despues_paleta
capturar('04_edicion_desde_paleta.png')
archivo = salida / 'edicion_desde_alzado.dxf'
ventana.document.save_as(archivo)
from core.document import Document
reabierto = Document.load(archivo)
assert not reabierto.doc.audit().has_errors
fuentes = [e for e in reabierto.doc.modelspace() if (meta(e) or {}).get('id') == puerta_id]
assert len(fuentes) == 1 and meta(fuentes[0])['height'] == 2.3
assert any(puerta_id in (meta(e) or {}).get('source_ids', []) for e in reabierto.doc.modelspace())
resultado = {'ventana_opengl_valida': True, 'paleta_puerta_desde_alzado': True,
             'doble_clic_real_ficha_fuente': True, 'un_deshacer_rehacer': True,
             'identidad_conservada': True, 'vista_actualizada': True,
             'notas_conservadas': True, 'dxf_reabierto': True, 'errores': errores}
(salida / 'RESULTADO.json').write_text(json.dumps(resultado, indent=2) + '\n')
print(json.dumps(resultado), flush=True)
ventana.close()
