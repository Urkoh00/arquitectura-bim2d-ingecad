# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la simetría y Deshacer de un INSERT no dejan un marco reflejado en la exportación.
from copy import deepcopy

import pytest
from ezdxf.math import Matrix44

from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo
from tests.test_wall_tools import Session

plugin = integracion.plugin


@pytest.fixture
def reactores(plugin):
    from core import commands

    for reactor in plugin.reactors:
        commands.register_reactor(reactor, 'auditoria3-p6-marco')
    yield
    commands.unregister_reactors('auditoria3-p6-marco')


def crear(plugin):
    sesion = Session(plugin)
    datos = modulo(plugin, 'muebles_catalogo').definicion('sofa_2')
    entidad = modulo(plugin, 'muebles').insertar(sesion.tool('MURO').ctx, (2, 3), datos).entity
    return sesion, entidad


def test_simetria_y_deshacer_restauran_tambien_el_contrato_del_insert(plugin, reactores):
    from core import actions

    sesion, entidad = crear(plugin)
    intercambio = modulo(plugin, 'exchange')
    antes = intercambio.build(sesion.document.doc)
    registro = deepcopy(sesion.meta(entidad))
    sesion.history.execute(actions.mirror_entities([entidad], (0, 0), (1, 0), keep_source=False))
    reflejado = intercambio.build(sesion.document.doc)
    assert reflejado['elements'][0]['id'] == registro['id']
    assert reflejado != antes
    for _ in range(3):
        sesion.history.undo()
        assert sesion.meta(entidad) == registro
        assert intercambio.build(sesion.document.doc) == antes
        sesion.history.redo()
        assert intercambio.build(sesion.document.doc) == reflejado


def test_simetria_sobre_el_propio_anclaje_sigue_siendo_una_transformacion_real(plugin, reactores):
    from core import actions

    sesion, entidad = crear(plugin)
    sesion.history.execute(actions.mirror_entities([entidad], (1, 3), (3, 3), keep_source=False))
    elemento = modulo(plugin, 'exchange').build(sesion.document.doc)['elements'][0]
    assert elemento['params']['position'] == pytest.approx((2, 3))
    assert elemento['params']['mirrored'] is True
    puntos = [p for f in elemento['faces'] for p in f['outer']]
    assert min(p[1] for p in puntos) == pytest.approx(3)
    assert max(p[1] for p in puntos) == pytest.approx(3.85)


def test_testigo_en_xy_no_descarta_un_desplazamiento_real_en_z(plugin):
    sesion, entidad = crear(plugin)
    registro = sesion.meta(entidad)
    entidad.transform(Matrix44.translate(0, 0, 1))
    leido = modulo(plugin, 'frame').reconcile(entidad, registro)
    assert leido['base'] == pytest.approx(registro['base'] + 1)
    assert leido['id'] == registro['id']
