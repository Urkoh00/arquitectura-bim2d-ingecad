# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: las órdenes nativas editan la pieza y el marco reconcilia sus parámetros.
from copy import deepcopy
import math

import pytest

from tests.aceptacion_planos2d import Sesion, cargar_perfil, modulo
from tests.test_r46_modelo import insertar

SPEC = cargar_perfil()


@pytest.fixture
def reactores():
    from core import commands

    for reactor in SPEC.reactors:
        commands.register_reactor(reactor, 'r46-edicion')
    yield
    commands.unregister_reactors('r46-edicion')


def muebles(sesion):
    return [e for e in sesion.document.doc.modelspace()
            if (sesion.datos(e) or {}).get('kind') == 'furniture']


@pytest.mark.parametrize('operacion', ('mover', 'girar', 'escalar', 'simetria'))
def test_edicion_nativa_conserva_id_y_reconcilia_parametros(reactores, operacion):
    from core import actions

    sesion = Sesion(SPEC)
    entidad = insertar(sesion, rotation=30, base=0.5).entity
    antes = deepcopy(sesion.datos(entidad))
    profundidad = sesion.history.depth
    if operacion == 'mover':
        orden = actions.move_entities([entidad], 4, -1)
    elif operacion == 'girar':
        orden = actions.rotate_entities([entidad], (2, 3), 70)
    elif operacion == 'escalar':
        orden = actions.scale_entities([entidad], (2, 3), 2)
    else:
        orden = actions.mirror_entities([entidad], (0, 0), (1, 0), keep_source=False)
    sesion.history.execute(orden)
    despues = deepcopy(sesion.datos(entidad))
    assert sesion.history.depth == profundidad + 1
    assert despues['id'] == antes['id']
    if operacion == 'mover':
        assert despues['position'] == pytest.approx([6, 2])
    elif operacion == 'girar':
        assert despues['rotation'] == pytest.approx(100)
    elif operacion == 'escalar':
        for clave in ('width', 'depth', 'height', 'base'):
            assert despues[clave] == pytest.approx(antes[clave] * 2)
    else:
        assert despues['position'] == pytest.approx([2, -3])
        assert despues['rotation'] == pytest.approx(-30)
        assert despues['mirrored'] is True
    for _ in range(3):
        sesion.history.undo()
        assert sesion.datos(entidad) == antes
        sesion.history.redo()
        assert sesion.datos(entidad) == despues
    assert not sesion.document.doc.audit().has_errors


@pytest.mark.parametrize('operacion', ('copia', 'matriz', 'simetria'))
def test_copias_tienen_id_propio_estable_al_rehacer(reactores, operacion):
    from core import actions, modify

    sesion = Sesion(SPEC)
    entidad = insertar(sesion, 'encimera_l', rotation=20).entity
    original = deepcopy(sesion.datos(entidad))
    if operacion == 'copia':
        orden = actions.copy_entities([entidad], 4, 0)
    elif operacion == 'matriz':
        orden = modify.array_rect([entidad], 2, 2, 4, 5)
    else:
        orden = actions.mirror_entities([entidad], (0, 0), (1, 0), keep_source=True)
    sesion.history.execute(orden)
    ids = {sesion.datos(e)['id'] for e in muebles(sesion)}
    assert len(ids) == (4 if operacion == 'matriz' else 2)
    assert sesion.datos(entidad) == original
    for _ in range(3):
        sesion.history.undo()
        assert len(muebles(sesion)) == 1
        sesion.history.redo()
        assert {sesion.datos(e)['id'] for e in muebles(sesion)} == ids
        assert sesion.datos(entidad) == original


def test_borrar_y_deshacer_no_destruye_definicion_de_bloque(reactores):
    from core import actions

    sesion = Sesion(SPEC)
    entidad = insertar(sesion).entity
    datos = deepcopy(sesion.datos(entidad))
    sesion.history.execute(actions.EraseCommand([entidad]))
    assert not muebles(sesion)
    for _ in range(3):
        sesion.history.undo()
        assert sesion.datos(muebles(sesion)[0]) == datos
        assert entidad.dxf.name in sesion.document.doc.blocks
        sesion.history.redo()
        assert not muebles(sesion)


@pytest.mark.parametrize('tipo', ('encimera_l', 'encimera_recta', 'mesa_comedor'))
def test_datos_y_trazos_nativos_tienen_la_misma_huella_tras_transformar(reactores, tipo):
    from core import actions

    sesion = Sesion(SPEC)
    entidad = insertar(sesion, tipo, rotation=17).entity
    sesion.history.execute(actions.scale_entities([entidad], (0, 0), 1.3))
    sesion.history.execute(actions.rotate_entities([entidad], (0, 0), 51))
    datos = sesion.datos(entidad)
    esperados = [modulo('muebles').puntos_planta(datos, trazo['points'])
                 for trazo in modulo('muebles_catalogo').simbolo(datos)]
    reales = [[tuple(p[:2]) for p in e.get_points('xy')] for e in entidad.virtual_entities()]
    assert len(esperados) == len(reales)
    for trazo_esperado, trazo_real in zip(esperados, reales):
        assert len(trazo_esperado) == len(trazo_real)
        assert all(math.dist(a, b) < 1e-8 for a, b in zip(trazo_esperado, trazo_real))


def test_cambio_de_cota_actualiza_referencia_y_protege_nivel_usado(reactores):
    sesion = Sesion(SPEC)
    niveles = modulo('levels')
    catalogo = niveles.load(sesion.document)
    niveles.apply(sesion.ctx, catalogo)
    entidad = insertar(sesion).entity
    antes = deepcopy(sesion.datos(entidad))
    catalogo = niveles.load(sesion.document)
    catalogo['levels'][0]['elevation'] = 3
    niveles.apply(sesion.ctx, catalogo)
    assert sesion.datos(entidad)['base'] == 3
    assert entidad.dxf.insert.z == 3
    sesion.history.undo()
    assert sesion.datos(entidad) == antes
    assert entidad.dxf.insert.z == 0
    sesion.history.redo()
    catalogo = niveles.load(sesion.document)
    catalogo['levels'].append({'id': 'otra', 'name': 'Otra', 'elevation': 6})
    catalogo['levels'].pop(0)
    catalogo['active'] = 'otra'
    with pytest.raises(ValueError, match='nivel'):
        niveles.apply(sesion.ctx, catalogo)
