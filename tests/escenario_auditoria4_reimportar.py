# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: lo que hace el usuario en IngeTrazo entre dos importaciones, con su escena, su historial,
#   sus órdenes y su escritor IGZ reales. Uso: escenario <modelo.arqbim> <modo> <carpeta>.
import copy
import dataclasses
import json
import os
import sys
import time
from collections import Counter
from pathlib import Path

sys.path[:0] = [os.environ["INGETRAZO_SRC"], str(Path(__file__).resolve().parents[1] / "arquitectura_ingetrazo")]

from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QVector3D
from PySide6.QtWidgets import QApplication

app_qt = QApplication.instance() or QApplication([])

import arquitectura_bim as extension
from core.history import (
    GroupInContextCommand,
    History,
    MakeNestedGroupCommand,
    MoveGroupCommand,
    RestampMaterialCommand,
)
from core.scene import Scene
from formats.igz import load_into, save_scene

RUTA, MODO, CARPETA = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
ORIGINAL = json.loads(RUTA.read_text(encoding="utf-8"))
EDITAR = extension._auxiliar_revision("_arq_edit")
SYNC = extension._auxiliar_revision("_arqbim_sync")
METRADO = extension._auxiliar_revision("_arq_metrado")


class Vista(QObject):
    sceneVersionChanged = Signal(int)

    def __init__(self):
        super().__init__()
        self.scene = Scene()
        self.history = History(self.scene)

    def notify_scene_changed(self):
        self.sceneVersionChanged.emit(self.scene.version)

    def update(self):
        pass


class Ventana:
    def __init__(self):
        self.viewport = Vista()
        self.mensajes = []

    def statusBar(self):
        return self

    def showMessage(self, texto, _tiempo=0):
        self.mensajes.append(texto)


class Anfitrion:
    key = "arquitectura_ingecad"

    def __init__(self):
        self.window = Ventana()
        self.avisos = []
        self.copias = 0

    viewport = property(lambda self: self.window.viewport)
    scene = property(lambda self: self.viewport.scene)

    def document_data(self, defecto=None):
        self.copias += 1
        datos = self.scene.plugin_data or {}
        return json.loads(json.dumps(datos[self.key])) if self.key in datos else defecto

    def on_document_changed(self, funcion):
        self.avisos.append(funcion)
        self.viewport.sceneVersionChanged.connect(lambda _v: funcion())

    def on_document_closed(self, funcion):
        pass

    def add_panel(self, _titulo, panel, *_args, **_opciones):
        self.panel = panel
        return panel

    def add_file_opener(self, _sufijo, funcion):
        self.abrir = funcion

    def add_menu_action(self, *_args, **_opciones):
        pass

    # ---- ayudas de la prueba
    def importar(self, contrato=None, nombre="modelo.arqbim"):
        ruta = CARPETA / nombre
        ruta.write_text(json.dumps(contrato or ORIGINAL))
        self.window.mensajes.clear()
        self.abrir(str(ruta))
        # en UTM se avisa siempre del desplazamiento del modelo: no es lo que se prueba
        return " ".join(self.window.mensajes).split("Modelo desplazado")[0].strip()

    def ejecutar(self, orden):
        assert self.viewport.history.execute(orden), self.viewport.history.last_error
        self.viewport.notify_scene_changed()

    def deshacer(self):
        self.viewport.history.undo()
        self.viewport.notify_scene_changed()

    def elementos(self):
        return {g.ext["arquitectura_ingecad"]["source_id"]: g for g in self.lista()}

    def lista(self):
        return [g for g in extension._grupos(self.scene.groups) if (g.ext or {}).get("arquitectura_ingecad")]

    def foto(self):
        return (json.dumps(self.scene.plugin_data, sort_keys=True), dict(self.scene.materials),
                [(g.uid, id(g.mesh), json.dumps(g.ext, sort_keys=True, default=str), SYNC.huella(g))
                 for g in extension._grupos(self.scene.groups)])


def cambiado(clase, n=0, nombre="cambiado"):
    """El mismo modelo con otro nombre en el elemento ``n`` de esa clase."""
    contrato = copy.deepcopy(ORIGINAL)
    elemento = [e for e in contrato["elements"] if e["ifc_class"] == clase][n]
    elemento["name"] = nombre
    return contrato, elemento["id"]


def ids(clase):
    return [e["id"] for e in ORIGINAL["elements"] if e["ifc_class"] == clase]


