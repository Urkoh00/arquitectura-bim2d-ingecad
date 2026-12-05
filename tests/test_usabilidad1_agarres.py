# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: editar el muro propietario conserva vanos, identidad, cancelación y protección.
import copy

import pytest

from tests.test_r12_conversion import module
from tests.test_wall_tools import Session, draw

pytest_plugins = ['tests.test_ingecad_integration']


def escenario(plugin, referencia='eje'):
    sesion = Session(plugin)
    arquitectura = module(sesion, 'architectural_v10')
    transacciones = module(sesion, 'transactions')
    contexto = sesion.tool('MURO').ctx
    muro = arquitectura.create_wall((0, 0), (6, 0), .20, 3, 0, referencia)
    transacciones.apply_architectural_change(contexto, muro)
    vano = arquitectura.create_opening(muro.entity, 2, .9, 0, 2.1, kind='puerta')
    transacciones.apply_architectural_change(contexto, vano, kind='opening')
    return sesion, contexto, muro.entity, vano.entity


@pytest.mark.parametrize('referencia', ['eje', 'izquierda', 'derecha'])
def test_solo_tres_agarres_del_propietario_y_ninguno_del_contorno(plugin, referencia):
    sesion, _contexto, muro, _vano = escenario(plugin, referencia)
    manejador = plugin.grip_handlers['LWPOLYLINE']
    assert manejador.grips(muro) == []
    assert len({id(plugin.grip_handlers[t]) for t in ('LINE', 'ARC', 'LWPOLYLINE')}) == 1
    contornos = [e for e in sesion.document.doc.modelspace()
                 if (sesion.meta(e) or {}).get('kind') == 'junction_edge']
    assert contornos
    portadores = [e for e in contornos if manejador.grips(e)]
    assert len(portadores) == 1
    assert [p[:2] for p in manejador.grips(portadores[0])] == [(0, 0), (6, 0), (3, 0)]


@pytest.mark.parametrize('indice,punto,inicial,final,posicion', [
    (0, (-1, 0), (-1, 0), (6, 0), 3),
    (1, (7, 0), (0, 0), (7, 0), 2),
    (2, (3, 2), (0, 2), (6, 2), 2),
])
def test_edicion_y_un_deshacer_conservan_muro_y_puerta(
    plugin, indice, punto, inicial, final, posicion
):
    sesion, contexto, muro, vano = escenario(plugin)
    manejador = plugin.grip_handlers['LWPOLYLINE']
    antes = (copy.deepcopy(sesion.meta(muro)), copy.deepcopy(sesion.meta(vano)))
    sesion.history.execute(manejador.drop(contexto, muro, indice, '', punto))
    assert sesion.meta(muro)['a'] == list(inicial)
    assert sesion.meta(muro)['b'] == list(final)
    assert sesion.meta(vano)['offset'] == pytest.approx(posicion)
    assert sesion.meta(muro)['id'] == antes[0]['id']
    assert sesion.meta(vano)['id'] == antes[1]['id']
    assert sesion.meta(vano)['wall_id'] == antes[0]['id']
    if indice == 2:
        assert min(p[1] for p in vano.get_points('xy')) > 1
    despues = (copy.deepcopy(sesion.meta(muro)), copy.deepcopy(sesion.meta(vano)))
    sesion.history.undo()
    assert (sesion.meta(muro), sesion.meta(vano)) == antes
    sesion.history.redo()
    assert (sesion.meta(muro), sesion.meta(vano)) == despues


def test_previsualizar_varias_veces_y_cancelar_restaura_todo(plugin):
    from core.actions import SnapshotCommand

    sesion, contexto, muro, vano = escenario(plugin)
    manejador = plugin.grip_handlers['LWPOLYLINE']
    antes = muro.dxfattribs(), list(muro.get_points()), muro.closed
    modelo = copy.deepcopy(sesion.meta(muro))
    puerta = copy.deepcopy(sesion.meta(vano))
    instantanea = SnapshotCommand([muro])
    for punto in ((3, 1), (3, 2), (3, 3)):
        assert manejador.move(muro, 2, 'center', punto)
        assert sesion.meta(muro) == modelo
        assert sesion.meta(vano) == puerta
    assert max(p[1] for p in muro.get_points('xy')) == pytest.approx(3.1)
    instantanea.undo(sesion.document)
    assert (muro.dxfattribs(), list(muro.get_points()), muro.closed) == antes
    # El anfitrión restaura también antes de ejecutar el comando de drop.
    sesion.history.execute(manejador.drop(contexto, muro, 2, 'center', (3, 2)))
    assert sesion.meta(muro)['a'] == [0, 2]
    assert not muro.closed


@pytest.mark.parametrize('indice,punto', [(1, (2.1, 0)), (1, (0, 0)), (2, (float('nan'), 0))])
def test_rechazo_no_deja_vano_fuera_ni_muro_degenerado(plugin, indice, punto):
    sesion, contexto, muro, vano = escenario(plugin)
    antes = copy.deepcopy(sesion.meta(muro)), copy.deepcopy(sesion.meta(vano))
    manejador = plugin.grip_handlers['LWPOLYLINE']
    sesion.history.execute(manejador.drop(contexto, muro, indice, '', punto))
    assert (sesion.meta(muro), sesion.meta(vano)) == antes
    assert any('sin modificar' in mensaje for mensaje in sesion.out)


