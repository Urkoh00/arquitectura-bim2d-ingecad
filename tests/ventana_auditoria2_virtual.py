# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: captura la ayuda editable en la ventana nativa de IngeTrazo sin alterar recintos.
import faulthandler
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

faulthandler.dump_traceback_later(180, exit=True)
raiz = Path(__file__).resolve().parents[1]
sys.path.insert(0, os.environ['INGETRAZO_SRC'])
from core.history import History, MoveGroupCommand
from formats.igz import save_scene
from PySide6.QtGui import QSurfaceFormat, QVector3D
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from views.main_window import MainWindow

formato = QSurfaceFormat()
formato.setVersion(3, 3)
formato.setProfile(QSurfaceFormat.CoreProfile)
formato.setDepthBufferSize(24)
formato.setStencilBufferSize(8)
QSurfaceFormat.setDefaultFormat(formato)
app = QApplication([])
salida = Path(sys.argv[1])
salida.mkdir(parents=True, exist_ok=True)
contrato = json.loads(Path(sys.argv[2]).read_text(encoding='utf-8'))
spec = importlib.util.spec_from_file_location('extension_auditoria2',
                                              raiz / 'arquitectura_ingetrazo/arquitectura_bim.py')
extension = importlib.util.module_from_spec(spec)
spec.loader.exec_module(extension)
escena = extension.build_scene(contrato)
extension.check_scene(escena, contrato)
ayuda = next(g for g in escena.groups if g.layer == 'ARQ-PARTICIONES-VIRTUALES')
identidad = ayuda.ext['arquitectura_ingecad']['source_id']
assert ayuda.ifc is None
historial = History(escena)
antes = [v.position.toTuple() for v in ayuda.mesh.vertices]
historial.execute(MoveGroupCommand(ayuda, QVector3D(.5, 0, 0)))
despues = [v.position.toTuple() for v in ayuda.mesh.vertices]
assert despues != antes
historial.undo()
assert [v.position.toTuple() for v in ayuda.mesh.vertices] == antes
historial.redo()
assert [v.position.toTuple() for v in ayuda.mesh.vertices] == despues
historial.undo()
ventana = MainWindow(defer_extensions=True)
ventana.resize(1800, 1100)
ventana.show()
assert QTest.qWaitForWindowExposed(ventana, 10000)
ventana.viewport.set_document(escena, historial)
ventana.active_document().import_name = 'Partición virtual: ayuda editable y dos recintos'
ventana.viewport.camera.perspective = False
ventana.viewport.camera.set_view('top')
ventana.viewport.camera.fit_to(QVector3D(-.3, -.3, 0), QVector3D(8.3, 5.3, 3), margin=1.2)
ventana.viewport.update()
QTest.qWait(1200)
app.processEvents()
info = getattr(ventana.viewport, 'gl_info', {})
assert info.get('supported'), info
assert ventana.screen().grabWindow(ventana.winId()).save(str(salida / '04_ayuda_virtual_ingetrazo.png'))
save_scene(escena, salida / 'particion_virtual.igz')
resultado = {'ventana_nativa': True, 'OpenGL': info, 'id': identidad,
             'sin_etiqueta_ifc': ayuda.ifc is None, 'aristas': len(ayuda.mesh.edges),
             'mover_deshacer_rehacer': True,
             'recintos': [e['volume'] for e in contrato['elements']
                          if e['ifc_class'] == 'IfcSpace'],
             'fuentes_commit': subprocess.check_output(
                 ['git', '-C', str(raiz), 'rev-parse', 'HEAD'], text=True, encoding="utf-8").strip()}
(salida / 'RESULTADO_INGETRAZO.json').write_text(
    json.dumps(resultado, indent=2, ensure_ascii=False) + '\n')
ventana.hide()
app.processEvents()
faulthandler.cancel_dump_traceback_later()
