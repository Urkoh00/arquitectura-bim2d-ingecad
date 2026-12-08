# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: captura la estructura en una ventana 3D real, con el techo oculto solo en presentación.
import faulthandler
import importlib.util
import json
import os
import sys
from pathlib import Path

faulthandler.dump_traceback_later(180, exit=True)
RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, os.environ["INGETRAZO_SRC"])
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
app.setApplicationName("IngeTrazo")
app.setOrganizationName("IngeLibre")
salida = Path(sys.argv[1])
modelos = Path(sys.argv[2])
salida.mkdir(parents=True, exist_ok=True)
especificacion = importlib.util.spec_from_file_location(
    "estructura_extension_r34", RAIZ / "arquitectura_ingetrazo/arquitectura_bim.py"
)
extension = importlib.util.module_from_spec(especificacion)
especificacion.loader.exec_module(extension)
ventana = MainWindow(defer_extensions=True)
ventana.resize(1900, 1150)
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
    puntos = [
        p for e in contrato["elements"] for cara in e["faces"] for p in cara["outer"]
    ]
    minimo = QVector3D(*[min(p[i] for p in puntos) for i in range(3)])
    maximo = QVector3D(*[max(p[i] for p in puntos) for i in range(3)])
    ventana.viewport.camera.set_view("iso")
    ventana.viewport.camera.fit_to(minimo, maximo, margin=1.2)
    ventana.active_document().import_name = carpeta.name
    for modo in ("completa", "solo_estructura"):
        for grupo in escena.groups:
            if (grupo.ifc or {}).get("class") == "IfcRoof":
                grupo.hidden = modo == "solo_estructura"
        escena.version += 1
        ventana.viewport.update()
        QTest.qWait(600)
        app.processEvents()
        info = getattr(ventana.viewport, "gl_info", {})
        assert info.get("supported"), info
        imagen = ventana.screen().grabWindow(ventana.winId())
        nombre = carpeta.name + "_" + modo + "_3d.png"
        assert not imagen.isNull() and imagen.save(str(salida / nombre))
        resultados.append(
            {"caso": carpeta.name, "captura": nombre, "modo": modo, "OpenGL": info}
        )
    assert extension.build_scene(contrato) is not None
    ventana.active_document().saved_content = escena.content_version
(salida / "RESULTADO.json").write_text(
    json.dumps(
        {
            "plataforma": app.platformName(),
            "recorridos": resultados,
            "techo_oculto_solo_para_ver_barras": True,
            "contrato_sin_cambios": True,
        },
        ensure_ascii=False,
        indent=2,
    )
    + "\n"
)
ventana.close()
print("Recorrido nativo 3D correcto")
