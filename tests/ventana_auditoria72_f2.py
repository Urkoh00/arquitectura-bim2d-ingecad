# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: recorre la ficha de puertas y ventanas en IngeCAD con límites elegidos y errores corregibles.
import faulthandler
import json
import os
import sys
import time
import traceback
from pathlib import Path

faulthandler.dump_traceback_later(180, exit=True)
raiz = Path(__file__).resolve().parents[1]
salida = Path(sys.argv[1]).resolve()
salida.mkdir(parents=True, exist_ok=True)
sys.path[:0] = [os.environ["INGECAD_SRC"], str(raiz)]
from core.plugins import PluginContext, load_plugin
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialogButtonBox
from views.main_window import MainWindow

from tests.escenarios_r27 import modulo
from tests.test_wall_tools import Session

app = QApplication([])
fallos = []


def registrar(tipo, error, traza):
    fallos.append("".join(traceback.format_exception(tipo, error, traza)))
    sys.stderr.write(fallos[-1])


sys.excepthook = registrar
cargado = load_plugin(raiz / "arquitectura_ingecad", bundled=False)
assert cargado.available, cargado.reason
sesion = Session(cargado.spec)
arq = modulo(cargado.spec, "architectural_v10")
for indice, tipo in enumerate(("door", "window")):
    pared = arq.create_wall(
        (0, 3 * indice), (5, 3 * indice), 0.15 if indice == 0 else 0.30, 3
    )
    sesion.history.execute(pared)
    sesion.history.execute(
        arq.create_opening(
            pared.entity,
            1,
            kind=tipo,
            width=0.9,
            height=2.1 if tipo == "door" else 1.2,
            sill=0 if tipo == "door" else 0.9,
            tapajuntas_ancho=0.07,
        )
    )
sesion.document.save_as(salida / "carpinterias.dxf")
ventana = MainWindow()
ventana.plugins.loaded[cargado.spec.id] = cargado
assert ventana.plugins.activate(cargado.spec.id)
ventana.new_document()
ventana.resize(1800, 1100)
ventana.show()
assert QTest.qWaitForWindowExposed(ventana, 10000)
ventana.open_path(salida / "carpinterias.dxf")
limite = time.monotonic() + 40
while time.monotonic() < limite:
    app.processEvents()
    if (
        ventana.document is not None
        and ventana.document.path == salida / "carpinterias.dxf"
    ):
        break
    QTest.qWait(20)
else:
    raise AssertionError("No termina la apertura nativa")
QTest.qWait(900)
ctx = PluginContext(host=ventana, echo=ventana.command_line.echo)
meta = modulo(cargado.spec, "architectural").metadata
formas = modulo(cargado.spec, "bim_dialogs")
registros = [
    meta(e)
    for e in ventana.document.doc.modelspace()
    if (meta(e) or {}).get("kind") == "opening"
]
for registro in registros:
    puerta = registro["type"] == "door"
    dialogo, leer = formas.carpentry_form(
        ctx, {**registro, "_wall_thickness": 0.15 if puerta else 0.30}
    )
    dialogo.show()
    assert QTest.qWaitForWindowExposed(dialogo, 5000)
    QTest.qWait(300)
    controles = dialogo._arq
    assert not controles["preview"].error
    assert not controles["problems"](leer())
    nombre = "01_puerta_dos_caras.png" if puerta else "02_ventana_enrasada.png"
    assert dialogo.grab().save(str(salida / nombre))
    if not puerta:
        controles["face"].setCurrentIndex(controles["face"].findData("distancia"))
        controles["setback"].setValue(0.03)
        QTest.qWait(250)
        boton = dialogo.findChild(QDialogButtonBox).button(QDialogButtonBox.Ok)
        assert not boton.isEnabled()
        assert "enrasado" in controles["status"].text().lower()
        assert dialogo.grab().save(str(salida / "03_retranqueo_rechazado.png"))
        controles["setback"].setValue(0)
        controles["tapajuntas_umbral"].setValue(0.35)
        QTest.qWait(250)
        assert boton.isEnabled()
        assert "interior, exterior" in controles["status"].text()
        assert not controles["preview"].error
        assert dialogo.grab().save(str(salida / "04_limite_proyectista.png"))
    dialogo.hide()
assert ventana.viewport.isValid()
# La exportación de comprobación usa el mismo DXF sintético y el perfil no lo transforma.
modulo(cargado.spec, "exchange").write(
    ventana.document.doc, salida / "carpinterias.arqbim"
)
assert not fallos
(salida / "RESULTADO.json").write_text(
    json.dumps(
        {
            "ventana_nativa": True,
            "perfil": os.environ.get("ARQ_PERFIL"),
            "OpenGL_valido": True,
            "puerta_dos_caras": True,
            "ventana_enrasada": True,
            "retranqueo_rechazado_y_corregido": True,
            "limite_elegido_035": True,
            "sin_excepciones_qt": not fallos,
        },
        indent=2,
        ensure_ascii=False,
    )
    + "\n"
)
ventana.hide()
app.processEvents()
faulthandler.cancel_dump_traceback_later()
