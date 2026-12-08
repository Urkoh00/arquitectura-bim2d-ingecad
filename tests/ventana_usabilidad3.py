# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: comprueba datos incompletos, manillas y regresiones de edición en ventana real.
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
from PySide6.QtWidgets import QApplication, QComboBox, QLineEdit
from views.main_window import MainWindow
from tests.escenarios_r27 import modulo
from tests.verificacion_r27 import estado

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
pared = api.create_wall((0, 0), (8, 0), .2, 3, 0, 'eje')
transacciones.apply_architectural_change(ctx, pared)
puerta = api.create_opening(pared.entity, 1.5, .885, 0, 2.1, kind='door')
transacciones.apply_architectural_change(ctx, puerta)
ventanal = api.create_opening(pared.entity, 5, 1.2, .9, 1.2, kind='window')
transacciones.apply_architectural_change(ctx, ventanal)
muebles = modulo(spec, 'muebles')
modelo = modulo(spec, 'muebles_catalogo').definicion('modulo_bajo')
mueble = muebles.insertar(ctx, (1, 4), modelo).entity
esperar()
ventana.viewport.view.zoom_extents(-1, -2, 9, 6)
ventana.regen_in_memory()
esperar()
ventana.toggle_properties_panel()
panel = ventana._properties_panel
identidades = [meta(e)['id'] for e in (pared.entity, puerta.entity, ventanal.entity, mueble)]


def seleccionar(entidad):
    # El portador BIM oculto se designa por su representación visible.
    datos = meta(entidad)
    if datos['kind'] == 'wall':
        entidad = next(e for e in ventana.document.doc.modelspace()
                       if (meta(e) or {}).get('wall_ids') == [datos['id']]
                       and e.dxftype() == 'LINE')
    elif datos['kind'] == 'opening':
        entidad = next(e for e in ventana.document.doc.modelspace()
                       if (meta(e) or {}).get('opening_id') == datos['id']
                       and (meta(e) or {}).get('kind') == 'opening_symbol')
    ventana.tools.clear_selection()
    assert ctx.select([entidad])
    esperar()
    assert panel.tree.topLevelItemCount()


def control(etiqueta):
    for i in range(panel.tree.topLevelItemCount()):
        cabecera = panel.tree.topLevelItem(i)
        if not cabecera.text(0).startswith('Arquitectura'):
            continue
        for j in range(cabecera.childCount()):
            item = cabecera.child(j)
            if item.text(0) == etiqueta:
                panel.tree.scrollToItem(item)
                return panel.tree.itemWidget(item, 1)
    raise AssertionError('Falta la propiedad: ' + etiqueta)


def editar(etiqueta, valor):
    widget = control(etiqueta)
    if isinstance(widget, QComboBox):
        indice = widget.findData(valor)
        assert indice >= 0
        widget.setFocus()
        widget.setCurrentIndex(indice)
        widget.activated.emit(indice)
    else:
        assert isinstance(widget, QLineEdit), (etiqueta, type(widget))
        widget.setFocus()
        widget.selectAll()
        QTest.keyClicks(widget, str(valor))
        QTest.keyClick(widget, Qt.Key_Return)
    esperar()


# El DXF sintético conserva su representación mientras se prueba una fuente dañada.
original = deepcopy(meta(pared.entity))
incompleto = dict(original)
incompleto.pop('height')
modulo(spec, 'architectural')._xdata(ventana.document.doc.modelspace(), pared.entity, incompleto)
antes_error = modulo(spec, 'conversion_plan').fingerprint(ventana.document.doc)
profundidad_error = ventana.history.depth
seleccionar(pared.entity)
control('Aviso')
aviso = next(panel.tree.topLevelItem(i).child(j).text(1)
             for i in range(panel.tree.topLevelItemCount())
             for j in range(panel.tree.topLevelItem(i).childCount())
             if panel.tree.topLevelItem(i).child(j).text(0) == 'Aviso')
