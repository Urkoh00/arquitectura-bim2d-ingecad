# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: escalera descontada, superficie construida, círculo libre y anchuras de paso (v1.49.27).
import math

import pytest

from arquitectura_ingecad import escalera_tools, superficies
from arquitectura_ingecad import planta_recintos as PR
from arquitectura_ingecad.geom import circulo, pasos
from tests.escenario_auditoria4 import UTM, Sesion
from tests.test_v14927_unidades import LUGARES, _colocador, _recinto, bloque


def _caja(s, q, ancho, fondo, base=0.0, medianera=False):
    puntos = [(0, 0), (ancho, 0), (ancho, fondo), (0, fondo)]
    for i, (a, b) in enumerate(zip(puntos, puntos[1:] + puntos[:1])):
        s.muro(q(a), q(b), 0.3, base=base, reference="eje",
               wall_category="medianera" if medianera and i == 3 else "fachada")


@pytest.mark.parametrize("grados,origen", LUGARES)
def test_la_escalera_se_descuenta_en_el_arranque_y_en_la_llegada(grados, origen):
    q = _colocador(grados, origen)
    with Sesion() as s:
        for z in (0.0, 3.0):
            _caja(s, q, 8, 5, z)
            _recinto(s, q((1, 1)), f"Planta {z:g}", z)
        antes = [r["useful"] for r in superficies.table(s.d.doc)[0]]
        escalera_tools.insertar(s.ctx, q((3, 1)), grados, {"stair_type": "u", "rise": 3.0})
        filas, totales = superficies.table(s.d.doc)
        assert [a - r["useful"] for a, r in zip(antes, filas)] == pytest.approx([6.02, 6.02], abs=1e-4)
        assert filas[0]["net"] == pytest.approx(7.7 * 4.7)                       # el suelo no cambia
        contrato = [e for e in s.contrato()["elements"] if e["ifc_class"] == "IfcSpace"]
        assert [e["psets"]["ARQ_Recinto"]["SuperficieEscalera"] for e in contrato] == pytest.approx([6.02, 6.02], abs=1e-3)
        assert [e["quantities"]["NetFloorArea"] for e in contrato] == pytest.approx([36.19, 36.19], abs=1e-3)
        assert totales["construida"] == pytest.approx(2 * 8.3 * 5.3)


@pytest.mark.parametrize("grados,origen", LUGARES)
def test_superficie_construida_hasta_el_eje_de_la_medianera(grados, origen):
    with Sesion() as s:
        q = _colocador(grados, origen)
        _caja(s, q, 10, 8, medianera=True)
        _recinto(s, q((2, 2)), "Local", 0.0)
        _filas, totales = superficies.table(s.d.doc)
        assert totales["construida"] == pytest.approx(10.3 * 8.3 - 8.3 * 0.15, abs=1e-5)


def test_cuadro_y_cuadro_por_planta_dan_la_construida():
    with Sesion() as s:
        bloque(s)
        filas, totales = superficies.table(s.d.doc)
        assert totales["construida"] == pytest.approx(2 * 20.3 * 8.3)
        pie = superficies.table_cells(filas, totales)[2]
        assert pie[-1][1] == "Superficie construida" and pie[-1][5] == "336,98"
        grupos, edificio = superficies.agrupar_por_planta(filas, totales, s.d.doc)
        assert edificio["construida"] == pytest.approx(totales["construida"])
        textos = [t[0] for t in superficies.layout_por_planta(grupos, edificio, (0, 0))[1]]
        assert "TOTAL EDIFICIO — superficie construida" in textos
        superficies.report(s.ctx, s.d.doc)
        assert any("Círculo libre inscrito" in a and "Portal" in a for a in s.avisos)


@pytest.mark.parametrize("origen", [(0.0, 0.0), UTM])
def test_circulo_inscrito_exacto(origen):
    def mueve(lazo):
        return [(x + origen[0], y + origen[1]) for x, y in lazo]
    rectangulo = mueve([(0, 0), (4, 0), (4, 3), (0, 3)])
    assert circulo.mayor(rectangulo, [], [])[0] == pytest.approx(3.0, abs=2e-3)
    # en una L de brazos de 1 m el mayor círculo toca la esquina interior: r = 2 − √2
    ele = mueve([(0, 0), (4, 0), (4, 1), (1, 1), (1, 4), (0, 4)])
    assert circulo.mayor(ele, [], [])[0] == pytest.approx(2 * (2 - math.sqrt(2)), abs=2e-3)
    puerta = mueve([(2, 0)])[0]
    separacion, _c = circulo.mas_cercano(rectangulo, [], [], 1.2, puerta)
    assert separacion == pytest.approx(0.0, abs=5e-3)
    assert circulo.mas_cercano(ele, [], [], 1.3, puerta) is None


def test_anchuras_y_recorridos():
    assert pasos.anchuras([(0, 0), (6, 0), (6, 1.1), (0, 1.1)])[0] == pytest.approx((1.1, 6.0))
    ele = [(0, 0), (6, 0), (6, 1.2), (1, 1.2), (1, 5), (0, 5)]
    assert pasos.anchuras(ele)[0][0] == pytest.approx(1.0)
    hasta = pasos.Plano([(ele, [])], []).distancias(0, (5.5, 0.6))
    assert hasta(0, (0.5, 4.5)) == pytest.approx(math.dist((5.5, .6), (1, 1.2)) + math.dist((1, 1.2), (.5, 4.5)))


def test_un_hueco_de_paso_une_los_dos_recintos():
    with Sesion() as s:
        bloque(s)
        modelo = PR.leer(s.d.doc)
        portal = next(r for r in modelo["recintos"] if r["nombre"] == "Portal")
        vecinos = [PR.otro(h, signo) for h, signo in portal["huecos"]]
        assert sorted(v["nombre"] if v else "calle" for v in vecinos) == ["Salón-cocina", "Salón-cocina", "calle"]
        assert all(h["barridos"] for h, _s in portal["huecos"])


def test_un_dibujo_con_escalera_vuelve_de_ingetrazo_sin_conflictos():
    from arquitectura_ingecad import roundtrip as R
    from arquitectura_ingecad import roundtrip_model as M
    with Sesion() as s:
        bloque(s)
        origen = R.export_snapshot(s.d.doc)
        assert origen["huecos_planta"]
        hueco = next(i for i, r in origen["records"].items() if r["kind"] == "opening" and r["type"] == "window")
        actual, _pendientes = M.propose(origen, hueco, {"height": 1.0})
        assert R.conflicts(s.d.doc, M.changes(origen, actual)) == {}
