# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: prueba CSV recuperable, cuadro de pluviales y ventanas configuradas en la ventana nativa.
import json
import os
import sys
import time
import traceback
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

raiz = Path(__file__).resolve().parents[1]
salida = Path(sys.argv[1]).resolve()
salida.mkdir(parents=True, exist_ok=True)
sys.path[:0] = [os.environ["INGECAD_SRC"], str(raiz)]

from core.plugins import load_plugin
from PySide6.QtCore import QPoint, Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialogButtonBox
from views.main_window import MainWindow
from tests.escenarios_r27 import modulo
from tests.test_r30_cubiertas_cad import crear_caso

aplicacion = QApplication([])
errores = []


def registrar(tipo, error, traza):
    errores.append("".join(traceback.format_exception(tipo, error, traza)))
    sys.stderr.write(errores[-1])


sys.excepthook = registrar
complemento = load_plugin(raiz / "arquitectura_ingecad", bundled=False)
assert complemento.available, complemento.reason
spec = complemento.spec
sesion, techo = crear_caso(spec)
parametros = modulo(spec, "parameters_arq")
datos = parametros.load_defaults(sesion.document)
datos["window"].update(width=1.43, height=1.11, sill=1.37)
sesion.history.execute(parametros.SetArchitecturalDefaults(datos))
arquitectura = modulo(spec, "architectural_v10")
transacciones = modulo(spec, "transactions")
transacciones.apply_architectural_change(
    sesion.tool("MURO").ctx, arquitectura.create_wall((-2, -3), (6, -3), 0.2))
origen = salida / "origen.dxf"
sesion.document.save_as(origen)
ventana = MainWindow()
ventana.plugins.loaded[spec.id] = complemento
assert ventana.plugins.activate(spec.id)
ventana.new_document()
ventana.resize(1800, 1100)
ventana.show()
assert QTest.qWaitForWindowExposed(ventana, 10000)
assert ventana.viewport.isValid()
meta = modulo(spec, "architectural").metadata
huella = modulo(spec, "conversion_plan").fingerprint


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


def escribir(texto):
    entrada = ventana.command_line.input
    entrada.setFocus()
    QTest.keyClicks(entrada, texto)
    QTest.keyClick(entrada, Qt.Key_Return)
    esperar()


def pulsar(punto):
    x, y = ventana.viewport.view.world_to_screen(*punto)
    QTest.mouseClick(ventana.viewport, Qt.LeftButton, Qt.NoModifier, QPoint(int(x), int(y)))
    esperar()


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


def etiquetas_por_entidad():
    from ezdxf.lldxf.tagwriter import TagCollector

    return {e.dxf.handle: repr(TagCollector.dxftags(e))
            for e in ventana.document.doc.modelspace()}


def estado_modelo():
    from ezdxf.lldxf.tagwriter import TagCollector

    dibujo = ventana.document.doc
    return {
        "entidades": etiquetas_por_entidad(),
        "bloques": {b.name: [repr(TagCollector.dxftags(b.block)),
                             {e.dxf.handle: repr(TagCollector.dxftags(e)) for e in b}]
                    for b in dibujo.blocks},
        "capas": {c.dxf.name: c.dxfattribs() for c in dibujo.layers},
        "grupos": modulo(spec, "sync").snapshot_groups(dibujo),
        "unidades": dibujo.header.get("$INSUNITS"),
        "parametros": parametros.load_defaults(ventana.document),
        "niveles": modulo(spec, "levels").load(ventana.document),
    }


abrir(origen)
ventana.viewport.view.zoom_extents(-3, -4, 12, 8)
ventana.regen_in_memory()
esperar()


def seleccionar_techo():
    ventana.tools.clear_selection()
    borde = next(e for e in ventana.document.doc.modelspace()
                 if (meta(e) or {}).get("kind") == "roof_edge")
    if borde.dxftype() == "LINE":
        puntos = [tuple(borde.dxf.start)[:2], tuple(borde.dxf.end)[:2]]
    else:
        puntos = list(borde.get_points("xy"))
    pulsar(tuple((a + b) / 2 for a, b in zip(puntos[0], puntos[1])))
    assert ventana.tools.selection


for orden in ("CUBCSV", "-CUBCSV"):
    seleccionar_techo()
    profundidad = ventana.history.depth
    anterior = huella(ventana.document.doc)
    escribir(orden)
    assert aplicacion.activeModalWidget() is None
    escribir(str(salida / "extension_incorrecta.txt"))
    assert ventana.tools.tool._campos_texto is not None
    assert aplicacion.activeModalWidget() is None
    assert aplicacion.primaryScreen().grabWindow(ventana.winId()).save(
        str(salida / ("01_ruta_" + orden.lstrip("-") + str(len(orden)) + ".png")))
    ruta = salida / ("superficies_" + str(len(orden)) + ".csv")
    escribir(str(ruta))
    assert ruta.exists() and ventana.tools.tool is None
    assert ventana.history.depth == profundidad
    assert huella(ventana.document.doc) == anterior

