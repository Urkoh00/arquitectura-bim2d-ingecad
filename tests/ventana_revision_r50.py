# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: recorre el importador, la comparación, selección, CSV y USDZ en una ventana real de IngeTrazo.
import faulthandler
import json
import os
from pathlib import Path
import sys
import traceback
import zipfile

faulthandler.dump_traceback_later(120, exit=True)
RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [os.environ["INGETRAZO_SRC"], str(RAIZ / "arquitectura_ingetrazo")]
from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QSurfaceFormat, QVector3D
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QFileDialog, QLineEdit
from views.main_window import MainWindow
from views.extension_api import ExtensionApp
import arquitectura_bim as extension
import _arq_metrado as metrado
import _arq_revision as interfaz
import _arq_presentacion as presentacion

formato = QSurfaceFormat()
formato.setVersion(3, 3)
formato.setProfile(QSurfaceFormat.CoreProfile)
formato.setDepthBufferSize(24)
QSurfaceFormat.setDefaultFormat(formato)
app = QApplication([])
app.setApplicationName("IngeTrazo_R50_Ensayo")
app.setAttribute(Qt.AA_DontUseNativeDialogs)
errores = []


def capturar_error(tipo, valor, traza):
    errores.append("".join(traceback.format_exception(tipo, valor, traza)))
    sys.stderr.write(errores[-1])


sys.excepthook = capturar_error
ruta = Path(sys.argv[1]).resolve()
salida = Path(sys.argv[2]).resolve()
salida.mkdir(parents=True, exist_ok=True)
ventana = MainWindow(defer_extensions=True)
ventana.resize(2200, 1350)
ventana.show()
QTest.qWaitForWindowExposed(ventana, 3000)
QTest.qWait(500)
assert ventana.viewport.isValid(), "La prueba exige una ventana xcb con OpenGL"
api = ExtensionApp(ventana, extension.DATA_KEY)
extension.setup(api)
grupos_antes = list(api.scene.groups)
assert ventana.open_path(ruta)
QTest.qWait(400)
ventana.viewport.camera.fit_to(QVector3D(-1, -1, -0.1), QVector3D(8, 2, 4))
ventana.viewport.update()
QTest.qWait(200)
modelo_antes = json.dumps(api.scene.plugin_data, sort_keys=True)
profundidad = len(ventana.viewport.history.undo_stack)
assert profundidad == 1
informe = metrado.revisar(api.scene)
guids = {fila["global_id"] for fila in informe["filas"] if fila["global_id"]}
assert informe["objetos_arquitectura"] == 4
cuadro = interfaz.formulario(api, metrado, presentacion)
cuadro.show()
QTest.qWait(200)
controles = cuadro._arq
tabla = controles["tabla"]
fila = next(
    i
    for i in range(tabla.rowCount())
    if tabla.item(i, 2).text() == "NetArea" and tabla.item(i, 7).text() == "Diferente"
)
tabla.setCurrentCell(fila, 0)
controles["seleccionar"].click()
assert len(api.scene.selection) == 1
QTest.qWait(100)
assert cuadro.grab().save(str(salida / "01_comparacion_real.png"))
assert ventana.grab().save(str(salida / "02_modelo_y_seleccion.png"))


def elegir_archivo(destino):
    selector = app.activeModalWidget()
    assert isinstance(selector, QFileDialog), type(selector)
    entrada = selector.findChild(QLineEdit, "fileNameEdit")
    assert entrada is not None
    entrada.setFocus()
    entrada.selectAll()
    QTest.keyClicks(entrada, str(destino))
    assert Path(selector.selectedFiles()[0]) == destino
    selector.accept()


csv = salida / "comparacion_desde_ficha.csv"
QTimer.singleShot(200, lambda: elegir_archivo(csv))
controles["guardar"].click()
assert csv.is_file()
usdz = salida / "presentacion_desde_ficha.usdz"
QTimer.singleShot(200, lambda: elegir_archivo(usdz))
controles["usd"].click()
assert usdz.is_file()
with zipfile.ZipFile(usdz) as archivo:
    assert archivo.testzip() is None
assert len(ventana.viewport.history.undo_stack) == profundidad
assert json.dumps(api.scene.plugin_data, sort_keys=True) == modelo_antes
cuadro.reject()
assert ventana.viewport.history.undo()
ventana.viewport.notify_scene_changed()
assert api.scene.groups == grupos_antes, [g.name for g in api.scene.groups]
assert ventana.viewport.history.redo()
ventana.viewport.notify_scene_changed()
rehacer = metrado.revisar(api.scene)
assert {f["global_id"] for f in rehacer["filas"] if f["global_id"]} == guids
QTest.qWait(200)
assert not errores, errores
resultado = {
    "version_ingetrazo": informe["version_ingetrazo"],
    "plataforma_qt": app.platformName(),
    "opengl_valido": ventana.viewport.isValid(),
    "importacion_un_deshacer": True,
    "objetos": informe["objetos_arquitectura"],
    "resumen": informe["resumen"],
    "seleccion_por_globalid": True,
    "csv_desde_ficha": True,
    "usdz_desde_ficha": True,
    "consulta_sin_cambios": True,
    "importacion_deshacer_rehacer": True,
    "excepciones": errores,
}
(salida / "RESULTADO.json").write_text(
    json.dumps(resultado, ensure_ascii=False, indent=2) + "\n"
)
ventana.close_document(ask=False)
ventana.close()
print(json.dumps(resultado, ensure_ascii=False))
