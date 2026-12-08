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
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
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


from types import SimpleNamespace

contexto = SimpleNamespace(document=ventana.document, execute=ventana.history.execute)
orden, datos = modulo(plugin.spec, "wall_tools").create_space(
    (1.5, 1.5),
    {
        "outer": [(0, 0), (3, 0), (3, 3), (0, 3)],
        "holes": [],
        "area": 9,
        "perimeter": 12,
    },
    name="Aseo accesible sintético",
    number="A01",
    height=2.7,
    use="Aseo accesible",
    boundary_mode="polyline",
)
modulo(plugin.spec, "transactions").apply_architectural_change(
    contexto, orden, kind="space"
)
antes = ventana.history.depth
escribir("-BLOQUE")
escribir("recinto")
escribir("1.5,1.5")
muebles = [
    e
    for e in ventana.document.doc.modelspace()
    if (metadatos(e) or {}).get("kind") == "furniture"
]
assert len(muebles) == 14
assert ventana.history.depth == antes + 1
identidades = {metadatos(e)["id"] for e in muebles}
ventana.history.undo()
assert not any(
    (metadatos(e) or {}).get("kind") == "furniture"
    for e in ventana.document.doc.modelspace()
)
ventana.history.redo()
assert {
    metadatos(e)["id"]
    for e in ventana.document.doc.modelspace()
    if (metadatos(e) or {}).get("kind") == "furniture"
} == identidades
ventana.viewport.view.zoom_extents(-0.3, -0.3, 3.3, 3.3)
# Solo presentación del ejemplo: el rótulo largo no debe tapar sus aparatos.
for entidad in ventana.document.doc.modelspace():
    if (metadatos(entidad) or {}).get("kind") == "space_label":
        entidad.dxf.height = 0.07
ventana.regen_in_memory()
esperar()
capturar(ventana, "aseo_completo_ingecad.png")
ventana.document.save_as(salida / "aseo_completo.dxf")
intercambio = modulo(plugin.spec, "exchange")
intercambio.write(ventana.document.doc, salida / "aseo_completo.arqbim")
contrato = intercambio.build(ventana.document.doc)
contrato["elements"] = [e for e in contrato["elements"] if e["ifc_class"] != "IfcSpace"]
(salida / "aseo_aparatos.arqbim").write_text(json.dumps(contrato, ensure_ascii=False))
resultado = {
    "perfil": os.environ["ARQ_PERFIL"],
    "qt": app.platformName(),
    "opengl_valido": ventana.viewport.isValid(),
    "muebles": 14,
    "fisicos": len(contrato["elements"]),
    "un_deshacer_rehacer": True,
    "identidades_conservadas": True,
    "excepciones": errores,
}
(salida / "RESULTADO.json").write_text(
    json.dumps(resultado, ensure_ascii=False, indent=2) + "\n"
)
ventana.document.dirty = False
ventana.close()
print(json.dumps(resultado, ensure_ascii=False), flush=True)
