# SPDX-License-Identifier: GPL-3.0-or-later
"""LINEASAMURO lee la POLYLINE 2D «pesada» de los dibujos R12 y anteriores
(planos desde los años ochenta) igual que LINE y LWPOLYLINE."""
import math

import pytest

from tests.test_ingecad_integration import plugin  # noqa: F401  (fixture)
from tests.test_lineas_a_muro import _plano
from tests.test_r12_conversion import module
from tests.test_wall_tools import Session


class _Pesadas:
    """Espacio modelo que dibuja cada línea como POLYLINE 2D de dos vértices."""

    def __init__(self, msp):
        self.msp = msp

    def add_line(self, a, b):
        return self.msp.add_polyline2d([a, b])

    def add_arc(self, *args, **kwargs):
        return self.msp.add_arc(*args, **kwargs)


def test_plano_de_polilineas_pesadas_a_muros_y_huecos(plugin):
    s = Session(plugin)
    msp = s.document.doc.modelspace()
    origen = _plano(_Pesadas(msp))
    assert sum(e.dxftype() == 'POLYLINE' for e in origen) == len(origen) - 1
    t = s.tool('LINEASAMURO')
    t.on_point((-1, -1))
    t.on_point((9, 6))
    espesores = sorted(s.meta(w)['thickness'] for w in s.walls().values())
    assert espesores == pytest.approx([0.1, 0.3, 0.3, 0.3, 0.3]), s.out
    huecos = sorted(s.meta(e)['type'] for e in msp if (s.meta(e) or {}).get('kind') == 'opening')
    assert huecos == ['door', 'window'], s.out
    assert all(e.dxf.layer == 'ARQ-PLANO-ORIGEN' for e in origen)
    s.history.undo()
    assert not s.walls() and all(e.dxf.layer == '0' for e in origen)


def test_pilar_dibujado_con_polilinea_pesada_cerrada(plugin):
    s = Session(plugin)
    msp = s.document.doc.modelspace()
    s.document.doc.layers.new('PILARES')
    msp.add_polyline2d([(0, 0), (0.3, 0), (0.3, 0.3), (0, 0.3)], close=True,
                       dxfattribs={'layer': 'PILARES'})
    C = module(s, 'convert_tools')
    *_, columnas, _bloques, _otras = C.collect(s.document.doc, (-1, -1), (1, 1), None, {'PILARES'}, set())
    assert columnas == [[(0.0, 0.0), (0.3, 0.0), (0.3, 0.3), (0.0, 0.3)]]


def _arco_pesado(m, r, a0, a1, capa):
    """Arco de radio r entre a0 y a1 (grados) como POLYLINE 2D con abombamiento."""
    p = (r * math.cos(math.radians(a0)), r * math.sin(math.radians(a0)))
    q = (r * math.cos(math.radians(a1)), r * math.sin(math.radians(a1)))
    bulge = math.tan(math.radians(a1 - a0) / 4)
    return m.add_polyline2d([(*p, 0, 0, bulge), q], format='xyseb', dxfattribs={'layer': capa})


def test_muro_curvo_de_polilineas_pesadas_por_la_hoja_de_capas(plugin):
    s = Session(plugin)
    d = s.document.doc
    for capa in ('Muro original', 'Carpinterias'):
        d.layers.new(capa)
    m = d.modelspace()
    for r in (5.85, 6.15):
        for a0, a1 in ((20, 40), (50, 80)):
            _arco_pesado(m, r, a0, a1, 'Muro original')
    _arco_pesado(m, 6.0, 40, 50, 'Carpinterias')
    P = module(s, 'conversion_plan')
    c = P.Classification({'Muro original': 'muros', 'Carpinterias': 'carpinteria'})
    plan = P.analyse(d, (-8, -8), (8, 8), c)
    assert len(plan.result[3]) == 1 and len(plan.curved_openings) == 1
    _k, posicion, ancho, tipo, _, _ = plan.curved_openings[0]
    assert (posicion, ancho) == pytest.approx((6 * math.radians(25), 6 * math.radians(10)))
    assert tipo == 'window'


def test_polilinea_3d_queda_para_revision_manual(plugin):
    s = Session(plugin)
    d = s.document.doc
    d.layers.new('Muro original')
    d.modelspace().add_polyline3d([(0, 0, 0), (4, 0, 1)], dxfattribs={'layer': 'Muro original'})
    P = module(s, 'conversion_plan')
    plan = P.analyse(d, (-8, -8), (8, 8), P.Classification({'Muro original': 'muros'}))
    assert any('Polilínea 3D' in aviso for aviso in plan.warnings)
    assert not plan.result[0]


def test_mover_un_vertice_invalida_la_vista_previa(plugin):
    s = Session(plugin)
    pl = s.document.doc.modelspace().add_polyline2d([(0, 0), (4, 0)])
    P = module(s, 'conversion_plan')
    antes = P.fingerprint(s.document.doc)
    pl.vertices[1].dxf.location = (5, 0, 0)
    assert P.fingerprint(s.document.doc) != antes


class _Centimetros:
    """Espacio modelo que dibuja el plano en centímetros (×100), sin $INSUNITS."""

    def __init__(self, msp):
        self.msp = msp

    def add_line(self, a, b):
        return self.msp.add_line((a[0] * 100, a[1] * 100), (b[0] * 100, b[1] * 100))

    def add_arc(self, centro, radio, a0, a1):
        return self.msp.add_arc((centro[0] * 100, centro[1] * 100), radio * 100, a0, a1)


def test_plano_en_centimetros_sugiere_escalar(plugin):
    s = Session(plugin)
    _plano(_Centimetros(s.document.doc.modelspace()))
    t = s.tool('LINEASAMURO')
    t.on_point((-100, -100))
    t.on_point((900, 600))
    assert not s.walls()
    aviso = next(linea for linea in s.out if 'no se han encontrado' in linea)
    assert 'centímetros' in aviso and 'factor 0,01' in aviso and aviso.endswith('repita LINEASAMURO.'), aviso
    assert s.history.depth == 0
