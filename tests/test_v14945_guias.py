# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: guías de construcción por grupos (GUIA y GUIAS, v1.49.45).
import math

import pytest

from arquitectura_ingecad import guias as G
from arquitectura_ingecad.guias_tools import GuiaTool, GuiasTool
from tests.escenario_auditoria4 import Sesion


def _ctx(s, elegir=None):
    servicios = type("Servicios", (), {"pick_entity": staticmethod(lambda p: elegir(p) if elegir else None)})()
    return type("Ctx", (), {"document": s.d, "execute": s.h.execute, "echo": s.avisos.append,
                            "prompt": s.avisos.append, "set_prompt": s.avisos.append,
                            "finish": lambda self=None: None, "services": servicios})()


@pytest.fixture(autouse=True)
def _valores_iniciales(monkeypatch):
    for nombre, valor in (("_grupo", "General"), ("_angulo", 0.0), ("_pendiente", 8.0),
                          ("_distancias", (1.0,)), ("_partes", 2)):
        monkeypatch.setattr(GuiaTool, nombre, valor)


def _guias(s, grupo=None):
    return [((e.dxf.start.x, e.dxf.start.y), math.degrees(math.atan2(e.dxf.unit_vector.y, e.dxf.unit_vector.x)))
            for e in G.del_grupo(s.d, grupo)]


def _cerca(a, b):
    return all(math.isclose(x, y, abs_tol=1e-9) for x, y in zip(a, b))


# --- geometría ------------------------------------------------------------------------------

def test_paralelas_acumuladas_hacia_el_lado_senalado():
    guias = G.paralelas((0.0, 0.0), 0.0, [3.0, 4.0, 2.5], (5.0, -1.0))
    assert [p for p, _g in guias] == [(0.0, -3.0), (0.0, -7.0), (0.0, -9.5)]
    assert {g for _p, g in guias} == {0.0}
    arriba = G.paralelas((702345.12, 4301234.56), 90.0, [1.0], (702340.0, 4301234.56))
    assert _cerca(arriba[0][0], (702344.12, 4301234.56))       # a la izquierda de una vertical


def test_pendiente_dividir_y_distancias():
    assert G.de_pendiente(100) == pytest.approx(45.0)
    assert G.de_pendiente(8) == pytest.approx(math.degrees(math.atan(0.08)))
    partes = G.dividir((0.0, 0.0), (9.0, 0.0), 3)
    assert [p for p, _g in partes] == [(3.0, 0.0), (6.0, 0.0)] and {g for _p, g in partes} == {90.0}
    assert G.distancias_de_texto("3 4;2,5") == [3.0, 4.0, 2.5]
    for malo in ("", "3 -1", "0", "x"):
        with pytest.raises(ValueError):
            G.distancias_de_texto(malo)
    with pytest.raises(ValueError):
        G.dividir((0, 0), (1, 0), 1)
    with pytest.raises(ValueError):
        G.por_dos_puntos((1, 1), (1, 1))


def test_grupos_por_nombre_o_iniciales():
    assert G.grupo_de_texto("dist") == "Distribución" and G.grupo_de_texto("DISTRIBUCION") == "Distribución"
    assert G.grupo_de_texto("f") == "Fachadas" and G.grupo_de_texto("x") is None
    assert G.grupo_de_texto("") is None


@pytest.mark.parametrize("referencia,caras", (("eje", (-0.15, 0.0, 0.15)), ("izquierda", (0.0, 0.3)),
                                              ("derecha", (-0.3, 0.0))))
def test_guia_por_la_cara_de_muro_mas_proxima(referencia, caras):
    datos = {"a": [10.0, 5.0], "b": [10.0, 9.0], "thickness": 0.3, "reference": referencia}
    # Muro vertical hacia arriba: la izquierda es -x.
    for desplazamiento in caras:
        punto, grados = G.de_muro(datos, (10.0 - desplazamiento, 7.0))
        assert grados == pytest.approx(90.0) and punto[0] == pytest.approx(10.0 - desplazamiento)
    with pytest.raises(ValueError):
        G.de_muro({**datos, "bulge": 0.4}, (10, 7))


# --- órdenes con Deshacer ----------------------------------------------------------------

def test_guia_por_dos_puntos_en_capa_que_no_se_imprime_y_un_deshacer():
    with Sesion() as s:
        h = GuiaTool(_ctx(s))
        h.start()
        h.on_point((0, 0))
        h.on_point((3, 4))
        assert _guias(s) == [((0.0, 0.0), pytest.approx(math.degrees(math.atan2(4, 3))))]
        capa = s.d.doc.layers.get("ARQ-GUIA-GENERAL")
        assert capa.dxf.plot == 0 and capa.color == 4
        s.h.undo()
        assert _guias(s) == [] and "ARQ-GUIA-GENERAL" not in s.d.doc.layers
        s.h.redo()
        assert len(_guias(s)) == 1 and s.d.doc.layers.get("ARQ-GUIA-GENERAL").dxf.plot == 0
        h.on_enter()


def test_paralelas_por_grupo_en_una_sola_orden():
    with Sesion() as s:
        linea = s.d.doc.modelspace().add_line((0, 0), (10, 0))
        h = GuiaTool(_ctx(s, lambda p: linea))
        h.start()
        assert h.on_option("G") and h.on_option("estr")
        assert h.on_option("PA") and h.on_option("3 4 2,5")
        h.on_point((5, 0))                       # la recta
        h.on_point((5, 2))                       # el lado
        assert [p for p, _g in _guias(s, "Estructura")] == [(0.0, 3.0), (0.0, 7.0), (0.0, 9.5)]
        assert _guias(s, "General") == []
        s.h.undo()
        assert _guias(s) == []


