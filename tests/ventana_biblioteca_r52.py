# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: selecciona las piezas accesibles y juveniles y sus vistas en la ficha real, e inserta con Deshacer/Rehacer.
import faulthandler
import json
import os
import sys
import time
import traceback
from pathlib import Path

faulthandler.dump_traceback_later(600, exit=True)
RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [os.environ["INGECAD_SRC"], str(RAIZ)]
from core.plugins import load_plugin
from PySide6.QtCore import Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialogButtonBox
from views.main_window import MainWindow

from tests.escenarios_r27 import modulo

app = QApplication([])
salida = Path(sys.argv[1])
salida.mkdir(parents=True, exist_ok=True)
errores = []


def registrar_error(tipo, error, traza):
    errores.append("".join(traceback.format_exception(tipo, error, traza)))
    sys.stderr.write(errores[-1])


sys.excepthook = registrar_error
plugin = load_plugin(RAIZ / "arquitectura_ingecad", bundled=False)
assert plugin.available, plugin.reason
ventana = MainWindow()
ventana.plugins.loaded[plugin.spec.id] = plugin
assert ventana.plugins.activate(plugin.spec.id)
ventana.new_document("R52 — piezas accesibles y juveniles detalladas")
ventana.resize(2200, 1400)
ventana.show()
QTest.qWaitForWindowExposed(ventana, 3000)
assert ventana.viewport.isValid(), "Se necesita una ventana real con OpenGL"
catalogo = modulo(plugin.spec, "muebles_catalogo")
metadatos = modulo(plugin.spec, "architectural").metadata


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
            assert not errores, errores
            return
        QTest.qWait(15)
    raise AssertionError("No termina la regeneración")


def escribir(texto):
    entrada = ventana.command_line.input
    entrada.setFocus()
    QTest.keyClicks(entrada, texto)
    QTest.keyClick(entrada, Qt.Key_Return)
    esperar()


def capturar(widget, nombre):
    app.processEvents()
    assert widget.grab().save(str(salida / nombre))


def elegir(tipo):
    cuadro = app.activeModalWidget()
    assert cuadro is not None and hasattr(cuadro, "_arq")
    datos = catalogo.definicion(tipo)
    controles = cuadro._arq
    controles["familia"].setCurrentIndex(controles["familia"].findData(datos["family"]))
    controles["tipo"].setCurrentIndex(controles["tipo"].findData(tipo))
    for vista in ("Axonométrica", "Alzado", "Sección"):
        controles["proyeccion"].setCurrentText(vista)
        capturar(cuadro, tipo + "_" + vista + ".png")
    cuadro.findChild(QDialogButtonBox).button(QDialogButtonBox.Ok).click()


tipos = sorted(
    (
        modulo(plugin.spec, "muebles_r52_tipos").TIPOS
        | modulo(plugin.spec, "muebles_juveniles").TIPOS
    )
    - modulo(plugin.spec, "muebles_r52_tipos").SOLO_2D
)
if os.environ.get("R52_TIPOS"):
    tipos = os.environ["R52_TIPOS"].split(",")
for indice, tipo in enumerate(tipos):
    QTimer.singleShot(100, lambda tipo=tipo: elegir(tipo))
    escribir("BLOQUE")
    escribir(f"{(indice % 10) * 5},{(indice // 10) * 5}")
    entidad = next(
        e
        for e in ventana.document.doc.modelspace()
        if (metadatos(e) or {}).get("furniture_type") == tipo
    )
    identidad = metadatos(entidad)["id"]
    profundidad = ventana.history.depth
    ventana.history.undo()
    assert not any(
        (metadatos(e) or {}).get("id") == identidad
        for e in ventana.document.doc.modelspace()
    )
    ventana.history.redo()
    assert ventana.history.depth == profundidad
    assert any(
        (metadatos(e) or {}).get("id") == identidad
        for e in ventana.document.doc.modelspace()
    )
ventana.viewport.view.zoom_extents(-1, -5, 51, 26)
ventana.regen_in_memory()
esperar()
capturar(ventana, "planta_siete_ingecad.png")
ventana.document.save_as(salida / "biblioteca_r52.dxf")
modulo(plugin.spec, "exchange").write(
    ventana.document.doc, salida / "biblioteca_r52.arqbim"
)
assert not ventana.document.doc.audit().has_errors
resultado = {
    "perfil": os.environ["ARQ_PERFIL"],
    "qt": app.platformName(),
    "opengl_valido": ventana.viewport.isValid(),
    "piezas": len(tipos),
    "ficha_y_tres_vistas": True,
    "insercion_deshacer_rehacer": True,
    "excepciones": errores,
}
(salida / "RESULTADO.json").write_text(
    json.dumps(resultado, ensure_ascii=False, indent=2) + "\n"
)
ventana.document.dirty = False
ventana.close()
print(json.dumps(resultado, ensure_ascii=False), flush=True)
