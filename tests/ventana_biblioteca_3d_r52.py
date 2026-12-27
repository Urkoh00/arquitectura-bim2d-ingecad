# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: recorre las piezas del contrato R52 y captura su conjunto en IngeTrazo real.
import faulthandler
import importlib.util
import json
import os
import sys
from pathlib import Path

faulthandler.dump_traceback_later(120, exit=True)
RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, os.environ["INGETRAZO_SRC"])
from core.history import History
from core.version import __version__
from formats.igz import save_scene
from PySide6.QtGui import QSurfaceFormat, QVector3D
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from views.main_window import MainWindow

formato = QSurfaceFormat()
formato.setVersion(3, 3)
formato.setProfile(QSurfaceFormat.CoreProfile)
formato.setDepthBufferSize(24)
QSurfaceFormat.setDefaultFormat(formato)
app = QApplication([])
salida = Path(sys.argv[1])
salida.mkdir(parents=True, exist_ok=True)
contrato = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
original = json.dumps(contrato, sort_keys=True)
spec = importlib.util.spec_from_file_location(
    "extension_r52", RAIZ / "arquitectura_ingetrazo/arquitectura_bim.py"
)
extension = importlib.util.module_from_spec(spec)
spec.loader.exec_module(extension)
extension.validate_contract(contrato)
escena = extension.build_scene(contrato)
extension.check_scene(escena, contrato)
assert len(escena.groups) == len(contrato["elements"])
ventana = MainWindow(defer_extensions=True)
ventana.resize(1900, 1150)
ventana.show()
assert QTest.qWaitForWindowExposed(ventana, 10000)
ventana.viewport.set_document(escena, History(escena))
ventana.active_document().import_name = "R52 — piezas físicas"
for indice, elemento in enumerate(contrato["elements"], 1):
    puntos = [p for cara in elemento["faces"] for p in cara["outer"]]
    minimo = [min(p[i] for p in puntos) for i in range(3)]
    maximo = [max(p[i] for p in puntos) for i in range(3)]
    centro = [(a + b) / 2 for a, b in zip(minimo, maximo)]
    ventana.viewport.camera.place(
        QVector3D(centro[0] + 2, centro[1] - 3, centro[2] + 1.8), QVector3D(*centro)
    )
    ventana.viewport.camera.fit_to(QVector3D(*minimo), QVector3D(*maximo), margin=1.4)
    ventana.viewport.update()
    QTest.qWait(250)
    assert ventana.viewport.isValid()
    nombre = f"{indice:02d}_{elemento['type_name']}.png"
    assert ventana.viewport.grab().save(str(salida / nombre))
assert json.dumps(contrato, sort_keys=True) == original
puntos = [
    p
    for elemento in contrato["elements"]
    for cara in elemento["faces"]
    for p in cara["outer"]
]
minimo = [min(p[i] for p in puntos) for i in range(3)]
maximo = [max(p[i] for p in puntos) for i in range(3)]
centro = [(a + b) / 2 for a, b in zip(minimo, maximo)]
ventana.viewport.camera.place(
    QVector3D(centro[0] + 4, centro[1] - 6, centro[2] + 5), QVector3D(*centro)
)
ventana.viewport.camera.fit_to(QVector3D(*minimo), QVector3D(*maximo), margin=1.3)
ventana.viewport.update()
QTest.qWait(250)
assert ventana.viewport.grab().save(str(salida / "conjunto_3d.png"))
save_scene(escena, salida / "conjunto_r52.igz")
resultado = {
    "qt": app.platformName(),
    "opengl_valido": ventana.viewport.isValid(),
    "version_ingetrazo": __version__,
    "grupos": len(escena.groups),
    "capturas": len(escena.groups) + 1,
    "contrato_sin_cambios": True,
}
(salida / "RESULTADO.json").write_text(
    json.dumps(resultado, ensure_ascii=False, indent=2) + "\n"
)
ventana.active_document().saved_content = escena.content_version
ventana.close()
print(json.dumps(resultado, ensure_ascii=False), flush=True)
