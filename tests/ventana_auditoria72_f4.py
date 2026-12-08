# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: recorre la edición cancelada, Tab sin consumo y una cubierta CAD alterada en IngeCAD.
import faulthandler
import json
import os
import sys
import time
from pathlib import Path

faulthandler.dump_traceback_later(180, exit=True)
raiz = Path(__file__).resolve().parents[1]
salida = Path(sys.argv[1]).resolve()
salida.mkdir(parents=True, exist_ok=True)
sys.path[:0] = [os.environ["INGECAD_SRC"], str(raiz)]
from core.plugins import load_plugin
from PySide6.QtCore import Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialogButtonBox
from views.main_window import MainWindow

from tests.escenarios_r27 import modulo
from tests.test_wall_tools import Session

app = QApplication([])


def esperar():
    limite = time.monotonic() + 30
    while time.monotonic() < limite:
        app.processEvents()
        temporizador = getattr(ventana.tools, "_regen_timer", None)
        if (
            getattr(ventana, "_regen_worker", None) is None
            and not (temporizador is not None and temporizador.isActive())
            and not ventana.tools.caches_warming()
        ):
            QTest.qWait(50)
            return
        QTest.qWait(20)
    raise AssertionError("No termina la regeneración nativa")


cargado = load_plugin(raiz / "arquitectura_ingecad", bundled=False)
assert cargado.available, cargado.reason
sesion = Session(cargado.spec)
herramienta = sesion.tool("MURO")
herramienta.on_point((0, 0))
herramienta.on_point((5, 0))
herramienta.on_enter()
ruta = salida / "origen.dxf"
sesion.document.save_as(ruta)
ventana = MainWindow()
ventana.plugins.loaded[cargado.spec.id] = cargado
assert ventana.plugins.activate(cargado.spec.id)
ventana.plugins.set_toolbar_enabled(cargado.spec.id, True)
ventana.new_document()
ventana.resize(1800, 1100)
ventana.show()
assert QTest.qWaitForWindowExposed(ventana, 10000)
assert ventana.viewport.isValid()
ventana.open_path(ruta)
limite = time.monotonic() + 40
while time.monotonic() < limite:
    app.processEvents()
    if ventana.document is not None and ventana.document.path == ruta:
        break
    QTest.qWait(20)
else:
    raise AssertionError("No termina la apertura nativa")
esperar()
meta = modulo(cargado.spec, "architectural").metadata
huella = modulo(cargado.spec, "conversion_plan").fingerprint
ventana.viewport.view.zoom_extents(-1, -1, 7, 3)
ventana.regen_in_memory()
esperar()
anterior = huella(ventana.document.doc)
profundidad = ventana.history.depth


def escribir(texto):
    linea = ventana.command_line.input
    linea.setFocus()
    QTest.keyClicks(linea, texto)
    QTest.keyClick(linea, Qt.Key_Return)
    esperar()


atendidos = []


def responder(cancelar=False):
    dialogo = app.activeModalWidget()
    assert dialogo is not None and hasattr(dialogo, "_arq")
    dialogo._arq["height"].setValue(3.4)
    QTest.qWait(100)
    assert dialogo.grab().save(
        str(salida / ("01_cancelar.png" if cancelar else "02_editar_muro.png"))
    )
    atendidos.append(True)
    botones = dialogo.findChild(QDialogButtonBox)
    botones.button(QDialogButtonBox.Cancel if cancelar else QDialogButtonBox.Ok).click()


# La designación y el diálogo pasan por la línea y el administrador nativos.
escribir("EDITARARQ")
QTimer.singleShot(200, lambda: responder(True))
escribir("2.5,0")
assert atendidos and ventana.history.depth == profundidad
assert huella(ventana.document.doc) == anterior
escribir("EDITARARQ")
QTimer.singleShot(200, responder)
escribir("2.5,0")
assert len(atendidos) == 2 and ventana.history.depth == profundidad + 1
pared = next(
    e
    for e in ventana.document.doc.modelspace()
    if (meta(e) or {}).get("kind") == "wall"
)
identidad = meta(pared)["id"]
assert meta(pared)["height"] == 3.4
ventana.history.undo()
esperar()
assert huella(ventana.document.doc) == anterior
ventana.history.redo()
esperar()
assert meta(pared)["height"] == 3.4 and meta(pared)["id"] == identidad
# El caso de devolución False se induce en la herramienta, manteniendo el filtro Qt real.
QTimer.singleShot(200, responder)
escribir("MURO")
escribir("7,0")
herramienta = ventana.tools.tool
original = herramienta.on_tab
herramienta.on_tab = lambda *_args, **_kw: False
linea = ventana.command_line.input
linea.setFocus()
QTest.keyClicks(linea, "12.5")
QTest.keyClick(linea, Qt.Key_Tab)
assert linea.text() == "12.5"
assert ventana.grab().save(str(salida / "03_tab_conserva_texto.png"))
herramienta.on_tab = original
QTest.keyClick(linea, Qt.Key_Escape)
esperar()
# Una modificación real de vértice deja el contorno pendiente de reparar, nunca lo regenera a ciegas.
ctx = herramienta.ctx
modelo = modulo(cargado.spec, "cubiertas").crear_fuente(
    [(8, 0), (14, 0), (14, 5), (8, 5)],
    nivel_id=modulo(cargado.spec, "levels").load(ventana.document)["active"],
    pendiente=0.3,
)
cambio = modulo(cargado.spec, "cubiertas_cad").crear(modelo)
modulo(cargado.spec, "transactions").apply_architectural_change(
    ctx, cambio, kind="roof"
)
techo = cambio.entity
puntos = list(techo.get_points("xy"))
puntos[0] = (puntos[0][0] + 0.13, puntos[0][1])
techo.set_points(puntos, format="xy")
antes = huella(ventana.document.doc)
pasos = ventana.history.depth
escribir("PLUVIALCUBIERTA")
ventana.tools.tool.on_selection([techo])
esperar()
assert huella(ventana.document.doc) == antes and ventana.history.depth == pasos
assert app.activeModalWidget() is None
ventana.viewport.view.zoom_extents(-1, -1, 16, 7)
ventana.regen_in_memory()
esperar()
assert ventana.grab().save(str(salida / "04_contorno_rechazado.png"))
ventana.document.save_as(salida / "modelo_sintetico.dxf")
assert not ventana.document.doc.audit().has_errors
(salida / "RESULTADO.json").write_text(
    json.dumps(
        {
            "ventana_nativa": True,
            "perfil": os.environ["ARQ_PERFIL"],
            "OpenGL_valido": True,
            "cancelar_sin_cambios": True,
            "edicion_muro_real": True,
            "un_deshacer_y_rehacer": True,
            "tab_false_conserva_texto": True,
            "contorno_cad_real_rechazado_sin_dialogo": True,
            "DXF_sin_errores": True,
        },
        indent=2,
    )
    + "\n",
    encoding="utf-8",
)
ventana.document.dirty = False
ventana.hide()
app.processEvents()
faulthandler.cancel_dump_traceback_later()
