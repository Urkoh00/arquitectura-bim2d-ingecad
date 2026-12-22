# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: v1.49.49: guías simétricas, círculos de guía y ESQUINAMURO (dos muros en L de una vez).
import math

import pytest

from arquitectura_ingecad import esquina_muros as E
from arquitectura_ingecad import guias as G
from arquitectura_ingecad.guias_tools import GuiaTool, GuiasTool
from tests.escenario_auditoria4 import Sesion
from tests.test_ingecad_integration import plugin  # noqa: F401  (fixture)
from tests.test_v14945_guias import _ctx, _guias
from tests.test_wall_tools import Session, _plan_union


@pytest.fixture(autouse=True)
def _valores_iniciales(monkeypatch):
    for nombre, valor in (("_grupo", "General"), ("_angulo", 0.0), ("_pendiente", 8.0),
                          ("_distancias", (1.0,)), ("_partes", 2), ("_simetrico", "8%"), ("_radio", 1.0)):
        monkeypatch.setattr(GuiaTool, nombre, valor)


# --- guías simétricas ---------------------------------------------------------------------------

def test_valor_simetrico_en_grados_o_en_pendiente():
    assert G.abertura_de_texto("30") == pytest.approx(30.0)
    assert G.abertura_de_texto("8%") == pytest.approx(math.degrees(math.atan(0.08)))
    assert G.abertura_de_texto(" 12,5 % ") == pytest.approx(math.degrees(math.atan(0.125)))
    for malo in ("", "0", "90", "-5", "x", "0%"):
        with pytest.raises(ValueError):
            G.abertura_de_texto(malo)


def test_simetricas_respecto_a_una_recta_por_un_punto():
    guias = G.simetricas(20.0, 30.0, (5.0, 2.0))
    assert [p for p, _g in guias] == [(5.0, 2.0), (5.0, 2.0)]
    assert [g for _p, g in guias] == pytest.approx([50.0, -10.0])


def test_orden_guia_simetricas_sobre_un_muro():
    with Sesion() as s:
        muro = s.muro((0.0, 0.0), (6.0, 0.0), 0.3)
        t = GuiaTool(_ctx(s, elegir=lambda p: muro))
        t.start()
        assert t.on_option("S") and t.wants_raw_text()
        assert t.on_option("8%")
        assert t.entity_picker
        t.on_point((3.0, 0.15))          # la referencia: la cara del muro
        assert not t.entity_picker
        t.on_point((3.0, 4.0))           # punto de paso
        guias = sorted(_guias(s), key=lambda g: g[1])
        a = math.degrees(math.atan(0.08))
        assert [g for _p, g in guias] == pytest.approx([-a, a])
        assert all(p == pytest.approx((3.0, 4.0)) for p, _g in guias)
        # Un solo Deshacer quita las dos.
        s.h.undo()
        assert _guias(s) == []


# --- círculos de guía ---------------------------------------------------------------------------

def _circulos(s, grupo=None):
    return [((e.dxf.center.x, e.dxf.center.y), e.dxf.radius) for e in G.del_grupo(s.d, grupo)
            if e.dxftype() == "CIRCLE"]


def test_circulo_por_punto_y_por_radio_escrito():
    with Sesion() as s:
        t = GuiaTool(_ctx(s))
        t.start()
        assert t.on_option("C")
        t.on_point((1.0, 1.0))
        t.on_point((4.0, 5.0))           # radio 5 por un punto
        t.on_point((10.0, 0.0))
        assert t.wants_raw_text()
        assert t.on_option("2,5")        # radio escrito
        assert sorted(_circulos(s)) == [((1.0, 1.0), pytest.approx(5.0)), ((10.0, 0.0), pytest.approx(2.5))]
        capa = {e.dxf.layer for e in G.del_grupo(s.d) if e.dxftype() == "CIRCLE"}
        assert capa == {"ARQ-GUIA-GENERAL"}
        assert all(G.es_guia(e) for e in G.del_grupo(s.d))
        with pytest.raises(ValueError):
            G.circulo((0.0, 0.0), 0.0)


def test_guias_cuenta_oculta_y_borra_tambien_los_circulos():
    with Sesion() as s:
        s.h.execute(G.crear(s.d, [((0.0, 0.0), 0.0)], "Estructura"))
        s.h.execute(G.crear_circulos(s.d, [G.circulo((0.0, 0.0), 2.0)], "Estructura"))
        assert G.resumen(s.d) == [("Estructura", 2, True)]
        t = GuiasTool(_ctx(s))
        t.start()
        t.on_option("B")
        t.on_option("E")
        assert G.del_grupo(s.d) == []
        s.h.undo()
        assert len(G.del_grupo(s.d, "Estructura")) == 2


