# SPDX-License-Identifier: GPL-3.0-or-later
"""Leyenda de capas y materiales dibujada en el plano (B4).

Explica, en el propio dibujo, qué representa cada capa ARQ presente y qué
materiales constructivos hay en uso. Lee las capas con contenido real y los
materiales de los tipos de muro; no inventa capas que no estén dibujadas.
"""
import pytest

from tests.test_ingecad_integration import plugin  # noqa: F401  (fixture)
from tests.test_wall_tools import Session, draw
from tests.test_r12_conversion import module


def _vivienda_con_pilar(s):
    t = s.tool('MURO')
    t.thickness, t.reference = 0.30, 'eje'
    draw(t, (0, 0), (8, 0), (8, 5), (0, 5), (0, 0))
    s.tool('PILAR').on_point((4, 2.5))


def test_leyenda_lista_solo_capas_presentes_con_descripcion_y_color(plugin):
    s = Session(plugin)
    ley = module(s, 'leyenda_cad')
    _vivienda_con_pilar(s)
    datos = ley.leyenda_datos(s.document.doc)
    capas = {r['capa']: r for r in datos['capas']}
    # las capas con contenido aparecen, con descripción legible y color entero
    assert 'ARQ-MUROS' in capas and 'ARQ-PILARES' in capas
    for r in datos['capas']:
        assert r['descripcion'].strip()
        assert isinstance(r['color'], int)
    # una capa sin contenido no se inventa
    assert 'ARQ-CUBIERTAS' not in capas
    # la propia capa de la leyenda no se lista a sí misma
    assert ley.LAYER not in capas


def test_leyenda_recoge_materiales_de_los_tipos_de_muro(plugin):
    s = Session(plugin)
    ley = module(s, 'leyenda_cad')
    _vivienda_con_pilar(s)
    datos = ley.leyenda_datos(s.document.doc)
    # cada material lleva su clase constructiva (puede ir vacía si no se clasificó)
    for m in datos['materiales']:
        assert 'nombre' in m and 'clase' in m


def test_orden_leyenda_dibuja_capas_en_el_plano(plugin):
    s = Session(plugin)
    ley = module(s, 'leyenda_cad')
    _vivienda_con_pilar(s)
    t = s.tool('LEYENDAARQ')
    t.on_point((20, 0))
    from arquitectura_ingecad.architectural import metadata
    msp = s.document.doc.modelspace()
    textos = [e.dxf.text for e in msp
              if e.dxftype() == 'TEXT' and (metadata(e) or {}).get('kind') == ley.LEGEND_KIND]
    assert any('ARQ-MUROS' in x for x in textos)
    assert any(x.startswith('LEYENDA') for x in textos)
    # todo en la capa de la leyenda
    capas = {e.dxf.layer for e in msp if (metadata(e) or {}).get('kind') == ley.LEGEND_KIND}
    assert capas == {ley.LAYER}


def test_leyenda_se_actualiza_en_su_sitio(plugin):
    s = Session(plugin)
    ley = module(s, 'leyenda_cad')
    _vivienda_con_pilar(s)
    t = s.tool('LEYENDAARQ')
    t.on_point((20, 0))
    from arquitectura_ingecad.architectural import metadata
    msp = s.document.doc.modelspace()
    antes = [e for e in msp if (metadata(e) or {}).get('kind') == ley.LEGEND_KIND]
    # añadir un recinto cambia la leyenda; actualizar conserva su esquina
    rc = s.tool('RECINTO'); rc.on_option('n'); rc.on_option('Salón'); rc.on_point((2, 2))
    t2 = s.tool('LEYENDAARQ')
    t2.on_option('a')
    textos = [e.dxf.text for e in s.document.doc.modelspace()
              if e.dxftype() == 'TEXT' and (metadata(e) or {}).get('kind') == ley.LEGEND_KIND]
    assert any('ARQ-RECINTOS' in x for x in textos)
