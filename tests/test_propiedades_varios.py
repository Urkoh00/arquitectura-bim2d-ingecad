# SPDX-License-Identifier: GPL-3.0-or-later
"""B2: editar una propiedad común a varios elementos en un solo Deshacer.

PROPIEDADESARQ edita de uno en uno; aquí se añade aplicar los mismos valores a
una selección en una sola operación deshacible, informando de los elementos que
no admiten el cambio sin frenar al resto.
"""
from tests.test_ingecad_integration import plugin  # noqa: F401  (fixture)
from tests.test_wall_tools import Session, draw
from tests.test_r12_conversion import module


def _rectangulo(s):
    t = s.tool('MURO')
    t.thickness, t.reference = 0.30, 'eje'
    draw(t, (0, 0), (8, 0), (8, 5), (0, 5), (0, 0))


def test_material_a_varios_muros_en_un_solo_deshacer(plugin):
    s = Session(plugin)
    _rectangulo(s)
    AP = module(s, 'arq_properties')
    muros = list(s.walls().values())[:3]
    previos = [s.meta(e).get('material') for e in muros]
    ctx = s.tool('MURO').ctx
    aplicadas, incompat = AP.cambio_propiedades_multiple(ctx, muros, {'material': 'Ladrillo visto'})
    assert len(aplicadas) == 3 and incompat == []
    for e in muros:
        assert s.meta(e)['material'] == 'Ladrillo visto'
    # un único Deshacer revierte los tres
    s.history.undo()
    for e, antes in zip(muros, previos):
        assert s.meta(e).get('material') == antes


def test_elemento_incompatible_se_informa_y_no_frena_al_resto(plugin):
    s = Session(plugin)
    _rectangulo(s)
    AP = module(s, 'arq_properties')
    linea = s.document.doc.modelspace().add_line((20, 20), (21, 21))  # ajena al plugin
    muro = next(iter(s.walls().values()))
    ctx = s.tool('MURO').ctx
    aplicadas, incompat = AP.cambio_propiedades_multiple(ctx, [muro, linea], {'material': 'Hormigón'})
    assert s.meta(muro)['material'] == 'Hormigón'
    assert len(aplicadas) == 1
    assert len(incompat) == 1
    assert incompat[0][1]  # motivo no vacío


def test_sin_elementos_aplicables_no_ejecuta_nada(plugin):
    s = Session(plugin)
    _rectangulo(s)
    AP = module(s, 'arq_properties')
    linea = s.document.doc.modelspace().add_line((20, 20), (21, 21))
    ctx = s.tool('MURO').ctx
    aplicadas, incompat = AP.cambio_propiedades_multiple(ctx, [linea], {'material': 'X'})
    assert aplicadas == [] and len(incompat) == 1
