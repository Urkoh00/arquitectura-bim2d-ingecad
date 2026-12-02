# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: el trazo evita las burbujas sin perder ejes, pilares, cotas ni edición por lado.
import math
from copy import deepcopy

import ezdxf
import pytest
from ezdxf.math import Matrix44

from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo
from tests.test_wall_tools import Session

plugin = integracion.plugin


def construir(plugin, angulo=0, **opciones):
    sesion = Session(plugin)
    rejilla = modulo(plugin, "grids")
    ctx = sesion.tool("MURO").ctx
    cambios = modulo(plugin, "transactions")
    cambios.apply_architectural_change(
        ctx,
        rejilla.create_grid(
            (10, 20), {"x": "5 5", "y": "4 4", "angle": angulo, **opciones}
        ),
        kind="column",
    )
    return sesion, rejilla, ctx, cambios


def comprobar_trazo(rejilla, dibujo):
    for entidad, registro in rejilla.axes(dibujo):
        visibles = [tuple(p) for p in entidad.get_points("xy")]
        originales = rejilla.endpoints(entidad)
        for activo, punto, centro in zip(registro["ends"], visibles, originales):
            distancia = math.dist(punto, centro)
            if activo:
                assert distancia > registro["radius"]
            else:
                assert distancia == pytest.approx(0)
        assert math.dist(*visibles) < math.dist(*originales)


@pytest.mark.parametrize("angulo", [0, 30])
def test_trazo_recortado_y_referencia_original_identica(plugin, angulo):
    sesion, rejilla, _ctx, _cambios = construir(plugin, angulo)
    comprobar_trazo(rejilla, sesion.document.doc)
    esperados = rejilla.grid_geometry(
        (10, 20), {"x": "5 5", "y": "4 4", "angle": angulo}
    )
    for (entidad, _registro), extremos in zip(
        rejilla.axes(sesion.document.doc), esperados
    ):
        for real, esperado in zip(rejilla.endpoints(entidad), extremos):
            assert real == pytest.approx(esperado)


@pytest.mark.parametrize("lado", ["siguiente", "anterior", "repartir"])
def test_edicion_conserva_lado_pilar_cotas_y_un_deshacer(plugin, lado):
    sesion, rejilla, ctx, cambios = construir(plugin, 30)
    assert rejilla.place_columns(
        ctx,
        {"shape": "rect", "width": 0.3, "depth": 0.4, "height": 3, "base": 0},
        selected={0},
    )
    pilar = next(
        e
        for e in sesion.document.doc.modelspace()
        if (rejilla.metadata(e) or {}).get("kind") == "column"
    )
    antes = deepcopy(rejilla.metadata(pilar))
    ejes = rejilla.snapshot(sesion.document.doc)
    rejilla_id = rejilla.axes(sesion.document.doc)[0][1]["grid_id"]
    profundidad = sesion.history.depth
    cambios.apply_architectural_change(
        ctx,
        rejilla.resize_gap(sesion.document.doc, rejilla_id, "U", 0, 6, lado),
        kind="column",
    )
    assert sesion.history.depth == profundidad + 1
    _valores, miembros, _origen, _x, _y, posiciones = rejilla.spacing_values(
        sesion.document.doc, rejilla_id
    )
    assert posiciones["U"][1] - posiciones["U"][0] == pytest.approx(6)
    extremo_fijo = 0 if lado == "siguiente" else -1
    entidad = miembros["U"][extremo_fijo][0]
    if lado != "repartir":
        assert rejilla.endpoints(entidad) == ejes[rejilla.metadata(entidad)["id"]]
    assert rejilla.metadata(pilar)["grid_link"]["u"] == antes["grid_link"]["u"]
    assert any(
        (rejilla.metadata(e) or {}).get("role") == "dimension"
        for e in sesion.document.doc.modelspace()
    )
    comprobar_trazo(rejilla, sesion.document.doc)
    sesion.history.undo()
    assert rejilla.metadata(pilar) == antes
    assert rejilla.snapshot(sesion.document.doc) == ejes
    sesion.history.redo()
    comprobar_trazo(rejilla, sesion.document.doc)


def test_guardar_reabrir_regenerar_y_transformar_conserva_referencia(plugin, tmp_path):
    sesion, rejilla, ctx, cambios = construir(plugin, start=False)
    ruta = tmp_path / "rejilla.dxf"
    sesion.document.doc.saveas(ruta)
    dibujo = ezdxf.readfile(ruta)
    comprobar_trazo(rejilla, dibujo)
    assert rejilla.snapshot(dibujo) == rejilla.snapshot(sesion.document.doc)
    entidad, _registro = rejilla.axes(sesion.document.doc)[0]
    anteriores = rejilla.endpoints(entidad)
    matriz = Matrix44.chain(Matrix44.scale(2), Matrix44.translate(3, -4, 0))
    entidad.transform(matriz)
    for real, anterior in zip(rejilla.endpoints(entidad), anteriores):
        assert real == pytest.approx(tuple(matriz.transform((*anterior, 0)))[:2])
    antes = rejilla.snapshot(sesion.document.doc)
    cambios.apply_architectural_change(ctx, rejilla.RegenerateGrid(), kind="column")
    assert rejilla.snapshot(sesion.document.doc) == antes
    comprobar_trazo(rejilla, sesion.document.doc)


def test_rotulo_largo_no_es_atravesado_por_el_eje(plugin):
    from ezdxf import bbox

    sesion, rejilla, _ctx, _cambios = construir(plugin, prefix="EJE-REFERENCIA-")
    entidad, registro = next(
        (e, m) for e, m in rejilla.axes(sesion.document.doc) if m["family"] == "V"
    )
    inicio = rejilla.endpoints(entidad)[0]
    textos = [
        e
        for e in sesion.document.doc.modelspace()
        if e.dxftype() == "TEXT"
        and (rejilla.metadata(e) or {}).get("axis_id") == registro["id"]
    ]
    texto = min(textos, key=lambda e: math.dist(tuple(e.dxf.align_point)[:2], inicio))
    caja = bbox.extents([texto])
    assert next(iter(entidad.get_points("xy")))[0] > caja.extmax.x
