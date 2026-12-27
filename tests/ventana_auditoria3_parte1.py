# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: recorre partición de muros, modo fijo, repetición de pilares y conversión curva.
import faulthandler
import json
import os
import subprocess
import sys
import time
import traceback
from pathlib import Path

faulthandler.dump_traceback_later(180, exit=True)
raiz = Path(sys.argv[1]).resolve()
salida = Path(sys.argv[2]).resolve()
salida.mkdir(parents=True, exist_ok=True)
sys.path[:0] = [os.environ["INGECAD_SRC"], str(raiz)]
from core.plugins import PluginContext, load_plugin
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from views.main_window import MainWindow

from tests.escenarios_r27 import modulo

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
ventana.resize(1800, 1200)
ventana.show()
assert QTest.qWaitForWindowExposed(ventana, 5000)
assert ventana.viewport.isValid()
ctx = PluginContext(host=ventana, echo=lambda texto: None)
mod = lambda nombre: modulo(cargado.spec, nombre)
L, T, A, S = [mod(n) for n in ("levels", "transactions", "architectural_v10", "slabs")]
meta = mod("architectural").metadata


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
                return
        QTest.qWait(15)
    raise AssertionError("No termina la regeneración nativa")


def ejecutar(cambio, clase=None):
    T.apply_architectural_change(ctx, cambio, kind=clase)
    esperar()
    return getattr(cambio, "entity", None)


def capturar(dialogo, nombre):
    dialogo.show()
    assert QTest.qWaitForWindowExposed(dialogo, 5000)
    QTest.qWait(120)
    assert dialogo.grab().save(str(salida / nombre))


catalogo = L.load(ventana.document)
inferior = catalogo["active"]
superior = "nivel_superior_ensayo"
catalogo["levels"].append({"id": superior, "name": "Superior", "elevation": 3.4})
L.apply(ctx, catalogo)
esperar()
forjado = ejecutar(
    S.create(
        [(-1, -2), (11, -2), (11, 5), (-1, 5)],
        top=3.4,
        thickness=0.2,
        level_id=superior,
    ),
    "slab",
)
enlace = {
    "height_constraint": "level",
    "level_id": inferior,
    "top_level_id": superior,
    "base_offset": 0.15,
    "top_offset": 0.03,
    "top_reference": "slab_underside",
    "top_slab_id": meta(forjado)["id"],
}
muro = ejecutar(
    A.create_wall(
        (0, 0),
        (10, 0),
        0.3,
        name="Muro multicapa",
        type_name="Composición local",
        layers=[[0.1, "Hoja"], [0.05, "Aislante"], [0.15, "Hoja interior"]],
        **enlace,
    ),
    "wall",
)
original = meta(muro)
antes = mod("exchange").build(ventana.document.doc)
profundidad = ventana.history.depth
ventana.tools.start_tool("PARTEMURO")
herramienta = ventana.tools.tool
for punto in [(1, 0.15), (3, 0), (5, 0)]:
    herramienta.on_point(punto)
    esperar()
assert ventana.history.depth == profundidad + 1
segundo = next(
    e
    for e in ventana.document.doc.modelspace()
    if (meta(e) or {}).get("kind") == "wall" and meta(e)["a"] == [5, 0]
)
for clave in ("layers", *mod("wall_constraints").KEYS):
    assert meta(segundo).get(clave) == original.get(clave)
despues = mod("exchange").build(ventana.document.doc)
ventana.history.undo()
esperar()
assert mod("exchange").build(ventana.document.doc) == antes
ventana.history.redo()
esperar()
assert mod("exchange").build(ventana.document.doc) == despues
pilar = ejecutar(
    mod("columns").column_command(
        (1, 2),
        {
            "shape": "rect",
            "width": 0.3,
            "depth": 0.4,
            "height": 3,
            "base": 0.15,
            "cover": 0.04,
            "cover_material": "Partición local",
            "insulation_mode": "con",
            "insulation_thickness": 0.06,
            "insulation_material": "Aislante de ensayo",
            **enlace,
        },
    ),
    "column",
)
from types import SimpleNamespace

