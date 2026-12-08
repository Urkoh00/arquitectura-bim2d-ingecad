# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: ejercita brochales y asignación SHS/RHS en la ventana nativa con un Deshacer.
# Las rutas se preparan antes de importar la ventana del anfitrión.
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
from tests.test_r34b_reservas import crear_patio

salida = Path(sys.argv[1])
salida.mkdir(parents=True, exist_ok=True)
app = QApplication([])
fallos = []


def registrar_error(tipo, error, traza):
    texto = "".join(traceback.format_exception(tipo, error, traza))
    fallos.append(texto)
    sys.stderr.write(texto)
    if app.activeModalWidget() is not None:
        app.activeModalWidget().reject()


sys.excepthook = registrar_error
cargado = load_plugin(RAIZ / "arquitectura_ingecad", bundled=False)
assert cargado.available, cargado.reason
plugin = cargado.spec
cad = modulo(plugin, "cubiertas_cad")
motor = modulo(plugin, "estructura_modelo")
estructura = modulo(plugin, "cubiertas_estructura")
intercambio = modulo(plugin, "exchange")
sesion, techo = crear_patio(plugin, False)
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
            temporizador and temporizador.isActive()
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


def captura(nombre):
    esperar()
    assert ventana.screen().grabWindow(ventana.winId()).save(str(salida / nombre))


def ficha(nombre, accion="verificar", configurar=False):
    cuadro = app.activeModalWidget()
    assert cuadro is not None and hasattr(cuadro, "_arq")
    controles = cuadro._arq
    controles["action"].setCurrentIndex(controles["action"].findData(accion))
    if configurar:
        for papel, familia in (("par", "SHS"), ("brochal", "RHS")):
            control = controles["family." + papel]
            control.setCurrentIndex(control.findData(familia))
            control = controles["section." + papel]
            control.setCurrentIndex(control.findData("medida:S275"))
            controles["rho." + papel].setText("7850")
            controles["rho." + papel].editingFinished.emit()
    app.processEvents()
    assert cuadro.screen().grabWindow(cuadro.winId()).save(str(salida / nombre))
    boton = cuadro.findChild(QDialogButtonBox).button(QDialogButtonBox.Ok)
    assert boton.isEnabled()
    QTest.mouseClick(boton, Qt.LeftButton)


inicial = cad.leer(techo)
sin_datos = [f for f in motor.verificar(inicial)["por_barra"] if "hueco" in f["motivo"]]
assert len(sin_datos) == 24
ventana.viewport.view.zoom_extents(-1, -1, 12, 12)
ventana.regen_in_memory()
captura("01_patio_sin_brochales.png")
profundidad = ventana.history.depth
ventana.tools.select_entities([techo])
escribir("-ESTRUCTURACUBIERTA")
for _ in range(100):
    herramienta = ventana.tools.tool
    if herramienta is None:
        break
    assert app.activeModalWidget() is None
    campo = herramienta._campos_texto[herramienta._indice_texto].clave
    escribir("Si" if campo == "brochales" else "")
else:
    raise AssertionError("No termina la variante de subestructura")
con_brochales = cad.leer(techo)
brochales = [p for p in estructura.generar(con_brochales) if p["role"] == "brochal"]
assert len(brochales) == 4 and ventana.history.depth == profundidad + 1
assert all(
    f["estado"] != "SIN DATOS"
    for f in motor.verificar(con_brochales)["por_barra"]
    if f["papel"] == "par"
)
contrato_brochales = intercambio.build(ventana.document.doc)
escribir("U")
assert cad.leer(techo) == inicial
escribir("REDO")
assert cad.leer(techo) == con_brochales
assert intercambio.build(ventana.document.doc) == contrato_brochales
captura("02_brochales_patio_2d.png")
ventana.tools.select_entities([techo])
QTimer.singleShot(300, lambda: ficha("03_pares_con_apoyo_declarado.png"))
escribir("ESTRUCTURAVERIFICAR")
ventana.tools.select_entities([techo])
QTimer.singleShot(300, lambda: ficha("04_familias_admisibles.png", "configurar", True))
escribir("ESTRUCTURAVERIFICAR")
configurada = cad.leer(techo)
assert configurada["structure"]["verification"]["families"]["par"] == "SHS"
assert configurada["structure"]["verification"]["families"]["brochal"] == "RHS"
ventana.tools.select_entities([techo])
QTimer.singleShot(300, lambda: ficha("05_propuesta_SHS_RHS.png", "proponer"))
escribir("ESTRUCTURAVERIFICAR")
assert cad.leer(techo) == configurada
profundidad = ventana.history.depth
ventana.tools.select_entities([techo])
QTimer.singleShot(300, lambda: ficha("06_aceptar_asignacion.png", "aplicar"))
escribir("ESTRUCTURAVERIFICAR")
asignada = cad.leer(techo)
assert asignada["structure"]["profiles"]["par"]["catalogue_code"].startswith("SHS")
assert asignada["structure"]["profiles"]["brochal"]["catalogue_code"].startswith("RHS")
assert ventana.history.depth == profundidad + 1
contrato = intercambio.build(ventana.document.doc)
escribir("U")
assert cad.leer(techo) == configurada
escribir("REDO")
assert cad.leer(techo) == asignada
assert intercambio.build(ventana.document.doc) == contrato
ventana.tools.select_entities([techo])
QTimer.singleShot(300, lambda: ficha("07_verificacion_tubos_asignados.png"))
escribir("ESTRUCTURAVERIFICAR")
carpeta = salida / "modelo_patio"
carpeta.mkdir(exist_ok=True)
ventana.document.doc.saveas(carpeta / "modelo_sintetico.dxf")
for nombre, datos in (
    ("modelo_sintetico.arqbim", contrato),
    ("fuente.json", asignada),
    ("verificacion.json", motor.verificar(asignada)),
):
    (carpeta / nombre).write_text(
        json.dumps(datos, ensure_ascii=False, indent=2) + "\n"
    )
ruta = carpeta / "subestructura.csv"
ventana.tools.select_entities([techo])
escribir("-ESTRUCTURAVERIFICAR")
for _ in range(100):
    herramienta = ventana.tools.tool
    if herramienta is None:
        break
    assert app.activeModalWidget() is None
    campo = herramienta._campos_texto[herramienta._indice_texto].clave
    escribir("CSV" if campo == "action" else str(ruta) if campo == "path" else "")
assert ruta.is_file()
(salida / "RESULTADO.json").write_text(
    json.dumps(
        {
            "plataforma": app.platformName(),
            "perfil": os.environ["ARQ_PERFIL"],
            "brochales": 4,
            "pares_antes_sin_datos": 24,
            "pares_despues_sin_datos": 0,
            "par_asignado": asignada["structure"]["profiles"]["par"]["catalogue_code"],
            "brochal_asignado": asignada["structure"]["profiles"]["brochal"][
                "catalogue_code"
            ],
            "propuesta_sin_mutacion": True,
            "un_deshacer_brochales": True,
            "un_deshacer_asignacion": True,
            "contrato_identico_rehacer": True,
            "guion_sin_dialogos": True,
            "csv_ruta_escrita": True,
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
print("Recorrido nativo 2D R34b correcto")
