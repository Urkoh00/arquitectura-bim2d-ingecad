# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: aceptación con ventana de proyecciones, ayuda, selección, cotas y aviso nativo de impresión.
# ruff: noqa: E402
import faulthandler
import json
import os
from pathlib import Path
import sys
import time

faulthandler.dump_traceback_later(240, exit=True)
raiz = Path(__file__).resolve().parents[1]
sys.path[:0] = [os.environ['INGECAD_SRC'], str(raiz)]
salida = Path(sys.argv[1]).resolve()
salida.mkdir(parents=True, exist_ok=True)
os.environ.setdefault('XDG_CONFIG_HOME', str(salida / 'config'))
os.environ.setdefault('XDG_DATA_HOME', str(salida / 'datos'))
os.environ['ARQ_PERFIL'] = 'termico'
from core.plugins import PluginContext, load_plugin
from PySide6.QtCore import Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialogButtonBox, QFileDialog, QLabel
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
mensajes = []
ctx = PluginContext(ventana, mensajes.append)


def mod(nombre):
    return modulo(cargado.spec, nombre)


def esperar():
    limite = time.monotonic() + 30
    while time.monotonic() < limite:
        app.processEvents()
        temporizador = getattr(ventana.tools, '_regen_timer', None)
        if getattr(ventana, '_regen_worker', None) is None and not (temporizador is not None and temporizador.isActive()):
            QTest.qWait(80)
            return
        QTest.qWait(20)
    raise AssertionError('No terminó la regeneración de la ventana')


def aceptar(preparar, captura):
    def responder():
        dialogo = QApplication.activeModalWidget()
        assert dialogo is not None, 'No apareció la ficha'
        preparar(dialogo)
        app.processEvents()
        assert dialogo.grab().save(str(salida / captura))
        QTest.mouseClick(dialogo.findChild(QDialogButtonBox).button(QDialogButtonBox.Ok), Qt.LeftButton)
    QTimer.singleShot(100, responder)


catalogo = mod('levels').load(ventana.document)
baja = catalogo['active']
catalogo['levels'].append({'id': 'alta', 'name': 'Planta primera', 'elevation': 3.0})
mod('levels').apply(ctx, catalogo)
for a, b in (((0, 0), (6, 0)), ((6, 0), (6, 4)), ((6, 4), (0, 4)), ((0, 4), (0, 0))):
    mod('transactions').apply_architectural_change(ctx, mod('architectural_v10').create_wall(a, b, 0.3, 2.7))
    esperar()
forjado = mod('slabs').create([(-0.5, -0.5), (6.5, -0.5), (6.5, 4.5), (-0.5, 4.5)],
                              [[(1, 1), (2, 1), (2, 2), (1, 2)]], top=3.0, level_id='alta', level='Planta primera')
ctx.execute(forjado)
escalera = mod('escalera_tools').CrearEscalera(mod('escaleras').registro((1, 0.5), 0,
    {'rise': 3.0, 'risers': 18, 'slab_hole': 'no', 'level_id': baja, 'level': 'Planta baja'}))
ctx.execute(escalera)
rampa = mod('rampa_tools').CrearRampa(mod('rampas').registro((10, 0), 0,
    {'rise': 0.3, 'slope': 6.0, 'level_id': baja, 'level': 'Planta baja'}))
ctx.execute(rampa)
esperar()
modelo = mod('exchange').build(ventana.document.doc)
aceptar(lambda d: None, 'proyecciones.png')
cargado.spec.commands['PROYECCIONESARQ'](ctx)
esperar()
assert mod('proyecciones').conjuntos(ventana.document.doc)
assert mod('exchange').build(ventana.document.doc) == modelo
cargado.spec.commands['-PROYECCIONESARQ'](ctx, 'estado')


def seleccionar_muros(d):
    d._arq['clase'].setCurrentIndex(d._arq['clase'].findData('wall'))
    d._arq['espesor'].setText('0,30')


aceptar(seleccionar_muros, 'seleccionar.png')
cargado.spec.commands['SELECCIONARQ'](ctx)
assert len(ctx.selection) == 4
ctx.run_command('-SELECCIONARQ clase=muro nivel="Planta baja" espesor=0,30')
app.processEvents()
assert len(ctx.selection) == 4
ctx.run_command('-PROYECCIONESARQ estado nivel="Planta baja"')
ctx.select([])


