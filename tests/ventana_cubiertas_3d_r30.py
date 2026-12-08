# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: captura en la ventana real de IngeTrazo el contrato sintético de cubiertas y muros.
import faulthandler
import importlib.util
import json
import os
import sys
import traceback
from pathlib import Path

faulthandler.dump_traceback_later(180, exit=True)
RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, os.environ["INGETRAZO_SRC"])
from core.history import History
from PySide6.QtCore import qVersion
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
app.setApplicationName("IngeTrazo")
app.setOrganizationName("IngeLibre")
salida = Path(sys.argv[1])
modelos = Path(sys.argv[2])
salida.mkdir(parents=True, exist_ok=True)
fallos = []


def registrar_error(tipo, error, traza):
    texto = "".join(traceback.format_exception(tipo, error, traza))
    fallos.append(texto)
    sys.stderr.write(texto)


sys.excepthook = registrar_error
especificacion = importlib.util.spec_from_file_location(
    "cubiertas_extension_r30", RAIZ / "arquitectura_ingetrazo/arquitectura_bim.py"
)
extension = importlib.util.module_from_spec(especificacion)
especificacion.loader.exec_module(extension)
ventana = MainWindow(defer_extensions=True)
ventana.show()
assert QTest.qWaitForWindowExposed(ventana, 10000)
QTest.qWait(500)
resultados = []
for carpeta in sorted(modelos.iterdir()):
    if not carpeta.is_dir():
        continue
    contrato = json.loads((carpeta / "modelo_sintetico.arqbim").read_text())
    extension.validate_contract(contrato)
    escena = extension.build_scene(contrato)
    ventana.viewport.set_document(escena, History(escena))
    puntos = [p for e in contrato["elements"] for cara in e["faces"] for p in cara["outer"]]
    minimo = QVector3D(*[min(p[i] for p in puntos) for i in range(3)])
    maximo = QVector3D(*[max(p[i] for p in puntos) for i in range(3)])
    ventana.viewport.camera.set_view("iso")
    ventana.viewport.camera.fit_to(minimo, maximo, margin=1.3)
    ventana.active_document().import_name = carpeta.name
    ventana.viewport.update()
    QTest.qWait(400)
    app.processEvents()
    assert not fallos, fallos
    informacion = getattr(ventana.viewport, "gl_info", {})
    assert informacion.get("supported"), informacion
    imagen = ventana.screen().grabWindow(ventana.winId())
    nombre = carpeta.name + "_3d.png"
    assert not imagen.isNull() and imagen.save(str(salida / nombre))
    resultados.append(
        {
            "caso": carpeta.name,
            "captura": nombre,
            "contrato_valido": True,
            "cubiertas": sum(e["ifc_class"] == "IfcRoof" for e in contrato["elements"]),
            "muros": sum(e["ifc_class"] == "IfcWall" for e in contrato["elements"]),
            "altura_maxima_muros": max(
                e["quantities"]["Height"]
                for e in contrato["elements"]
                if e["ifc_class"] == "IfcWall"
            ),
            "OpenGL": informacion,
        }
    )
    ventana.active_document().saved_content = escena.content_version
(salida / "RESULTADO.json").write_text(
    json.dumps(
        {
            "plataforma": app.platformName(),
            "qt": qVersion(),
            "recorridos": resultados,
            "excepciones": fallos,
        },
        ensure_ascii=False,
        indent=2,
    )
    + "\n"
)
ventana.close()
print(f"Recorrido 3D correcto, {len(resultados)} contratos y ninguna excepción")
