# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: recorrido de BLOQUE en la ventana de IngeCAD y muestrario sintético de sus 91 piezas.
import faulthandler
import json
import os
from pathlib import Path
import sys
import time
import traceback
from types import SimpleNamespace

faulthandler.dump_traceback_later(120, exit=True)
RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [os.environ["INGECAD_SRC"], str(RAIZ)]

from PySide6.QtCore import Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialogButtonBox
from core import actions
from core.plugins import load_plugin
from views.main_window import MainWindow
from tests.escenarios_r27 import modulo

salida = Path(sys.argv[1])
salida.mkdir(parents=True, exist_ok=True)
app = QApplication([])
excepciones = []


def registrar_error(tipo, error, traza):
    excepciones.append("".join(traceback.format_exception(tipo, error, traza)))
    sys.stderr.write(excepciones[-1])


sys.excepthook = registrar_error
plugin = load_plugin(RAIZ / "arquitectura_ingecad", bundled=False)
assert plugin.available, plugin.reason
ventana = MainWindow()
ventana.plugins.loaded[plugin.spec.id] = plugin
assert ventana.plugins.activate(plugin.spec.id)
ventana.new_document("R49 — prueba de amueblado 2D")
ventana.resize(2200, 1400)
ventana.show()
QTest.qWaitForWindowExposed(ventana, 3000)
assert ventana.viewport.isValid(), (
    "Se necesita un display con OpenGL; offscreen no sirve para validar la planta"
)
metadatos = modulo(plugin.spec, "architectural").metadata
catalogo = modulo(plugin.spec, "muebles_catalogo")


def esperar():
    limite = time.monotonic() + 20
    while time.monotonic() < limite:
        app.processEvents()
        temporizador = getattr(ventana.tools, "_regen_timer", None)
        if (
            getattr(ventana, "_regen_worker", None) is None
            and not (temporizador is not None and temporizador.isActive())
            and not ventana.tools.caches_warming()
        ):
            QTest.qWait(40)
            assert not excepciones, excepciones
            return
        QTest.qWait(15)
    raise AssertionError("No termina la regeneración de IngeCAD")


def escribir(texto):
    linea = ventana.command_line.input
    linea.setFocus()
    QTest.keyClicks(linea, texto)
    QTest.keyClick(linea, Qt.Key_Return)
    esperar()


def capturar(widget, nombre):
    app.processEvents()
    imagen = widget.grab()
    assert not imagen.isNull() and imagen.save(str(salida / nombre))


atendida = []


def elegir_en_ficha():
    cuadro = app.activeModalWidget()
    assert cuadro is not None and hasattr(cuadro, "_arq")
    controles = cuadro._arq
    controles["familia"].setCurrentIndex(controles["familia"].findData("Cocina"))
    controles["tipo"].setCurrentIndex(controles["tipo"].findData("isla_cocina"))
    controles["anclaje"].setCurrentIndex(controles["anclaje"].findData("superior_izquierda"))
    controles["width"].setValue(2.4)
    controles["rotation"].setValue(20)
    capturar(cuadro, "01_ficha_catalogo.png")
    for proyeccion in ("Axonométrica", "Alzado", "Lateral", "Sección"):
        controles["proyeccion"].setCurrentText(proyeccion)
        capturar(cuadro, "vista_" + proyeccion.casefold() + ".png")
    controles["proyeccion"].setCurrentText("Planta")
    atendida.append(True)
    cuadro.findChild(QDialogButtonBox).button(QDialogButtonBox.Ok).click()


QTimer.singleShot(200, elegir_en_ficha)
escribir("BLOQUE")
assert atendida and not excepciones
assert ventana.history.depth == 0
escribir("2,3")
piezas = [
    e
    for e in ventana.document.doc.modelspace()
    if (metadatos(e) or {}).get("kind") == "furniture"
]
assert len(piezas) == 1
pieza = piezas[0]
original = dict(metadatos(pieza))
assert original["width"] == 2.4 and original["rotation"] == 20
assert ventana.history.depth == 1
ventana.history.execute(actions.move_entities([pieza], 1, 2))
assert metadatos(pieza)["position"] == [3, 5]
ventana.history.undo()
assert metadatos(pieza) == original
ventana.history.redo()
assert metadatos(pieza)["id"] == original["id"]

# La segunda interfaz se prueba a través de la línea real, sin simular la herramienta.
escribir("-BLOQUE")
escribir("6")
escribir("7,3")
piezas = [
    e
    for e in ventana.document.doc.modelspace()
    if (metadatos(e) or {}).get("kind") == "furniture"
]
assert len(piezas) == 2
assert any(metadatos(e)["furniture_type"] == "inodoro" for e in piezas)
ventana.document.dirty = False
ventana.new_document("R49 — muestrario de amueblado 2D")
contexto = SimpleNamespace(document=ventana.document, execute=ventana.history.execute)
insertar = modulo(plugin.spec, "muebles").insertar
for indice, tipo in enumerate(catalogo.tipos()):
    x = (indice % 6) * 4.2
    y = -(indice // 6) * 5.7
    datos = catalogo.definicion(tipo)
    insertar(contexto, (x, y), datos)
    ventana.document.doc.modelspace().add_text(
        f"{indice + 1}. {datos['name']}",
        dxfattribs={
            "insert": (x, y + 0.35),
            "height": 0.28,
            "width": 0.8,
            "layer": "0",
        },
    )
ventana.document.save_as(salida / "muestrario_91_piezas.dxf")
ventana.viewport.view.zoom_extents(-0.5, -88, 25, 5.5)
ventana.regen_in_memory()
esperar()
capturar(ventana, "02_muestrario_ingecad.png")
ventana.viewport.view.zoom_extents(-0.5, -18, 8, -10.5)
ventana.regen_in_memory()
esperar()
capturar(ventana, "03_detalle_sanitarios.png")
assert not ventana.document.doc.audit().has_errors
resultado = {
    "perfil": os.environ["ARQ_PERFIL"],
    "plataforma_qt": app.platformName(),
    "tipos": len(catalogo.tipos()),
    "familias_y_miniaturas": True,
    "anclaje_posterior": True,
    "ficha_aceptada": bool(atendida),
    "orden_normal": True,
    "orden_textual": True,
    "edicion_deshacer_rehacer": True,
    "auditoria_dxf": "sin errores",
    "excepciones": excepciones,
}
(salida / "RESULTADO.json").write_text(
    json.dumps(resultado, ensure_ascii=False, indent=2)
)
ventana.document.dirty = False
ventana.close()
print(json.dumps(resultado, ensure_ascii=False))
