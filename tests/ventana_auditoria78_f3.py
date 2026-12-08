# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: comprueba el rechazo contextual de pilares y memorias incoherentes en la ventana nativa.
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
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from views.main_window import MainWindow
from tests.escenarios_r27 import modulo
from tests.test_r28_marcas_dibujo import modelo
from tests.verificacion_r27 import estado

aplicacion = QApplication([])
errores = []


def registrar(tipo, error, traza):
    errores.append("".join(traceback.format_exception(tipo, error, traza)))
    sys.stderr.write(errores[-1])


sys.excepthook = registrar
complemento = load_plugin(raiz / "arquitectura_ingecad", bundled=False)
assert complemento.available, complemento.reason
spec = complemento.spec
sesion, _, arquitectura = modelo(spec)
parametros = modulo(spec, "parameters_arq")
transacciones = modulo(spec, "transactions")
contexto = sesion.tool("MURO").ctx
orden, _ = modulo(spec, "wall_tools").create_space(
    (22, 2), {"outer": [(20, 0), (25, 0), (25, 5), (20, 5)],
              "holes": [], "area": 25, "perimeter": 20},
    height=2.7, name="Aseo sintético", number="A01", use="Aseo accesible",
    boundary_mode="polyline")
transacciones.apply_architectural_change(contexto, orden, kind="space")
from core.layers import NewLayerCommand
sesion.history.execute(NewLayerCommand("ARQ-PILARES"))
columnas = modulo(spec, "columns")
orden = columnas.column_command((24.5, 4.5), {
    "shape": "rect", "width": 0.3, "depth": 0.3, "height": 3,
    "base": 0, "rotation": 0, "cover": 0, "insulation_mode": "sin"})
sesion.history.execute(orden)
meta = modulo(spec, "architectural").metadata
original_pilar = deepcopy(meta(orden.entity))
incompleto = deepcopy(original_pilar)
incompleto.pop("height")
modulo(spec, "architectural")._xdata(sesion.document.doc.modelspace(), orden.entity, incompleto)
origen = salida / "origen_pilar_incompleto.dxf"
sesion.document.save_as(origen)
ventana = MainWindow()
ventana.plugins.loaded[spec.id] = complemento
assert ventana.plugins.activate(spec.id)
ventana.new_document()
ventana.resize(1800, 1100)
ventana.show()
assert QTest.qWaitForWindowExposed(ventana, 10000)
assert ventana.viewport.isValid()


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


def estado_modelo(*, recursos_estables=True):
    from ezdxf.lldxf.tagwriter import TagCollector

    dibujo = ventana.document.doc
    def etiquetas_recurso(entidad):
        etiquetas = TagCollector.dxftags(entidad)
        if not recursos_estables:
            # Estos bloques de dibujo se eliminan al quedar sin uso y se reconstruyen.
            # Su nombre y geometría deben coincidir; no son identidades BIM.
            etiquetas = [t for t in etiquetas if t.code not in (5, 330)]
        return repr(etiquetas)

    return {
        "entidades": etiquetas_por_entidad(),
        "bloques": {b.name: [etiquetas_recurso(b.block),
                             [etiquetas_recurso(e) for e in b]]
                    for b in dibujo.blocks},
        "capas": {c.dxf.name: {k: v for k, v in c.dxfattribs().items()
                              if recursos_estables or k != "handle"} for c in dibujo.layers},
        "grupos": modulo(spec, "sync").snapshot_groups(dibujo),
        "unidades": dibujo.header.get("$INSUNITS"),
        "parametros": parametros.load_defaults(ventana.document),
        "niveles": modulo(spec, "levels").load(ventana.document),
    }


abrir(origen)
ventana.viewport.view.zoom_extents(19.5, -0.5, 25.5, 5.5)
ventana.regen_in_memory()
esperar()


def captura(nombre):
    assert aplicacion.primaryScreen().grabWindow(ventana.winId()).save(str(salida / nombre))


def entidades(clase):
    return [e for e in ventana.document.doc.modelspace() if (meta(e) or {}).get("kind") == clase]


def contexto_actual():
    from types import SimpleNamespace
    return SimpleNamespace(document=ventana.document, execute=ventana.history.execute)


# Se altera un dato fuente a propósito; no es un fallo espontáneo del dibujo válido.
antes = deepcopy(estado_modelo())
profundidad = ventana.history.depth
escribir("-BLOQUE")
escribir("recinto")
escribir("22,2")
assert original_pilar["id"] in ventana.command_line.history.toPlainText()
assert "Revise el pilar" in ventana.command_line.history.toPlainText()
assert estado_modelo() == antes and ventana.history.depth == profundidad
assert not entidades("furniture")
captura("01_pilar_rechazado.png")
QTest.keyClick(ventana.command_line.input, Qt.Key_Escape)
esperar()
pilar = entidades("column")[0]
transacciones.apply_architectural_change(
    contexto_actual(), columnas.EditColumnCommand(pilar, {"height": 3}), kind="column")