seleccionar_techo()
escribir("-PLUVIALCUBIERTA")
for _ in range(100):
    herramienta = ventana.tools.tool
    if getattr(herramienta, "_campos_texto", None) is None:
        break
    campo = herramienta._campos_texto[herramienta._indice_texto]
    if campo.clave == "action":
        escribir("#2")
    elif campo.clave == "accept_distribution":
        escribir("Si")
    else:
        escribir("")
else:
    raise AssertionError("La ficha de pluviales no termina")
assert herramienta.pendiente_cuadro
anterior = huella(ventana.document.doc)
etiquetas_antes = etiquetas_por_entidad()
estado_antes = deepcopy(estado_modelo())
orden_antes = list(etiquetas_antes)
profundidad = ventana.history.depth


def rechazar(*_):
    raise ValueError("Prueba controlada: regeneración rechazada")


with patch.object(modulo(spec, "wall_network").RegenerateContoursCommand,
                  "_new_symbols", rechazar):
    pulsar((10, 4))
assert herramienta.pendiente_cuadro
etiquetas_despues = etiquetas_por_entidad()
if huella(ventana.document.doc) != anterior:
    cambios = {h: {"antes": etiquetas_antes.get(h), "despues": etiquetas_despues.get(h)}
               for h in etiquetas_antes.keys() | etiquetas_despues.keys()
               if etiquetas_antes.get(h) != etiquetas_despues.get(h)}
    cambios["orden_iteracion_modificado"] = orden_antes != list(etiquetas_despues)
    cambios["estado_canonico_igual"] = estado_modelo() == estado_antes
    (salida / "DIFERENCIAS_RESTAURACION.json").write_text(json.dumps(cambios, indent=2))
assert estado_modelo() == estado_antes
assert ventana.history.depth == profundidad
assert aplicacion.primaryScreen().grabWindow(ventana.winId()).save(
    str(salida / "02_reintento_pluviales.png"))
pulsar((10, 5))
assert ventana.tools.tool is None
assert ventana.history.depth == profundidad + 1
estado_despues = deepcopy(estado_modelo())
escribir("U")
assert estado_modelo() == estado_antes
escribir("REDO")
assert estado_modelo() == estado_despues

fichas = []


def cancelar_ficha():
    dialogo = aplicacion.activeModalWidget()
    assert dialogo is not None and hasattr(dialogo, "_arq")
    assert dialogo._arq["sill"].value() == 1.37
    assert dialogo._arq["height"].value() == 1.11
    assert dialogo._arq["width"].value() == 1.43
    assert aplicacion.primaryScreen().grabWindow(dialogo.winId()).save(
        str(salida / "03_ficha_ventana_configurada.png"))
    fichas.append(True)
    dialogo.findChild(QDialogButtonBox).button(QDialogButtonBox.Cancel).click()


QTimer.singleShot(150, cancelar_ficha)
escribir("VENTANAARQ")
assert fichas and ventana.tools.tool is None
escribir("-VENTANAARQ")
assert aplicacion.activeModalWidget() is None
for _ in range(150):
    herramienta = ventana.tools.tool
    if getattr(herramienta, "_campos_texto", None) is None:
        break
    escribir("")
else:
    raise AssertionError("La ficha textual de ventana no termina")
assert herramienta.v["sill"] == 1.37
profundidad = ventana.history.depth
pulsar((0, -2.9))
pulsar((2, -2.9))
QTest.keyClick(ventana.command_line.input, Qt.Key_Escape)
esperar()
abertura = next(e for e in ventana.document.doc.modelspace()
                if (meta(e) or {}).get("kind") == "opening")
registro = deepcopy(meta(abertura))
assert registro["sill"] == 1.37
assert ventana.history.depth == profundidad + 1
escribir("U")
assert not [e for e in ventana.document.doc.modelspace()
            if (meta(e) or {}).get("kind") == "opening"]
escribir("REDO")
assert meta(abertura) == registro
destino = salida / "verificado.dxf"
ventana.document.save_as(destino)
ventana.document.dirty = False
abrir(destino)
releida = next(e for e in ventana.document.doc.modelspace()
              if (meta(e) or {}).get("id") == registro["id"])
assert meta(releida)["sill"] == 1.37
assert aplicacion.primaryScreen().grabWindow(ventana.winId()).save(
    str(salida / "04_modelo_reabierto.png"))
resultado = {"version": spec.version, "perfil": os.environ["ARQ_PERFIL"],
             "ventana_nativa": True, "csv_reintentado": ["CUBCSV", "-CUBCSV"],
             "pluviales_fallo_inducido_restaurado": True, "pluviales_un_deshacer": True,
             "ficha_ventana_configurada": True, "ventana_texto_sin_dialogos": True,
             "ventana_creada_antepecho": 1.37, "ventana_id": registro["id"],
             "ventana_un_deshacer": True, "dxf_reabierto": True, "errores_qt": errores}
(salida / "RESULTADO.json").write_text(json.dumps(resultado, indent=2) + "\n")
print(json.dumps(resultado), flush=True)
ventana.document.dirty = False
ventana.close()
