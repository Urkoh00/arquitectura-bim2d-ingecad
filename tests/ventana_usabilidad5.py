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
from PySide6.QtCore import QPoint, Qt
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
cargado = load_plugin(raiz / 'arquitectura_ingecad', bundled=False)
assert cargado.available, cargado.reason
spec = cargado.spec
ventana = MainWindow()
ventana.plugins.loaded[spec.id] = cargado
assert ventana.plugins.activate(spec.id)
ventana.new_document()
ventana.resize(1800, 1100)
ventana.show()
assert QTest.qWaitForWindowExposed(ventana, 10000)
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


catalogo = modulo(spec, 'levels').load(ventana.document)
catalogo['levels'].append({'id': 'alta', 'name': 'Planta alta', 'elevation': 3})
ctx.execute(modulo(spec, 'levels').StoreCatalog(catalogo))
paredes = []
for a, b in (((0, 0), (6, 0)), ((6, 0), (6, 4)), ((6, 4), (0, 4)), ((0, 4), (0, 0))):
    cambio = api.create_wall(a, b, .3, 3, 0, 'eje')
    transacciones.apply_architectural_change(ctx, cambio)
    paredes.append(cambio.entity)
for muro, inicio, ancho, antepecho, alto, clase in (
        (paredes[0], 1, .9, 0, 2.1, 'door'),
        (paredes[0], 3.5, 1.2, .9, 1.2, 'window')):
    transacciones.apply_architectural_change(ctx, api.create_opening(
        muro, inicio, ancho, antepecho, alto, kind=clase))
forjado = modulo(spec, 'slabs').create([(-.15, -.15), (6.15, -.15), (6.15, 4.15), (-.15, 4.15)],
                                      thickness=.2, top=3.2)
transacciones.apply_architectural_change(ctx, forjado[0] if isinstance(forjado, tuple) else forjado)
muebles = modulo(spec, 'muebles')
catalogo_muebles = modulo(spec, 'muebles_catalogo')
for posicion, tipo in (((.3, 3.8), 'modulo_bajo'), ((2, 3), 'mesa_comedor')):
    muebles.insertar(ctx, posicion, catalogo_muebles.definicion(tipo))
esperar()
ventana.viewport.view.zoom_extents(-10, -10, 12, 9)
ventana.regen_in_memory()
esperar()
contrato_inicial = modulo(spec, 'exchange').build(ventana.document.doc)
profundidad = ventana.history.depth
escribir('PERSPECTIVAARQ')
for opcion, valor in (('Nombre', 'Exterior'), ('Ojo', '6'), ('Objetivo', '1.2'), ('Angulo', '55')):
    escribir(opcion)
    escribir(valor)
# Los dos puntos de cámara se entregan por clic nativo sobre el plano.
for punto in ((-8, -8), (3, 2)):
    xy = ventana.viewport.view.world_to_screen(*punto)
    QTest.mouseClick(ventana.viewport, Qt.LeftButton, Qt.NoModifier, QPoint(int(xy[0]), int(xy[1])))
    esperar()
herramienta = ventana.tools.tool
assert herramienta.datos and herramienta.preview_segments((9, 0))
assert herramienta.overlay((9, 0))['chosen']
assert ventana.history.depth == profundidad
xy = ventana.viewport.view.world_to_screen(9, 0)
QTest.mouseMove(ventana.viewport, QPoint(int(xy[0]), int(xy[1])))
esperar()
capturar('00_previsualizacion_exterior.png')
escribir('9,0')
vistas = modulo(spec, 'vistas_arq')
(exterior, datos), = vistas.vistas(ventana.document.doc)
assert datos['tipo'] == 'perspectiva' and ventana.history.depth == profundidad + 1
assert modulo(spec, 'exchange').build(ventana.document.doc) == contrato_inicial
escribir('U')
assert not vistas.vistas(ventana.document.doc)
escribir('REDO')
assert vistas.vistas(ventana.document.doc)[0][1] == datos
ventana.viewport.view.zoom_extents(-1, -3, 21, 9)
ventana.regen_in_memory()
esperar()
capturar('01_perspectiva_exterior.png')