assert 'height' in aviso and pared.entity.dxf.handle in aviso
capturar('00_datos_incompletos.png')
# El despacho real de doble clic debe consumir el evento y conservar el dibujo.
esquina = ventana.viewport.view.world_to_screen(.5, .1)
QTest.mouseDClick(ventana.viewport, Qt.LeftButton, Qt.NoModifier,
                 QPoint(int(esquina[0]), int(esquina[1])))
esperar()
assert app.activeModalWidget() is None
assert ventana.history.depth == profundidad_error
assert modulo(spec, 'conversion_plan').fingerprint(ventana.document.doc) == antes_error
escribir('ARQVALIDAR')
informe = modulo(spec, 'quality').audit_architecture(ventana.document)
assert not any('no existe' in texto for texto in informe['incidencias'])
assert modulo(spec, 'conversion_plan').fingerprint(ventana.document.doc) == antes_error
modulo(spec, 'architectural')._xdata(ventana.document.doc.modelspace(), pared.entity, original)
ventana.regen_in_memory()
esperar()

seleccionar(pared.entity)
profundidad = ventana.history.depth
editar('Nombre', 'Muro revisado')
assert meta(pared.entity)['name'] == 'Muro revisado'
assert ventana.history.depth == profundidad + 1
capturar('01_muro.png')
seleccionar(puerta.entity)
profundidad = ventana.history.depth
editar('Ancho de hoja (m)', .95)
assert abs(meta(puerta.entity)['width'] - 1.01) < 1e-8
assert ventana.history.depth == profundidad + 1
editar('Mano', 1)
editar('Apertura hacia', -1)
assert meta(puerta.entity)['hinge'] == 1 and meta(puerta.entity)['side'] == -1
capturar('02_puerta.png')
ventana.viewport.view.zoom_extents(1.35, -1.2, 2.8, .25)
ventana.regen_in_memory()
esperar()
capturar('02b_manillas_L.png')
ventana.viewport.view.zoom_extents(-1, -2, 9, 6)
ventana.regen_in_memory()
esperar()
for entidad in (puerta.entity, ventanal.entity):
    registro = meta(entidad)
    geometria = modulo(spec, 'geom.junctions').walls_from_records(
        [(meta(pared.entity)['id'], meta(pared.entity))])[0]
    piezas = modulo(spec, 'openings').carpentry_parts(geometria, registro, 0)
    for pieza in piezas:
        if pieza['role'] == 'handle':
            import math
            a, b, c = pieza['axis']
            assert abs(math.dist(a, b) - .12) < 1e-9
            assert abs(math.dist(b, c) - .05) < 1e-9

seleccionar(ventanal.entity)
editar('Ancho (m)', 1.35)
editar('Altura (m)', 1.1)
editar('Antepecho (m)', 1.3)
assert meta(ventanal.entity)['sill'] == 1.3
capturar('03_ventana.png')
seleccionar(mueble)
antes = deepcopy(estado(spec, ventana.document))
profundidad = ventana.history.depth
editar('Ancho (m)', 1.2)
assert meta(mueble)['width'] == 1.2 and ventana.history.depth == profundidad + 1
despues = deepcopy(estado(spec, ventana.document))
escribir('U')
assert estado(spec, ventana.document) == antes
escribir('REDO')
assert estado(spec, ventana.document) == despues
seleccionar(mueble)
editar('Altura sobre suelo (m)', .4)
editar('Planta', 'alta')
assert meta(mueble)['base'] == 3.4 and meta(mueble)['level_id'] == 'alta'
capturar('04_mueble.png')

# Cancelar y aceptar una ficha por el gesto real de doble clic.
llamadas = []


