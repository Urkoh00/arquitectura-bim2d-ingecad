# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: el alcance real de las vistas determina su obsolescencia sin alterar el modelo.
import ast
from copy import deepcopy
from pathlib import Path

import pytest

from tests import test_ingecad_integration as anfitrion
from tests.escenarios_r27 import modulo
from tests.test_vistas_arq import _anclas, _detalles, casa

plugin = anfitrion.plugin


def crear_vista(sesion, tipo="seccion", p=(-1.0, 2.0), q=(7.0, 2.0), profundidad=5.0):
    modulo_vistas = modulo(sesion.plugin, "vistas_arq")
    datos = {
        "tipo": tipo,
        "nombre": "R32",
        "p": list(p),
        "q": list(q),
        "lado": [p[0], p[1] + 1.0],
        "profundidad": profundidad,
        "insert": [20.0, 0.0],
    }
    cambio = modulo_vistas.generar(sesion.tool("SECCIONARQ").ctx, datos)
    return cambio.ancla


def estado(sesion, ancla):
    return modulo(sesion.plugin, "vistas_estado").estado(sesion.document.doc, sesion.meta(ancla))


@pytest.mark.parametrize("tipo", ["seccion", "alzado"])
def test_generar_guarda_huella_y_dependencias_de_su_alcance(plugin, tipo):
    sesion = casa(plugin)
    antes = modulo(plugin, "exchange").build(sesion.document.doc)
    ancla = crear_vista(sesion, tipo)
    datos = sesion.meta(ancla)
    assert len(datos["input_fingerprint"]) == 64
    assert datos["dependency_ids"] and datos["scope"]["element_ids"]
    assert estado(sesion, ancla)["estado"] == "al día"
    assert modulo(plugin, "exchange").build(sesion.document.doc) == antes


@pytest.mark.parametrize("tipo", ["seccion", "alzado"])
@pytest.mark.parametrize("elemento", ["wall", "opening", "slab"])
def test_edicion_dentro_del_alcance_se_detecta_sin_escribir_la_vista(plugin, tipo, elemento):
    sesion = casa(plugin)
    ancla = crear_vista(sesion, tipo, p=(-1.0, -1.0), q=(7.0, -1.0))
    registro = deepcopy(sesion.meta(ancla))
    entidad = next(
        e
        for e in sesion.document.doc.modelspace()
        if (sesion.meta(e) or {}).get("kind") == elemento
    )
    datos = sesion.meta(entidad)
    v10 = modulo(plugin, "architectural_v10")
    if elemento == "wall":
        cambio = v10.edit_wall(entidad, height=datos["height"] + 0.5)
    elif elemento == "opening":
        cambio = v10.edit_opening(entidad, height=datos["height"] - 0.2)
    else:
        cambio = modulo(plugin, "slabs").EditSlab(entidad, dict(datos, base=datos["base"] + 0.5))
    sesion.history.execute(cambio)
    profundidad_historial = sesion.history.depth
    assert estado(sesion, ancla)["estado"] == "obsoleta"
    assert sesion.meta(ancla) == registro
    assert sesion.history.depth == profundidad_historial
    sesion.history.undo()
    assert estado(sesion, ancla)["estado"] == "al día"
    sesion.history.redo()
    assert estado(sesion, ancla)["estado"] == "obsoleta"


def test_fuera_de_la_franja_o_profundidad_no_invalida_y_un_nuevo_elemento_dentro_si(plugin):
    sesion = casa(plugin)
    ancla = crear_vista(sesion, p=(-1.0, -1.0), q=(7.0, -1.0), profundidad=6.0)
    v10 = modulo(plugin, "architectural_v10")
    for a, b in (((30.0, 2.0), (34.0, 2.0)), ((1.0, 30.0), (4.0, 30.0))):
        sesion.history.execute(v10.create_wall(a, b, 0.2))
        assert estado(sesion, ancla)["estado"] == "al día"
    sesion.history.execute(v10.create_wall((1.0, 1.0), (4.0, 1.0), 0.2))
    assert estado(sesion, ancla)["estado"] == "obsoleta"


def test_cota_de_nivel_en_alcance_si_y_nivel_alejado_no(plugin):
    sesion = casa(plugin)
    niveles = modulo(plugin, "levels")
    catalogo = niveles.load(sesion.document)
    catalogo["levels"].extend(
        [
            {"id": "nivel-referencia-intermedia", "name": "Intermedio", "elevation": 1.5},
            {"id": "nivel-alejado", "name": "Fuera de la vista", "elevation": 100.0},
        ]
    )
    niveles.apply(sesion.tool("SECCIONARQ").ctx, catalogo)
    ancla = crear_vista(sesion)
    otro = deepcopy(catalogo)
    otro["levels"][-1]["elevation"] = 101.0
    sesion.history.execute(niveles.StoreCatalog(otro))
    assert estado(sesion, ancla)["estado"] == "al día"
    otro["levels"][-2]["elevation"] = 1.8
    sesion.history.execute(niveles.StoreCatalog(otro))
    assert estado(sesion, ancla)["estado"] == "obsoleta"