assert mod("double_click").crear_similar(
    SimpleNamespace(document=ventana.document, start_tool=ventana.tools.start_tool),
    pilar,
)
herramienta = ventana.tools.tool
assert herramienta.values["height_constraint"] == "level"
assert herramienta.values["insulation_mode"] == "con"
herramienta.on_point((6, 2))
esperar()
nuevo_pilar = next(
    e
    for e in ventana.document.doc.modelspace()
    if (meta(e) or {}).get("kind") == "column" and meta(e)["id"] != meta(pilar)["id"]
)
assert meta(nuevo_pilar)["top_slab_id"] == meta(forjado)["id"]
assert meta(nuevo_pilar)["insulation_thickness"] == 0.06
dialogo, leer = mod("bim_dialogs").column_form(ctx, meta(nuevo_pilar))
assert leer()["height_constraint"] == "level"
assert leer()["insulation_mode"] == "con"
capturar(dialogo, "01_pilar_repetido_con_restriccion.png")
dialogo.reject()
from tests.test_auditoria3_p1_muro_texto import responder

ventana.tools.start_tool("-MURO")
herramienta = ventana.tools.tool
responder(
    herramienta,
    {"height_constraint": "level", "level_id": inferior, "top_level_id": superior},
)
herramienta.on_option("ficha")
responder(herramienta, {"height_constraint": "fixed", "height": 2.6})
assert not {"top_level_id", "roof_id", "top_slab_id"}.intersection(herramienta.bim)
for punto in [(0, -3), (8, -3)]:
    herramienta.on_point(punto)
    esperar()
conversion = mod("conversion_plan")
clasificacion = conversion.Classification()
for nombre, papel, centro, radio, espesor in (
    ("Origen partición", "particiones", (15, 2), 3, 0.15),
    ("Origen medianera", "medianeras", (24, 2), 4, 0.3),
):
    if nombre not in ventana.document.doc.layers:
        ventana.document.doc.layers.new(nombre)
    for desplazamiento in (-espesor / 2, espesor / 2):
        ventana.document.doc.modelspace().add_arc(
            centro, radio + desplazamiento, 10, 100, dxfattribs={"layer": nombre}
        )
    clasificacion.layers[nombre] = papel
propuesta = conversion.analyse(
    ventana.document.doc, (10, -3), (31, 8), clasificacion, origin="conservar"
)
assert len(propuesta.curved_roles) == 2
assert conversion.commit(ctx, propuesta)
esperar()
curvos = [
    meta(e)
    for e in ventana.document.doc.modelspace()
    if (meta(e) or {}).get("kind") == "wall" and meta(e).get("bulge")
]
assert {r["wall_category"] for r in curvos} == {"particion", "medianera"}
ventana.viewport.view.zoom_extents(-2, -5, 31, 10)
ventana.regen_in_memory()
esperar()
ventana.viewport.update()
QTest.qWait(200)
assert (
    ventana.screen()
    .grabWindow(ventana.winId())
    .save(str(salida / "02_modelo_y_categorias.png"))
)
ventana.document.save_as(salida / "edicion_integridad.dxf")
mod("exchange").write(ventana.document.doc, salida / "edicion_integridad.arqbim")
resultado = {
    "ventana_nativa": True,
    "OpenGL_valido": ventana.viewport.isValid(),
    "partir_capas_y_restricciones": True,
    "un_deshacer_rehacer": True,
    "pilar_repetido_con_recubrimiento_y_nivel": True,
    "muro_fijo_sin_referencias_obsoletas": True,
    "categorias_curvas": [r["wall_category"] for r in curvos],
    "fuentes_commit": subprocess.check_output(
        ["git", "-C", str(raiz), "rev-parse", "HEAD"], text=True, encoding="utf-8"
    ).strip(),
    "errores_qt": fallos,
}
(salida / "RESULTADO.json").write_text(
    json.dumps(resultado, indent=2, ensure_ascii=False) + "\n"
)
assert not fallos
ventana.close()
app.processEvents()
faulthandler.cancel_dump_traceback_later()