def nuevo():
    app = Anfitrion()
    extension.setup(app)
    assert app.importar() == ""
    return app


def sin_repetidos(app):
    cuenta = Counter(g.ext["arquitectura_ingecad"]["source_id"] for g in app.lista())
    assert set(cuenta.values()) == {1}, cuenta
    return len(cuenta)


app = nuevo()
total = sin_repetidos(app)

if MODO == "color":
    madera = app.scene.materials["Madera"]
    app.ejecutar(RestampMaterialCommand("Madera", dataclasses.replace(madera, color=(.35, .2, .1), opacity=.5)))
    antes = app.foto()
    contrato, puerta = cambiado("IfcDoor")
    app.importar(contrato)
    assert app.elementos()[puerta].name == "cambiado"
    caras = [c for g in app.lista() for c in g.mesh.faces if c.attrs.get("mat") == "Madera"]
    assert caras and {tuple(c.attrs["color"]) for c in caras} == {(.35, .2, .1)}
    nuevas = [c for c in app.elementos()[puerta].mesh.faces if c.attrs.get("mat") == "Madera"]
    assert nuevas and all(c.attrs.get("back") for c in nuevas)        # translúcido: por las dos caras
    app.deshacer()
    assert app.foto() == antes
    app.viewport.history.redo()
    assert app.elementos()[puerta].name == "cambiado"

elif MODO == "agrupar":
    muros = ids("IfcWall")[:2]
    raiz = app.scene.groups[0]
    grupos = [app.elementos()[i] for i in muros]
    app.ejecutar(GroupInContextCommand(MakeNestedGroupCommand([], [], grupos, name="Fachadas"), raiz))
    antes = app.foto()
    contrato, ident = cambiado("IfcWall")
    app.importar(contrato)
    assert sin_repetidos(app) == total and app.elementos()[ident].name == "cambiado"
    fachadas = next(g for g in raiz.children if g.name == "Fachadas")
    assert app.elementos()[ident] in fachadas.children               # se actualiza donde está
    app.deshacer()
    assert app.foto() == antes
    # un muro agrupado que se elimina en IngeCAD desaparece también del grupo
    sin = copy.deepcopy(ORIGINAL)
    fuera = muros[1]
    sin["elements"] = [e for e in sin["elements"] if e["id"] != fuera and e.get("fills") != fuera
                       and e.get("host") != fuera and (e.get("params") or {}).get("host") != fuera]
    app.importar(sin)
    assert fuera not in app.elementos() and len(fachadas.children) == 1
    app.deshacer()
    assert app.foto() == antes
    # el grupo movido se rechaza con un mensaje claro y sin tocar nada
    app.ejecutar(MoveGroupCommand(fachadas, QVector3D(1, 0, 0)))
    antes = app.foto()
    try:
        app.importar(contrato)
    except ValueError as error:
        assert "se ha movido" in str(error)
    else:
        raise AssertionError("se aceptó un grupo desplazado")
    assert app.foto() == antes

elif MODO == "mover":
    muro, otro = ids("IfcWall")[:2]
    grupo = app.elementos()[muro]
    origen = SYNC.huella(grupo)
    assert not SYNC.movidos(app.scene.groups[0])
    assert not any(i["estado"] == "movido_o_editado" for i in METRADO.revisar(app.scene)["incidencias"])
    # guardar y abrir no es mover
    save_scene(app.scene, CARPETA / "modelo.igz")
    leida = Scene()
    load_into(leida, CARPETA / "modelo.igz")
    assert not SYNC.movidos(leida.groups[0])
    app.ejecutar(MoveGroupCommand(grupo, QVector3D(.01, 0, 0)))       # un centímetro
    assert [g is grupo for g in SYNC.movidos(app.scene.groups[0])] == [True]
    avisos = [i for i in METRADO.revisar(app.scene)["incidencias"] if i["estado"] == "movido_o_editado"]
    assert [i["source_id"] for i in avisos] == [muro]
    try:
        EDITAR.export_changes(app, "modelo.arqbim", CARPETA / "c.arqcambios")
    except ValueError as error:
        assert "movidos o editados" in str(error) and not (CARPETA / "c.arqcambios").exists()
    else:
        raise AssertionError("se exportaron cambios con un muro movido")
    antes = app.foto()
    contrato, ident = cambiado("IfcWall", 1)
    assert ident == otro
    mensaje = app.importar(contrato)                                  # cambia OTRO muro
    assert "1 elemento(s) movidos" in mensaje and SYNC.huella(app.elementos()[muro]) == origen
    app.deshacer()
    assert app.foto() == antes
    assert "1 elemento(s) movidos" in app.importar()                   # también con el mismo archivo
    assert SYNC.huella(app.elementos()[muro]) == origen
    assert app.importar() == ""
    # mover el modelo completo no es mover sus elementos
    app.ejecutar(MoveGroupCommand(app.scene.groups[0], QVector3D(5, 0, 0)))
    assert not SYNC.movidos(app.scene.groups[0])

