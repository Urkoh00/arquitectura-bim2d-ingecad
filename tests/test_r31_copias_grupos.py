# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: las copias nativas conservan grupo, categoría e identidad también tras Deshacer/Rehacer.
from copy import deepcopy

import pytest

from tests import test_ingecad_integration as anfitrion
from tests.escenarios_r27 import modulo
from tests.test_wall_tools import Session

plugin = anfitrion.plugin
reactor_on = anfitrion.reactor_on


def modelo(plugin, categoria="particion", con_nivel=False, bulge=0):
    sesion = Session(plugin)
    if con_nivel:
        niveles = modulo(plugin, 'levels')
        niveles.apply(sesion.tool('MURO').ctx, niveles.load(sesion.document))
    orden = modulo(plugin, 'architectural_v10').create_wall(
        (0, 0), (4, 0), 0.2, wall_category=categoria, bulge=bulge)
    modulo(plugin, 'transactions').apply_architectural_change(sesion.tool('MURO').ctx, orden)
    grupo = sesion.document.doc.groups.get('ARQ_' + orden.entity.dxf.handle)
    return sesion, orden.entity, list(grupo)


def comprobar_grupos(sesion, capa="ARQ-PARTICIONES"):
    muros = list(sesion.walls().values())
    for muro in muros:
        nombre = 'ARQ_' + muro.dxf.handle
        assert nombre in sesion.document.doc.groups, nombre
        miembros = list(sesion.document.doc.groups.get(nombre))
        assert muro in miembros
        assert any((sesion.meta(e) or {}).get('kind') == 'junction_edge' for e in miembros)
        assert muro.dxf.layer == capa
        assert muro.dxf.invisible == 1
    return {sesion.meta(e)['id'] for e in muros}


@pytest.mark.parametrize('operacion', ['copia', 'simetria', 'matriz'])
def test_copia_nativa_y_rehacer_dejan_todos_los_ejes_agrupados(plugin, reactor_on, operacion):
    from core import actions, modify

    sesion, original, seleccion = modelo(plugin)
    antes = deepcopy(sesion.meta(original))
    profundidad = sesion.history.depth
    if operacion == 'copia':
        orden = actions.copy_entities(seleccion, 0, 4)
    elif operacion == 'simetria':
        orden = actions.mirror_entities(seleccion, (0, 2), (4, 2), keep_source=True)
    else:
        orden = modify.array_rect(seleccion, 2, 2, 4, 6)
    sesion.history.execute(orden)
    identidades = comprobar_grupos(sesion)
    assert len(identidades) == (4 if operacion == 'matriz' else 2)
    assert sesion.history.depth == profundidad + 1
    assert sesion.meta(original) == antes
    for _ in range(3):
        sesion.history.undo()
        assert comprobar_grupos(sesion) == {antes['id']}
        sesion.history.redo()
        assert comprobar_grupos(sesion) == identidades
        assert sesion.meta(original) == antes


@pytest.mark.parametrize('categoria', ['fachada', 'particion', 'medianera', 'sotano'])
@pytest.mark.parametrize('con_nivel', [False, True])
def test_copia_conserva_categoria_capa_nivel_y_cantidades(plugin, reactor_on, categoria, con_nivel):
    from core import actions

    sesion, original, seleccion = modelo(plugin, categoria, con_nivel)
    capa = original.dxf.layer
    assert not capa.startswith('ARQ-MUROS3D')
    intercambio = modulo(plugin, 'exchange')
    primero = next(e for e in intercambio.build(sesion.document.doc)['elements']
                   if e['id'] == sesion.meta(original)['id'])
    sesion.history.execute(actions.copy_entities(seleccion, 0, 4))
    ids = comprobar_grupos(sesion, capa)
    exportado = intercambio.build(sesion.document.doc)
    for elemento in exportado['elements']:
        if elemento['id'] in ids:
            for clave in ('ifc_class', 'level'):
                assert elemento[clave] == primero[clave]
            assert elemento['volume'] == pytest.approx(primero['volume'], abs=1e-9, rel=0)
            assert elemento['quantities'] == pytest.approx(primero['quantities'], abs=1e-9, rel=0)
            assert elemento['enums'] == primero['enums']
    sesion.history.undo()
    sesion.history.redo()
    assert comprobar_grupos(sesion, capa) == ids
    assert intercambio.build(sesion.document.doc) == exportado


def test_simetria_curva_conserva_identidad_y_arco_al_rehacer(plugin, reactor_on):
    from core import actions

    sesion, _original, seleccion = modelo(plugin, bulge=0.3)
    sesion.history.execute(actions.mirror_entities(seleccion, (0, 2), (4, 2), keep_source=True))
    antes = {sesion.meta(e)['id']: deepcopy(sesion.meta(e)) for e in sesion.walls().values()}
    ids = comprobar_grupos(sesion)
    for _ in range(3):
        sesion.history.undo()
        sesion.history.redo()
        assert comprobar_grupos(sesion) == ids
        assert {sesion.meta(e)['id']: sesion.meta(e) for e in sesion.walls().values()} == antes


def test_rehacer_no_acumula_las_caras_que_ya_no_pueden_reutilizarse(plugin, reactor_on):
    from core import actions

    sesion, _original, seleccion = modelo(plugin)
    sesion.history.execute(actions.copy_entities(seleccion, 0, 4))
    primera = sum(e.is_alive for e in sesion.document.doc.entitydb.values())
    for _ in range(8):
        sesion.history.undo()
        sesion.history.redo()
    assert sum(e.is_alive for e in sesion.document.doc.entitydb.values()) <= primera
    comprobar_grupos(sesion)
