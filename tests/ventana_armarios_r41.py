# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: dibuja particiones y coloca un frente por clic en la ventana real, con y sin maletero.
import faulthandler
import json
import os
import sys
import time
import traceback
from pathlib import Path

faulthandler.dump_traceback_later(180, exit=True)
RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [os.environ['INGECAD_SRC'], str(RAIZ)]
from core.plugins import load_plugin
from PySide6.QtCore import QPoint, Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialog
from views.main_window import MainWindow

from tests.escenarios_r27 import modulo
from tests.test_r27_creacion_texto import responder

salida = Path(sys.argv[1])
salida.mkdir(parents=True, exist_ok=True)
maletero = sys.argv[2] == 'si'
app = QApplication([])
errores = []


def excepcion(tipo, error, traza):
    errores.append(''.join(traceback.format_exception(tipo, error, traza)))
    sys.stderr.write(errores[-1])


sys.excepthook = excepcion
cargado = load_plugin(RAIZ / 'arquitectura_ingecad', bundled=False)
assert cargado.available, cargado.reason
ventana = MainWindow()
ventana.resize(1900, 1200)
ventana.new_document('Armario sintético con maletero' if maletero else 'Armario sintético sin maletero')
ventana.plugins.loaded[cargado.spec.id] = cargado
assert ventana.plugins.activate(cargado.spec.id)
ventana.show()
assert QTest.qWaitForWindowExposed(ventana, 8000)


def esperar():
    limite = time.monotonic() + 25
    while time.monotonic() < limite:
        app.processEvents()
        temporizador = getattr(ventana.tools, '_regen_timer', None)
        pendiente = temporizador is not None and temporizador.isActive()
        if getattr(ventana, '_regen_worker', None) is None and not pendiente:
            QTest.qWait(60)
            if not ventana.tools.caches_warming():
                assert not errores, errores
                return
        QTest.qWait(15)
    raise AssertionError('La regeneración de la ventana no termina')


def escribir(texto):
    entrada = ventana.command_line.input
    entrada.setFocus()
    QTest.keyClicks(entrada, texto)
    QTest.keyClick(entrada, Qt.Key_Return)
    esperar()


def captura(nombre, objeto=ventana):
    app.processEvents()
    QTest.qWait(120)
    imagen = objeto.screen().grabWindow(objeto.winId())
    assert not imagen.isNull()
    assert imagen.save(str(salida / (nombre + '.png')))


# Las coordenadas se introducen por la línea real para no alterar el reparto
# exacto mediante el error de cuantización de píxeles del dibujo de prueba.
ventana.tools.start_tool('-MURO')
responder(ventana.tools.tool, {'wall_category': 'Partición', 'thickness': '0.1', 'height': '3'})
for coordenada in ('0,0', '2.5,0', '2.5,-0.7', '0,-0.7', '0,0'):
    escribir(coordenada)
escribir('')
ventana.tools.cancel()
esperar()
ventana.viewport.view.zoom_extents(-0.5, -1.1, 3.0, 0.8)
ventana.viewport.update()
esperar()
captura('01_particiones')


def aceptar_ficha():
    ficha = next((w for w in app.topLevelWidgets() if isinstance(w, QDialog) and w.isVisible()), None)
    if ficha is None:
        QTimer.singleShot(20, aceptar_ficha)
        return
    controles = ficha._arq
    assert controles['cabinet_mode'].currentData() == 'tabique'
    controles['maletero'].setChecked(maletero)
    controles['tamano_hoja'].setCurrentText('0.4')
    controles['altura_division'].setValue(2.1)
    app.processEvents()
    captura('02_ficha_opciones', ficha)
    assert not controles['preview'].error, controles['preview'].error
    ficha.accept()