esperar()
antes = deepcopy(estado_modelo())
profundidad = ventana.history.depth
escribir("-BLOQUE")
escribir("recinto")
escribir("22,2")
assert entidades("furniture") and ventana.history.depth == profundidad + 1
identidades = {meta(e)["id"] for e in entidades("furniture")}
despues = deepcopy(estado_modelo(recursos_estables=False))
escribir("U")
assert estado_modelo() == antes
escribir("REDO")
if estado_modelo(recursos_estables=False) != despues:
    (salida / "DIFERENCIAS_REHACER.json").write_text(json.dumps(
        {"esperado": despues, "actual": estado_modelo(recursos_estables=False)},
        default=str, indent=2))
    raise AssertionError("El estado no coincide después de Rehacer; véase DIFERENCIAS_REHACER.json")
assert {meta(e)["id"] for e in entidades("furniture")} == identidades
captura("02_bano_reparado.png")

escribir("-MEMORIACARP")
for _ in range(30):
    if getattr(ventana.tools.tool, "_campos_texto", None) is None:
        break
    escribir("")
else:
    raise AssertionError("La ficha textual de memoria no termina")
escribir("0,10")
planos = modulo(spec, "memoria_plano")
assert len(planos.planos(ventana.document.doc)) == 1
objetivo = entidades("opening")[-1]
identidad = meta(objetivo)["id"]
memoria = modulo(spec, "memoria_carpinteria")
medir = memoria.medir


def sin_manilla(muro, registro):
    medidas = medir(muro, registro)
    if registro["id"] == identidad:
        medidas["plantillas"] = [p for p in medidas["plantillas"] if p["role"] != "handle"]
    return medidas


antes = deepcopy(estado_modelo())
profundidad = ventana.history.depth
ventana.viewport.view.zoom_extents(-1, 7, 11, 20)
ventana.regen_in_memory()
esperar()
with patch.object(memoria, "medir", sin_manilla):
    escribir("MEMORIACARP")
    escribir("Actualizar")
assert identidad in ventana.command_line.history.toPlainText()
assert "no se puede formar su memoria" in ventana.command_line.history.toPlainText()
assert estado_modelo() == antes and ventana.history.depth == profundidad
captura("03_memoria_rechazada.png")

# Con la fuente válida, el mismo actualizador cambia el plano en un solo Deshacer.
transacciones.apply_architectural_change(
    contexto_actual(), arquitectura.edit_opening(objetivo, width=1.085), kind="opening")
esperar()
assert planos.avisos(ventana.document.doc)
antes = deepcopy(estado(spec, ventana.document))
profundidad = ventana.history.depth
escribir("MEMORIACARP")
escribir("Actualizar")
assert not planos.avisos(ventana.document.doc)
assert ventana.history.depth == profundidad + 1
despues = deepcopy(estado(spec, ventana.document))
escribir("U")
assert estado(spec, ventana.document) == antes
escribir("REDO")
if estado(spec, ventana.document) != despues:
    (salida / "DIFERENCIAS_REHACER.json").write_text(json.dumps(
        {"esperado": despues, "actual": estado(spec, ventana.document)}, default=str, indent=2))
    raise AssertionError("El estado no coincide después de Rehacer; véase DIFERENCIAS_REHACER.json")
captura("04_memoria_actualizada.png")
ruta = salida / "modelo_reparado.dxf"
ventana.document.save_as(ruta)
fuentes = {meta(e)["id"]: meta(e) for e in ventana.document.doc.modelspace()
           if (meta(e) or {}).get("kind") in ("opening", "column", "furniture", "space")}
catalogo = deepcopy(modulo(spec, "memoria_modelo").catalogo(ventana.document.doc)[1])
abrir(ruta)
assert fuentes == {meta(e)["id"]: meta(e) for e in ventana.document.doc.modelspace()
                   if (meta(e) or {}).get("kind") in ("opening", "column", "furniture", "space")}
assert modulo(spec, "memoria_modelo").catalogo(ventana.document.doc)[1] == catalogo
assert not planos.avisos(ventana.document.doc)
assert not errores
(salida / "CONSOLA.txt").write_text(ventana.command_line.history.toPlainText())
resultado = {"version": spec.version, "perfil": os.environ["ARQ_PERFIL"],
             "qt": aplicacion.platformName(), "opengl_valido": ventana.viewport.isValid(),
             "pilar_rechazado_sin_cambios": True, "pilar_identificado": original_pilar["id"],
             "memoria_rechazada_sin_cambios": True, "carpinteria_identificada": identidad,
             "errores_inducidos": ["Pilar sin height", "Medición sin piezas de manilla"],
             "amueblado_un_deshacer": True, "memoria_un_deshacer": True,
             "identidades_conservadas": True, "dxf_reabierto": True, "errores_qt": errores}
(salida / "RESULTADO.json").write_text(json.dumps(resultado, ensure_ascii=False, indent=2) + "\n")
ventana.document.dirty = False
ventana.close()
print(json.dumps(resultado, ensure_ascii=False), flush=True)
