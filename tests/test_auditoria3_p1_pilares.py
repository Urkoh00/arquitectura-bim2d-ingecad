# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: editar a altura fija purga vínculos y el doble clic conserva definición de pilar.
from copy import deepcopy
from types import SimpleNamespace

import ezdxf

from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo
from tests.test_auditoria3_p1_partir import muro_de_prueba

plugin = integracion.plugin


def pilar_de_prueba(plugin):
    sesion, muro = muro_de_prueba(plugin, "nivel")
    datos_muro = sesion.meta(muro)
    valores = {
        "shape": "rect",
        "width": 0.3,
        "depth": 0.4,
        "height": 3,
        "base": 0.15,
        "name": "Pilar de ensayo",
        "cover": 0.04,
        "cover_material": "Partición local",
        "insulation_mode": "con",
        "insulation_thickness": 0.06,
        "insulation_material": "Aislante de ensayo",
    }
    valores.update(
        {
            k: datos_muro[k]
            for k in modulo(plugin, "wall_constraints").KEYS
            if k in datos_muro
        }
    )
    crear = modulo(plugin, "columns").column_command((2, 1), valores)
    modulo(plugin, "transactions").apply_architectural_change(
        sesion.tool("MURO").ctx, crear, kind="column"
    )
    return sesion, crear.entity


def test_editar_pilar_a_fijo_retira_todos_los_desfases_y_limites(plugin, tmp_path):
    sesion, pilar = pilar_de_prueba(plugin)
    datos = sesion.meta(pilar)
    # Referencia inactiva que pudo quedar de una edición anterior. Pasar a fijo
    # debe retirarla, además del desfase válido del modo entre niveles.
    datos["roof_id"] = "limite_anterior"
    modulo(plugin, "architectural")._xdata(
        sesion.document.doc.modelspace(), pilar, datos
    )
    antes = deepcopy(sesion.meta(pilar))
    profundidad = sesion.history.depth
    cambio = modulo(plugin, "columns").EditColumnCommand(
        pilar, {"height_constraint": "fixed", "height": 2.6}
    )
    modulo(plugin, "transactions").apply_architectural_change(
        sesion.tool("MURO").ctx, cambio, kind="column"
    )
    despues = sesion.meta(pilar)
    assert sesion.history.depth == profundidad + 1
    assert despues["id"] == antes["id"] and despues["center"] == antes["center"]
    assert not {
        "top_level_id",
        "top_offset",
        "base_offset",
        "roof_id",
        "top_reference",
        "top_slab_id",
    }.intersection(despues)
    assert despues["height_constraint"] == "fixed" and despues["height"] == 2.6
    ruta = tmp_path / "pilar_fijo.dxf"
    sesion.document.doc.saveas(ruta)
    releido = ezdxf.readfile(ruta).entitydb[pilar.dxf.handle]
    assert modulo(plugin, "architectural").metadata(releido) == despues
    sesion.history.undo()
    assert sesion.meta(pilar) == antes
    sesion.history.redo()
    assert sesion.meta(pilar) == despues


def test_crear_similar_repite_recubrimiento_y_restriccion_sin_reutilizar_identidad(plugin):
    sesion, pilar = pilar_de_prueba(plugin)
    antes = deepcopy(sesion.meta(pilar))
    herramientas = []
    contexto = SimpleNamespace(
        document=sesion.document,
        start_tool=lambda nombre: herramientas.append(sesion.tool(nombre)),
    )
    doble = modulo(plugin, "double_click")
    assert doble.crear_similar(contexto, pilar)
    herramienta = herramientas[0]
    claves = (
        *modulo(plugin, "wall_constraints").KEYS,
        *modulo(plugin, "recubrimientos_pilar").CAMPOS,
    )
    assert {k: herramienta.values[k] for k in claves if k in herramienta.values} == {
        k: antes[k] for k in claves if k in antes
    }
    assert doble.preset("PILAR") is None
    profundidad = sesion.history.depth
    antes_contrato = modulo(plugin, "exchange").build(sesion.document.doc)
    herramienta.on_point((4, 1))
    assert sesion.history.depth == profundidad + 1, sesion.out
    nuevo = next(
        e
        for e in sesion.document.doc.modelspace()
        if (sesion.meta(e) or {}).get("kind") == "column"
        and sesion.meta(e)["id"] != antes["id"]
    )
    datos = sesion.meta(nuevo)
    assert datos["center"] == [4, 1]
    assert {k: datos[k] for k in claves if k in datos} == {
        k: antes[k] for k in claves if k in antes
    }
    assert datos["height"] == antes["height"]
    assert sesion.meta(pilar) == antes
    despues = modulo(plugin, "exchange").build(sesion.document.doc)
    sesion.history.undo()
    assert nuevo not in list(sesion.document.doc.modelspace())
    assert modulo(plugin, "exchange").build(sesion.document.doc) == antes_contrato
    sesion.history.redo()
    assert modulo(plugin, "exchange").build(sesion.document.doc) == despues