def ejecutar_desde_ayuda():
    d = QApplication.activeModalWidget()
    assert d is not None
    d.buscador.setText('COTACADENA')
    from arquitectura_ingecad.incidencias_ejecucion import primero
    item = primero(d.arbol.topLevelItem(i).child(j) for i in range(d.arbol.topLevelItemCount())
                   for j in range(d.arbol.topLevelItem(i).childCount())
                   if d.arbol.topLevelItem(i).child(j).text(0) == 'COTACADENA')
    d.arbol.setCurrentItem(item)
    app.processEvents()
    assert d.grab().save(str(salida / 'ayuda_ejecutar.png'))
    QTest.mouseClick(d.boton_ejecutar, Qt.LeftButton)


QTimer.singleShot(100, ejecutar_desde_ayuda)
ctx.run_command('AYUDAARQ')
app.processEvents()
assert ventana.tools.tool.name == 'COTACADENA'
ventana.tools.tool.on_enter()
ctx.execute(mod('cotas')._StyleCommand(0.20))
ctx.execute(mod('cotas').dimension_commands([((0, 0), (2, 0), (0, -2))], ventana.document)[0])
esperar()
ctx.run_command('COTACADENA')
tool = ventana.tools.tool
tool.on_point((1, -2))
assert tool.base is not None
tool.on_point((4, 0))
tool.on_point((6, 0))
tool.on_enter()
esperar()
assert len(list(ventana.document.doc.modelspace().query('DIMENSION'))) == 3
ctx.run_command("U")
assert len(list(ventana.document.doc.modelspace().query('DIMENSION'))) == 1
ctx.run_command("REDO")
esperar()
ctx.run_command('COTAPENDIENTE')
tool = ventana.tools.tool
tool.on_point((11, -0.6))
assert tool.fuente is not None
tool.on_point((11, 0))
tool.on_point((13, 3))
esperar()
assert len(list(ventana.document.doc.modelspace().query('DIMENSION'))) == 4
assert mod('exchange').build(ventana.document.doc) == modelo

# El cuadro nativo conserva su propia salida a PDF; solo se automatiza la ruta sintética.
from views.print_dialog import PrintDialog
pdf = salida / 'plano_aceptacion.pdf'
original_archivo = QFileDialog.getSaveFileName
QFileDialog.getSaveFileName = lambda *_a, **_k: (str(pdf), 'PDF')
cuadro = PrintDialog(ventana)
cuadro.show()
app.processEvents()
etiqueta = cuadro.findChild(QLabel, 'arq_aviso_impresion')
assert etiqueta is not None and 'no imprimible' in etiqueta.text()
assert etiqueta.geometry().top() >= 0
assert cuadro.grab().save(str(salida / 'revision_impresion.png'))
QTest.mouseClick(cuadro._pdf_btn, Qt.LeftButton)
app.processEvents()
QFileDialog.getSaveFileName = original_archivo
cuadro.close()
assert pdf.is_file() and pdf.stat().st_size > 1000
ventana.document.doc.saveas(salida / 'modelo_sintetico.dxf')
assert ventana.grab().save(str(salida / 'ventana.png'))
resultado = {'version': cargado.spec.version, 'ventana_expuesta': ventana.isVisible(),
             'seleccion_nativa': 4, 'cotas': 4, 'contrato_sin_cambios': True,
             'ayuda_lanza_la_herramienta': True, 'cadena_un_deshacer': True,
             'aviso_en_cuadro_nativo': True, 'pdf_bytes': pdf.stat().st_size, 'mensajes': mensajes}
(salida / 'RESULTADO.json').write_text(json.dumps(resultado, ensure_ascii=False, indent=2))
ventana.plugins.deactivate(cargado.spec.id)
assert all(spec.id != cargado.spec.id for spec in ventana.plugins.active_specs())
desactivado = PrintDialog(ventana)
desactivado.show()
app.processEvents()
assert desactivado.findChild(QLabel, 'arq_aviso_impresion') is None
desactivado.close()
resultado['sin_aviso_al_desactivar'] = True
(salida / 'RESULTADO.json').write_text(json.dumps(resultado, ensure_ascii=False, indent=2))
print(json.dumps(resultado, ensure_ascii=False))
ventana.document.dirty = False
ventana.close()
app.processEvents()