def test_actualizar_solo_obsoletas_conserva_identidad_y_un_solo_deshacer(plugin):
    sesion = casa(plugin)
    ancla = crear_vista(sesion)
    otra = crear_vista(sesion, p=(40.0, 40.0), q=(48.0, 40.0))
    datos = deepcopy(sesion.meta(ancla))
    detalles = [e.dxf.handle for e in _detalles(sesion, datos["id"])]
    detalles_otra = [e.dxf.handle for e in _detalles(sesion, sesion.meta(otra)["id"])]
    muro = next(
        entidad for ident, entidad in sesion.walls().items() if ident in datos["dependency_ids"]
    )
    sesion.history.execute(modulo(plugin, "architectural_v10").edit_wall(muro, height=4.0))
    assert estado(sesion, ancla)["estado"] == "obsoleta"
    historial = sesion.history.depth
    cambios = modulo(plugin, "vistas_arq").actualizar(
        sesion.tool("SECCIONARQ").ctx, solo_obsoletas=True
    )
    assert len(cambios) == 1 and sesion.history.depth == historial + 1
    assert sesion.meta(ancla)["id"] == datos["id"]
    assert estado(sesion, ancla)["estado"] == "al día"
    assert [e.dxf.handle for e in _detalles(sesion, sesion.meta(otra)["id"])] == detalles_otra
    sesion.history.undo()
    assert sesion.meta(ancla) == datos
    assert estado(sesion, ancla)["estado"] == "obsoleta"
    assert [e.dxf.handle for e in _detalles(sesion, datos["id"])] == detalles
    sesion.history.redo()
    assert estado(sesion, ancla)["estado"] == "al día"
    assert len(_anclas(sesion)) == 2


def test_huella_canonica_no_redondea_y_rechaza_no_finitos(plugin):
    sesion = casa(plugin)
    ancla = crear_vista(sesion)
    modulo_estado = modulo(plugin, "vistas_estado")
    lectura = modulo_estado.contexto(sesion.document.doc)
    datos = sesion.meta(ancla)
    original = modulo_estado.entrada(sesion.document.doc, datos, lectura)["input_fingerprint"]
    identificador = next(ident for ident in sesion.walls() if ident in datos["dependency_ids"])
    lectura["fuentes"][identificador]["height"] += 1e-12
    assert (
        modulo_estado.entrada(sesion.document.doc, datos, lectura)["input_fingerprint"] != original
    )
    lectura["fuentes"][identificador]["height"] = float("nan")
    with pytest.raises(ValueError):
        modulo_estado.entrada(sesion.document.doc, datos, lectura)
    arbol = ast.parse((Path(__file__).parents[1] / "arquitectura_ingecad/vistas_estado.py").read_text())
    assert not any(
        isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "round"
        for n in ast.walk(arbol)
    )


def test_editar_pilar_y_eliminar_elemento_del_alcance_invalida(plugin):
    sesion = casa(plugin)
    columnas = modulo(plugin, "columns")
    valores = modulo(plugin, "parameters_arq").load_defaults(sesion.document)["column"]
    sesion.history.execute(columnas.column_command((3.0, 3.0), valores))
    ancla = crear_vista(sesion)
    pilar = next(
        e
        for e in sesion.document.doc.modelspace()
        if (sesion.meta(e) or {}).get("kind") == "column"
    )
    assert sesion.meta(pilar)["id"] in sesion.meta(ancla)["dependency_ids"]
    cambio = dict(sesion.meta(pilar), height=4.0)
    sesion.history.execute(columnas.EditColumnCommand(pilar, cambio))
    assert estado(sesion, ancla)["estado"] == "obsoleta"
    sesion.history.undo()
    assert estado(sesion, ancla)["estado"] == "al día"
    from core.actions import EraseCommand

    sesion.history.execute(EraseCommand([pilar]))
    assert estado(sesion, ancla)["estado"] == "obsoleta"


def test_huella_independiente_del_orden_de_entidades_y_estado_sin_falso_al_dia(plugin):
    sesion = casa(plugin)
    ancla = crear_vista(sesion)
    modulo_estado = modulo(plugin, "vistas_estado")
    lectura = modulo_estado.contexto(sesion.document.doc)
    datos = sesion.meta(ancla)
    lectura["elementos"].reverse()
    lectura["fuentes"] = dict(reversed(list(lectura["fuentes"].items())))
    assert (
        modulo_estado.entrada(sesion.document.doc, datos, lectura)["input_fingerprint"]
        == (datos["input_fingerprint"])
    )
    invalido = dict(datos, p=[float("nan"), 0.0])
    diagnostico = modulo_estado.estado(sesion.document.doc, invalido, lectura)
    assert diagnostico["estado"] == "obsoleta" and diagnostico["motivo"]
