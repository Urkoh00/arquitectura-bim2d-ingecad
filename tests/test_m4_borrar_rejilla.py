# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: M4 — borrar la rejilla completa de una vez (por su capa), sin designar
#   elemento a elemento; no afecta a otras capas ni a los pilares vinculados; con
#   varias rejillas se elige cuál o todas. Un solo Deshacer.
import pytest

from tests.test_ingecad_integration import plugin  # noqa: F401
from tests.test_wall_tools import Session
from tests.escenarios_r27 import modulo


def _construir(plugin, origen=(0.0, 0.0), x="2x5", y="2x4"):
    sesion = Session(plugin)
    grids = modulo(plugin, "grids")
    tx = modulo(plugin, "transactions")
    ctx = sesion.tool("MURO").ctx
    tx.apply_architectural_change(ctx, grids.create_grid(origen, {"x": x, "y": y}), kind="column")
    return sesion, grids, tx, ctx


def _capa_ejes(sesion, grids):
    return [e for e in sesion.document.doc.modelspace() if e.dxf.layer == grids.LAYER]


def test_borra_toda_la_capa_de_la_rejilla(plugin):
    sesion, grids, tx, ctx = _construir(plugin)
    antes = len(_capa_ejes(sesion, grids))
    assert antes > 0
    cambio = grids.delete_grid(sesion.document.doc)
    tx.apply_architectural_change(ctx, cambio, kind="column")
    assert _capa_ejes(sesion, grids) == []


def test_un_solo_deshacer_restaura_la_rejilla(plugin):
    sesion, grids, tx, ctx = _construir(plugin)
    antes = len(_capa_ejes(sesion, grids))
    cambio = grids.delete_grid(sesion.document.doc)
    tx.apply_architectural_change(ctx, cambio, kind="column")
    assert _capa_ejes(sesion, grids) == []
    sesion.history.undo()
    assert len(_capa_ejes(sesion, grids)) == antes
    sesion.history.redo()
    assert _capa_ejes(sesion, grids) == []


def test_no_borra_otras_capas(plugin):
    sesion, grids, tx, ctx = _construir(plugin)
    # Una entidad en otra capa debe sobrevivir.
    from core.actions import AddEntityCommand
    from core.layers import NewLayerCommand
    sesion.history.execute(NewLayerCommand("OTRA-CAPA"))
    def factory(msp):
        return msp.add_lwpolyline([(50.0, 50.0), (60.0, 55.0)])
    sesion.history.execute(AddEntityCommand("ensayo", factory, layer="OTRA-CAPA"))
    cambio = grids.delete_grid(sesion.document.doc)
    tx.apply_architectural_change(ctx, cambio, kind="column")
    otras = [e for e in sesion.document.doc.modelspace() if e.dxf.layer == "OTRA-CAPA"]
    assert len(otras) == 1


def test_no_borra_los_pilares_vinculados(plugin):
    sesion, grids, tx, ctx = _construir(plugin)
    assert grids.place_columns(ctx, {"shape": "rect", "width": 0.3, "depth": 0.4,
                                     "height": 3.0, "base": 0.0}, selected={0})
    pilares_antes = [e for e in sesion.document.doc.modelspace()
                     if (grids.metadata(e) or {}).get("kind") == "column"]
    assert pilares_antes
    cambio = grids.delete_grid(sesion.document.doc)
    tx.apply_architectural_change(ctx, cambio, kind="column")
    pilares = [e for e in sesion.document.doc.modelspace()
               if (grids.metadata(e) or {}).get("kind") == "column"]
    assert len(pilares) == len(pilares_antes)


def test_borrar_una_rejilla_entre_varias_conserva_las_demas(plugin):
    sesion, grids, tx, ctx = _construir(plugin)
    gid1 = next(m["grid_id"] for _e, m in grids.axes(sesion.document.doc))
    tx.apply_architectural_change(ctx, grids.create_grid((100.0, 0.0), {"x": "1x5", "y": "1x5"}), kind="column")
    assert len(grids.grid_ids(sesion.document.doc)) == 2
    cambio = grids.delete_grid(sesion.document.doc, gid1)
    tx.apply_architectural_change(ctx, cambio, kind="column")
    restantes = grids.grid_ids(sesion.document.doc)
    assert restantes and gid1 not in restantes
    # La rejilla superviviente conserva sus cotas y burbujas regeneradas.
    assert any((grids.metadata(e) or {}).get("role") == "dimension"
               for e in sesion.document.doc.modelspace())


def test_sin_rejilla_avisa(plugin):
    sesion = Session(plugin)
    grids = modulo(plugin, "grids")
    with pytest.raises(ValueError):
        grids.delete_grid(sesion.document.doc)


def test_borrarrejilla_pertenece_al_perfil_planos(plugin):
    perfiles = modulo(plugin, "perfiles")
    assert perfiles.disponible("BORRARREJILLA", "planos")


def test_tool_borrarrejilla_con_una_rejilla_borra_al_iniciar(plugin):
    sesion, grids, _tx, _ctx = _construir(plugin)
    assert _capa_ejes(sesion, grids)
    sesion.tool("BORRARREJILLA")
    assert _capa_ejes(sesion, grids) == []


def test_tool_borrarrejilla_todas_con_varias(plugin):
    sesion, grids, tx, ctx = _construir(plugin)
    tx.apply_architectural_change(ctx, grids.create_grid((100.0, 0.0), {"x": "1x5", "y": "1x5"}), kind="column")
    t = sesion.tool("BORRARREJILLA")   # con dos rejillas pregunta
    assert _capa_ejes(sesion, grids)   # todavía no ha borrado nada
    t.on_option("todas")
    assert _capa_ejes(sesion, grids) == []
