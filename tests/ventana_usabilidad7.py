# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: cotas de muro con encuentros, recintos interiores, historia y reapertura real.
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
escribir('-RECINTO')
for _ in range(32):
    if getattr(ventana.tools.tool, '_campos_texto', None) is None:
        break
    escribir('')
assert getattr(ventana.tools.tool, '_campos_texto', None) is None
escribir('3,2')
QTest.keyClick(ventana.viewport, Qt.Key_Escape)
esperar()
recinto = next(e for e in ventana.document.doc.modelspace()
               if (meta(e) or {}).get('kind') == 'space')
ventana.viewport.view.zoom_extents(-.8, -1.5, 7.8, 4.8)
ventana.regen_in_memory()
esperar()


def seleccionar(fuente):
    representantes = modelo.representantes(ctx, fuente)
    assert representantes and ctx.select(representantes)
    QTest.qWait(250)
    controlador = interfaz.instalar(ctx)
    assert controlador.datos and controlador.datos['id'] == meta(fuente)['id']
    return controlador


def editar(controlador, rol, texto, tecla=Qt.Key_Return):
    boton = controlador.botones[rol]
    assert boton.isVisible()
    QTest.mouseClick(boton, Qt.LeftButton)
    QTest.qWait(50)
    assert controlador.editor.isVisible() and controlador.editor.hasFocus()
    QTest.keyClick(controlador.editor, Qt.Key_A, Qt.ControlModifier)
    QTest.keyClicks(controlador.editor, texto)
    QTest.keyClick(controlador.editor, tecla)
    esperar()
    QTest.qWait(250)


controlador = seleccionar(paredes[0])
fuentes = [*paredes, puerta, recinto]
antes = [deepcopy(meta(e)) for e in fuentes]
profundidad = ventana.history.depth
assert abs(meta(recinto)['area'] - 5.8*3.8) < 1e-8
assert controlador.botones['longitud'].isVisible()
assert controlador.botones['espesor'].isVisible()
capturar('01_muro_cotas_referencia.png')
editar(controlador, 'espesor', '40cm')
assert abs(meta(paredes[0])['thickness'] - .4) < 1e-9
assert abs(meta(recinto)['area'] - 5.8*3.7) < 1e-8
assert controlador.datos['id'] == meta(paredes[0])['id']
assert ventana.history.depth == profundidad + 1
escribir('U')
assert [meta(e) for e in fuentes] == antes
escribir('REDO')
assert abs(meta(recinto)['area'] - 5.8*3.7) < 1e-8
escribir('U')
controlador = seleccionar(paredes[0])
editar(controlador, 'longitud', '700cm')
assert meta(paredes[0])['a'] == [0, 0] and meta(paredes[0])['b'] == [7, 0]
assert meta(paredes[1])['a'] == [7, 0] and meta(paredes[1])['b'] == [6, 4]
assert meta(puerta)['offset'] == 1
from shapely.geometry import Polygon
esperada = Polygon([(0, 0), (7, 0), (6, 4), (0, 4)]).buffer(-.1, join_style=2).area
assert abs(meta(recinto)['area'] - esperada) < 1e-8
assert [meta(e)['id'] for e in fuentes] == [d['id'] for d in antes]
despues = [deepcopy(meta(e)) for e in fuentes]
escribir('U')
assert [meta(e) for e in fuentes] == antes
escribir('REDO')
assert [meta(e) for e in fuentes] == despues
controlador = seleccionar(paredes[0])
capturar('02_longitud_con_esquina_y_recinto.png')
profundidad = ventana.history.depth
editar(controlador, 'longitud', '2', Qt.Key_Escape)
assert ventana.history.depth == profundidad
editar(controlador, 'longitud', '0')
assert ventana.history.depth == profundidad and controlador.editor.isVisible()
capturar('03_rechazo_sin_modificar.png')
QTest.keyClick(controlador.editor, Qt.Key_Escape)
# Una T a cara debe conservar su contacto, también al cambiar el espesor.
cambio = api.create_wall((4.5, .1), (4.5, 2), .1, 3, 0, 'eje')
transacciones.apply_architectural_change(ctx, cambio)
esperar()
controlador = seleccionar(paredes[0])
profundidad = ventana.history.depth
editar(controlador, 'longitud', '4')
assert ventana.history.depth == profundidad and meta(paredes[0])['b'] == [7, 0]
assert controlador.editor.isVisible()
QTest.keyClick(controlador.editor, Qt.Key_Escape)
# Cambiar de familia no deja controles de la anterior ni crea otro controlador.
controlador = seleccionar(puerta)
assert controlador.botones['hoja'].isVisible()
assert not controlador.botones['longitud'].isVisible()
editar(controlador, 'hoja', '88,5cm')
assert abs(meta(puerta)['leaf'] - .885) < 1e-9
capturar('04_puerta_sin_regresion.png')
# El muro pasante también protege un ramal que nace en la planta superior.
transacciones.apply_architectural_change(ctx, api.edit_wall(paredes[0], height=6))
niveles = modulo(spec, 'levels')
catalogo = niveles.load(ventana.document)
catalogo['levels'].append({'id': 'alta', 'name': 'Alta', 'elevation': 3})
ctx.execute(niveles.StoreCatalog(catalogo))
transacciones.apply_architectural_change(ctx, api.create_wall(
    (6.5, 0), (6.5, 2), .1, 3, 3, 'eje', level_id='alta', level='Alta'))