def doble_clic_mueble(aceptar):
    anterior = deepcopy(estado(spec, ventana.document))
    profundidad = ventana.history.depth
    atendidos = []
    temporizador = QTimer()

    def resolver():
        ficha = app.activeModalWidget()
        if ficha is None:
            return
        temporizador.stop()
        try:
            assert ficha.windowTitle() == 'Arquitectura — Editar mobiliario'
            assert ficha._arq['galeria'].isHidden()
            atendidos.append(ficha.windowTitle())
            if aceptar:
                ficha._arq['depth'].setValue(.75)
                ficha.accept()
            else:
                ficha.reject()
        except BaseException:
            ficha.reject()
            raise

    temporizador.timeout.connect(resolver)
    temporizador.start(80)
    punto = ventana.viewport.view.world_to_screen(1.3, 4)
    QTest.mouseDClick(ventana.viewport, Qt.LeftButton, Qt.NoModifier,
                     QPoint(int(punto[0]), int(punto[1])))
    esperar()
    temporizador.stop()
    assert atendidos
    assert ventana.tools.tool is None
    if aceptar:
        assert ventana.history.depth == profundidad + 1 and meta(mueble)['depth'] == .75
    else:
        assert ventana.history.depth == profundidad and estado(spec, ventana.document) == anterior
    llamadas.extend(atendidos)


doble_clic_mueble(False)
doble_clic_mueble(True)
seleccionar(mueble)
profundidad = ventana.history.depth
escribir('CREARSIMILARARQ')
assert app.activeModalWidget() is None
assert ventana.tools.tool.name == 'BLOQUE' and ventana.history.depth == profundidad
escribir('4,4')
QTest.keyClick(ventana.command_line.input, Qt.Key_Escape)
esperar()
nueva = next(e for e in ventana.document.doc.modelspace()
             if (meta(e) or {}).get('kind') == 'furniture' and e is not mueble)
assert meta(nueva)['id'] != meta(mueble)['id']
assert meta(nueva)['depth'] == .75 and meta(nueva)['level_id'] == 'alta'
assert ventana.history.depth == profundidad + 1
identidad_copia = meta(nueva)['id']
escribir('U')
assert not any((meta(e) or {}).get('id') == identidad_copia
               for e in ventana.document.doc.modelspace())
escribir('REDO')
assert any((meta(e) or {}).get('id') == identidad_copia
           for e in ventana.document.doc.modelspace())
capturar('05_crear_similar.png')

seleccionar(pared.entity)
editar('Planta', 'alta')
assert meta(pared.entity)['base'] == 3
escribir('U')
assert meta(pared.entity)['base'] == 0
escribir('REDO')
assert meta(pared.entity)['base'] == 3
escribir('U')
assert meta(pared.entity)['base'] == 0
actuales = [meta(e)['id'] for e in (pared.entity, puerta.entity, ventanal.entity, mueble)]
assert actuales == identidades
ruta = salida / 'paleta_y_edicion.dxf'
contrato = modulo(spec, 'exchange').build(ventana.document.doc)
ventana.document.save_as(ruta)
documento_guardado = ventana.document
assert not documento_guardado.dirty
assert ventana.close_document()
ventana.open_path(ruta)
limite_apertura = time.monotonic() + 40
while getattr(ventana, '_open_thread', None) is not None:
    app.processEvents()
    QTest.qWait(20)
    assert time.monotonic() < limite_apertura, 'No termina la lectura del DXF desde disco'
esperar()
assert ventana.document is not documento_guardado
assert ventana.document.path.resolve() == ruta.resolve()
assert modulo(spec, 'exchange').build(ventana.document.doc) == contrato
assert not errores
(salida / 'CONSOLA.txt').write_text(ventana.command_line.history.toPlainText())
resultado = {'version': spec.version, 'perfil': os.environ['ARQ_PERFIL'],
             'qt': app.platformName(), 'opengl_valido': ventana.viewport.isValid(),
             'paleta_muro_puerta_ventana_mueble': True,
    'datos_incompletos_localizados_sin_edicion': True,
    'manillas_5_y_12_cm': True, 'edicion_desde_controles_nativos': True,
             'doble_clic_ficha_propia': llamadas, 'cancelar_sin_cambios': True,
             'crear_similar_explicito': True, 'un_deshacer_rehacer': True,
             'identidades_conservadas': True, 'dxf_reabierto': True,
             'dxf_documento_distinto': True, 'errores_qt': errores}
(salida / 'RESULTADO.json').write_text(json.dumps(resultado, ensure_ascii=False, indent=2) + '\n')
ventana.document.dirty = False
ventana.close()
print(json.dumps(resultado, ensure_ascii=False), flush=True)
