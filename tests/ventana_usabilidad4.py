# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: biblioteca, colocación continua y alzado por cara en la ventana nativa de IngeCAD.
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
pared = api.create_wall((0, 0), (8, 0), .3, 6, 0, 'eje')
transacciones.apply_architectural_change(ctx, pared)
puerta = api.create_opening(pared.entity, 5, .885, 0, 2.1, kind='door')
transacciones.apply_architectural_change(ctx, puerta)
esperar()
ventana.viewport.view.zoom_extents(-2, -2, 10, 5)
ventana.regen_in_memory()
esperar()

# La ficha y sus controles reales se atienden dentro de su bucle modal.
atendidos = []
temporizador = QTimer()


def biblioteca():
    ficha = app.activeModalWidget()
    if ficha is None:
        return
    temporizador.stop()
    try:
        controles = ficha._arq
        tipo = controles['tipo']
        tipo.setCurrentIndex(tipo.findData('modulo_bajo'))
        favorito = controles['favorito']
        if not favorito.isChecked():
            QTest.mouseClick(favorito, Qt.LeftButton)
        coleccion = controles['coleccion']
        coleccion.setCurrentIndex(coleccion.findData('favoritos'))
        assert controles['galeria'].currentItem() is not None
        assert not controles['galeria'].currentItem().isHidden()
        controles['colocacion_continua'].setFocus()
        QTest.keyClick(controles['colocacion_continua'], Qt.Key_Space)
        assert ficha.property('arq_colocacion_continua')
        QTest.qWait(120)
        assert ficha.grab().save(str(salida / '00_biblioteca_favoritos.png'))
        atendidos.append(ficha.windowTitle())
        ficha.accept()
    except BaseException:
        ficha.reject()
        raise


temporizador.timeout.connect(biblioteca)
temporizador.start(80)
antes = ventana.history.depth
escribir('BLOQUE')
assert atendidos and ventana.tools.tool.name == 'BLOQUE'
assert ventana.history.depth == antes
escribir('Giro')
escribir('180')
escribir('1,0.2')
escribir('3,0.2')
assert ventana.tools.tool.name == 'BLOQUE' and ventana.history.depth == antes + 2
QTest.keyClick(ventana.command_line.input, Qt.Key_Escape)
esperar()
piezas = [e for e in ventana.document.doc.modelspace()
          if (meta(e) or {}).get('kind') == 'furniture']
assert len(piezas) == 2
assert meta(piezas[0])['id'] != meta(piezas[1])['id']
assert piezas[0].dxf.name == piezas[1].dxf.name
escribir('U')
assert len([e for e in ventana.document.doc.modelspace()
            if (meta(e) or {}).get('kind') == 'furniture']) == 1
escribir('REDO')
assert modulo(spec, 'muebles_preferencias').leer()['recientes'][0] == 'modulo_bajo'
# No se abre ninguna ventana en la variante textual, ni se inserta al elegir el tipo.
profundidad = ventana.history.depth
escribir('-BLOQUE')
escribir('Ultimo')
assert app.activeModalWidget() is None
assert ventana.tools.tool.valores['furniture_type'] == 'modulo_bajo'
assert ventana.history.depth == profundidad
QTest.keyClick(ventana.command_line.input, Qt.Key_Escape)
esperar()
capturar('01_biblioteca_insertada.png')

# Selección de la cara visible mediante clic nativo y vista previa del alzado.
escribir('ALZADOARQ')
escribir('Cara')
escribir('Nombre')
escribir('Alcance')
assert ventana.tools.tool.nombre == 'Alcance'
escribir('Nombre')
escribir('Cocina')
escribir('Alcance')
escribir('1.5')
xy = ventana.viewport.view.world_to_screen(7, .15)
QTest.mouseClick(ventana.viewport, Qt.LeftButton, Qt.NoModifier, QPoint(int(xy[0]), int(xy[1])))
esperar()
herramienta = ventana.tools.tool
assert herramienta.guia is not None, ventana.command_line.history.toPlainText()
assert herramienta.guia['cota_maxima'] == 3
# Se desplaza el cursor dentro de la vista, manteniendo el dibujo sin entidades nuevas.
antes_vista = ventana.history.depth
ventana.viewport.view.zoom_extents(-2, -2, 10, 9)
ventana.regen_in_memory()
esperar()
posicion = ventana.viewport.view.world_to_screen(0, 4)
QTest.mouseMove(ventana.viewport, QPoint(int(posicion[0]), int(posicion[1])))
esperar()
assert herramienta.preview_segments((0, 4)) and herramienta.overlay((0, 4))['chosen']
assert ventana.history.depth == antes_vista
capturar('02_previsualizacion_alzado.png')
escribir('0,4')
esperar()
vistas = modulo(spec, 'vistas_arq')
(ancla, datos), = vistas.vistas(ventana.document.doc)
assert datos['guia_cara']['wall_id'] == meta(pared.entity)['id']
assert datos['cota_minima'] == 0 and datos['cota_maxima'] == 3
assert ventana.history.depth == antes_vista + 1
manual = ventana.document.doc.modelspace().add_text(
    'NOTA INDEPENDIENTE', dxfattribs={'insert': (0, 2.8), 'height': .15})
