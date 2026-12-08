# SPDX-License-Identifier: GPL-3.0-or-later
"""ARQVALIDAR localiza: cada aviso ligado a un elemento lleva su ``handle`` (y su
``id`` BIM) para poder ir a él y seleccionarlo en el dibujo, no solo leerlo.
"""
from importlib import import_module

from tests.test_ingecad_integration import plugin  # noqa: F401  (fixture)
from tests.test_wall_tools import Session, draw


def _quality(plugin):
    return import_module(plugin.commands['ARQVALIDAR'].__module__)


def _vivienda(s):
    t = s.tool('MURO')
    t.thickness, t.reference = 0.30, 'eje'
    draw(t, (0, 0), (8, 0), (8, 5), (0, 5), (0, 0))


def test_el_informe_incluye_localizables_con_handles(plugin):
    s = Session(plugin)
    _vivienda(s)
    report = _quality(plugin).audit_architecture(s.document)
    assert 'localizables' in report
    for loc in report['localizables']:
        assert set(loc) >= {'text', 'handles', 'ids'}
        assert isinstance(loc['handles'], list)
        # todo localizable es también una incidencia (mismo texto)
        assert loc['text'] in report['incidencias']


def test_aviso_de_eje_movido_lleva_su_handle(plugin):
    s = Session(plugin)
    _vivienda(s)
    q = _quality(plugin)
    # mover el eje CAD de un muro sin tocar su XDATA (como un MOVE): salta el aviso
    ident, ent = next(iter(s.walls().items()))
    pts = [tuple(p) for p in ent.get_points('xy')]
    ent.set_points([(pts[0][0] + 10, pts[0][1] + 10), pts[1]])
    report = q.audit_architecture(s.document)
    assert any('eje CAD diferente' in t for t in report['incidencias'])
    locs = [l for l in report['localizables'] if ent.dxf.handle in l['handles']]
    assert locs, "el aviso del muro movido debe llevar su handle"
    assert any('eje CAD diferente' in l['text'] for l in locs)
    assert ident in locs[0]['ids'] or any(ident in l['ids'] for l in locs)


class _ServiciosSel:
    def __init__(self):
        self.sel = None
        self.zoom = None

    def select_entities(self, ents):
        self.sel = [e.dxf.handle for e in ents]
        return len(ents)

    def zoom_to_window(self, rect):
        self.zoom = rect


def _mover_un_muro(s):
    ident, ent = next(iter(s.walls().items()))
    pts = [tuple(p) for p in ent.get_points('xy')]
    ent.set_points([(pts[0][0] + 10, pts[0][1] + 10), pts[1]])
    return ident, ent


def test_arqvalidar_N_va_y_selecciona_la_incidencia(plugin):
    s = Session(plugin)
    _vivienda(s)
    q = _quality(plugin)
    _ident, ent = _mover_un_muro(s)
    report = q.audit_architecture(s.document)
    idx = next(i for i, l in enumerate(report['localizables'])
               if 'eje CAD diferente' in l['text'])
    serv = _ServiciosSel()
    out = []
    ctx = type('C', (), {'document': s.document, 'services': serv, 'echo': out.append})()
    q.validar_arq(ctx, str(idx + 1))
    assert serv.sel is not None and ent.dxf.handle in serv.sel
    assert serv.zoom is not None and len(serv.zoom) == 4


def test_arqvalidar_numera_las_localizables_para_seleccion(plugin):
    s = Session(plugin)
    _vivienda(s)
    q = _quality(plugin)
    _mover_un_muro(s)
    out = []
    ctx = type('C', (), {'document': s.document, 'services': None, 'echo': out.append})()
    q.validar_arq(ctx)
    assert any('[1]' in o for o in out)
    assert any('ARQVALIDAR' in o and 'seleccion' in o.lower() for o in out)


def test_arqvalidar_N_fuera_de_rango_no_rompe(plugin):
    s = Session(plugin)
    _vivienda(s)
    q = _quality(plugin)
    out = []
    ctx = type('C', (), {'document': s.document, 'services': _ServiciosSel(), 'echo': out.append})()
    q.validar_arq(ctx, '99')
    assert any('no hay incidencia localizable' in o.lower() for o in out)


def test_integrity_conserva_sus_handles_en_localizables(plugin):
    s = Session(plugin)
    _vivienda(s)
    q = _quality(plugin)
    from arquitectura_ingecad.integrity import audit
    ent = next(iter(s.walls().values()))
    ent.set_points([(99, 99), (99.0001, 99.0001)])   # dimensión ~nula: incoherencias
    problemas = [p for p in audit(s.document.doc) if p['handles']]
    report = q.audit_architecture(s.document)
    textos_loc = {l['text'] for l in report['localizables']}
    for p in problemas:
        assert p['text'] in textos_loc