def test_horizontal_vertical_angulo_pendiente_normal_y_dividir():
    with Sesion() as s:
        linea = s.d.doc.modelspace().add_line((0, 0), (4, 4))
        h = GuiaTool(_ctx(s, lambda p: linea))
        h.start()
        assert h.on_option("H")
        h.on_point((1, 2))
        assert h.on_option("V")
        h.on_point((3, 0))
        assert h.on_option("A") and h.on_option("30")
        h.on_point((0, 0))
        assert h.on_option("PE") and h.on_option("100")
        h.on_point((0, 1))
        assert h.on_option("N")
        h.on_point((2, 2))
        h.on_point((5, 0))
        assert h.on_option("D") and h.on_option("4")
        h.on_point((0, 0))
        h.on_point((8, 0))
        angulos = [round(g, 9) for _p, g in _guias(s)]
        assert angulos == [0.0, 90.0, 30.0, 45.0, 135.0, 90.0, 90.0, 90.0]
        assert [p for p, _g in _guias(s)][-3:] == [(2.0, 0.0), (4.0, 0.0), (6.0, 0.0)]


def test_elemento_toma_la_cara_del_muro():
    with Sesion() as s:
        muro = s.muro((0, 0), (6, 0), 0.3)
        h = GuiaTool(_ctx(s, lambda p: muro))
        h.start()
        assert h.on_option("E")
        h.on_point((3, 0.2))
        assert _guias(s) == [((0.0, pytest.approx(0.15)), pytest.approx(0.0))]
        h.on_point((3, 0.02))                    # la línea de referencia (el eje)
        assert _guias(s)[-1][0] == (0.0, 0.0)


def test_entrada_mala_no_dibuja_ni_rompe():
    with Sesion() as s:
        h = GuiaTool(_ctx(s))
        h.start()
        assert h.on_option("PA") and h.on_option("3 -2")
        assert "positivas" in s.avisos[-2]
        h.on_option("2")
        assert h.on_option("D") and h.on_option("1")
        h.on_point((0, 0))
        h.on_point((0, 0))
        h.on_option("E")
        h.on_point((1, 1))                       # nada designado
        assert _guias(s) == [] and "designe un muro recto" in " ".join(s.avisos)


def test_guias_muestra_oculta_y_borra_por_grupo():
    with Sesion() as s:
        s.h.execute(G.crear(s.d, [((0, 0), 0.0), ((0, 1), 0.0)], "General"))
        s.h.execute(G.crear(s.d, [((0, 0), 90.0)], "Fachadas"))
        h = GuiasTool(_ctx(s))
        h.start()
        assert "General 2 (visibles)" in s.avisos[0]
        assert h.on_option("O") and h.on_option("fach")
        assert not s.d.doc.layers.get("ARQ-GUIA-FACHADAS").is_on()
        assert s.d.doc.layers.get("ARQ-GUIA-GENERAL").is_on()
        s.h.undo()
        assert s.d.doc.layers.get("ARQ-GUIA-FACHADAS").is_on()
        h = GuiasTool(_ctx(s))
        h.start()
        assert h.on_option("B") and h.on_option("")
        assert _guias(s) == []
        s.h.undo()
        assert len(_guias(s)) == 3


def test_las_guias_no_son_elementos_bim():
    with Sesion() as s:
        s.muro((0, 0), (5, 0))
        from arquitectura_ingecad import exchange as X
        antes = [len(parte) for parte in X.read_model(s.d.doc)]
        s.h.execute(G.crear(s.d, [((0, 0), 0.0)], "Replanteo"))
        assert [len(parte) for parte in X.read_model(s.d.doc)] == antes


# --- IngeCAD 0.8.1: nivel 3 del contrato -----------------------------------------------------

def test_contrato_nivel_3_cuando_el_anfitrion_lo_ofrece():
    import dataclasses

    import arquitectura_ingecad as A
    from core.plugins import PluginSpec

    campos = {f.name for f in dataclasses.fields(PluginSpec)}
    spec = A.plugin_spec()
    assert spec.name == "ARQBIM-CTEX" and spec.id == "arquitectura_ingecad"     # el id no cambia: dibujos y ajustes siguen valiendo
    if "bar_controls" in campos:
        assert spec.api_version == 3 and [c.id for c in spec.bar_controls] == ["nivel"]
        assert spec.on_deactivate is A.al_desactivar
    assert "GUIA" in spec.tools and "GUIAS" in spec.tools


def test_desactivar_retira_el_filtro_del_menu_contextual():
    from PySide6.QtCore import QObject
    from PySide6.QtWidgets import QApplication, QWidget

    import arquitectura_ingecad as A
    from arquitectura_ingecad import menu_contextual as M

    app = QApplication.instance() or QApplication([])
    host = QWidget()
    host.viewport = QWidget(host)
    host.echo = lambda *_a: None
    ctx = type("Ctx", (), {"host": host, "__init__": lambda self, host=None, echo=None: None})()
    ctx.host = host
    assert M.instalar(ctx) is not None
    assert [f for f in host.viewport.findChildren(QObject, M.NOMBRE) if getattr(f, "_arq", None)]
    A.al_desactivar(None)
    app.processEvents()
    assert not [f for f in host.viewport.findChildren(QObject, M.NOMBRE) if getattr(f, "_arq", None)]
    host.deleteLater()
