# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: las operaciones CAD sobre escaleras conservan identidad, medidas y Deshacer.
from copy import deepcopy

import pytest

from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo
from tests.test_wall_tools import Session


def crear(plugin):
    sesion = Session(plugin)
    orden = modulo(plugin, 'escalera_tools').insertar(
        sesion.tool('MURO').ctx, (2, 3), 25, {'stair_type': 'l'})
    return sesion, orden.entity


def escaleras(sesion):
    return [e for e in sesion.document.doc.modelspace()
            if (sesion.meta(e) or {}).get('kind') == 'stair']


@pytest.mark.parametrize('operacion', ['copia', 'simetria', 'giro_copia'])
def test_copia_con_identidad_estable_al_rehacer(plugin, reactor_on, operacion):
    from core import actions
    sesion, original = crear(plugin)
    identidad = sesion.meta(original)['id']
    orden = {
        'copia': lambda: actions.copy_entities([original], 10, 4),
        'simetria': lambda: actions.mirror_entities([original], (0, 0), (1, 0)),
        'giro_copia': lambda: actions.rotate_entities([original], (0, 0), 40, copy=True),
    }[operacion]()
    sesion.history.execute(orden)
    ids = {sesion.meta(e)['id'] for e in escaleras(sesion)}
    assert len(ids) == 2
    copia = next(e for e in escaleras(sesion) if sesion.meta(e)['id'] != identidad)
    assert sesion.meta(copia)['copied_from'] == identidad
    sesion.history.undo()
    assert [sesion.meta(e)['id'] for e in escaleras(sesion)] == [identidad]
    sesion.history.redo()
    assert {sesion.meta(e)['id'] for e in escaleras(sesion)} == ids
    assert not any(p['code'] == 'duplicado' for p in
                   modulo(plugin, 'integrity').audit(sesion.document.doc))


def test_uniones_repara_una_copia_sin_reactor(plugin):
    sesion, original = crear(plugin)
    copia = original.copy()
    sesion.document.doc.modelspace().add_entity(copia)
    from ezdxf.math import Matrix44
    copia.transform(Matrix44.translate(12, 4, 0))
    sesion.history.execute(modulo(plugin, 'wall_network').RegenerateContoursCommand())
    assert sesion.meta(copia)['id'] != sesion.meta(original)['id']
    assert sesion.meta(copia)['position'] == pytest.approx((14, 7))


def test_movimiento_se_reconcilia_una_vez_y_se_deshace(plugin, reactor_on):
    from core import actions
    sesion, entidad = crear(plugin)
    antes = deepcopy(sesion.meta(entidad))
    sesion.history.execute(actions.move_entities([entidad], 4, 5))
    assert sesion.meta(entidad)['position'] == pytest.approx((6, 8))
    assert modulo(plugin, 'escaleras').leer(entidad)['position'] == pytest.approx((6, 8))
    sesion.history.undo()
    assert sesion.meta(entidad) == antes
    sesion.history.redo()
    assert sesion.meta(entidad)['position'] == pytest.approx((6, 8))


def test_bloqueo_incluye_escaleras_y_nombre_del_diagnostico(plugin):
    sesion, entidad = crear(plugin)
    sesion.document.doc.layers.get(entidad.dxf.layer).lock()
    captura = modulo(plugin, 'level_layers').locked_snapshot(sesion.document)
    assert entidad.dxf.handle in captura
    assert modulo(plugin, 'integrity')._label({'kind': 'stair', 'name': 'Norte'}) == 'Escalera Norte'


def test_plantas_de_escaleras_usan_capas_y_estados_del_anfitrion(plugin):
    sesion, baja = crear(plugin)
    contexto = sesion.tool('MURO').ctx
    niveles = modulo(plugin, 'levels')
    catalogo = niveles.load(sesion.document)
    catalogo['levels'].append({'id': 'alta', 'name': 'Alta', 'elevation': 3})
    niveles.apply(contexto, catalogo)
    alta = modulo(plugin, 'escalera_tools').insertar(
        contexto, (12, 0), 0,
        {'stair_type': 'u', 'base': 3, 'level_id': 'alta', 'level': 'Alta'}).entity
    capas = modulo(plugin, 'level_layers')
    assert baja.dxf.layer != alta.dxf.layer
    assert alta.dxf.layer == 'ARQ-ESCALERAS' + capas.suffix(niveles.load(sesion.document), 'alta')
    capas.set_state(contexto, 'alta', 'on', False)
    assert sesion.document.doc.layers.get(alta.dxf.layer).is_off()
    assert sesion.document.doc.layers.get(baja.dxf.layer).is_on()
    sesion.history.undo()
    assert sesion.document.doc.layers.get(alta.dxf.layer).is_on()
    sesion.history.redo()
    assert sesion.document.doc.layers.get(alta.dxf.layer).is_off()


plugin = integracion.plugin
reactor_on = integracion.reactor_on
