# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: recorre el aviso y la actualización de vistas en la ventana nativa con un modelo propio.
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
from PySide6.QtWidgets import QApplication, QDialogButtonBox
from views.main_window import MainWindow

from tests.escenarios_r27 import modulo
from tests.test_r32_vistas_estado import crear_vista
from tests.test_vistas_arq import casa

salida = Path(sys.argv[1])
salida.mkdir(parents=True, exist_ok=True)
app = QApplication([])
fallos = []


def error(tipo, valor, traza):
    texto = "".join(traceback.format_exception(tipo, valor, traza))
    fallos.append(texto)
    sys.stderr.write(texto)


sys.excepthook = error
cargado = load_plugin(RAIZ / "arquitectura_ingecad", bundled=False)
assert cargado.available, cargado.reason
sesion = casa(cargado.spec)
crear_vista(sesion)
sesion.document.save_as(salida / "01_modelo_sintetico_inicial.dxf")
ventana = MainWindow()
ventana.plugins.loaded[cargado.spec.id] = cargado
assert ventana.plugins.activate(cargado.spec.id)
ventana.new_document()
documento = Document.load(salida / "01_modelo_sintetico_inicial.dxf")
ventana.document = documento
ventana.tools.attach_document(documento)
ventana.plugins.document_opened(documento)
ventana.show()
QTest.qWaitForWindowExposed(ventana, 5000)
vistas = modulo(cargado.spec, "vistas_arq")
estado = modulo(cargado.spec, "vistas_estado")
intercambio = modulo(cargado.spec, "exchange")
ancla, datos = vistas.vistas(documento.doc)[0]
metadata = modulo(cargado.spec, "architectural").metadata
identificador = datos["id"]


def esperar():
    limite = time.monotonic() + 20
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
    entrada = ventana.command_line.input
    entrada.setFocus()
    QTest.keyClicks(entrada, texto)
    QTest.keyClick(entrada, Qt.Key_Return)
    esperar()


def picar(x, y):
    px, py = ventana.viewport.view.world_to_screen(x, y)
    QTest.mouseClick(ventana.viewport, Qt.LeftButton, pos=QPoint(int(px), int(py)))
    esperar()


def capturar(nombre):
    esperar()
    assert ventana.screen().grabWindow(ventana.winId()).save(str(salida / (nombre + ".png")))


def diagnostico():
    return estado.estado(documento.doc, metadata(ancla))["estado"]


ventana.viewport.view.zoom_extents(-2, -3, 31, 7)
ventana.regen_in_memory()
esperar()
assert diagnostico() == "al día"
capturar("01_vista_al_dia")
escribir("-PROPIEDADESARQ")
picar(3.0, 4.15)
for _ in range(100):
    herramienta = ventana.tools.tool
    if herramienta is None:
        break
    assert app.activeModalWidget() is None
    campos = getattr(herramienta, "_campos_texto", None)
    assert campos is not None, "No se ha designado el muro"
    campo = campos[herramienta._indice_texto]
    escribir("4" if campo.clave == "height" else "")
else:
    raise AssertionError("No termina la ficha de muro por texto")
assert diagnostico() == "obsoleta"
escribir("ARQVALIDAR")
capturar("02_aviso_obsoleta")
log = ventana.command_line.history.toPlainText()
assert "1 vistas obsoletas (Actualizar)" in log


def comprobar_ficha():
    ficha = app.activeModalWidget()
    assert ficha is not None and hasattr(ficha, "_arq")
    assert ficha._arq["estado"].text() == "obsoleta"
    assert ficha._arq["estado"].isReadOnly()
    assert ficha.screen().grabWindow(ficha.winId()).save(str(salida / "03_ficha_obsoleta.png"))
    boton = ficha.findChild(QDialogButtonBox).button(QDialogButtonBox.Cancel)
    QTest.mouseClick(boton, Qt.LeftButton)


escribir("PROPIEDADESARQ")
QTimer.singleShot(250, comprobar_ficha)
picar(24.0, 3.3)
modelo = intercambio.build(documento.doc)
profundidad = ventana.history.depth
huella_anterior = metadata(ancla)["input_fingerprint"]
escribir("-SECCIONARQ")
escribir("Obsoletas")
assert ventana.history.depth == profundidad + 1
assert metadata(ancla)["id"] == identificador
assert metadata(ancla)["input_fingerprint"] != huella_anterior
assert diagnostico() == "al día"
assert intercambio.build(documento.doc) == modelo
capturar("04_vista_actualizada")
escribir("U")
assert diagnostico() == "obsoleta"
capturar("05_deshacer_vista")
escribir("REDO")
assert diagnostico() == "al día"
escribir("ARQVALIDAR")
capturar("06_rehacer_al_dia")
documento.save_as(salida / "02_modelo_sintetico_actualizado.dxf")
(salida / "modelo_sintetico.arqbim").write_text(json.dumps(modelo, ensure_ascii=False, indent=2))
(salida / "ORDENES.txt").write_text(ventana.command_line.history.toPlainText())
(salida / "RESULTADO.json").write_text(
    json.dumps(
        {
            "plataforma": app.platformName(),
            "perfil": os.environ.get("ARQ_PERFIL"),
            "estado_inicial": "al día",
            "estado_tras_editar_muro": "obsoleta",
            "aviso_ARQVALIDAR": True,
            "ficha_real_obsoleta": True,
            "actualizar_solo_obsoletas": True,
            "identidad_conservada": True,
            "un_solo_deshacer": True,
            "rehacer_al_dia": True,
            "contrato_invariable_al_actualizar": True,
            "capturas": 6,
            "excepciones": fallos,
        },
        ensure_ascii=False,
        indent=2,
    )
    + "\n"
)
assert not fallos, fallos
print("Recorrido R32 correcto, sin excepciones")
documento.dirty = False
ventana.close()
