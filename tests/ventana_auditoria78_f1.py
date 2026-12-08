# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: recorre UNIONESARQ, capas, historial y reapertura en la ventana nativa de IngeCAD.
import json
import os
import sys
import time
import traceback
from pathlib import Path

raiz = Path(__file__).resolve().parents[1]
salida = Path(sys.argv[1]).resolve()
salida.mkdir(parents=True, exist_ok=True)
sys.path[:0] = [os.environ["INGECAD_SRC"], str(raiz)]

from core.plugins import load_plugin
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from views.main_window import MainWindow
from tests.escenarios_r27 import modulo
from tests.test_auditoria78_f1_capas_pilar import caso, comprobar_capas

aplicacion = QApplication([])
errores = []


def registrar(tipo, error, traza):
    errores.append("".join(traceback.format_exception(tipo, error, traza)))
    sys.stderr.write(errores[-1])


sys.excepthook = registrar
complemento = load_plugin(raiz / "arquitectura_ingecad", bundled=False)
assert complemento.available, complemento.reason
sesion = caso(complemento.spec)
ruta_origen = salida / "origen_sin_capas_derivadas.dxf"
sesion.document.save_as(ruta_origen)
ventana = MainWindow()
ventana.plugins.loaded[complemento.spec.id] = complemento
assert ventana.plugins.activate(complemento.spec.id)
ventana.new_document()
ventana.resize(1800, 1100)
ventana.show()
assert QTest.qWaitForWindowExposed(ventana, 10000)
assert ventana.viewport.isValid()


def esperar():
    limite = time.monotonic() + 40
    while time.monotonic() < limite:
        aplicacion.processEvents()
        temporizador = getattr(ventana.tools, "_regen_timer", None)
        if (getattr(ventana, "_regen_worker", None) is None
                and not (temporizador is not None and temporizador.isActive())
                and not ventana.tools.caches_warming()):
            QTest.qWait(50)
            assert not errores, errores
            return
        QTest.qWait(20)
    raise AssertionError("No termina la regeneración nativa")


def abrir(ruta):
    ventana.open_path(ruta)
    limite = time.monotonic() + 40
    while time.monotonic() < limite:
        aplicacion.processEvents()
        if ventana.document is not None and ventana.document.path == ruta:
            esperar()
            return
        QTest.qWait(20)
    raise AssertionError("No termina la apertura nativa")


def escribir(texto):
    entrada = ventana.command_line.input
    entrada.setFocus()
    QTest.keyClicks(entrada, texto)
    QTest.keyClick(entrada, Qt.Key_Return)
    esperar()


abrir(ruta_origen)
assert "ARQ-PARTICIONES" not in ventana.document.doc.layers
assert "ARQ-AISLAMIENTOS" not in ventana.document.doc.layers
huella = modulo(complemento.spec, "conversion_plan").fingerprint
antes = huella(ventana.document.doc)
profundidad = ventana.history.depth
escribir("UNIONESARQ")
comprobar_capas(ventana.document.doc)
assert ventana.history.depth == profundidad + 1
capa = ventana.document.doc.layers.get("ARQ-PARTICIONES")
identidad_capa = capa.dxf.handle
assert "ARQ-AISLAMIENTOS" not in ventana.document.doc.layers
despues = huella(ventana.document.doc)
ventana.viewport.view.zoom_extents(-0.5, -0.5, 6.5, 5.5)
ventana.regen_in_memory()
esperar()
assert aplicacion.primaryScreen().grabWindow(ventana.winId()).save(
    str(salida / "01_planta_regenerada.png"))
ventana.viewport.view.zoom_extents(1.5, 1.5, 2.5, 2.5)
ventana.regen_in_memory()
esperar()
assert aplicacion.primaryScreen().grabWindow(ventana.winId()).save(
    str(salida / "02_recubrimiento.png"))
for _ in range(3):
    escribir("U")
    assert huella(ventana.document.doc) == antes
    assert "ARQ-PARTICIONES" not in ventana.document.doc.layers
    escribir("REDO")
    assert huella(ventana.document.doc) == despues
    assert ventana.document.doc.layers.get("ARQ-PARTICIONES").dxf.handle == identidad_capa
    comprobar_capas(ventana.document.doc)
ruta_final = salida / "recubrimiento_verificado.dxf"
ventana.document.save_as(ruta_final)
ventana.document.dirty = False
abrir(ruta_final)
comprobar_capas(ventana.document.doc)
assert ventana.document.doc.layers.get("ARQ-PARTICIONES").dxf.handle == identidad_capa
assert "ARQ-AISLAMIENTOS" not in ventana.document.doc.layers
escribir("-ARQDIAG")
QTest.keyClick(ventana.command_line.input, Qt.Key_Escape)
esperar()
resultado = {
    "version": complemento.spec.version, "perfil": os.environ["ARQ_PERFIL"],
    "ventana_nativa": True, "uniones_por_linea": True,
    "ciclos_deshacer_rehacer": 3, "un_solo_deshacer": True,
    "capa_mismo_handle": identidad_capa, "dxf_reabierto": True,
    "aislamiento_inexistente": True, "errores_qt": errores,
}
(salida / "RESULTADO.json").write_text(json.dumps(resultado, indent=2) + "\n")
print(json.dumps(resultado), flush=True)
ventana.document.dirty = False
ventana.close()