def test_capa_bloqueada_no_ofrece_agarres(plugin):
    sesion, contexto, muro, _vano = escenario(plugin)
    sesion.document.doc.layers.get(muro.dxf.layer).lock()
    manejador = plugin.grip_handlers['LWPOLYLINE']
    assert manejador.grips(muro) == []
    antes = copy.deepcopy(sesion.meta(muro))
    sesion.history.execute(manejador.drop(contexto, muro, 2, 'center', (3, 2)))
    assert sesion.meta(muro) == antes


def test_polilinea_y_linea_ajenas_conservan_agarres_y_movimiento_nativos(plugin):
    sesion = Session(plugin)
    manejador = plugin.grip_handlers['LWPOLYLINE']
    for entidad in (sesion.document.doc.modelspace().add_line((0, 0), (1, 0)),
                    sesion.document.doc.modelspace().add_lwpolyline([(0, 0), (1, 0)])):
        assert manejador.grips(entidad) is None
        assert manejador.move(entidad, 0, 'endpoint', (2, 0)) is False
        assert manejador.drop(None, entidad, 0, 'endpoint', (2, 0)) is None


def test_ejes_estructurales_conservan_su_manejador(plugin):
    sesion = Session(plugin)
    rejillas = module(sesion, 'grids')
    contexto = sesion.tool('MURO').ctx
    module(sesion, 'transactions').apply_architectural_change(
        contexto, rejillas.create_grid((0, 0), {'x': '1x4', 'y': '1x3'})
    )
    entidad, _datos = rejillas.axes(sesion.document.doc)[0]
    manejador = plugin.grip_handlers['LWPOLYLINE']
    assert manejador.grips(entidad) == rejillas.GridGrips().grips(entidad)
    originales = rejillas.endpoints(entidad)
    destino = (originales[1][0] + .5, originales[1][1])
    sesion.history.execute(manejador.drop(contexto, entidad, 1, 'endpoint', destino))
    assert rejillas.endpoints(entidad)[1] == destino
    sesion.history.undo()
    assert rejillas.endpoints(entidad) == originales


def test_trasladar_fachada_conserva_esquinas_y_superficie_por_caras_interiores(plugin):
    sesion = Session(plugin)
    herramienta = sesion.tool('MURO')
    herramienta.thickness = .2
    herramienta.reference = 'eje'
    draw(herramienta, (0, 0), (5, 0), (5, 4), (0, 4), (0, 0))
    sesion.tool('RECINTO').on_point((2, 2))
    muros = list(sesion.walls().values())
    muro = next(e for e in muros if sesion.meta(e)['a'] == [5, 0])
    recinto = next(e for e in sesion.document.doc.modelspace()
                   if (sesion.meta(e) or {}).get('kind') == 'space')
    antes = {e.dxf.handle: copy.deepcopy(sesion.meta(e)) for e in [*muros, recinto]}
    assert sesion.meta(recinto)['area'] == pytest.approx(4.8 * 3.8)
    manejador = plugin.grip_handlers['LWPOLYLINE']
    sesion.history.execute(manejador.drop(herramienta.ctx, muro, 2, 'center', (6, 2)))
    assert sesion.meta(recinto)['area'] == pytest.approx(5.8 * 3.8)
    assert {sesion.meta(e)['id'] for e in muros} == {d['id'] for d in antes.values() if d['kind'] == 'wall'}
    assert sesion.meta(recinto)['id'] == antes[recinto.dxf.handle]['id']
    sesion.history.undo()
    assert all(sesion.meta(e) == antes[e.dxf.handle] for e in [*muros, recinto])
    sesion.history.redo()
    assert sesion.meta(recinto)['area'] == pytest.approx(5.8 * 3.8)


def test_no_arrastra_esquina_coincidente_de_otra_planta(plugin):
    sesion, contexto, muro, _vano = escenario(plugin)
    arquitectura = module(sesion, 'architectural_v10')
    vecino = arquitectura.create_wall((6, 0), (6, 4), .2, 3, 3, 'eje')
    module(sesion, 'transactions').apply_architectural_change(contexto, vecino)
    antes = copy.deepcopy(sesion.meta(vecino.entity))
    sesion.history.execute(plugin.grip_handlers['LWPOLYLINE'].drop(contexto, muro, 1, '', (7, 0)))
    assert sesion.meta(vecino.entity) == antes


def test_muro_vecino_bloqueado_rechaza_el_gesto_completo(plugin):
    sesion, contexto, muro, vano = escenario(plugin)
    arquitectura = module(sesion, 'architectural_v10')
    vecino = arquitectura.create_wall((6, 0), (6, 4), .2, 3, 0, 'eje')
    module(sesion, 'transactions').apply_architectural_change(contexto, vecino)
    sesion.document.doc.layers.new('PROTEGIDA')
    vecino.entity.dxf.layer = 'PROTEGIDA'
    sesion.document.doc.layers.get('PROTEGIDA').lock()
    antes = {e.dxf.handle: copy.deepcopy(sesion.meta(e)) for e in (muro, vano, vecino.entity)}
    sesion.history.execute(plugin.grip_handlers['LWPOLYLINE'].drop(contexto, muro, 1, '', (7, 0)))
    assert all(sesion.meta(e) == antes[e.dxf.handle] for e in (muro, vano, vecino.entity))
    assert any('sin modificar' in mensaje for mensaje in sesion.out)
