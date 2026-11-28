# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: M5-a — CUBIERTAARQ prefiere la polilínea cerrada frente al muro y
#   acepta designar los muros exteriores para construir el contorno de la
#   cubierta a partir de su cara exterior (reutilizando junctions + spaces).
import math

import pytest

from tests.test_ingecad_integration import plugin  # noqa: F401
from tests.test_wall_tools import Session
from tests.escenarios_r27 import modulo


def _poligono_area(puntos):
    s = 0.0
    for (x0, y0), (x1, y1) in zip(puntos, puntos[1:] + puntos[:1]):
        s += x0 * y1 - x1 * y0
    return abs(s) / 2


def _rectangulo_de_muros(plugin, ancho=6.0, alto=4.0, t=0.2):
    sesion = Session(plugin)
    v10 = modulo(plugin, "architectural_v10")
    tx = modulo(plugin, "transactions")
    ctx = sesion.tool("MURO").ctx
    esquinas = [(0.0, 0.0), (ancho, 0.0), (ancho, alto), (0.0, alto)]
    muros = []
    for a, b in zip(esquinas, esquinas[1:] + esquinas[:1]):
        cambio = v10.create_wall(a, b, t, 3.0, reference="eje")
        tx.apply_architectural_change(ctx, cambio)
        muros.append(cambio.entity)
    return sesion, muros, ctx


def test_contorno_desde_muros_reproduce_la_cara_exterior(plugin):
    sesion, muros, _ctx = _rectangulo_de_muros(plugin, 6.0, 4.0, 0.2)
    cubiertas = modulo(plugin, "cubiertas")
    anillo = cubiertas.contorno_desde_muros(sesion.document, muros)
    # Cuatro lados, cerrado, con el área de la huella exterior (6+0.2)(4+0.2).
    assert len(anillo) == 4
    assert _poligono_area(anillo) == pytest.approx((6.2) * (4.2), rel=1e-6)


def test_contorno_exige_muros_que_cierren(plugin):
    sesion, muros, _ctx = _rectangulo_de_muros(plugin)
    cubiertas = modulo(plugin, "cubiertas")
    with pytest.raises(ValueError):
        cubiertas.contorno_desde_muros(sesion.document, muros[:2])  # solo dos lados


def test_seleccion_prefiere_la_polilinea_frente_al_muro(plugin):
    sesion, muros, ctx = _rectangulo_de_muros(plugin)
    # Una polilínea cerrada dibujada (sin metadata) sobre la zona de los muros.
    from core.actions import AddEntityCommand
    pts = [(1.0, 1.0), (3.0, 1.0), (3.0, 3.0), (1.0, 3.0)]
    def factory(msp):
        return msp.add_lwpolyline(pts, close=True)
    orden = AddEntityCommand("ensayo", factory, layer="0")
    sesion.history.execute(orden)
    poli = orden.entity
    t = sesion.tool("CUBIERTAARQ")
    t._preparar_fuente(sesion.document, [poli, muros[0]])
    assert t.desde_muros is False
    assert t.entidad is poli


def test_seleccion_de_muros_construye_la_cubierta_desde_su_cara(plugin):
    sesion, muros, ctx = _rectangulo_de_muros(plugin, 6.0, 4.0, 0.2)
    t = sesion.tool("CUBIERTAARQ")
    t._preparar_fuente(sesion.document, muros)
    assert t.desde_muros is True
    assert t.entidad is None
    assert t.existente is False
    assert len(t.modelo["outer"]["vertices"]) == 4


def test_seleccion_vacia_o_ambigua_se_rechaza(plugin):
    sesion, muros, ctx = _rectangulo_de_muros(plugin)
    t = sesion.tool("CUBIERTAARQ")
    with pytest.raises(ValueError):
        t._preparar_fuente(sesion.document, [])
