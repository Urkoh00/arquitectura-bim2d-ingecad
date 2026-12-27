# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: captura el patio y las paredes huecas SHS/RHS en la ventana 3D real.
# El anfitrión se añade a la ruta antes de importar sus clases.
# ruff: noqa: E402
import faulthandler
import importlib.util
import json
import os
import sys
from pathlib import Path

faulthandler.dump_traceback_later(240, exit=True)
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
salida = Path(sys.argv[1])
salida.mkdir(parents=True, exist_ok=True)
contrato = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
original = json.dumps(contrato, sort_keys=True)
spec = importlib.util.spec_from_file_location(
    "extension_r34b", RAIZ / "arquitectura_ingetrazo/arquitectura_bim.py"
)
extension = importlib.util.module_from_spec(spec)
spec.loader.exec_module(extension)
extension.validate_contract(contrato)
escena = extension.build_scene(contrato)
extension.check_scene(escena, contrato)
ventana = MainWindow(defer_extensions=True)
ventana.resize(1900, 1150)
ventana.show()
assert QTest.qWaitForWindowExposed(ventana, 10000)
QTest.qWait(500)
ventana.viewport.set_document(escena, History(escena))
ventana.active_document().import_name = "Patio con brochales y perfiles SHS/RHS"
elementos = {e["id"]: e for e in contrato["elements"]}
recorridos = []


def capturar(nombre, grupos, detalle=None):
    for grupo in escena.groups:
        grupo.hidden = grupo not in grupos
    escena.version += 1
    puntos = [
        p
        for grupo in grupos
        for cara in elementos[grupo.ext["arquitectura_ingecad"]["source_id"]]["faces"]
        for p in cara["outer"]
    ]
    if detalle:
        centro = detalle
        puntos = [[centro[i] + signo * 0.35 for i in range(3)] for signo in (-1, 1)]
    minimo = QVector3D(*[min(p[i] for p in puntos) for i in range(3)])
    maximo = QVector3D(*[max(p[i] for p in puntos) for i in range(3)])
    ventana.viewport.camera.perspective = detalle is None
    ventana.viewport.camera.set_view("iso")
    ventana.viewport.camera.fit_to(minimo, maximo, margin=1.2)
    if detalle:
        registro = grupos[0].ext["arquitectura_ingecad"]
        eje = registro["params"]["axis"]
        direccion = QVector3D(*eje["end"]) - QVector3D(*eje["start"])
        direccion.normalize()
        objetivo = QVector3D(*detalle)
        assert ventana.viewport.camera.place(objetivo - direccion * 0.45, objetivo)
    ventana.viewport.update()
    QTest.qWait(800)
    app.processEvents()
    info = getattr(ventana.viewport, "gl_info", {})
    assert info.get("supported"), info
    assert ventana.screen().grabWindow(ventana.winId()).save(str(salida / nombre))
    recorridos.append(
        {"captura": nombre, "grupos_visibles": len(grupos), "OpenGL": info}
    )


capturar("01_patio_completo_3d.png", list(escena.groups))
estructura = [
    g for g in escena.groups if (g.ifc or {}).get("class") in ("IfcMember", "IfcBeam")
]
capturar("02_brochales_y_reticula_3d.png", estructura)
for papel, nombre in (("brochal", "03_RHS_hueco.png"), ("par", "04_SHS_hueco.png")):
    grupo = next(
        g for g in estructura if g.ext["arquitectura_ingecad"]["params"].get("role") == papel
    )
    elemento = elementos[grupo.ext["arquitectura_ingecad"]["source_id"]]
    assert elemento["faces"][0]["holes"] and elemento["faces"][1]["holes"]
    centro = elemento["params"]["axis"]["start"]
    capturar(nombre, [grupo], centro)
assert json.dumps(contrato, sort_keys=True) == original
(salida / "RESULTADO.json").write_text(
    json.dumps(
        {
            "plataforma": app.platformName(),
            "recorridos": recorridos,
            "contrato_sin_cambios": True,
            "huecos_reales_en_las_tapas": True,
            "visibilidad_cambiada_solo_para_presentacion": True,
        },
        ensure_ascii=False,
        indent=2,
    )
    + "\n"
)
ventana.active_document().saved_content = escena.content_version
ventana.close()
print("Recorrido nativo 3D R34b correcto")
