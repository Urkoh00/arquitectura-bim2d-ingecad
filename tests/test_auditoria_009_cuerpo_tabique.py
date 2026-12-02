# SPDX-License-Identifier: GPL-3.0-or-later
"""Auditoría 009: la previsualización de IngeTrazo debe regenerar el cuerpo
(`-cuerpo`) de un armario en modo 'tabique', no solo en 'adosado'."""
from tests.test_ingecad_integration import plugin  # noqa: F401  (fixture)
from tests.test_r21_roundtrip import fixture
from tests.test_r12_conversion import module


def test_preview_regenera_el_cuerpo_del_armario_tabique(plugin):
    s, ctx, w, o = fixture(plugin, 'door', cabinet=True, niche_depth=.2,
                           cabinet_mode='tabique', leaves=2, operation='SWINGING',
                           body_material='Madera')
    M = module(s, 'roundtrip_model')
    E = module(s, 'exchange')
    R = module(s, 'roundtrip')
    before = E.build(s.document.doc)
    ident = s.meta(o)['id']
    current, pending = M.propose(before['roundtrip'], ident, {'body_material': 'Acero'})
    preview = M.preview_contract(before, current, ident)
    R.accept(ctx, M.changes(before['roundtrip'], current))
    cuerpo = ident + '-cuerpo'
    prev_body = next(e for e in preview['elements'] if e['id'] == cuerpo)
    real_body = next(e for e in E.build(s.document.doc)['elements'] if e['id'] == cuerpo)
    assert prev_body == real_body