# Cámara interior: se ven las piezas reales; la variante con guion no abre ventanas.
escribir('-PERSPECTIVAARQ')
for opcion, valor in (('Nombre', 'Interior'), ('Ojo', '1.6'), ('Objetivo', '.9'), ('Angulo', '80')):
    escribir(opcion)
    escribir(valor)
for punto in ('4.8,1.5', '.7,3.5', '9,-10'):
    escribir(punto)
assert app.activeModalWidget() is None
assert len(vistas.vistas(ventana.document.doc)) == 2
interior = next(e for e, d in vistas.vistas(ventana.document.doc) if d['nombre'] == 'Interior')
assert meta(interior)['tipo'] == 'perspectiva'
ventana.viewport.view.zoom_extents(-1, -12, 21, 9)
ventana.regen_in_memory()
esperar()
capturar('02_perspectivas_y_planta.png')
ficha, leer = modulo(spec, 'vistas_ficha').formulario(ctx, interior)
ficha.show()
QTest.qWait(120)
assert ficha._arq['ojo'].isReadOnly() and 'sin escala' in ficha._arq['modo'].text()
assert leer() == {'accion': 'conservar'}
assert ficha.grab().save(str(salida / '03_ficha_camara.png'))
ficha.reject()

nota = ventana.document.doc.modelspace().add_text(
    'NOTA INDEPENDIENTE', dxfattribs={'insert': (9, -1.3), 'height': .15})
antes = {d['id']: deepcopy(d) for _e, d in vistas.vistas(ventana.document.doc)}
transacciones.apply_architectural_change(ctx, api.edit_wall(paredes[0], height=3.5))
esperar()
diagnostico = modulo(spec, 'vistas_estado').estado(ventana.document.doc, meta(exterior))
assert diagnostico['estado'] == 'obsoleta'
profundidad = ventana.history.depth
escribir('-PERSPECTIVAARQ')
escribir('Actualizar')
assert ventana.history.depth == profundidad + 1 and nota.is_alive
actualizadas = {d['id']: deepcopy(d) for _e, d in vistas.vistas(ventana.document.doc)}
assert actualizadas != antes and actualizadas.keys() == antes.keys()
escribir('U')
assert {d['id']: d for _e, d in vistas.vistas(ventana.document.doc)} == antes
escribir('REDO')
assert {d['id']: d for _e, d in vistas.vistas(ventana.document.doc)} == actualizadas
assert nota.is_alive
capturar('04_actualizacion.png')

ruta = salida / 'perspectivas_y_modelo.dxf'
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
assert ventana.document.path.resolve() == ruta.resolve()
assert modulo(spec, 'exchange').build(ventana.document.doc) == contrato
assert {d['id']: d for _e, d in vistas.vistas(ventana.document.doc)} == actualizadas
assert all(modulo(spec, 'vistas_estado').estado(ventana.document.doc, d)['estado'] == 'al día'
           for _e, d in vistas.vistas(ventana.document.doc))
assert any(e.dxftype() == 'TEXT' and e.dxf.text == 'NOTA INDEPENDIENTE'
           for e in ventana.document.doc.modelspace())
assert not errores
(salida / 'CONSOLA.txt').write_text(ventana.command_line.history.toPlainText())
resultado = {'version': spec.version, 'perfil': os.environ['ARQ_PERFIL'], 'qt': app.platformName(),
             'opengl_valido': ventana.viewport.isValid(), 'clics_nativos_camara': True,
             'previsualizacion_sin_historial': True, 'perspectivas_exterior_e_interior': True,
             'variante_textual_sin_dialogos': True, 'ficha_camara_sin_escala': True,
             'contrato_sin_modificar_al_crear_vistas': True, 'actualizar_un_deshacer_rehacer': True,
             'identidades_y_notas_conservadas': True, 'dxf_reabierto': True,
             'dxf_documento_distinto': True, 'errores_qt': errores}
(salida / 'RESULTADO.json').write_text(json.dumps(resultado, ensure_ascii=False, indent=2) + '\n')
ventana.document.dirty = False
ventana.close()
print(json.dumps(resultado, ensure_ascii=False), flush=True)
