# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: usa Scene, API de extensión, Mover, Deshacer/Rehacer e IGZ nativos de IngeTrazo.
import faulthandler
import json
import os
import sys
from copy import deepcopy
from pathlib import Path

faulthandler.dump_traceback_later(180, exit=True)
raiz = Path(os.environ.get("ARQ_FUENTES", Path(__file__).resolve().parents[1]))
sys.path[:0] = [os.environ["INGETRAZO_SRC"], str(raiz / "arquitectura_ingetrazo")]
import _arqbim_sync as sync
import arquitectura_bim as api
from core.group import Group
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
entrada = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
modo, carpeta = sys.argv[2], Path(sys.argv[3])
ventana = MainWindow(defer_extensions=True)
extension = ExtensionApp(ventana, "arquitectura")
api.setup(extension)
historia = extension.viewport.history
escena = extension.scene
antes, esperado = entrada["antes"], entrada["esperado"]
orden = sync.prepare(
    escena, api.build_scene(antes), antes, "modelo", api.definition(antes)
)
assert historia.execute(orden), historia.last_error
extension.viewport.notify_scene_changed()
raiz_modelo = next(
    g
    for g in escena.groups
    if ((g.ext or {}).get("arquitectura_import") or {}).get("model_key") == "modelo"
)
ajeno = Group(name="Grupo propio")
ajeno.ext = (
    {"arquitectura_ingecad": None, "tercero": {"dato": 7}}
    if modo == "namespace_vacio"
    else None
    if modo == "sin_ext"
    else {"tercero": {"dato": 7}}
)
raiz_modelo.adopt([*raiz_modelo.children, ajeno])
ext_ajena = deepcopy(ajeno.ext)


def grupos():
    return list(api._grupos(escena.groups))


def por_id():
    return {
        ((g.ext or {}).get("arquitectura_ingecad") or {}).get("source_id"): g
        for g in grupos()
        if ((g.ext or {}).get("arquitectura_ingecad") or {}).get("source_id")
    }


def contrato():
    return escena.plugin_data["arquitectura_ingecad"]["models"]["modelo"]["editing"]["contract"]


ayuda = next(
    g
    for g in grupos()
    if ((g.ext or {}).get("arquitectura_ingecad") or {}).get("kind") == "virtual_partition"
)
recinto = por_id()[entrada["espacio_id"]]
altos = {
    i: g.mesh
    for i, g in por_id().items()
    if (g.ext["arquitectura_ingecad"].get("params") or {}).get("base", 0) >= 3
}
estado_inicial = deepcopy(escena.plugin_data)
capas_iniciales = [c.name for c in escena.layers]
materiales_iniciales = dict(escena.materials)
seleccion = {ayuda}
escena.selection = seleccion.copy()
profundidad = len(historia.undo_stack)
vector = QVector3D(-1 if modo == "baja" else 1, 0, 0)
techo_id = entrada["espacio_id"] + "-techo"
existente = por_id().get(techo_id)
original_setattr = Group.__setattr__
fallo = [modo == "fallo"]


def rechazar_una_vez(objeto, campo, valor):
    if objeto is recinto and campo == "ifc" and fallo[0]:
        fallo[0] = False
        raise RuntimeError("Fallo inducido de aplicación")
    original_setattr(objeto, campo, valor)


if modo == "fallo":
    Group.__setattr__ = rechazar_una_vez
assert historia.execute(MoveGroupCommand(ayuda, vector)), historia.last_error
extension.viewport.notify_scene_changed()
app.processEvents()
Group.__setattr__ = original_setattr
assert ajeno in raiz_modelo.children and ajeno.ext == ext_ajena
assert len(historia.undo_stack) == profundidad + 1
if modo == "fallo":
    modelo = escena.plugin_data["arquitectura_ingecad"]["models"]["modelo"]
    assert "Fallo inducido" in modelo["virtual_partitions_error"]
    assert contrato() == antes
    assert (techo_id in por_id()) == (existente is not None)
    assert [c.name for c in escena.layers] == capas_iniciales
    assert escena.materials == materiales_iniciales
    historia.undo()
    extension.viewport.notify_scene_changed()
    assert escena.plugin_data == estado_inicial
else:
    assert contrato()["elements"] == esperado["elements"]
    assert contrato()["virtual_partitions"] == esperado["virtual_partitions"]
    assert escena.selection == seleccion
    creado = por_id().get(techo_id)
    for _ in range(3):
        historia.undo()
        extension.viewport.notify_scene_changed()
        app.processEvents()
        assert escena.plugin_data == estado_inicial
        assert [c.name for c in escena.layers] == capas_iniciales
        assert escena.materials == materiales_iniciales
        if existente is not None:
            assert por_id()[techo_id] is existente
        historia.redo()
        extension.viewport.notify_scene_changed()
        app.processEvents()
        assert contrato()["elements"] == esperado["elements"]
        if creado is not None:
            assert por_id()[techo_id] is creado
        assert por_id()[entrada["espacio_id"]] is recinto
    assert all(por_id()[i].mesh is malla for i, malla in altos.items())
    api.check_scene(escena, contrato())
    if modo == "reabrir":
        ruta = carpeta / "techos_actualizados.igz"
        save_scene(escena, ruta)
        nueva = Scene()
        load_into(nueva, ruta)
        api.check_scene(nueva, contrato())
        assert nueva.plugin_data == escena.plugin_data
    if modo == "reimportar":
        nueva_fuente = deepcopy(esperado)
        nueva_fuente["project"]["name"] += " revisado"
        cambio = sync.prepare(
            escena,
            api.build_scene(nueva_fuente),
            nueva_fuente,
            "modelo",
            api.definition(nueva_fuente),
        )
        assert historia.execute(cambio), historia.last_error
        extension.viewport.notify_scene_changed()
        api.check_scene(escena, nueva_fuente)
        assert ajeno in raiz_modelo.children and ajeno.ext == ext_ajena
if "--visible" in sys.argv:
    carpeta.mkdir(parents=True, exist_ok=True)
    ventana.resize(1800, 1100)
    ventana.show()
    assert QTest.qWaitForWindowExposed(ventana, 10000)
    extension.viewport.camera.perspective = False
    extension.viewport.camera.set_view("top")
    extension.viewport.camera.fit_to(
        QVector3D(-0.3, -0.3, 0), QVector3D(8.3, 5.3, 3), margin=1.2
    )
    ventana.statusBar().showMessage(
        "Auditoría 72 · "
        + modo
        + ": recintos y techos comprobados; tres ciclos Deshacer/Rehacer"
    )
    extension.viewport.update()
    QTest.qWait(900)
    assert extension.viewport.gl_info.get("supported")
    assert ventana.grab().save(str(carpeta / (modo + ".png")))
    save_scene(escena, carpeta / (modo + ".igz"))
    (carpeta / (modo + ".json")).write_text(
        json.dumps(
            {
                "ventana_visible": True,
                "OpenGL": extension.viewport.gl_info,
                "modo": modo,
                "un_solo_paso_nativo": True,
                "tres_ciclos_deshacer_rehacer": modo != "fallo",
                "grupo_propio_conservado": ajeno.ext == ext_ajena,
                "elementos": [
                    {"id": e["id"], "clase": e["ifc_class"], "volumen": e["volume"]}
                    for e in contrato()["elements"]
                ],
            },
            indent=2,
            ensure_ascii=False,
        )
        + "\n"
    )
ventana.hide()
app.processEvents()
faulthandler.cancel_dump_traceback_later()
print(json.dumps({"modo": modo, "correcto": True, "tres_ciclos": modo != "fallo"}))
