# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: ejecuta el observador en IngeTrazo real con historial, API y guardado IGZ.
import faulthandler
import json
import os
import sys
from copy import deepcopy
from pathlib import Path

faulthandler.dump_traceback_later(180, exit=True)
raiz = Path(__file__).resolve().parents[1]
sys.path[:0] = [os.environ["INGETRAZO_SRC"], str(raiz / "arquitectura_ingetrazo")]
import _arqbim_sync as sync
import arquitectura_bim as api
from core.history import MoveGroupCommand
from core.scene import Scene
from formats.igz import load_into, save_scene
from PySide6.QtGui import QSurfaceFormat, QVector3D
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from views.extension_api import ExtensionApp
from views.main_window import MainWindow

formato = QSurfaceFormat()
formato.setVersion(3, 3)
formato.setProfile(QSurfaceFormat.CoreProfile)
QSurfaceFormat.setDefaultFormat(formato)
app = QApplication([])
contrato = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
modo = sys.argv[2]
carpeta = Path(sys.argv[3])
carpeta.mkdir(exist_ok=True, parents=True)
ventana = MainWindow(defer_extensions=True)
extension = ExtensionApp(ventana, "arquitectura")
api.setup(extension)
offset = (1, 2, 0.5) if modo == "offset" else (0, 0, 0)
incoming = api.build_scene(contrato, offset)
cmd = sync.prepare(
    extension.scene,
    incoming,
    contrato,
    "modelo",
    api.definition(contrato, "modelo.arqbim"),
)
historial = extension.viewport.history
assert historial.execute(cmd), historial.last_error
extension.viewport.notify_scene_changed()
escena = extension.scene


def grupos():
    return list(api._grupos(escena.groups))


def estado():
    return deepcopy(escena.plugin_data)


def mover(grupo, vector):
    assert historial.execute(MoveGroupCommand(grupo, QVector3D(*vector))), (
        historial.last_error
    )
    extension.viewport.notify_scene_changed()
    app.processEvents()


def volumenes():
    return sorted(
        g.ifc["quantities"]["NetVolume"]
        for g in grupos()
        if g.ifc and g.ifc.get("class") == "IfcSpace"
    )


ayuda = next(
    g
    for g in grupos()
    if (g.ext or {}).get("arquitectura_ingecad", {}).get("kind") == "virtual_partition"
)
recintos = {
    g.ext["arquitectura_ingecad"]["source_id"]: g
    for g in grupos()
    if g.ifc and g.ifc.get("class") == "IfcSpace"
}
assert len(recintos) == (3 if modo == "planta" else 2), [
    (g.name, g.ifc) for g in grupos()
]
mallas_altas = {
    i: g.mesh
    for i, g in recintos.items()
    if g.ext["arquitectura_ingecad"]["params"]["base"] >= 3
}
antes = estado()
profundidad = len(historial.undo_stack)
if modo == "invalida":
    mover(ayuda, (10, 0, 0))
    modelo = escena.plugin_data["arquitectura_ingecad"]["models"]["modelo"]
    assert "superpuestos" in modelo["virtual_partitions_error"]
    assert all(g.ext.get("arquitectura_virtual_pending") for g in [ayuda])
    assert all(
        g.ext["arquitectura_ingecad"]["source_id"] in recintos for g in recintos.values()
    )
    historial.undo()
    extension.viewport.notify_scene_changed()
    app.processEvents()
    assert estado() == antes
    historial.redo()
    extension.viewport.notify_scene_changed()
    app.processEvents()
    modelo = escena.plugin_data["arquitectura_ingecad"]["models"]["modelo"]
    assert "superpuestos" in modelo["virtual_partitions_error"]
    assert ayuda.ext.get("arquitectura_virtual_pending")
    assert len(historial.undo_stack) == profundidad + 1
    historial.undo()
    extension.viewport.notify_scene_changed()
    app.processEvents()
    assert estado() == antes
else:
    mover(ayuda, (1, 0, 0))
    assert len(historial.undo_stack) == profundidad + 1
    modelo = escena.plugin_data["arquitectura_ingecad"]["models"]["modelo"]
    assert not modelo.get("virtual_partitions_error"), modelo.get(
        "virtual_partitions_error"
    )
    assert modelo["virtual_partitions"][0]["points"] == [[4.0, 0.0], [4.0, 5.0]]
    for identidad, grupo in recintos.items():
        assert grupo is next(
            g
            for g in grupos()
            if g.ext.get("arquitectura_ingecad", {}).get("source_id") == identidad
        )
        if identidad in mallas_altas:
            assert grupo.mesh is mallas_altas[identidad]
        else:
            assert abs(grupo.ifc["quantities"]["NetVolume"] - 18.095 * 3) < 1e-7
    despues = estado()
    for _ in range(3):
        historial.undo()
        extension.viewport.notify_scene_changed()
        app.processEvents()
        assert estado() == antes
        historial.redo()
        extension.viewport.notify_scene_changed()
        app.processEvents()
        assert estado() == despues
    if modo == "persistencia":
        ruta = carpeta / "recintos_actualizados.igz"
        save_scene(escena, ruta)
        recuperada = Scene()
        load_into(recuperada, ruta)
        assert recuperada.plugin_data == escena.plugin_data
        api.check_scene(recuperada, modelo["editing"]["contract"])
    if modo == "reimportacion":
        nuevo = deepcopy(contrato)
        nuevo["project"]["name"] += " revisado"
        orden = sync.prepare(
            escena,
            api.build_scene(nuevo, offset),
            nuevo,
            "modelo",
            api.definition(nuevo),
        )
        assert historial.execute(orden), historial.last_error
        extension.viewport.notify_scene_changed()
        app.processEvents()
        api.check_scene(escena, nuevo)
    else:
        api.check_scene(escena, modelo["editing"]["contract"])
    if "--visible" in sys.argv:
        ventana.resize(1800, 1100)
        ventana.show()
        assert QTest.qWaitForWindowExposed(ventana, 10000)
        extension.viewport.camera.perspective = False
        extension.viewport.camera.set_view("top")
        extension.viewport.camera.fit_to(
            QVector3D(-0.3, -0.3, 0), QVector3D(8.3, 5.3, 3), margin=1.2
        )
        extension.viewport.update()
        ventana.statusBar().showMessage(
            "Partición x=4 m: dos recintos de 18,095 m² / 54,285 m³; Deshacer/Rehacer verificado"
        )
        QTest.qWait(900)
        assert extension.viewport.gl_info.get("supported")
        assert ventana.grab().save(str(carpeta / "particion_actualizada.png"))
        (carpeta / "VENTANA_INGETRAZO.json").write_text(
            json.dumps(
                {
                    "OpenGL": extension.viewport.gl_info,
                    "volumenes": volumenes(),
                    "ventana_visible": True,
                    "pasos_deshacer_adicionales": 1,
                    "tres_ciclos_deshacer_rehacer": True,
                },
                ensure_ascii=False,
                indent=2,
            )
            + "\n"
        )
ventana.hide()
app.processEvents()
faulthandler.cancel_dump_traceback_later()
print(
    json.dumps(
        {"modo": modo, "correcto": True, "pasos_historial": len(historial.undo_stack)}
    )
)