QTimer.singleShot(50, aceptar_ficha)
profundidad = ventana.history.depth
ventana.tools.start_tool('ARMARIOBIM')
px, py = ventana.viewport.view.world_to_screen(1.25, 0.05)
QTest.mouseClick(ventana.viewport, Qt.LeftButton, pos=QPoint(int(px), int(py)))
esperar()
arquitectura = modulo(cargado.spec, 'architectural')
armarios = [arquitectura.metadata(e) for e in ventana.document.doc.modelspace()
            if (arquitectura.metadata(e) or {}).get('cabinet')]
assert len(armarios) == 1, ventana.command_line.history.toPlainText()
registro = armarios[0]
assert registro['leaves'] == 6, registro
assert registro['maletero'] == maletero
assert abs(registro['width'] - 2.4) <= 1e-7
assert ventana.history.depth == profundidad + 1
ventana.tools.cancel()
captura('03_planta')
escribir('U')
assert not [e for e in ventana.document.doc.modelspace() if (arquitectura.metadata(e) or {}).get('cabinet')]
escribir('REDO')
assert next(arquitectura.metadata(e)['id'] for e in ventana.document.doc.modelspace()
            if (arquitectura.metadata(e) or {}).get('cabinet')) == registro['id']


def revisar_ficha_existente():
    ficha = next((w for w in app.topLevelWidgets() if isinstance(w, QDialog) and w.isVisible()), None)
    if ficha is None:
        QTimer.singleShot(20, revisar_ficha_existente)
        return
    _geometria, muestra, ancho = ficha._arq['preview'].sample()
    assert muestra['leaves'] == 6
    assert abs(ancho - registro['width']) <= 1e-7
    captura('06_ficha_frente_resuelto', ficha)
    ficha.reject()


# Se abre por el símbolo visible: la ficha debe recuperar las seis hojas
# resueltas, en vez del ancho de ejemplo que había antes de designar la cara.
simbolo = next(e for e in ventana.document.doc.modelspace()
               if e.dxftype() == 'LWPOLYLINE'
               and (arquitectura.metadata(e) or {}).get('kind') == 'opening_symbol')
vertices = list(simbolo.get_points('xy'))
centro_arista = tuple((vertices[0][i] + vertices[1][i]) / 2 for i in range(2))
ventana.tools.start_tool('PROPIEDADESARQ')
QTimer.singleShot(50, revisar_ficha_existente)
px, py = ventana.viewport.view.world_to_screen(*centro_arista)
QTest.mouseClick(ventana.viewport, Qt.LeftButton, pos=QPoint(int(px), int(py)))
esperar()
assert (salida / '06_ficha_frente_resuelto.png').is_file()

ventana.tools.start_tool('ALZADOARQ')
for coordenada in ('3,0.3', '-0.5,0.3', '1,-1', '6,0'):
    escribir(coordenada)
ventana.viewport.view.zoom_extents(5.4, -0.5, 10, 3.7)
ventana.viewport.update()
esperar()
captura('04_alzado')
contrato = modulo(cargado.spec, 'exchange').build(ventana.document.doc)
(salida / 'modelo_sintetico.json').write_text(json.dumps(contrato, ensure_ascii=False), encoding='utf-8')
ventana.document.save_as(salida / 'modelo_sintetico.dxf')
resultado = {'maletero': maletero, 'hojas': registro['leaves'], 'ancho': registro['width'],
             'plataforma': app.platformName(), 'un_deshacer': True, 'identidad_rehacer': True,
             'particiones_puntos_por_teclado': 5, 'clics_para_colocar_frente': 1,
             'aceptaciones_ficha': 1, 'configuracion_muro_automatizada': True,
             'ficha_existente_seis_hojas': True,
             'sin_trazas': not errores, 'excepciones': errores}
(salida / 'RESULTADO.json').write_text(json.dumps(resultado, ensure_ascii=False, indent=2) + '\n')
(salida / 'ORDENES.txt').write_text(ventana.command_line.history.toPlainText(), encoding='utf-8')
ventana.document.dirty = False
ventana.close()
print(json.dumps(resultado))