elif MODO == "igz_anterior":
    for grupo in app.lista():
        grupo.ext["arquitectura_import"].pop("geometry", None)
    grupo = app.elementos()[ids("IfcWall")[0]]
    origen = SYNC.huella(grupo)
    app.ejecutar(MoveGroupCommand(grupo, QVector3D(1, 0, 0)))
    assert not SYNC.movidos(app.scene.groups[0])                      # sin huella no se juzga
    contrato, _ident = cambiado("IfcDoor")
    app.importar(contrato)
    assert SYNC.huella(grupo) == origen                              # pero se restaura

elif MODO == "propuesta":
    clave = "modelo.arqbim"
    puerta = ids("IfcDoor")[0]
    EDITAR.edit(app, clave, puerta, {"frame_width": .08}, extension)
    assert not SYNC.movidos(app.scene.groups[0])                      # una propuesta no es un movimiento
    EDITAR.export_changes(app, clave, CARPETA / "c.arqcambios")
    antes = app.foto()
    assert app.importar() == "" and app.foto() == antes                # el mismo archivo no descarta nada
    contrato, _ident = cambiado("IfcWall")
    mensaje = app.importar(contrato)
    assert "se descartan" in mensaje and "movidos" not in mensaje
    nueva = nuevo()
    assert SYNC.huella(app.elementos()[puerta]) == SYNC.huella(nueva.elementos()[puerta])
    # la previsión conserva la cara exterior que resolvió IngeCAD
    muro = next(e for e in ORIGINAL["elements"] if e["ifc_class"] == "IfcWall"
                and e["params"].get("cara_exterior_resuelta"))
    EDITAR.edit(nueva, clave, muro["id"], {"material": "Termoarcilla"}, extension)
    previsto = next(e for e in nueva.document_data({})["models"][clave]["editing"]["contract"]["elements"]
                    if e["id"] == muro["id"])
    assert previsto["params"]["cara_exterior_resuelta"] == muro["params"]["cara_exterior_resuelta"]

elif MODO == "virtual":
    limite = next(g for g in app.lista() if g.ext["arquitectura_ingecad"].get("kind") == "virtual_partition")
    datos = lambda: app.document_data({})["models"]["modelo.arqbim"]
    (xa, ya), (xb, yb) = ORIGINAL["virtual_partitions"][0]["points"]   # medio metro a un lado
    largo = ((xb - xa) ** 2 + (yb - ya) ** 2) ** .5
    app.ejecutar(MoveGroupCommand(limite, QVector3D((yb - ya) / largo / 2, (xa - xb) / largo / 2, 0)))
    assert datos()["virtual_partitions"] != datos()["virtual_partitions_origen"]
    assert not SYNC.movidos(app.scene.groups[0])                      # los recintos recalculados, tampoco
    antes = app.foto()
    assert app.importar() == "" and app.foto() == antes
    contrato, _ident = cambiado("IfcWall")
    mensaje = app.importar(contrato)
    assert "límites virtuales" in mensaje
    assert datos()["virtual_partitions"] == ORIGINAL["virtual_partitions"]
    app.deshacer()
    assert app.foto() == antes

elif MODO == "consultar":
    antes = json.dumps(app.scene.plugin_data, sort_keys=True)
    app.copias = 0
    inicio = time.perf_counter()
    for _ in range(20):
        app.scene.version += 1
        app.viewport.notify_scene_changed()
    for grupo in app.lista():
        app.scene.selection = {grupo}
        app.avisos[0]()
    assert app.copias == 0, "una consulta copió el modelo entero"
    assert json.dumps(app.scene.plugin_data, sort_keys=True) == antes
    print("%.1f ms" % ((time.perf_counter() - inicio) * 1000))
else:
    raise SystemExit("modo desconocido")
print("correcto", MODO)