ventana.viewport.view.zoom_extents(-2, -2, 10, 9)
ventana.regen_in_memory()
esperar()
capturar('03_alzado_y_planta.png')
escribir('U')
assert not vistas.vistas(ventana.document.doc) and manual.is_alive
escribir('REDO')
assert vistas.vistas(ventana.document.doc)[0][1]['id'] == datos['id']

# La actualización reutiliza el mismo muro y planta y conserva las notas.
catalogo['levels'][1]['elevation'] = 3.5
ctx.execute(modulo(spec, 'levels').StoreCatalog(catalogo))
esperar()
diagnostico = modulo(spec, 'vistas_estado').estado(ventana.document.doc, meta(ancla))
assert diagnostico['estado'] == 'obsoleta'
antes = ventana.history.depth
escribir('-ALZADOARQ')
escribir('Actualizar')
assert app.activeModalWidget() is None
assert ventana.history.depth == antes + 1
assert meta(ancla)['cota_maxima'] == 3.5 and manual.is_alive
actualizado = deepcopy(meta(ancla))
escribir('U')
assert meta(ancla)['cota_maxima'] == 3 and manual.is_alive
escribir('REDO')
assert meta(ancla) == actualizado
ventana.regen_in_memory()
esperar()
capturar('04_alzado_actualizado.png')

# Una guía dañada conserva el dibujo y presenta el motivo en su ficha.
guardada = deepcopy(meta(ancla))
danada = deepcopy(guardada)
danada['guia_cara']['distancia'] = None
modulo(spec, 'architectural')._xdata(ventana.document.doc.modelspace(), ancla, danada)
profundidad = ventana.history.depth
ficha_vista, leer_vista = modulo(spec, 'vistas_ficha').formulario(ctx, ancla)
ficha_vista.show()
QTest.qWait(120)
assert ficha_vista._arq['estado'].text() == 'obsoleta'
assert 'alcance' not in ficha_vista._arq and leer_vista() == {'accion': 'conservar'}
assert ficha_vista.grab().save(str(salida / '04b_guia_danada.png'))
ficha_vista.reject()
assert ventana.history.depth == profundidad
modulo(spec, 'architectural')._xdata(ventana.document.doc.modelspace(), ancla, guardada)

ruta = salida / 'biblioteca_y_alzado_cara.dxf'
contrato = modulo(spec, 'exchange').build(ventana.document.doc)
identidad_vista = deepcopy(meta(ancla))
ventana.document.save_as(ruta)
documento_guardado = ventana.document
assert not documento_guardado.dirty
assert ventana.close_document()
ventana.open_path(ruta)
limite = time.monotonic() + 40
while getattr(ventana, '_open_thread', None) is not None:
    app.processEvents()
    QTest.qWait(20)
    assert time.monotonic() < limite
esperar()
assert ventana.document is not documento_guardado
assert ventana.document.path.resolve() == ruta.resolve()
assert modulo(spec, 'exchange').build(ventana.document.doc) == contrato
(ancla, datos), = vistas.vistas(ventana.document.doc)
assert datos == identidad_vista
assert modulo(spec, 'vistas_estado').estado(ventana.document.doc, datos)['estado'] == 'al día'
assert any(e.dxftype() == 'TEXT' and e.dxf.text == 'NOTA INDEPENDIENTE'
           for e in ventana.document.doc.modelspace())
assert not errores
(salida / 'CONSOLA.txt').write_text(ventana.command_line.history.toPlainText())
resultado = {'version': spec.version, 'perfil': os.environ['ARQ_PERFIL'],
             'qt': app.platformName(), 'opengl_valido': ventana.viewport.isValid(),
             'biblioteca_favoritos_controles_nativos': True,
             'colocacion_continua_uuid_propios': True, 'recursos_compartidos': True,
             'ultimo_sin_dialogos_ni_insercion': True, 'seleccion_cara_con_clic_nativo': True,
             'previsualizacion_sin_historial': True, 'alzado_recortado_por_planta': True,
             'actualizacion_vinculada': True, 'notas_conservadas': True,
             'guia_danada_aviso_sin_mutacion': True,
             'nombre_literal_sin_confundir_opciones': True,
             'un_deshacer_rehacer': True, 'dxf_reabierto': True,
             'dxf_documento_distinto': True, 'errores_qt': errores}
(salida / 'RESULTADO.json').write_text(json.dumps(resultado, ensure_ascii=False, indent=2) + '\n')
ventana.document.dirty = False
ventana.close()
print(json.dumps(resultado, ensure_ascii=False), flush=True)
