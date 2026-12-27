# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: comprueba y captura las piezas del armario en el visor 3D real, sin alterar el contrato.
import faulthandler
import importlib.util
import json
import os
import sys
from pathlib import Path

faulthandler.dump_traceback_later(180, exit=True)
RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, os.environ['INGETRAZO_SRC'])
from core.history import History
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
original = json.dumps(contrato, sort_keys=True)
spec = importlib.util.spec_from_file_location('extension_armarios_r41', RAIZ / 'arquitectura_ingetrazo/arquitectura_bim.py')
extension = importlib.util.module_from_spec(spec)
spec.loader.exec_module(extension)
extension.validate_contract(contrato)
escena = extension.build_scene(contrato)
extension.check_scene(escena, contrato)
ventana = MainWindow(defer_extensions=True)
ventana.resize(1900, 1150)
ventana.show()
assert QTest.qWaitForWindowExposed(ventana, 10000)
ventana.viewport.set_document(escena, History(escena))
ventana.active_document().import_name = 'Frente de armario: piezas reales'
puntos = [p for e in contrato['elements'] for f in e['faces'] for p in f['outer']]
minimo = QVector3D(*[min(p[i] for p in puntos) for i in range(3)])
maximo = QVector3D(*[max(p[i] for p in puntos) for i in range(3)])
ventana.viewport.camera.place(QVector3D(5, 6, 4.8), QVector3D(1.25, -0.35, 1.5))
ventana.viewport.camera.fit_to(minimo, maximo, margin=1.3)
ventana.viewport.update()
QTest.qWait(1600)
app.processEvents()
assert ventana.viewport.gl_info.get('supported'), ventana.viewport.gl_info
assert ventana.screen().grabWindow(ventana.winId()).save(str(salida / '05_armario_3d.png'))
assert json.dumps(contrato, sort_keys=True) == original
frente = next(e for e in contrato['elements'] if e.get('params', {}).get('cabinet'))
resultado = {'plataforma': app.platformName(), 'entidades_frente': 1,
             'piezas': len(frente['parts']), 'volumen': frente['volume'],
             'suma_piezas': sum(p['volume'] for p in frente['parts']),
             'maletero': frente['params']['maletero'], 'contrato_sin_cambios': True}
assert abs(resultado['volumen'] - resultado['suma_piezas']) < 1e-9
(salida / 'RESULTADO_3D.json').write_text(json.dumps(resultado, indent=2) + '\n')
ventana.active_document().saved_content = escena.content_version
ventana.close()
print(json.dumps(resultado))
