# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: recorre amueblado, baño, parámetros, regeneración y vistas desde la ventana nativa.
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
from core.plugins import load_plugin
from PySide6.QtCore import Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialogButtonBox
from views.main_window import MainWindow

from tests.escenarios_r27 import modulo
from tests.test_auditoria72_f3_plantas import espacio, puerta, sesion_niveles

app = QApplication([])
fallos = []


def registrar(tipo, error, traza):
    fallos.append("".join(traceback.format_exception(tipo, error, traza)))
    sys.stderr.write(fallos[-1])


sys.excepthook = registrar
cargado = load_plugin(raiz / "arquitectura_ingecad", bundled=False)
assert cargado.available, cargado.reason
ventana = MainWindow()
ventana.plugins.loaded[cargado.spec.id] = cargado
assert ventana.plugins.activate(cargado.spec.id)
ventana.new_document()
ventana.resize(1800, 1100)
ventana.show()
assert QTest.qWaitForWindowExposed(ventana, 10000)
assert ventana.viewport.isValid()
meta = modulo(cargado.spec, "architectural").metadata
huella = modulo(cargado.spec, "conversion_plan").fingerprint
resultados = []


def esperar():
    limite = time.monotonic() + 30
    while time.monotonic() < limite:
        app.processEvents()
        temporizador = getattr(ventana.tools, "_regen_timer", None)
        if (
            getattr(ventana, "_regen_worker", None) is None
            and not (temporizador is not None and temporizador.isActive())
            and not ventana.tools.caches_warming()
        ):
            QTest.qWait(50)
            assert not fallos, fallos
            return
        QTest.qWait(20)
    raise AssertionError("No termina la regeneración nativa")


def escribir(texto):
    linea = ventana.command_line.input
    linea.setFocus()
    QTest.keyClicks(linea, texto)
    QTest.keyClick(linea, Qt.Key_Return)
    esperar()


for indice, (uso, cota, lado) in enumerate(
    (("Cocina", 3, 5), ("Aseo accesible", 6, 4.3)), 1
):
    sesion, nivel, _ = sesion_niveles(cota)
    espacio(sesion, nivel, uso, desfase=0.2, lado=lado)
    puerta(sesion, nivel)
    ruta = salida / f"{indice:02d}_origen.dxf"
    sesion.document.save_as(ruta)
    ventana.document.dirty = False
    ventana.open_path(ruta)
    limite = time.monotonic() + 40
    while time.monotonic() < limite:
        app.processEvents()
        if ventana.document is not None and ventana.document.path == ruta:
            break
        QTest.qWait(20)
    else:
        raise AssertionError("No termina la apertura nativa")
    QTest.qWait(500)
    esperar()
    anterior = huella(ventana.document.doc)
    profundidad = ventana.history.depth
    atendida = []

    def elegir(atendida=atendida):
        dialogo = app.activeModalWidget()
        assert dialogo is not None and hasattr(dialogo, "_arq")
        dialogo._arq["auto_recinto"].setChecked(True)
        atendida.append(True)
        dialogo.findChild(QDialogButtonBox).button(QDialogButtonBox.Ok).click()

    QTimer.singleShot(200, elegir)
    escribir("BLOQUE")
    assert atendida and not fallos
    escribir("1.5,1.5")
    piezas = [
        meta(e)
        for e in ventana.document.doc.modelspace()
        if (meta(e) or {}).get("kind") == "furniture"
    ]
    assert piezas and all(p["level_id"] == nivel["id"] for p in piezas)
    assert all(p["base"] >= cota + 0.2 for p in piezas)
    assert ventana.history.depth == profundidad + 1
    ids = {p["id"] for p in piezas}
    QTest.keyClick(ventana.command_line.input, Qt.Key_Escape)
    esperar()
    ventana.history.undo()
    esperar()
    assert huella(ventana.document.doc) == anterior
    ventana.history.redo()
    esperar()
    assert {
        meta(e)["id"]
        for e in ventana.document.doc.modelspace()
        if (meta(e) or {}).get("kind") == "furniture"
    } == ids
    ventana.viewport.view.zoom_extents(-0.3, -0.3, lado + 0.3, lado + 0.3)
    ventana.regen_in_memory()
    esperar()
    assert ventana.grab().save(str(salida / f"{indice:02d}_amueblado.png"))
    ventana.document.save_as(salida / f"{indice:02d}_amueblado.dxf")
    modulo(cargado.spec, "exchange").write(
        ventana.document.doc, salida / f"{indice:02d}_amueblado.arqbim"
    )
    assert not ventana.document.doc.audit().has_errors
    resultados.append(
        {
            "uso": uso,
            "cota_planta": cota,
            "desfase_suelo": 0.2,
            "piezas": len(piezas),
            "planta_correcta": True,
            "un_deshacer": True,
            "rehacer_conserva_ids": True,
            "DXF_sin_errores": True,
        }
    )

