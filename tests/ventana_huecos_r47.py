# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: recorre la ficha térmica en IngeCAD nativo y guarda evidencias sintéticas.
import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [os.environ["INGECAD_SRC"], str(RAIZ)]

from core.document import Document
from core.plugins import load_plugin
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialogButtonBox, QTabWidget
from views.main_window import MainWindow

from tests.escenarios_r27 import modulo

salida = Path(sys.argv[1])
salida.mkdir(parents=True, exist_ok=True)
app = QApplication([])
plugin = load_plugin(RAIZ / "arquitectura_ingecad", bundled=False)
assert plugin.available, plugin.reason
ventana = MainWindow()
ventana.plugins.loaded[plugin.spec.id] = plugin
assert ventana.plugins.activate(plugin.spec.id)
ventana.new_document("R47 · caso sintético HE de huecos")
ventana.resize(1800, 1100)
ventana.show()
assert QTest.qWaitForWindowExposed(ventana, 3000)
assert ventana.viewport.isValid(), "Se necesita OpenGL nativo; offscreen no valida la ventana"
ctx = SimpleNamespace(
    document=ventana.document,
    execute=ventana.history.execute,
    echo=print,
    services=SimpleNamespace(window=ventana),
    host=ventana,
)
api = modulo(plugin.spec, "architectural_v10")
metadatos = modulo(plugin.spec, "architectural").metadata
parametros = modulo(plugin.spec, "parameters_arq")
for inicio, final in [((0, 0), (6, 0)), ((6, 0), (6, 4)), ((6, 4), (0, 4)), ((0, 4), (0, 0))]:
    ventana.history.execute(api.create_wall(inicio, final, thickness=0.4, wall_category="fachada"))
muro = next(
    e for e in ventana.document.doc.modelspace() if (metadatos(e) or {}).get("kind") == "wall"
)
ventana.history.execute(
    api.create_opening(
        muro,
        1,
        1.2,
        1,
        1.2,
        "window",
        he_envolvente="si",
        he_uh=1.6,
        he_clase_aire=3,
        he_g_vidrio=0.6,
        he_obstaculo="retranqueo",
        face="interior",
        side=1,
        frame_depth=0.05,
    )
)
parametros.guardar_zona(ctx, "C")
parametros.guardar_verano(ctx, 4, 0.4)
ventana.history.execute(modulo(plugin.spec, "wall_network").RegenerateContoursCommand())
entidad = next(
    e for e in ventana.document.doc.modelspace() if (metadatos(e) or {}).get("kind") == "opening"
)
original = metadatos(entidad)
especificacion = modulo(plugin.spec, "geom.junctions").walls_from_records(
    [(metadatos(muro)["id"], metadatos(muro))]
)[0]
registro = {**original, "_wall_spec": especificacion, "_wall_thickness": 0.4}
ficha, leer = modulo(plugin.spec, "bim_dialogs").carpentry_form(ctx, registro, editing=True)
ficha.resize(1200, 900)
ficha.show()
assert QTest.qWaitForWindowExposed(ficha, 3000)
controles = ficha._arq["he_hueco"]
assert "Uh (W/m²K): CUMPLE" in controles["resultado"].text()
assert "CUMPLE OBJETIVO" in controles["resultado"].text()
pestanas = next(t for t in ficha.findChildren(QTabWidget) if t.count() == 2)
pestanas.setCurrentIndex(1)
QTest.qWait(100)
assert ficha.grab().save(str(salida / "01_ficha_termica.png"))
controles["he_uh"].setFocus()
controles["he_uh"].selectAll()
QTest.keyClicks(controles["he_uh"], "2.2")
assert "INCUMPLE" in controles["resultado"].text()
assert ficha.grab().save(str(salida / "02_incumple_uh.png"))
valores = leer()
QTest.mouseClick(ficha.findChild(QDialogButtonBox).button(QDialogButtonBox.Ok), Qt.LeftButton)
cambio = modulo(plugin.spec, "arq_properties").opening_change(entidad, valores)
ventana.history.execute(cambio)
assert metadatos(entidad)["he_uh"] == 2.2
ventana.history.undo()
assert metadatos(entidad) == original
ventana.history.redo()
assert metadatos(entidad)["he_uh"] == 2.2
ruta_dxf = salida / "huecos_sinteticos.dxf"
ventana.document.save_as(ruta_dxf)
copia = Document.load(ruta_dxf)
assert metadatos(copia.doc.entitydb[entidad.dxf.handle])["he_uh"] == 2.2
he = modulo(plugin.spec, "he_envolvente")
he.escribir_csv(ventana.document.doc, salida / "envolvente.csv")
os.environ["ARQ_PERFIL"] = "planos"
ficha_planos, leer_planos = modulo(plugin.spec, "bim_dialogs").carpentry_form(
    ctx, metadatos(entidad), editing=True
)
assert "he_hueco" not in ficha_planos._arq
assert leer_planos()["he_uh"] == 2.2
ficha_planos.show()
QTest.qWaitForWindowExposed(ficha_planos, 3000)
assert ficha_planos.grab().save(str(salida / "03_planos_sin_he.png"))
ficha_planos.close()
resultado = {
    "plataforma_qt": app.platformName(),
    "ficha_termica": True,
    "edicion_deshacer_rehacer": True,
    "persistencia_dxf": True,
    "csv": True,
    "planos_oculta_y_conserva": True,
}
(salida / "RESULTADO.json").write_text(json.dumps(resultado, indent=2), encoding="utf-8")
print(json.dumps(resultado))
ventana.close()
