# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: comprueba agarres y paleta en una ventana nativa, con capturas y Deshacer/Rehacer.
import json
import os
import sys
import time
import traceback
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
arquitectura = modulo(complemento.spec, 'architectural_v10')
transacciones = modulo(complemento.spec, 'transactions')
metadatos = modulo(complemento.spec, 'architectural').metadata
huella = modulo(complemento.spec, 'conversion_plan').fingerprint


def esperar():
    limite = time.monotonic() + 30
    while time.monotonic() < limite:
        aplicacion.processEvents()
        temporizador = getattr(ventana.tools, '_regen_timer', None)
        if (getattr(ventana, '_regen_worker', None) is None
                and not (temporizador is not None and temporizador.isActive())
                and not ventana.tools.caches_warming()):
            QTest.qWait(50)
            assert not errores, errores
            return
        QTest.qWait(20)
    raise AssertionError('No termina la regeneración nativa')


def seleccionar(muro):
    contorno = next(
        entidad for entidad in ventana.document.doc.modelspace()
        if (metadatos(entidad) or {}).get('wall_ids') == [metadatos(muro)['id']]
    )
    ventana.tools.clear_selection()
    contexto.redraw()
    esperar()
    inicial = contorno.dxf.start
    final = contorno.dxf.end
    x, y = ventana.viewport.view.world_to_screen(
        (inicial.x + final.x) / 2, (inicial.y + final.y) / 2
    )
    QTest.mouseClick(ventana.viewport, Qt.LeftButton, Qt.NoModifier, QPoint(int(x), int(y)))
    assert len(contexto.selection) > 1
    contexto.redraw()
    esperar()
    agarres = ventana.tools.grip_points()
    assert len(agarres) == 3, agarres
    assert all(metadatos(ventana.document.doc.entitydb[agarre[3]])['grip_sources']
               == [muro.dxf.handle] for agarre in agarres)
    return agarres


muro = arquitectura.create_wall((0, 0), (6, 0), .2, 3, 0, 'eje')
transacciones.apply_architectural_change(contexto, muro)
puerta = arquitectura.create_opening(muro.entity, 2, .9, 0, 2.1, kind='puerta')
transacciones.apply_architectural_change(contexto, puerta, kind='opening')
esperar()
ventana.viewport.view.zoom_extents(-1, -1, 7, 4)
ventana.regen_in_memory()
esperar()
ventana.toggle_properties_panel()
agarres = seleccionar(muro.entity)
assert aplicacion.primaryScreen().grabWindow(ventana.winId()).save(
    str(salida / '01_tres_agarres_y_paleta.png')
)
antes = huella(ventana.document.doc)
from ezdxf.lldxf.tagwriter import TagCollector

etiquetas_antes = {e.dxf.handle: repr(TagCollector.dxftags(e))
                   for e in ventana.document.doc.modelspace()}
centro = next(agarre for agarre in agarres if agarre[2] == 'center')
ventana.tools.begin_grip_drag(centro)
ventana.tools.update_grip_drag(3, 2)
QTest.qWait(100)
assert aplicacion.primaryScreen().grabWindow(ventana.winId()).save(
    str(salida / '02_previsualizacion.png')
)
ventana.tools.cancel()
esperar()
assert huella(ventana.document.doc) == antes
centro = next(agarre for agarre in seleccionar(muro.entity) if agarre[2] == 'center')
profundidad = ventana.history.depth
ventana.tools.begin_grip_drag(centro)
ventana.tools.update_grip_drag(3, 1)
ventana.tools.finish_grip_drag(3, 1)
esperar()
assert ventana.history.depth == profundidad + 1
assert metadatos(muro.entity)['a'] == [0, 1]
assert min(p[1] for p in puerta.entity.get_points('xy')) > .5
despues = huella(ventana.document.doc)
ventana.history.undo()
esperar()
etiquetas_tras_deshacer = {e.dxf.handle: repr(TagCollector.dxftags(e))
                          for e in ventana.document.doc.modelspace()}
if huella(ventana.document.doc) != antes:
    diferencias = {manejador: [etiquetas_antes.get(manejador), etiquetas_tras_deshacer.get(manejador)]
                   for manejador in etiquetas_antes.keys() | etiquetas_tras_deshacer.keys()
                   if etiquetas_antes.get(manejador) != etiquetas_tras_deshacer.get(manejador)}
    (salida / 'DIFERENCIAS_DESHACER.json').write_text(json.dumps(diferencias, indent=2) + '\n')
assert huella(ventana.document.doc) == antes
ventana.history.redo()
esperar()
assert huella(ventana.document.doc) == despues

seleccionar(muro.entity)
secciones = complemento.spec.properties_sections(contexto, contexto.selection)
filas = {fila.label: fila for _titulo, grupo in secciones for fila in grupo}
profundidad = ventana.history.depth
assert filas['Longitud (m)'].apply(7)
esperar()
assert ventana.history.depth == profundidad + 1
assert metadatos(muro.entity)['b'] == [7, 1]
ventana._properties_panel.refresh()
assert aplicacion.primaryScreen().grabWindow(ventana.winId()).save(
    str(salida / '03_longitud_editada.png')
)

ids = metadatos(muro.entity)['id'], metadatos(puerta.entity)['id']
documento = salida / 'muros_agarres_y_paleta.dxf'
ventana.document.save_as(documento)
from core.document import Document

reabierto = Document.load(documento)
assert {metadatos(e)['id'] for e in reabierto.doc.modelspace()
        if (metadatos(e) or {}).get('kind') in ('wall', 'opening')} == set(ids)
assert not reabierto.doc.audit().has_errors
assert not errores, errores
resultado = {
    'tres_agarres_sin_duplicados': True,
    'cancelar_restaura_modelo': True,
    'traslado_con_puerta': True,
    'un_deshacer_y_rehacer': True,
    'paleta_publica': True,
    'dxf_reabierto_ids_conservados': True,
    'errores_de_ventana': errores,
}
(salida / 'RESULTADO.json').write_text(json.dumps(resultado, indent=2) + '\n')
ventana.document.dirty = False
ventana.close()
print(json.dumps(resultado))
