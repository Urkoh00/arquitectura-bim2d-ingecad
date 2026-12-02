# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: altura real de muros y pilares ligada al forjado, con cantidades e historial coherentes.
from copy import deepcopy

import pytest
from core.actions import EraseCommand

from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo
from tests.test_wall_tools import Session

plugin = integracion.plugin


def caso(plugin, clase='wall', referencia='slab_underside'):
    sesion = Session(plugin)
    niveles = modulo(plugin, 'levels')
    catalogo = niveles.load(sesion.document)
    inferior = catalogo['active']
    superior = 'nivel_superior_r53'
    catalogo['levels'].append({'id': superior, 'name': 'Primera', 'elevation': 3.0})
    sesion.history.execute(niveles.StoreCatalog(catalogo))
    ctx = sesion.tool('MURO').ctx
    cambios = modulo(plugin, 'transactions')
    forjados = modulo(plugin, 'slabs')
    crear_forjado = forjados.create(
        [(-1, -1), (7, -1), (7, 7), (-1, 7)], top=3.0, thickness=0.2,
        level_id=superior, level='Primera'
    )
    cambios.apply_architectural_change(ctx, crear_forjado)
    forjado = crear_forjado.entity
    enlace = {'height_constraint': 'level', 'top_reference': referencia,
              'top_slab_id': sesion.meta(forjado)['id'], 'top_level_id': superior,
              'level_id': inferior, 'base_offset': 0.0, 'top_offset': 0.0}
    if clase == 'wall':
        crear = modulo(plugin, 'architectural_v10').create_wall(
            (0, 0), (4, 0), .2, 3.0, **enlace
        )
    else:
        crear = modulo(plugin, 'columns').column_command(
            (2, 2), dict(shape='rect', width=.3, depth=.4, height=3.0, base=0.0, **enlace)
        )
    cambios.apply_architectural_change(ctx, crear, kind=clase)
    return sesion, crear.entity, forjado


def engrosar(plugin, sesion, forjado, espesor):
    cambio = modulo(plugin, 'slab_tools').edit_change(
        sesion.tool('MURO').ctx, forjado,
        {'name': 'Forjado', 'material': 'Sin definir', 'thickness': espesor, 'top_offset': 0.0}
    )
    modulo(plugin, 'transactions').apply_architectural_change(sesion.tool('MURO').ctx, cambio)


@pytest.mark.parametrize('clase', ['wall', 'column'])
def test_altura_a_cara_inferior_recalcula_cantidades_y_un_deshacer(plugin, clase):
    sesion, entidad, forjado = caso(plugin, clase)
    original = deepcopy(sesion.meta(entidad))
    assert original['height'] == pytest.approx(2.8)
    assert original['top_reference'] == 'slab_underside'
    profundidad = sesion.history.depth
    engrosar(plugin, sesion, forjado, .3)
    assert sesion.history.depth == profundidad + 1
    nuevo = deepcopy(sesion.meta(entidad))
    assert nuevo['height'] == pytest.approx(2.7)
    assert nuevo['id'] == original['id']
    contrato = modulo(plugin, 'exchange').build(sesion.document.doc)
    elemento = next(e for e in contrato['elements'] if e['id'] == nuevo['id'])
    assert elemento['params']['height'] == pytest.approx(2.7)
    assert elemento['params']['top_slab_id'] == sesion.meta(forjado)['id']
    assert elemento['quantities']['NetVolume'] == pytest.approx(4 * .2 * 2.7 if clase == 'wall'
                                                              else .3 * .4 * 2.7)
    cotas = [p[2] for cara in elemento['faces'] for p in cara['outer']]
    assert max(cotas) - min(cotas) == pytest.approx(2.7)
    sesion.history.undo()
    assert sesion.meta(entidad) == original
    assert modulo(plugin, 'slabs').read(forjado)['thickness'] == pytest.approx(.2)
    sesion.history.redo()
    assert sesion.meta(entidad) == nuevo


@pytest.mark.parametrize('clase', ['wall', 'column'])
def test_a_cota_nominal_no_cambia_al_engrosar_forjado(plugin, clase):
    sesion, entidad, forjado = caso(plugin, clase, 'level')
    antes = deepcopy(sesion.meta(entidad))
    engrosar(plugin, sesion, forjado, .3)
    assert sesion.meta(entidad)['height'] == pytest.approx(3.0)
    assert sesion.meta(entidad)['id'] == antes['id']


