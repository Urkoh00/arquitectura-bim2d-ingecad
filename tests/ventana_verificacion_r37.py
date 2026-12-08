# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: verifica, propone y asigna en la ventana nativa con historial y CSV por texto.
# Las rutas del anfitrión se preparan antes de importar su ventana.
# ruff: noqa: E402
import faulthandler
import json
import os
import sys
import time
import traceback
from pathlib import Path

faulthandler.dump_traceback_later(240, exit=True)
RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [os.environ["INGECAD_SRC"], str(RAIZ)]

from core.plugins import load_plugin
from PySide6.QtCore import Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialogButtonBox
from views.main_window import MainWindow

from tests.escenarios_r27 import modulo
from tests.test_r37_ordenes import preparado

salida = Path(sys.argv[1])
salida.mkdir(parents=True, exist_ok=True)
app = QApplication([])
fallos = []


def registrar_error(tipo, error, traza):
    texto = "".join(traceback.format_exception(tipo, error, traza))
    fallos.append(texto)
    sys.stderr.write(texto)
    modal = app.activeModalWidget()
    if modal is not None:
        modal.reject()


sys.excepthook = registrar_error
cargado = load_plugin(RAIZ / "arquitectura_ingecad", bundled=False)
assert cargado.available, cargado.reason
plugin = cargado.spec
cad = modulo(plugin, "cubiertas_cad")
motor = modulo(plugin, "estructura_modelo")
intercambio = modulo(plugin, "exchange")
sesion, techo = preparado(plugin)
ventana = MainWindow()
ventana.plugins.loaded[plugin.id] = cargado
assert ventana.plugins.activate(plugin.id)
ventana.new_document()
ventana.document = sesion.document
ventana.tools.attach_document(sesion.document)
ventana.plugins.document_opened(sesion.document)
ventana.resize(1900, 1150)
ventana.show()
assert QTest.qWaitForWindowExposed(ventana, 10000)


def esperar():
    limite = time.monotonic() + 30
    while time.monotonic() < limite:
        app.processEvents()
        temporizador = getattr(ventana.tools, "_regen_timer", None)
        if getattr(ventana, "_regen_worker", None) is None and not (
            temporizador is not None and temporizador.isActive()
        ):
            QTest.qWait(40)
            if not ventana.tools.caches_warming():
                assert not fallos, fallos
                return
        QTest.qWait(15)
    raise AssertionError("No termina la regeneración")


def escribir(texto):
    linea = ventana.command_line.input
    linea.setFocus()
    QTest.keyClicks(linea, texto)
    QTest.keyClick(linea, Qt.Key_Return)
    esperar()


def capturar_modal(nombre, accion="verificar"):
    ficha = app.activeModalWidget()
    assert ficha is not None and hasattr(ficha, "_arq_tabla")
    control = ficha._arq["action"]
    control.setCurrentIndex(control.findData(accion))
    app.processEvents()
    assert ficha.screen().grabWindow(ficha.winId()).save(str(salida / nombre))
    boton = ficha.findChild(QDialogButtonBox).button(QDialogButtonBox.Ok)
    assert boton.isEnabled()
    QTest.mouseClick(boton, Qt.LeftButton)


ventana.viewport.view.zoom_extents(-1, -1, 12, 8)
ventana.regen_in_memory()
esperar()
inicial = cad.leer(techo)
contrato_inicial = intercambio.build(ventana.document.doc)
profundidad = ventana.history.depth
ventana.tools.select_entities([techo])
QTimer.singleShot(300, lambda: capturar_modal("01_no_cumple.png"))
escribir("ESTRUCTURAVERIFICAR")
assert cad.leer(techo) == inicial and ventana.history.depth == profundidad
assert any(g["estado"] == "NO CUMPLE" for g in motor.verificar(inicial)["grupos"])
ventana.tools.select_entities([techo])
QTimer.singleShot(
    300, lambda: capturar_modal("02_propuesta_antes_de_aplicar.png", "aplicar")
)
escribir("ESTRUCTURAVERIFICAR")
aplicado = cad.leer(techo)
contrato_aplicado = intercambio.build(ventana.document.doc)
assert ventana.history.depth == profundidad + 1
assert {p["id"] for p in inicial["structure"]["identities"]} == {
    p["id"] for p in aplicado["structure"]["identities"]
}
assert all(
    g["estado"] == "OK"
    for g in motor.verificar(aplicado)["grupos"]
    if g["papel"] in ("par", "lima")
)
escribir("U")
assert cad.leer(techo) == inicial
assert intercambio.build(ventana.document.doc) == contrato_inicial
escribir("REDO")
assert cad.leer(techo) == aplicado
assert intercambio.build(ventana.document.doc) == contrato_aplicado
ventana.tools.select_entities([techo])
QTimer.singleShot(300, lambda: capturar_modal("03_cumple_tras_asignar.png"))
escribir("ESTRUCTURAVERIFICAR")

ruta = salida / "subestructura.csv"
ventana.tools.select_entities([techo])
escribir("-ESTRUCTURAVERIFICAR")
for _ in range(100):
    herramienta = ventana.tools.tool
    if herramienta is None:
        break
    assert app.activeModalWidget() is None
    campo = herramienta._campos_texto[herramienta._indice_texto].clave
    escribir("CSV" if campo == "action" else str(ruta) if campo == "path" else "")
else:
    raise AssertionError("No termina la variante con guion")
assert ruta.is_file()
assert cad.leer(techo) == aplicado and ventana.history.depth == profundidad + 1

ventana.tools.select_entities([techo])
escribir("-ESTRUCTURACUBIERTA")
for _ in range(100):
    herramienta = ventana.tools.tool
    if herramienta is None or getattr(herramienta, "pendiente_cuadro", False):
        break
    campo = herramienta._campos_texto[herramienta._indice_texto].clave
    escribir(
        "Cuadro en planta"
        if campo == "action"
        else "Si"
        if campo == "table_include_bim"
        else ""
    )
escribir("10,7")
ventana.viewport.view.zoom_extents(-1, -1, 29, 9)
ventana.regen_in_memory()
esperar()
assert (
    ventana.screen()
    .grabWindow(ventana.winId())
    .save(str(salida / "04_cuadro_en_planta.png"))
)
ventana.document.doc.saveas(salida / "modelo_sintetico.dxf")
for nombre, datos in (
    ("modelo_sintetico.arqbim", intercambio.build(ventana.document.doc)),
    ("antes.json", inicial),
    ("despues.json", cad.leer(techo)),
    ("verificacion.json", motor.verificar(cad.leer(techo))),
):
    (salida / nombre).write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n")
(salida / "RESULTADO.json").write_text(
    json.dumps(
        {
            "plataforma": app.platformName(),
            "perfil": os.environ["ARQ_PERFIL"],
            "comando_real": True,
            "propuesta_antes_de_aplicar": True,
            "guion_sin_dialogos": True,
            "csv_ruta_escrita": True,
            "un_solo_deshacer": True,
            "contrato_identico_al_rehacer": True,
            "identidades_conservadas": True,
            "excepciones": fallos,
        },
        ensure_ascii=False,
        indent=2,
    )
    + "\n"
)
(salida / "ORDENES.txt").write_text(ventana.command_line.history.toPlainText())
assert not fallos
ventana.document.dirty = False
ventana.close()
print("Recorrido nativo R37 correcto")
