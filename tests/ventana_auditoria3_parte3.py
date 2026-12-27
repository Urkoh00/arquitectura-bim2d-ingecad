# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: verifica conversión a metros y vista regenerada en ventana nativa.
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

from tests.test_auditoria3_p3_modelo_completo import modelo_completo

cargado = load_plugin(raiz / "arquitectura_ingecad", bundled=False)
assert cargado.available, cargado.reason
mod = lambda nombre: modulo(cargado.spec, nombre)
sesion = modelo_completo(cargado.spec)
unidades = mod("unidades_exportacion")
antes = mod("conversion_plan").fingerprint(sesion.document.doc)
copia = unidades.copia_en_metros(sesion.document.doc)
assert mod("conversion_plan").fingerprint(sesion.document.doc) == antes
copia.saveas(salida / "modelo_metros.dxf")
sesion.document.doc.saveas(salida / "modelo_milimetros.dxf")
mod("exchange").write(copia, salida / "modelo_metros.arqbim")

app = QApplication([])
fallos = []


def registrar(tipo, error, traza):
    fallos.append("".join(traceback.format_exception(tipo, error, traza)))
    sys.stderr.write(fallos[-1])


sys.excepthook = registrar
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


from tests.test_auditoria3_p3_modelo_completo import modelo_completo

ventana.open_path(salida / "modelo_metros.dxf")
limite_apertura = time.monotonic() + 40
while time.monotonic() < limite_apertura:
    app.processEvents()
    if ventana.document is not None and ventana.document.path == salida / "modelo_metros.dxf":
        break
    QTest.qWait(20)
else:
    raise AssertionError("No terminó la apertura del DXF convertido")
esperar()
assert ventana.document.path == salida / "modelo_metros.dxf"
ctx.execute(mod("wall_network").RegenerateContoursCommand())
esperar()
ventana.tools.cancel()
ventana.viewport.view.zoom_extents(8, -2, 36, 27)
ventana.regen_in_memory()
esperar()
QTest.qWait(150)
assert ventana.screen().grabWindow(ventana.winId()).save(str(salida / "01_modelo_en_metros.png"))
vista = next(e for e in ventana.document.doc.modelspace()
             if (meta(e) or {}).get("kind") == "arq_view")
datos = meta(vista)
assert datos["p"] == [10, 20] and datos["q"] == [14, 20]
assert datos["profundidad"] == 5
ctx.execute(mod("vistas_arq").VistaArq(datos, vista))
esperar()
assert meta(vista)["resumen"]["cortados"] > 0
ventana.tools.cancel()
ventana.viewport.view.zoom_extents(28, 17, 38, 27)
ventana.regen_in_memory()
esperar()
QTest.qWait(150)
assert ventana.screen().grabWindow(ventana.winId()).save(str(salida / "02_seccion_regenerada_en_metros.png"))
ventana.document.save_as(salida / "modelo_metros_vista_regenerada.dxf")
resultado = {
    "ventana_nativa": True, "OpenGL_valido": ventana.viewport.isValid(),
    "copia_metros_origen_intacto": True, "vista_regenerada_tras_conversion": True,
    "camara": {k: datos[k] for k in ("p", "q", "lado", "profundidad", "insert")},
    "fuentes_commit": subprocess.check_output(["git", "-C", str(raiz), "rev-parse", "HEAD"], text=True, encoding="utf-8").strip(),
    "errores_qt": fallos,
}
(salida / "RESULTADO.json").write_text(json.dumps(resultado, indent=2, ensure_ascii=False) + "\n")
assert not fallos
ventana.hide()
app.processEvents()
faulthandler.cancel_dump_traceback_later()