esperar()
controlador = seleccionar(paredes[0])
profundidad = ventana.history.depth
editar(controlador, 'longitud', '6')
assert ventana.history.depth == profundidad and meta(paredes[0])['b'] == [7, 0]
assert controlador.editor.isVisible()
QTest.keyClick(controlador.editor, Qt.Key_Escape)
# Tipo con capas: mismo valor físico y control solo informativo.
transacciones.apply_architectural_change(ctx, api.edit_wall(
    paredes[0], layers=[[.08, 'hoja'], [.12, 'hoja']], type_name='Tipo de ensayo'))
esperar()
controlador = seleccionar(paredes[0])
assert 'espesor' not in controlador.datos['editables']
controlador.editar('espesor')
assert not controlador.editor.isVisible()
# Guardar y abrir otro Document prueba la persistencia, no solo el objeto en memoria.
ruta = salida / 'muros_cotas.dxf'
contrato = modulo(spec, 'exchange').build(ventana.document.doc)
ventana.document.save_as(ruta)
guardado = ventana.document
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
muro = next(e for e in ventana.document.doc.modelspace()
            if (meta(e) or {}).get('id') == antes[0]['id'])
seleccionar(muro)
capturar('05_dxf_reabierto.png')
(salida / 'muros_cotas.arqbim').write_text(json.dumps(contrato, ensure_ascii=False))
(salida / 'CONSOLA.txt').write_text(ventana.command_line.history.toPlainText())
resultado = {'version': spec.version, 'perfil': os.environ['ARQ_PERFIL'],
             'qt': app.platformName(), 'opengl_valido': ventana.viewport.isValid(),
             'clics_en_cotas': True, 'longitud_y_espesor': True,
             'encuentros_y_carpinterias': True, 'muro_pasante_protegido': True, 'recintos_por_caras_interiores': True,
             'un_deshacer_rehacer': True, 'identidades_conservadas': True,
             'escape_sin_cambios': True, 'rechazo_sin_cambios': True,
             'tipo_con_capas_solo_lectura': True, 'puerta_sin_regresion': True,
             'dxf_documento_distinto': True, 'contrato_persistente': True,
             'errores_qt': errores}
assert not errores, errores
(salida / 'RESULTADO.json').write_text(json.dumps(resultado,ensure_ascii=False,indent=2)+'\n')
ventana.document.dirty = False
ventana.close()
app.processEvents()
print(json.dumps(resultado, ensure_ascii=False))
