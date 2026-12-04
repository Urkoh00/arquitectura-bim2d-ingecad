# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: comprueba familias pendientes, panel y avisos en el IngeTrazo real, aislado del editor.
import copy
import json
import logging
import os
import sys
from pathlib import Path

raiz = Path(os.environ.get("ARQ_FUENTES", Path(__file__).resolve().parents[1]))
sys.path[:0] = [os.environ["INGETRAZO_SRC"], str(raiz / "ingetrazo_ext")]
import _arqbim_sync as sincronizador
import arquitectura_bim as api
from core.group import Group
from core.scene import Scene
from formats.igz import load_into, save_scene
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox, QPushButton
from views.extension_api import ExtensionApp
from views.main_window import MainWindow

app = QApplication([])
entrada = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
modo, salida = sys.argv[2], Path(sys.argv[3])
ventana = MainWindow(defer_extensions=True)
extension = ExtensionApp(ventana, "arquitectura")
acciones = {}
registrar = extension.add_menu_action


def registrar_accion(nombre, funcion):
    acciones[nombre] = funcion
    return registrar(nombre, funcion)


extension.add_menu_action = registrar_accion
api.setup(extension)
edicion = api.__import_edit()
escena = extension.scene
historial = extension.viewport.history
for indice, contrato in enumerate(entrada["modelos"]):
    clave = f"modelo_{indice}"
    orden = sincronizador.prepare(
        escena, api.build_scene(contrato), contrato, clave, api.definition(contrato)
    )
    assert historial.execute(orden), historial.last_error
extension.viewport.notify_scene_changed()


def elementos():
    return {
        ((g.ext or {}).get("arquitectura") or {}).get("source_id"): g
        for g in api._grupos(escena.groups)
        if ((g.ext or {}).get("arquitectura") or {}).get("source_id")
    }


def refrescar():
    extension.viewport.notify_scene_changed()
    app.processEvents()


if modo == "pendiente":
    contrato = entrada["modelos"][0]
    registro = next(
        r for r in contrato["roundtrip"]["records"].values() if r.get("cabinet")
    )
    ident = registro["id"]
    grupos = elementos()
    familia = [grupos[ident]]
    if ident + "-cuerpo" in grupos:
        familia.append(grupos[ident + "-cuerpo"])
    for grupo in familia:
        grupo.ext["tercero"] = {"dato": ["intacto", 7]}
    propio = Group(name="Grupo propio sin metadatos BIM")
    propio.ext = None
    escena.groups[0].adopt([*escena.groups[0].children, propio])
    antes = copy.deepcopy(escena.plugin_data)
    respaldos = [
        (g, g.mesh, copy.deepcopy(g.ext), copy.deepcopy(g.ifc)) for g in familia
    ]
    pasos = len(historial.undo_stack)
    edicion.edit(
        extension, "modelo_0", ident, {"height": registro["height"] - 0.1}, api
    )
    assert len(historial.undo_stack) == pasos + 1
    assert all(g.ext.get("arquitectura_pending") for g in familia)
    assert all(g.mesh is mesh for g, mesh, _, _ in respaldos)
    assert propio.ext is None
    despues = copy.deepcopy(escena.plugin_data)
    for _ in range(3):
        historial.undo()
        assert escena.plugin_data == antes
        for grupo, mesh, ext, ifc in respaldos:
            assert grupo.mesh is mesh and grupo.ext == ext and grupo.ifc == ifc
        historial.redo()
        assert escena.plugin_data == despues
        assert all(g.ext.get("arquitectura_pending") for g in familia)
        assert propio.ext is None
    ruta = salida / "familia.igz"
    save_scene(escena, ruta)
    releida = Scene()
    load_into(releida, ruta)
    pendientes = [
        g
        for g in api._grupos(releida.groups)
        if ((g.ext or {}).get("arquitectura") or {}).get("source_id")
        in {registro["id"], registro["id"] + "-cuerpo"}
    ]
    assert len(pendientes) == len(familia) and all(
        g.ext.get("arquitectura_pending") for g in pendientes
    )
    assert all(g.ext["tercero"] == {"dato": ["intacto", 7]} for g in pendientes)

elif modo.startswith("panel"):
    if modo.endswith("seleccion"):
        identificador = next(
            r["id"]
            for r in entrada["modelos"][0]["roundtrip"]["records"].values()
            if r.get("cabinet")
        )
        escena.selection = {elementos()[identificador]}
    else:
        escena.selection = set()
    refrescar()
    boton = next(
        b
        for b in ventana.findChildren(QPushButton)
        if b.text() == "Exportar cambios a IngeCAD…"
    )
    esperado = len(entrada["modelos"]) == 1 or modo.endswith("seleccion")
    assert boton.isEnabled() == esperado
    if esperado:
        ruta = salida / "propuesta.arqcambios"
        QFileDialog.getSaveFileName = lambda *_: (str(ruta), "")
        boton.click()
        assert ruta.is_file()
        edicion.shared().validate_changes(json.loads(ruta.read_text(encoding="utf-8")))

elif modo.startswith("importar"):
    estado = copy.deepcopy(escena.plugin_data)
    grupos = list(escena.groups)
    pasos = len(historial.undo_stack)
    avisos = []
    registros = []

    class Captura(logging.Handler):
        def emit(self, registro):
            registros.append(registro)

    manejador = Captura()
    logging.getLogger(api.__name__).addHandler(manejador)
    QMessageBox.warning = lambda *args: avisos.append(args)
    ruta = salida / "entrada.arqbim"
    if modo == "importar_roto":
        ruta.write_text("{no es JSON", encoding="utf-8")
    elif modo == "importar_valido":
        ruta.write_text(json.dumps(entrada["nuevo"]), encoding="utf-8")
    QFileDialog.getOpenFileName = lambda *_: (
        "" if modo == "importar_cancelar" else str(ruta),
        "",
    )
    aceptar = acciones["Importar arquitectura IngeCAD (.arqbim)…"]
    resultado = aceptar()
    if modo == "importar_valido":
        assert resultado is True and not avisos and not registros
        assert len(historial.undo_stack) == pasos + 1
    else:
        assert resultado is False
        assert escena.plugin_data == estado and escena.groups == grupos
        assert len(historial.undo_stack) == pasos
        error = modo != "importar_cancelar"
        assert len(avisos) == int(error)
        assert len(registros) == int(error)
        if error:
            assert registros[0].exc_info is not None
    logging.getLogger(api.__name__).removeHandler(manejador)

ventana.hide()
app.processEvents()
print(json.dumps({"modo": modo, "correcto": True}))
