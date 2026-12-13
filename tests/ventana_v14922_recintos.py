# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: crea alzados interiores y usa el gestor en la ventana nativa, con historial y persistencia.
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

region = modulo(complemento.spec, 'slabs').region([(0.15, .15), (5.85, .15), (5.85, 3.85), (.15, 3.85)])
region['perimeter'] = 2 * (5.7 + 3.7)
creacion, _registro = modulo(complemento.spec, 'wall_tools').create_space(
    (3, 2), region, name='Estudio', number=1, height=3, height_mode='auto')
transacciones.apply_architectural_change(contexto, creacion, kind='space')
recinto = creacion.entity
esperar()
modelo = modulo(complemento.spec, 'exchange').build(ventana.document.doc)
ventana.viewport.view.zoom_extents(-1, -1, 7, 5)
ventana.regen_in_memory()
esperar()
historial = ventana.history.depth
from PySide6.QtWidgets import QDialogButtonBox


def configurar():
    cuadro = aplicacion.activeModalWidget()
    if cuadro is None:
        errores.append('No se abrió la ficha de alzados interiores')
        return
    try:
        assert cuadro._arq['tramos'].count() == 4
        cuadro._arq['distancia'].setText('1.5')
        assert aplicacion.primaryScreen().grabWindow(ventana.winId()).save(
            str(salida / '01_eleccion_de_caras_interiores.png'))
        QTest.mouseClick(cuadro.findChild(QDialogButtonBox).button(QDialogButtonBox.Ok), Qt.LeftButton)
    except BaseException:
        cuadro.reject()
        raise


contexto.start_tool('ALZADOSRECINTO')
rotulo = next(e for e in ventana.document.doc.modelspace()
              if (m := meta(e) or {}).get('kind') == 'space_label' and m.get('space_id') == meta(recinto)['id'])
base = rotulo.dxf.insert
posicion = None
for dx in (0.05, 0.1, 0.2, 0.3):
    for dy in (0.01, .05, -.01, -.05):
        p = (base.x + dx, base.y + dy)
        designada = ventana.tools.pick_entity(p)
        if designada is not None and (meta(designada) or {}).get('kind') in ('space', 'space_label'):
            posicion = p
            break
    if posicion is not None:
        break
assert posicion is not None, 'No se encuentra un punto de designación del rótulo'
x, y = ventana.viewport.view.world_to_screen(*posicion)
QTimer.singleShot(400, configurar)
QTest.mouseClick(ventana.viewport, Qt.LeftButton, Qt.NoModifier, QPoint(int(x), int(y)))
esperar()
assert not errores and ventana.tools.tool.opciones is not None, errores
contexto.run_command('12,0')
esperar()
assert len(vistas.vistas(ventana.document.doc)) == 4
assert ventana.history.depth == historial + 1
assert modulo(complemento.spec, 'exchange').build(ventana.document.doc) == modelo
ventana.viewport.view.zoom_extents(11, -1, 40, 4)
ventana.regen_in_memory()
capturar('02_serie_de_alzados_interiores.png')
ventana.history.undo()
esperar()
assert not vistas.vistas(ventana.document.doc)
ventana.history.redo()
esperar()
assert len(vistas.vistas(ventana.document.doc)) == 4


def usar_gestor():
    cuadro = aplicacion.activeModalWidget()
    if cuadro is None:
        errores.append('No se abrió el gestor de vistas')
        return
    try:
        tabla = cuadro._arq['tabla']
        assert tabla.rowCount() == 4
        QTest.mouseClick(tabla.viewport(), Qt.LeftButton, Qt.NoModifier,
                         tabla.visualItemRect(tabla.item(0, 0)).center())
        assert cuadro._arq['guia'].isEnabled()
        assert aplicacion.primaryScreen().grabWindow(ventana.winId()).save(
            str(salida / '03_gestor_de_vistas.png'))
        QTest.mouseClick(cuadro._arq['guia'], Qt.LeftButton)
    except BaseException:
        cuadro.reject()
        raise


QTimer.singleShot(400, usar_gestor)
complemento.spec.commands['VISTASARQ'](contexto)
esperar()
assert contexto.selection and any((meta(e) or {}).get('role') == 'guia' for e in contexto.selection)
archivo = salida / 'alzados_interiores.dxf'
ventana.document.save_as(archivo)
from core.document import Document
reabierto = Document.load(archivo)
leidas = vistas.vistas(reabierto.doc)
assert len(leidas) == 4 and all(m['guia_recinto']['space_id'] == meta(recinto)['id'] for _a, m in leidas)
estado = modulo(complemento.spec, 'vistas_estado').estado
assert all(estado(reabierto.doc, m)['estado'] == 'al día' for _a, m in leidas)
assert not errores
(salida / 'RESULTADO.json').write_text(json.dumps({
    'ventana_opengl_valida': ventana.viewport.isValid(),
    'designacion_rotulo_clic_real': True, 'ficha_tramos_nativa': True,
    'serie_cuatro_alzados': True, 'modelo_invariable': True,
    'un_deshacer_rehacer': True, 'gestor_seleccion_guia_real': True,
    'reapertura_dxf_al_dia': True, 'errores': errores}, indent=2))
print('RECORRIDO VENTANA CORRECTO', flush=True)
ventana.document.dirty = False
ventana.close()
