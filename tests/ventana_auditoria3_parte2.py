# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: verifica maletero desde tabla y cubierta desde encuentros en ventana nativa.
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


armarios = mod("cabinets")
muro = ejecutar(
    A.create_wall((0, 0), (4, 0), 0.1, height=3, wall_category="particion"), "wall"
)
ejecutar(S.create([(-1, -1), (5, -1), (5, 2), (-1, 2)], top=3, thickness=0.2), "slab")
armario = ejecutar(
    armarios.create(
        muro,
        0.4,
        1.2,
        0.6,
        2.1,
        2,
        "SLIDING",
        1,
        mode="adosado",
        altura_puertas=2.1,
        maletero=False,
        altura_division=2.1,
    ),
    "opening",
)
identidad = meta(armario)["id"]
antes = mod("exchange").build(ventana.document.doc)
profundidad = ventana.history.depth
dialogo, leer = armarios.tabla_armarios(ctx, [armario])
dialogo._arq["filas"][0][2].setChecked(True)
capturar(dialogo, "01_tabla_maletero.png")
valores = leer()
dialogo.accept()
armarios.aplicar_tabla(ctx, valores)
esperar()
assert meta(armario)["height"] == 2.8
assert meta(armario)["altura_puertas"] == 2.1
assert ventana.history.depth == profundidad + 1
despues = mod("exchange").build(ventana.document.doc)
ventana.history.undo()
esperar()
assert mod("exchange").build(ventana.document.doc) == antes
ventana.history.redo()
esperar()
assert mod("exchange").build(ventana.document.doc) == despues
dialogo, leer = armarios.form(ctx, meta(armario))
assert leer()["altura_puertas"] == 2.1
assert meta(armario)["height"] == 2.8
capturar(dialogo, "02_ficha_maletero_resuelto.png")
dialogo.reject()
armarios.aplicar_tabla(ctx, [(armario, {"maletero": False})])
esperar()
assert meta(armario)["height"] == meta(armario)["altura_puertas"] == 2.1
assert meta(armario)["id"] == identidad
identidades = set()
for inicio, final in [
    ((6, 0), (14, 0)),
    ((14, 0), (14, 6)),
    ((14, 6), (6, 6)),
    ((6, 6), (6, 0)),
]:
    entidad = ejecutar(A.create_wall(inicio, final, 0.3, height=3), "wall")
    identidades.add(meta(entidad)["id"])
bordes = [
    e
    for e in ventana.document.doc.modelspace()
    if (meta(e) or {}).get("kind") == "junction_edge"
    and set(meta(e).get("wall_ids", [])) <= identidades
    and len(meta(e).get("wall_ids", [])) == 1
]
assert len(bordes) >= 4
from tests.test_r27_creacion_texto import responder

ventana.tools.start_tool("-CUBIERTAARQ")
herramienta = ventana.tools.tool
herramienta.on_selection(bordes)
responder(herramienta, {})
esperar()
cubierta = next(
    e
    for e in ventana.document.doc.modelspace()
    if (meta(e) or {}).get("kind") == "roof"
)
assert (
    abs(
        mod("cubiertas").medir(mod("cubiertas_cad").leer(cubierta))["area_planta"]
        - 52.29
    )
    < 1e-8
)
# La ruta de texto usa selección controlada sobre la ventana real; no abre una ficha.
from types import SimpleNamespace

from tools.base import ToolContext

mensajes = []
finalizadas = []
contexto = ToolContext(
    execute=ventana.history.execute,
    prompt=mensajes.append,
    echo=mensajes.append,
    finish=lambda: finalizadas.append(True),
    services=SimpleNamespace(window=ventana, pick_entity=lambda _p: cubierta),
)
propiedades = cargado.spec.tools["-PROPIEDADESARQ"](contexto)
propiedades.start()
profundidad = ventana.history.depth
propiedades.on_point((0, 0))
assert finalizadas and any("-CUBEDIT" in texto for texto in mensajes)
assert ventana.history.depth == profundidad
for texto in mensajes:
    ventana.command_line.echo(texto)
ventana.tools.cancel()
ventana.viewport.view.zoom_extents(-2, -2, 16, 8)
ventana.regen_in_memory()
esperar()
ventana.viewport.update()
QTest.qWait(150)
assert (
    ventana.screen()
    .grabWindow(ventana.winId())
    .save(str(salida / "03_cubierta_desde_encuentros.png"))
)
ventana.document.save_as(salida / "armario_y_cubierta.dxf")
mod("exchange").write(ventana.document.doc, salida / "armario_y_cubierta.arqbim")
resultado = {
    "ventana_nativa": True,
    "OpenGL_valido": ventana.viewport.isValid(),
    "maletero_tabla_altura_real": True,
    "altura_puertas_restaurada": True,
    "un_deshacer_rehacer": True,
    "cubierta_desde_encuentros": True,
    "propiedades_texto_remite_cubedit": True,
    "selector_texto_controlado": True,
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
