# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: M3 — editar una cota (separación entre dos ejes) de la rejilla
#   eligiendo a qué lado afecta el cambio (siguiente, anterior o repartir),
#   en un solo Deshacer y regenerando burbujas, ejes y cotas.
import math

import pytest

from tests.test_ingecad_integration import plugin  # noqa: F401
from tests.test_wall_tools import Session
from tests.escenarios_r27 import modulo


def _construir(plugin, x="2x5", y="2x4"):
    sesion = Session(plugin)
    grids = modulo(plugin, "grids")
    tx = modulo(plugin, "transactions")
    ctx = sesion.tool("MURO").ctx
    tx.apply_architectural_change(
        ctx, grids.create_grid((0.0, 0.0), {"x": x, "y": y}), kind="column")
    gid = next(m["grid_id"] for _e, m in grids.axes(sesion.document.doc))
    return sesion, grids, tx, ctx, gid


def _posiciones(sesion, grids, familia):
    doc = sesion.document.doc
    if familia == "U":  # ejes verticales: su posición es la X
        valores = [grids.endpoints(e)[0][0] for e, m in grids.axes(doc) if m["family"] == familia]
    else:               # ejes horizontales: su posición es la Y
        valores = [grids.endpoints(e)[0][1] for e, m in grids.axes(doc) if m["family"] == familia]
    return sorted(valores)


def _extremos_x(sesion, grids, familia="V"):
    doc = sesion.document.doc
    xs = [x for e, m in grids.axes(doc) if m["family"] == familia for x in (grids.endpoints(e)[0][0], grids.endpoints(e)[1][0])]
    return min(xs), max(xs)


def test_lado_siguiente_mueve_los_ejes_posteriores(plugin):
    sesion, grids, tx, ctx, gid = _construir(plugin)
    assert _posiciones(sesion, grids, "U") == pytest.approx([0.0, 5.0, 10.0])
    cambio = grids.resize_gap(sesion.document.doc, gid, "U", 0, 7.0, "siguiente")
    tx.apply_architectural_change(ctx, cambio, kind="column")
    assert _posiciones(sesion, grids, "U") == pytest.approx([0.0, 7.0, 12.0])
    # La familia perpendicular no cambia de posición.
    assert _posiciones(sesion, grids, "V") == pytest.approx([0.0, 4.0, 8.0])


def test_lado_anterior_mueve_los_ejes_previos(plugin):
    sesion, grids, tx, ctx, gid = _construir(plugin)
    cambio = grids.resize_gap(sesion.document.doc, gid, "U", 0, 7.0, "anterior")
    tx.apply_architectural_change(ctx, cambio, kind="column")
    assert _posiciones(sesion, grids, "U") == pytest.approx([-2.0, 5.0, 10.0])
    assert _posiciones(sesion, grids, "V") == pytest.approx([0.0, 4.0, 8.0])


def test_repartir_mantiene_fijos_los_extremos(plugin):
    sesion, grids, tx, ctx, gid = _construir(plugin)
    cambio = grids.resize_gap(sesion.document.doc, gid, "U", 0, 7.0, "repartir")
    tx.apply_architectural_change(ctx, cambio, kind="column")
    # El vano 0 pasa a 7; el otro (5) absorbe el resto para mantener el total 10.
    assert _posiciones(sesion, grids, "U") == pytest.approx([0.0, 7.0, 10.0])


def test_editar_cota_en_y_tambien_funciona(plugin):
    sesion, grids, tx, ctx, gid = _construir(plugin)
    cambio = grids.resize_gap(sesion.document.doc, gid, "V", 1, 6.0, "siguiente")
    tx.apply_architectural_change(ctx, cambio, kind="column")
    assert _posiciones(sesion, grids, "V") == pytest.approx([0.0, 4.0, 10.0])
    assert _posiciones(sesion, grids, "U") == pytest.approx([0.0, 5.0, 10.0])


def test_un_solo_deshacer_restaura_por_completo(plugin):
    sesion, grids, tx, ctx, gid = _construir(plugin)
    antes = _posiciones(sesion, grids, "U")
    cambio = grids.resize_gap(sesion.document.doc, gid, "U", 1, 9.0, "siguiente")
    tx.apply_architectural_change(ctx, cambio, kind="column")
    assert _posiciones(sesion, grids, "U") == pytest.approx([0.0, 5.0, 14.0])
    sesion.history.undo()
    assert _posiciones(sesion, grids, "U") == pytest.approx(antes)
    sesion.history.redo()
    assert _posiciones(sesion, grids, "U") == pytest.approx([0.0, 5.0, 14.0])


def test_la_cota_dibujada_lleva_familia_y_vano(plugin):
    sesion, grids, _tx, _ctx, _gid = _construir(plugin)
    doc = sesion.document.doc
    vanos = [m for e, m in [(e, grids.metadata(e)) for e in doc.modelspace()]
             if (m or {}).get("role") == "dimension" and "gap" in (m or {})]
    # Dos familias con dos vanos cada una.
    assert {(m["family"], m["gap"]) for m in vanos} == {("U", 0), ("U", 1), ("V", 0), ("V", 1)}


def test_separacion_no_positiva_se_rechaza(plugin):
    sesion, grids, _tx, _ctx, gid = _construir(plugin)
    for malo in (0.0, -3.0, float("inf"), float("nan")):
        with pytest.raises(ValueError):
            grids.resize_gap(sesion.document.doc, gid, "U", 0, malo, "siguiente")


def test_editarcota_pertenece_al_perfil_planos(plugin):
    perfiles = modulo(plugin, "perfiles")
    assert perfiles.disponible("EDITARCOTA", "planos")
    assert perfiles.PUBLICADOS == perfiles.ORDEN


def test_orden_editarcota_registrada(plugin):
    assert "EDITARCOTA" in plugin.tools


def test_tool_editarcota_designa_dos_ejes_y_aplica(plugin):
    sesion, grids, _tx, _ctx, _gid = _construir(plugin)
    t = sesion.tool("EDITARCOTA")
    t.on_point((0.0, 2.0))   # eje U índice 0 (x=0)
    t.on_point((5.0, 2.0))   # eje U índice 1 (x=5)
    t.on_option("8")          # nueva separación 8 m, lado por defecto: siguiente
    assert _posiciones(sesion, grids, "U") == pytest.approx([0.0, 8.0, 13.0])
