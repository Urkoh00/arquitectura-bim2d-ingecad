# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: repite el trazado hasta PDF y comprueba escaleras transformadas en ventana nativa.
import faulthandler
import json
import os
import runpy
import sys
from pathlib import Path

# Se reutiliza el recorrido existente para que el mismo plano recorra el trazador nativo.
if '--solo-escaleras' in sys.argv:
    raiz = Path(__file__).resolve().parents[1]
    sys.path[:0] = [os.environ['INGECAD_SRC'], str(raiz)]
    salida_previa = Path(sys.argv[1]).resolve()
    os.environ.setdefault('XDG_CONFIG_HOME', str(salida_previa / 'config'))
    os.environ.setdefault('XDG_DATA_HOME', str(salida_previa / 'datos'))
    from core.plugins import load_plugin
    from PySide6.QtWidgets import QApplication
    from views.main_window import MainWindow

    from tests.escenarios_r27 import modulo

    app_previa = QApplication([])
    cargado = load_plugin(raiz / 'arquitectura_ingecad', bundled=False)
    assert cargado.available, cargado.reason
    ventana_previa = MainWindow()
    ventana_previa.plugins.loaded[cargado.spec.id] = cargado
    assert ventana_previa.plugins.activate(cargado.spec.id)
    pdf_previo = json.loads((salida_previa / 'RESULTADO_PDF.json').read_text())
    assert pdf_previo['version'] == cargado.spec.version
    recorrido = {'ventana': ventana_previa, 'app': app_previa,
                 'mod': lambda nombre: modulo(cargado.spec, nombre),
                 'salida': salida_previa, 'cargado': cargado,
                 'resultados': pdf_previo['pdf']}
else:
    recorrido = runpy.run_path(str(Path(__file__).with_name('ventana_v14923_documentacion.py')))
faulthandler.dump_traceback_later(180, exit=True)
ventana = recorrido['ventana']
app = recorrido['app']
mod = recorrido['mod']
salida = recorrido['salida']
from core import actions
from core.plugins import PluginContext
from PySide6.QtTest import QTest

ventana.new_document()
ventana.show()
assert QTest.qWaitForWindowExposed(ventana, 10000)
assert ventana.viewport.isValid()
contexto = PluginContext(host=ventana, echo=ventana.command_line.echo)
meta = mod('architectural').metadata
orden = mod('escalera_tools').insertar(contexto, (0, 0), 0, {'stair_type': 'recta'})
original = orden.entity
for forma, x in [('l', 8), ('u', 16)]:
    mod('escalera_tools').insertar(contexto, (x, 0), 0, {'stair_type': forma})
identidad = meta(original)['id']
contexto.execute(actions.copy_entities([original], 0, 8))


def escaleras():
    return [e for e in ventana.document.doc.modelspace()
            if (meta(e) or {}).get('kind') == 'stair']


ids = {meta(e)['id'] for e in escaleras()}
assert len(ids) == 4
ventana.history.undo()
assert len(escaleras()) == 3
ventana.history.redo()
assert {meta(e)['id'] for e in escaleras()} == ids
contexto.execute(actions.scale_entities([original], (0, 0), 1.25))
assert abs(meta(original)['width'] - 1.25) < 1e-8
assert meta(original)['id'] == identidad
ventana.history.undo()
assert meta(original)['width'] == 1
ventana.history.redo()
assert abs(meta(original)['width'] - 1.25) < 1e-8
contexto.regen()
QTest.qWait(1200)
app.processEvents()
ventana.viewport.view.zoom_extents(-2, -2, 23, 14)
ventana.viewport.update()
QTest.qWait(900)
app.processEvents()
assert ventana.grab().save(str(salida / '09_escaleras_cad.png'))

ficha, leer = mod('escaleras_ficha').formulario(contexto, mod('escaleras').leer(original))
ficha.show()
assert QTest.qWaitForWindowExposed(ficha, 5000)
# Los mínimos de la vista previa impiden el ancho/alto negativos atribuidos por Google.
for forma in ['recta', 'l', 'u']:
    selector = ficha._arq['stair_type']
    selector.setCurrentIndex(selector.findData(forma))
    ficha.resize(100, 100)
    QTest.qWait(80)
    app.processEvents()
    assert leer()['stair_type'] == forma
ficha.resize(620, 700)
QTest.qWait(200)
app.processEvents()
assert ficha.grab().save(str(salida / '10_ficha_escalera.png'))
ficha.reject()
ventana.document.save_as(salida / 'escaleras_cad.dxf')
(salida / 'RESULTADO_AUDITORIA.json').write_text(json.dumps({
    'correcto': True,
    'version': recorrido['cargado'].spec.version,
    'perfil': 'planos',
    'ventana_visible': True,
    'opengl': ventana.viewport.isValid(),
    'identidades': len(ids),
    'copia_deshacer_rehacer': True,
    'escala_deshacer_rehacer': True,
    'formas_ficha': ['recta', 'l', 'u'],
    'pdf': len(recorrido['resultados']),
}, ensure_ascii=False, indent=2))
ventana.hide()
app.processEvents()
faulthandler.cancel_dump_traceback_later()
