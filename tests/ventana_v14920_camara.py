# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: recorre una cámara existente en la ventana nativa y verifica Aplicar, Cancelar e historial.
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
api_camara = modulo(complemento.spec, 'perspectiva_modelo')
datos = dict(api_camara.definir(ventana.document.doc, (-8, -8), (3, 2)),
             nombre='Acceso', insert=[15, 0])
ancla = vistas.generar(contexto, datos).ancla
identidad = meta(ancla)['id']
esperar()
ventana.viewport.view.zoom_extents(-10, -10, 28, 12)
ventana.regen_in_memory()
esperar()
ventana.toggle_properties_panel()
guia = next(e for e in ventana.document.doc.modelspace()
            if (d := meta(e) or {}).get('view_id') == identidad and d.get('role') == 'guia_camara')
x, y = ventana.viewport.view.world_to_screen(-2.5, -3)
QTest.mouseClick(ventana.viewport, Qt.LeftButton, Qt.NoModifier, QPoint(int(x), int(y)))
esperar()
assert guia in contexto.selection and len(contexto.selection) > 1
assert len(ventana.tools.grip_points()) == 3
capturar('01_camara_seleccionada.png')
anterior = deepcopy(meta(ancla))
agarre = next(g for g in ventana.tools.grip_points() if g[2] == 'arq_camara_ojo')
profundidad_historial = ventana.history.depth
ventana.tools.begin_grip_drag(agarre)
ventana.tools.update_grip_drag(-6, -8)
ventana.tools.finish_grip_drag(-6, -8)
esperar()
assert meta(ancla)['lado'] == [-6, -8]
assert ventana.history.depth == profundidad_historial + 1
ventana.history.undo()
esperar()
assert meta(ancla) == anterior
ventana.history.redo()
esperar()
assert meta(ancla)['lado'] == [-6, -8]
antes_ficha = deepcopy(meta(ancla))
historial = ventana.history.depth
from PySide6.QtWidgets import QDialogButtonBox


def probar_cancelar():
    cuadro = aplicacion.activeModalWidget()
    try:
        previa = cuadro._arq['previa']
        QTest.mouseClick(previa, Qt.LeftButton)
        for tecla in (Qt.Key_W, Qt.Key_W, Qt.Key_A, Qt.Key_Right):
            QTest.keyClick(previa, tecla)
        QTest.qWait(180)
        assert not cuadro._arq['error'].text()
        assert previa.datos['lado'] != antes_ficha['lado']
        assert meta(ancla) == antes_ficha
        assert aplicacion.primaryScreen().grabWindow(ventana.winId()).save(
            str(salida / '02_recorrido_provisional.png'))
        for clave, valor in {'ojo_x': '3', 'ojo_y': '2', 'objetivo_x': '4', 'objetivo_y': '3'}.items():
            cuadro._arq[clave].setText(valor)
        QTest.qWait(180)
        assert not cuadro._arq['error'].text()
        assert previa.datos['lado'] == [3, 2] and previa.segmentos
        assert meta(ancla) == antes_ficha
        assert aplicacion.primaryScreen().grabWindow(ventana.winId()).save(
            str(salida / '02b_recorrido_interior.png'))
    finally:
        cuadro.reject()


def designar():
    guia_actual = next(e for e in ventana.document.doc.modelspace()
                      if (d := meta(e) or {}).get('view_id') == identidad and d.get('role') == 'guia_camara')
    QTimer.singleShot(400, probar_cancelar)
    assert ventana.plugins.double_click(guia_actual)


designar()
esperar()
assert not errores, errores
assert meta(ancla) == antes_ficha and ventana.history.depth == historial


def probar_aplicar():
    cuadro = aplicacion.activeModalWidget()
    try:
        previa = cuadro._arq['previa']
        QTest.keyClick(previa, Qt.Key_W)
        cuadro._arq['altura_ojo'].setText('1.75')
        QTest.qWait(150)
        assert not cuadro._arq['error'].text()
        assert meta(ancla) == antes_ficha
        cuadro.findChild(QDialogButtonBox).button(QDialogButtonBox.Ok).click()
    except BaseException:
        cuadro.reject()
        raise


guia = next(e for e in ventana.document.doc.modelspace()
            if (d := meta(e) or {}).get('view_id') == identidad and d.get('role') == 'guia_camara')
QTimer.singleShot(400, probar_aplicar)
assert ventana.plugins.double_click(guia)
esperar()
assert not errores, errores
assert ventana.history.depth == historial + 1
posterior = deepcopy(meta(ancla))
assert posterior['perspectiva']['altura_ojo'] == 1.75
assert posterior['lado'] != antes_ficha['lado']
assert posterior['id'] == identidad and posterior['insert'] == antes_ficha['insert']
ventana.history.undo()
esperar()
assert meta(ancla) == antes_ficha
ventana.history.redo()
esperar()
assert meta(ancla) == posterior
assert modulo(complemento.spec, 'exchange').build(ventana.document.doc) == modelo
capturar('03_perspectiva_actualizada.png')
archivo = salida / 'camara_editable.dxf'
ventana.document.save_as(archivo)
from core.document import Document
reabierto = Document.load(archivo)
assert not reabierto.doc.audit().has_errors
_ancla, registro = vistas.vistas(reabierto.doc)[0]
assert registro == posterior
resultado = {'ventana_opengl_valida': True, 'clic_seleccion_tres_agarres': True,
             'observador_agarre': True, 'recorrido_teclado_previo': True,
             'cancelar_conserva_camara': True, 'aplicar_un_deshacer_rehacer': True,
             'modelo_sin_cambio': True, 'identidad_e_insercion_conservadas': True,
             'dxf_reabierto': True, 'errores': errores}
(salida / 'RESULTADO.json').write_text(json.dumps(resultado, indent=2) + '\n')
print(json.dumps(resultado), flush=True)
ventana.close()
