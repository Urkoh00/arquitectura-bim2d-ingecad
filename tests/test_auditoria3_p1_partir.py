# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: partir y borrar tramos conserva composición, restricciones y datos de defensa.
from copy import deepcopy

import ezdxf
import pytest

from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo
from tests.test_wall_tools import Session

plugin = integracion.plugin


def muro_de_prueba(plugin, modo):
    sesion = Session(plugin)
    niveles = modulo(plugin, "levels")
    catalogo = niveles.load(sesion.document)
    ctx = sesion.tool("MURO").ctx
    cambios = modulo(plugin, "transactions")
    propiedades = {
        "name": "Muro de ensayo",
        "type_name": "Composición local",
        "material": "Hoja",
        "layers": [[0.1, "Hoja"], [0.05, "Aislante"], [0.15, "Hoja interior"]],
        "wall_role": "muros",
        "orden_capas": "exterior-interior",
        "cara_exterior": "izquierda",
    }
    if modo == "nivel":
        superior = "nivel_superior_ensayo"
        catalogo["levels"].append(
            {"id": superior, "name": "Superior", "elevation": 3.4}
        )
        sesion.history.execute(niveles.StoreCatalog(catalogo))
        forjado = modulo(plugin, "slabs").create(
            [(-1, -2), (10, -2), (10, 4), (-1, 4)],
            top=3.4,
            thickness=0.2,
            level_id=superior,
        )
        cambios.apply_architectural_change(ctx, forjado)
        propiedades.update(
            height_constraint="level",
            level_id=catalogo["active"],
            top_level_id=superior,
            top_offset=0.03,
            base_offset=0.15,
            top_reference="slab_underside",
            top_slab_id=sesion.meta(forjado.entity)["id"],
        )
    elif modo == "cubierta":
        fuente = modulo(plugin, "cubiertas").crear_fuente(
            [(-1, -2), (10, -2), (10, 4), (-1, 4)],
            nivel_id=catalogo["active"],
            desfase=3,
            pendiente=0.4,
        )
        cubierta = modulo(plugin, "cubiertas_cad").crear(fuente)
        cambios.apply_architectural_change(ctx, cubierta, kind="roof")
        propiedades.update(
            height_constraint="roof",
            level_id=catalogo["active"],
            roof_id=sesion.meta(cubierta.entity)["id"],
            base_offset=0.15,
        )
    elif modo == "defensa":
        propiedades.update(
            wall_category="defensa", defense_type="barandilla", void_ratio=0.43
        )
    orden = modulo(plugin, "architectural_v10").create_wall(
        (0, 0), (8, 0), 0.3, 1.1 if modo == "defensa" else 3, **propiedades
    )
    cambios.apply_architectural_change(ctx, orden)
    return sesion, orden.entity


@pytest.mark.parametrize("modo", ["fijo", "nivel", "cubierta", "defensa"])
@pytest.mark.parametrize("nombre", ["PARTEMURO", "BORRATRAMO"])
def test_segundo_tramo_conserva_datos_y_un_deshacer(plugin, modo, nombre, tmp_path):
    sesion, muro = muro_de_prueba(plugin, modo)
    cambios = modulo(plugin, "transactions")
    if nombre == "BORRATRAMO":
        for posicion in (3, 5):
            cruce = modulo(plugin, "architectural_v10").create_wall(
                (posicion, -1), (posicion, 1), 0.1, 3
            )
            cambios.apply_architectural_change(sesion.tool("MURO").ctx, cruce)
    original = deepcopy(sesion.meta(muro))
    intercambio = modulo(plugin, "exchange")
    antes = intercambio.build(sesion.document.doc)
    profundidad = sesion.history.depth
    herramienta = sesion.tool(nombre)
    if nombre == "PARTEMURO":
        herramienta.on_point((1, 0.15))
        herramienta.on_point((3, 0))
        herramienta.on_point((5, 0))
    else:
        herramienta.on_point((4, 0.15))
    assert sesion.history.depth == profundidad + 1, sesion.out
    segundo = next(e for e in sesion.walls().values() if sesion.meta(e)["a"] == [5, 0])
    datos = sesion.meta(segundo)
    assert datos["layers"] == original["layers"]
    claves = (
        *modulo(plugin, "wall_constraints").KEYS,
        "wall_role",
        "wall_category",
        "orden_capas",
        "cara_exterior",
        "defense_type",
        "void_ratio",
    )
    assert {k: datos[k] for k in claves if k in datos} == {
        k: original[k] for k in claves if k in original
    }
    assert datos["id"] != original["id"]
    despues = intercambio.build(sesion.document.doc)
    exportado = next(e for e in despues["elements"] if e["id"] == datos["id"])
    if modo != "defensa":
        assert [
            [capa["thickness"], capa["material"]]
            for capa in exportado["material_layers"]
        ] == original["layers"]
    else:
        assert exportado["params"]["void_ratio"] == original["void_ratio"]
    if modo in ("nivel", "cubierta"):
        resuelto = modulo(plugin, "wall_constraints").resolve(
            datos, modulo(plugin, "levels").load(sesion.document), sesion.document.doc
        )
        assert exportado["quantities"]["Height"] == pytest.approx(resuelto["height"])
    ruta = tmp_path / "tramos.dxf"
    sesion.document.doc.saveas(ruta)
    assert intercambio.build(ezdxf.readfile(ruta))["elements"] == despues["elements"]
    sesion.history.undo()
    assert intercambio.build(sesion.document.doc) == antes
    sesion.history.redo()
    assert intercambio.build(sesion.document.doc) == despues


def test_propiedades_para_segundo_tramo_no_comparten_listas(plugin):
    sesion, muro = muro_de_prueba(plugin, "fijo")
    datos = sesion.meta(muro)
    copia = modulo(plugin, "wall_tools")._props(datos)
    copia["layers"][0][1] = "Otro material"
    assert datos["layers"][0][1] == "Hoja"


@pytest.mark.parametrize("curvatura", [0.0, 1e-10])
def test_subtramo_recto_no_retiene_curvatura_del_original(
    plugin, monkeypatch, curvatura
):
    sesion = Session(plugin)
    orden = modulo(plugin, "architectural_v10").create_wall(
        (0, 0), (8, 0), 0.3, bulge=0.1
    )
    sesion.history.execute(orden)
    herramientas = modulo(plugin, "wall_tools")
    subtramo = herramientas.sub_wall

    def clasificar_tramo(datos, desde, hasta):
        inicio, final, bulge = subtramo(datos, desde, hasta)
        return inicio, final, curvatura if desde == 0 else bulge

    from importlib import import_module

    implementacion = import_module(herramientas.split_wall.__module__)
    monkeypatch.setattr(implementacion, "sub_wall", clasificar_tramo)
    ordenes, _mensaje = herramientas.split_wall(orden.entity, 3, 5)
    assert "bulge" not in ordenes[0].new_record
    assert all(punto[2] == 0 for punto in ordenes[0].new_points)
