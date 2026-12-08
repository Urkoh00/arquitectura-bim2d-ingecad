# SPDX-License-Identifier: GPL-3.0-or-later
"""Cuadro de superficies útiles agrupado y subtotalizado por planta (nivel).

B4 de la hoja de ruta 2D: el cuadro ya existía por recinto; aquí se le añade
la agrupación por planta, ordenada por cota, con subtotal por planta y total
de edificio. Una sola definición: reutiliza ``table`` y los recintos reales.
"""
import uuid
import pytest

from tests.test_ingecad_integration import plugin  # noqa: F401  (fixture)
from tests.test_wall_tools import Session, draw
from tests.test_r12_conversion import module


def _vivienda(s):
    """8 x 5 m de muros de 0,30 al eje y un tabique de 0,10 en x = 4."""
    t = s.tool('MURO')
    t.thickness, t.reference = 0.30, 'eje'
    draw(t, (0, 0), (8, 0), (8, 5), (0, 5), (0, 0))
    t = s.tool('MURO')
    t.thickness = 0.10
    t.bim['wall_category'] = 'tabique'
    draw(t, (4, 0.15), (4, 4.85))


def _spaces(s):
    return [e for e in s.document.doc.modelspace()
            if (s.meta(e) or {}).get('kind') == 'space']


def _dos_plantas(s):
    """Salón en planta baja, Cocina trasladada a la planta primera (cota 3)."""
    _vivienda(s)
    t = s.tool('RECINTO'); t.on_option('n'); t.on_option('Salón'); t.on_point((2, 2))
    t = s.tool('RECINTO'); t.on_option('n'); t.on_option('Cocina'); t.on_point((6, 2))
    L = module(s, 'levels')
    ctx = s.tool('MURO').ctx
    data = L.load(s.document)
    pa = {'id': uuid.uuid4().hex, 'name': 'Planta primera', 'elevation': 3.}
    data['levels'].append(pa)
    L.apply(ctx, data)
    cocina = next(e for e in _spaces(s) if s.meta(e)['name'] == 'Cocina')
    L.assign(ctx, [cocina], pa['id'], keep_absolute=True)
    return module(s, 'superficies')


def test_cada_fila_lleva_su_planta(plugin):
    s = Session(plugin)
    sup = _dos_plantas(s)
    rows, _totals = sup.table(s.document.doc)
    assert {r.get('level') for r in rows} == {'Planta baja', 'Planta primera'}


def test_agrupa_ordena_por_cota_y_subtotaliza(plugin):
    s = Session(plugin)
    sup = _dos_plantas(s)
    rows, totals = sup.table(s.document.doc)
    grupos, total_edificio = sup.agrupar_por_planta(rows, totals, s.document.doc)
    # ordenadas por cota ascendente
    assert [g['planta'] for g in grupos] == ['Planta baja', 'Planta primera']
    # un recinto en cada planta
    assert [len(g['filas']) for g in grupos] == [1, 1]
    # cada subtotal = suma de computable de sus recintos (sin redondear la identidad)
    for g in grupos:
        assert g['subtotales']['computable'] == pytest.approx(
            sum(r['computable'] for r in g['filas'] if 'error' not in r))
    # el total de edificio = suma de subtotales = total global del cuadro
    assert total_edificio['computable'] == pytest.approx(totals['computable'])
    assert sum(g['subtotales']['computable'] for g in grupos) == pytest.approx(
        total_edificio['computable'])


def test_layout_por_planta_rotula_cada_planta_y_total_edificio(plugin):
    s = Session(plugin)
    sup = _dos_plantas(s)
    rows, totals = sup.table(s.document.doc)
    grupos, total_edificio = sup.agrupar_por_planta(rows, totals, s.document.doc)
    lines, texts = sup.layout_por_planta(grupos, total_edificio, (0, 0), 0.20)
    textos = [t[0] for t in texts]
    rotulos = [t for t in textos if t.startswith("PLANTA:")]
    assert rotulos == ["PLANTA: Planta baja", "PLANTA: Planta primera"]
    assert any(t.startswith("TOTAL EDIFICIO") for t in textos)
    assert sup._m2(total_edificio["computable"]) in textos
    assert lines  # dibuja rejilla


def test_opcion_por_planta_dibuja_cuadro_agrupado(plugin):
    s = Session(plugin)
    sup = _dos_plantas(s)
    t = s.tool('SUPERFICIES')
    t.on_option('p')          # agrupar por planta
    t.on_point((20, 0))
    msp = s.document.doc.modelspace()
    from arquitectura_ingecad.architectural import metadata
    textos = [e.dxf.text for e in msp
              if e.dxftype() == 'TEXT' and (metadata(e) or {}).get('kind') == sup.TABLE_KIND]
    assert 'PLANTA: Planta baja' in textos
    assert 'PLANTA: Planta primera' in textos
    assert any(x.startswith('TOTAL EDIFICIO') for x in textos)


def test_sin_niveles_una_sola_planta(plugin):
    """Un dibujo de una sola planta agrupa en un único bloque (sin perder nada)."""
    s = Session(plugin)
    _vivienda(s)
    t = s.tool('RECINTO'); t.on_option('n'); t.on_option('Salón'); t.on_point((2, 2))
    sup = module(s, 'superficies')
    rows, totals = sup.table(s.document.doc)
    grupos, total_edificio = sup.agrupar_por_planta(rows, totals, s.document.doc)
    assert len(grupos) == 1
    assert total_edificio['computable'] == pytest.approx(totals['computable'])