# --- ESQUINAMURO --------------------------------------------------------------------------------

def test_cruce_y_extremo_que_se_mueve():
    assert E.cruce((0, 0), (4, 0), (5, 1), (5, 5)) == pytest.approx((5.0, 0.0))
    with pytest.raises(ValueError):
        E.cruce((0, 0), (4, 0), (0, 1), (4, 1))
    # Cruce fuera del muro: se alarga el extremo más próximo.
    assert E.extremo_que_se_mueve((0, 0), (4, 0), (1, 0), (5, 0)) == 1
    assert E.extremo_que_se_mueve((0, 0), (4, 0), (3, 0), (-2, 0)) == 0
    # Cruce dentro: se conserva la parte designada.
    assert E.extremo_que_se_mueve((0, 0), (6, 0), (1, 0), (4, 0)) == 1
    assert E.extremo_que_se_mueve((0, 0), (6, 0), (5, 0), (4, 0)) == 0


def test_nuevos_extremos_rechaza_curvos_y_el_mismo_muro():
    recto = {"id": "a", "a": [0, 0], "b": [4, 0]}
    with pytest.raises(ValueError):
        E.nuevos_extremos(recto, (1, 0), {"id": "b", "a": [5, 1], "b": [5, 5], "bulge": 0.3}, (5, 3))
    with pytest.raises(ValueError):
        E.nuevos_extremos(recto, (1, 0), dict(recto), (3, 0))


def _encuentro(s):
    from arquitectura_ingecad.geom import junctions as J
    walls = s.walls()
    return J.walls_from_records([(s.meta(e)["id"], s.meta(e)) for e in walls.values()])


def test_esquinamuro_alarga_uno_recorta_otro_y_un_deshacer(plugin):
    s = Session(plugin)
    t = s.tool("MURO")
    for p in ((0, 0), (4, 0)):
        t.on_point(p)
    t.on_enter()
    t = s.tool("MURO")
    for p in ((5, -2), (5, 5)):
        t.on_point(p)
    t.on_enter()
    muros = s.walls()
    ids = {tuple(s.meta(e)["a"]): i for i, e in muros.items()}
    corto, largo = muros[ids[(0, 0)]], muros[ids[(5, -2)]]
    t = s.tool("ESQUINAMURO")
    t.on_point((1.0, 0.15))              # el primero, por su cara
    t.on_point((5.15, 3.0))              # el segundo, por encima del cruce: se recorta abajo
    assert s.meta(corto)["b"] == pytest.approx([5.0, 0.0])
    assert s.meta(largo)["a"] == pytest.approx([5.0, 0.0])
    assert s.meta(largo)["b"] == pytest.approx([5.0, 5.0])
    assert any("esquina cerrada" in str(x) for x in s.out)
    # Los dos muros conservan sus id y cierran sin hueco ni solape en planta: la unión
    # de sus huellas es una L de seis vértices y su área es la suma de las dos.
    assert set(s.walls()) == set(muros)
    union, suma = _plan_union(s.export(None))
    assert union.geom_type == "Polygon" and union.area == pytest.approx(suma, rel=1e-9)
    assert len(union.exterior.coords) - 1 == 6
    assert union.bounds == pytest.approx((-0.15, -0.15, 5.15, 5.0), abs=1e-6) or \
        union.bounds == pytest.approx((0.0, -0.15, 5.15, 5.0), abs=1e-6)
    s.history.undo()
    assert s.meta(corto)["b"] == pytest.approx([4.0, 0.0]) and s.meta(largo)["a"] == pytest.approx([5.0, -2.0])


def test_esquinamuro_avisa_con_muros_paralelos(plugin):
    s = Session(plugin)
    for a, b in (((0, 0), (4, 0)), ((0, 2), (4, 2))):
        t = s.tool("MURO")
        t.on_point(a)
        t.on_point(b)
        t.on_enter()
    t = s.tool("ESQUINAMURO")
    t.on_point((1.0, 0.15))
    t.on_point((1.0, 2.15))
    assert any("paralelos" in str(x) for x in s.out)


def test_esquinamuro_registrada_con_menu_y_ayuda(plugin):
    assert "ESQUINAMURO" in plugin.tools
    from arquitectura_ingecad import ayuda
    assert "ESQUINAMURO" in ayuda.ordenes()
