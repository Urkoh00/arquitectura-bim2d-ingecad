# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: comprueba ficha, variante de texto e historial en una ventana 2D real.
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
from PySide6.QtCore import Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialogButtonBox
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
cad = modulo(cargado.spec, "cubiertas_cad")
metadata = modulo(cargado.spec, "architectural").metadata
intercambio = modulo(cargado.spec, "exchange")
ventana = MainWindow()
ventana.plugins.loaded[cargado.spec.id] = cargado
assert ventana.plugins.activate(cargado.spec.id)
ventana.new_document()
ventana.resize(1900, 1150)
ventana.show()
assert QTest.qWaitForWindowExposed(ventana, 10000)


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
    documento = Document.load(carpeta / "modelo_sintetico.dxf")
    ventana.document = documento
    ventana.tools.attach_document(documento)
    ventana.plugins.document_opened(documento)
    techo = next(
        e
        for e in documento.doc.modelspace()
        if (metadata(e) or {}).get("kind") == "roof"
    )
    modelo = cad.leer(techo)
    puntos = modelo["solution"]["outer"]
    ventana.viewport.view.zoom_extents(
        min(p[0] for p in puntos) - 1, -1, 22, max(p[1] for p in puntos) + 1
    )
    ventana.regen_in_memory()
    esperar()
    captura(carpeta.name + "_2d")
    if carpeta.name.startswith("01"):
        ventana.tools.select_entities([techo])
        antes = intercambio.build(documento.doc)
        profundidad = ventana.history.depth

        def cambiar_ficha():
            ficha = app.activeModalWidget()
            assert ficha is not None and hasattr(ficha, "_arq")
            campos = ficha._arq
            assert "par.width" not in campos and "par.material" not in campos
            assert (
                ficha.screen()
                .grabWindow(ficha.winId())
                .save(str(salida / "ficha_planos.png"))
            )
            campos["spacing_s"].setText("0.8")
            boton = ficha.findChild(QDialogButtonBox).button(QDialogButtonBox.Ok)
            assert boton.isEnabled()
            QTest.mouseClick(boton, Qt.LeftButton)

        QTimer.singleShot(250, cambiar_ficha)
        escribir("ESTRUCTURACUBIERTA")
        despues = intercambio.build(documento.doc)
        assert despues != antes and ventana.history.depth == profundidad + 1
        escribir("U")
        assert intercambio.build(documento.doc) == antes
        escribir("REDO")
        assert intercambio.build(documento.doc) == despues
        captura("01_separacion_cambiada")
        ventana.tools.select_entities([techo])
        escribir("-ESTRUCTURACUBIERTA")
        for _ in range(100):
            herramienta = ventana.tools.tool
            if herramienta is None:
                break
            assert app.activeModalWidget() is None
            assert getattr(herramienta, "_campos_texto", None) is not None
            escribir("")
        else:
            raise AssertionError("No termina la variante de texto")
        assert intercambio.build(documento.doc) == despues
        captura("01_variante_texto")
    resultados.append(
        {"caso": carpeta.name, "piezas": len(modelo["structure"]["identities"])}
    )
    documento.dirty = False
assert not fallos
(salida / "RESULTADO.json").write_text(
    json.dumps(
        {
            "plataforma": app.platformName(),
            "perfil": os.environ["ARQ_PERFIL"],
            "recorridos": resultados,
            "ficha_planos": True,
            "guion_sin_dialogos": True,
            "un_solo_deshacer": True,
            "contrato_identico_al_rehacer": True,
            "excepciones": fallos,
        },
        ensure_ascii=False,
        indent=2,
    )
    + "\n"
)
(salida / "ORDENES.txt").write_text(ventana.command_line.history.toPlainText())
ventana.document.dirty = False
ventana.close()
print("Recorrido nativo 2D correcto")
