# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: recorre las cubiertas sintéticas en la ventana nativa 2D y verifica ficha, texto e historial.
import faulthandler
import json
import os
import sys
import time
import traceback
from pathlib import Path

faulthandler.dump_traceback_later(180, exit=True)
RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [os.environ["INGECAD_SRC"], str(RAIZ)]
from core.document import Document
from core.plugins import load_plugin
from PySide6.QtCore import QPoint, Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialogButtonBox, QScrollArea
from views.main_window import MainWindow

from tests.escenarios_r27 import modulo

salida = Path(sys.argv[1])
modelos = Path(sys.argv[2])
salida.mkdir(parents=True, exist_ok=True)
app = QApplication([])
fallos = []


def registrar_error(tipo, error, traza):
    texto = "".join(traceback.format_exception(tipo, error, traza))
    fallos.append(texto)
    sys.stderr.write(texto)


sys.excepthook = registrar_error
cargado = load_plugin(RAIZ / "arquitectura_ingecad", bundled=False)
assert cargado.available, cargado.reason
metadata = modulo(cargado.spec, "architectural").metadata
CAD = modulo(cargado.spec, "cubiertas_cad")
C = modulo(cargado.spec, "cubiertas")
intercambio = modulo(cargado.spec, "exchange")
ventana = MainWindow()
ventana.plugins.loaded[cargado.spec.id] = cargado
assert ventana.plugins.activate(cargado.spec.id)
ventana.new_document()
ventana.show()
QTest.qWaitForWindowExposed(ventana, 5000)


def esperar():
    limite = time.monotonic() + 20
    while time.monotonic() < limite:
        app.processEvents()
        temporizador = getattr(ventana.tools, "_regen_timer", None)
        pendiente = temporizador is not None and temporizador.isActive()
        if getattr(ventana, "_regen_worker", None) is None and not pendiente:
            QTest.qWait(40)
            if not ventana.tools.caches_warming():
                assert not fallos, fallos
                return
        QTest.qWait(15)
    raise AssertionError("No termina la regeneración 2D")


def escribir(texto):
    linea = ventana.command_line.input
    linea.setFocus()
    QTest.keyClicks(linea, texto)
    QTest.keyClick(linea, Qt.Key_Return)
    esperar()


def captura(nombre):
    esperar()
    imagen = ventana.screen().grabWindow(ventana.winId())
    assert not imagen.isNull() and imagen.save(str(salida / (nombre + ".png")))


resultados = []
for carpeta in sorted(modelos.iterdir()):
    if not carpeta.is_dir():
        continue
    if carpeta.name.startswith("09_"):
        continue
    documento = Document.load(carpeta / "modelo_sintetico.dxf")
    ventana.document = documento
    ventana.tools.attach_document(documento)
    ventana.plugins.document_opened(documento)
    cubierta = next(
        e for e in documento.doc.modelspace() if (metadata(e) or {}).get("kind") == "roof"
    )
    modelo = CAD.leer(cubierta)
    puntos = modelo["solution"]["outer"]
    ventana.viewport.view.zoom_extents(
        min(p[0] for p in puntos) - 1,
        min(p[1] for p in puntos) - 1,
        max(p[0] for p in puntos) + 1,
        max(p[1] for p in puntos) + 1,
    )
    ventana.regen_in_memory()
    esperar()
    captura(carpeta.name + "_planta")
    resultados.append(
        {
            "caso": carpeta.name,
            "modo": modelo["mode"],
            "medicion": C.medir(modelo),
            "captura": carpeta.name + "_planta.png",
        }
    )
    if not carpeta.name.startswith("07_"):
        documento.dirty = False
        continue
    antes = intercambio.build(documento.doc)
    ids = {f["id"] for f in modelo["solution"]["facets"]}
    px, py = ventana.viewport.view.world_to_screen(3, 4)
    ventana.viewport.setFocus()
    QTest.mouseClick(ventana.viewport, Qt.LeftButton, pos=QPoint(int(px), int(py)))
    esperar()
    assert cubierta in ventana.tools.selected_entities()
    profundidad = ventana.history.depth

    def cambiar_pendiente(modelo=modelo):
        ficha = app.activeModalWidget()
        assert ficha is not None and hasattr(ficha, "_arq_cubierta")
        controles = ficha._arq_cubierta["campos"]
        assert "material" not in controles and "name" not in controles
        assert "level_id" in controles
        assert ficha.screen().grabWindow(ficha.winId()).save(str(salida / "07_ficha_planos.png"))
        for lado in modelo["edges"]:
            if lado["role"] == "eave":
                control = controles[lado["id"] + ".slope"]
                ficha.findChild(QScrollArea).ensureWidgetVisible(control)
                control.setFocus()
                QTest.keyClick(control, Qt.Key_A, Qt.ControlModifier)
                QTest.keyClicks(control, "1")
                QTest.keyClick(control, Qt.Key_Tab)
        boton = ficha.findChild(QDialogButtonBox).button(QDialogButtonBox.Ok)
        assert boton.isEnabled(), ficha._arq_cubierta["aviso"].text()
        QTest.mouseClick(boton, Qt.LeftButton)

    QTimer.singleShot(200, cambiar_pendiente)
    escribir("CUBIERTAARQ")
    assert ventana.history.depth == profundidad + 1
    cambiado = intercambio.build(documento.doc)
    assert {f["id"] for f in CAD.leer(cubierta)["solution"]["facets"]} == ids
    assert (
        max(e["quantities"]["Height"] for e in cambiado["elements"] if e["ifc_class"] == "IfcWall")
        == 5.8
    )
    captura("07_pendiente_cambiada")
    escribir("U")
    assert intercambio.build(documento.doc) == antes
    escribir("REDO")
    assert intercambio.build(documento.doc) == cambiado
    ventana.tools.select_entities([cubierta])
    escribir("-CUBIERTAARQ")
    for _ in range(100):
        herramienta = ventana.tools.tool
        if herramienta is None:
            break
        assert app.activeModalWidget() is None
        assert getattr(herramienta, "_campos_texto", None) is not None
        escribir("")
    else:
        raise AssertionError("No termina -CUBIERTAARQ")
    assert intercambio.build(documento.doc) == cambiado
    captura("07_variante_texto")
    variante = modelos / "09_pinon_pendiente_cambiada"
    variante.mkdir(exist_ok=True)
    (variante / "modelo_sintetico.arqbim").write_text(
        json.dumps(cambiado, ensure_ascii=False, indent=2) + "\n"
    )
    documento.save_as(variante / "modelo_sintetico.dxf")
    (variante / "fuente_resuelta.json").write_text(
        json.dumps(CAD.leer(cubierta), ensure_ascii=False, indent=2) + "\n"
    )
    (salida / "ORDENES.txt").write_text(ventana.command_line.history.toPlainText())
    resultados.append(
        {
            "caso": "07_recorrido",
            "ficha_planos": True,
            "sin_dialogos_en_guion": True,
            "cambio_cubierta_y_muros_un_solo_deshacer": True,
            "ids_panos_conservados": True,
        }
    )
    documento.dirty = False
assert not fallos
(salida / "RESULTADO.json").write_text(
    json.dumps(
        {
            "plataforma": app.platformName(),
            "perfil": os.environ["ARQ_PERFIL"],
            "recorridos": resultados,
            "excepciones": fallos,
        },
        ensure_ascii=False,
        indent=2,
    )
    + "\n"
)
ventana.document.dirty = False
ventana.close()
print("Recorrido 2D correcto, sin excepciones")