# Configuración: se acepta la ficha real; la lectura valida su copia antes de guardar.
parametros = modulo(cargado.spec, "parameters_arq")
antes_parametros = parametros.load_defaults(ventana.document)


def aceptar_parametros():
    dialogo = app.activeModalWidget()
    assert dialogo is not None and hasattr(dialogo, "_arq")
    dialogo._arq[("wall", "height")].setValue(3.4)
    assert dialogo.grab().save(str(salida / "03_parametros.png"))
    dialogo.findChild(QDialogButtonBox).button(QDialogButtonBox.Ok).click()


QTimer.singleShot(200, aceptar_parametros)
escribir("PARAMETROSARQ")
assert parametros.load_defaults(ventana.document)["wall"]["height"] == 3.4
ventana.history.undo()
esperar()
assert parametros.load_defaults(ventana.document) == antes_parametros
ventana.history.redo()
esperar()
# Las vistas se crean con su herramienta real y vuelven a calcularse en un solo Deshacer.
vistas = modulo(cargado.spec, "vistas_arq")
for comando, insercion in (("SECCIONARQ", "8,0"), ("ALZADOARQ", "15,0")):
    pasos = ventana.history.depth
    escribir(comando)
    escribir("-1,1")
    escribir("6,1")
    escribir("0,3")
    escribir(insercion)
    assert ventana.history.depth == pasos + 1
assert len(vistas.vistas(ventana.document.doc)) == 2
identidades = {datos["id"] for _, datos in vistas.vistas(ventana.document.doc)}
pasos = ventana.history.depth
escribir("SECCIONARQ")
escribir("Actualizar")
assert ventana.history.depth == pasos + 1
ventana.history.undo()
esperar()
ventana.history.redo()
esperar()
assert {datos["id"] for _, datos in vistas.vistas(ventana.document.doc)} == identidades
assert all(
    estado["estado"] == "al día"
    for _, _, estado in modulo(cargado.spec, "vistas_estado").estados(
        ventana.document.doc
    )
)
escribir("UNIONESARQ")
ventana.viewport.view.zoom_extents(-1, -2, 24, 11)
ventana.regen_in_memory()
esperar()
assert ventana.grab().save(str(salida / "04_vistas_y_planta.png"))
ventana.document.save_as(salida / "modelo_completo.dxf")
assert not ventana.document.doc.audit().has_errors

assert not fallos
(salida / "RESULTADO.json").write_text(
    json.dumps(
        {
            "ventana_nativa": True,
            "perfil": os.environ["ARQ_PERFIL"],
            "OpenGL_valido": True,
            "orden_BLOQUE_y_ficha_reales": True,
            "parametros_reales": True,
            "dos_vistas_y_actualizar": True,
            "identidad_vistas_conservada": True,
            "regeneracion_real": True,
            "casos": resultados,
            "sin_excepciones_qt": True,
        },
        indent=2,
        ensure_ascii=False,
    )
    + "\n"
)
ventana.document.dirty = False
ventana.hide()
app.processEvents()
faulthandler.cancel_dump_traceback_later()
print(json.dumps(resultados, ensure_ascii=False))