@pytest.mark.parametrize('clase', ['wall', 'column'])
def test_no_se_borra_el_forjado_referenciado_ni_se_crea_altura_negativa(plugin, clase):
    sesion, entidad, forjado = caso(plugin, clase)
    original = deepcopy(sesion.meta(entidad))
    profundidad = sesion.history.depth
    with pytest.raises(ValueError, match='[Ff]orjado'):
        modulo(plugin, 'transactions').apply_architectural_change(
            sesion.tool('MURO').ctx, EraseCommand([forjado])
        )
    assert forjado.dxf.owner is not None
    assert sesion.meta(entidad) == original
    assert sesion.history.depth == profundidad
    with pytest.raises(ValueError, match='positiva'):
        engrosar(plugin, sesion, forjado, 4)
    assert sesion.meta(entidad) == original
    assert modulo(plugin, 'slabs').read(forjado)['thickness'] == pytest.approx(.2)


@pytest.mark.parametrize('clase', ['wall', 'column'])
def test_cambio_cota_superior_usa_el_forjado_propuesto_y_conserva_desfases(plugin, clase):
    sesion, entidad, forjado = caso(plugin, clase)
    niveles = modulo(plugin, 'levels')
    catalogo = niveles.load(sesion.document)
    catalogo['levels'][1]['elevation'] = 4.0
    niveles.apply(sesion.tool('MURO').ctx, catalogo)
    assert sesion.meta(entidad)['height'] == pytest.approx(3.8)
    assert modulo(plugin, 'slabs').read(forjado)['base'] == pytest.approx(3.8)
    sesion.history.undo()
    assert sesion.meta(entidad)['height'] == pytest.approx(2.8)


def test_recinto_auto_y_alturas_fijas_conviven_con_el_vinculo(plugin, tmp_path):
    sesion, muro, forjado = caso(plugin)
    api = modulo(plugin, 'architectural_v10')
    tx = modulo(plugin, 'transactions')
    ctx = sesion.tool('MURO').ctx
    campos = {k: sesion.meta(muro)[k] for k in (
        'height_constraint', 'top_reference', 'top_slab_id', 'top_level_id', 'level_id',
        'base_offset', 'top_offset')}
    for a, b in [((4, 0), (4, 4)), ((4, 4), (0, 4)), ((0, 4), (0, 0))]:
        tx.apply_architectural_change(ctx, api.create_wall(a, b, .2, **campos))
    fijo = api.create_wall((8, 0), (10, 0), .2, 2.45)
    tx.apply_architectural_change(ctx, fijo)
    recinto = sesion.tool('RECINTO')
    recinto.height_mode = 'auto'
    recinto.on_point((2, 2))
    espacios = [e for e in sesion.document.doc.modelspace()
                if (sesion.meta(e) or {}).get('kind') == 'space']
    assert len(espacios) == 1
    anterior = deepcopy(sesion.meta(espacios[0]))
    engrosar(plugin, sesion, forjado, .3)
    contrato = modulo(plugin, 'exchange').build(sesion.document.doc)
    espacio = next(e for e in contrato['elements'] if e['id'] == anterior['id'])
    assert espacio['quantities']['NetVolume'] == pytest.approx(3.8 * 3.8 * 2.7)
    assert sesion.meta(fijo.entity)['height'] == pytest.approx(2.45)
    ruta = tmp_path / 'alturas.arqbim'
    intercambio = modulo(plugin, 'exchange')
    intercambio.write(sesion.document.doc, ruta)
    import json
    guardado = json.loads(ruta.read_text())
    assert next(e for e in guardado['elements'] if e['id'] == sesion.meta(muro)['id'])[
        'params']['top_reference'] == 'slab_underside'
    sesion.history.undo()
    assert sesion.meta(espacios[0]) == anterior


@pytest.mark.parametrize('clase', ['wall', 'column'])
def test_desfases_y_seleccion_de_forjado_son_explicitos(plugin, clase):
    sesion, entidad, _forjado = caso(plugin, clase)
    cambios = {'base_offset': .15, 'top_offset': .10}
    if clase == 'wall':
        orden = modulo(plugin, 'architectural_v10').edit_wall(entidad, **cambios)
    else:
        orden = modulo(plugin, 'columns').EditColumnCommand(entidad, cambios)
    modulo(plugin, 'transactions').apply_architectural_change(sesion.tool('MURO').ctx, orden)
    assert sesion.meta(entidad)['base'] == pytest.approx(.15)
    assert sesion.meta(entidad)['height'] == pytest.approx(2.75)
    registro = deepcopy(sesion.meta(entidad))
    registro['top_level_id'] = registro['level_id']
    with pytest.raises(ValueError, match='no pertenece'):
        modulo(plugin, 'wall_constraints').resolve(
            registro, modulo(plugin, 'levels').load(sesion.document), sesion.document.doc
        )
