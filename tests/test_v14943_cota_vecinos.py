# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: cota hasta los muros vecinos paralelos, traslado con sus encuentros y candado (v1.49.43).
import math

import pytest
from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo
from tests.test_usabilidad1_agarres import Session, module

plugin = integracion.plugin


def _habitacion(plugin, grados=0.0, origen=(0.0, 0.0)):
    """Caja de 6 × 4 con un tabique en T a los 3 m; devuelve (sesión, ctx, {nombre: entidad})."""
    sesion = Session(plugin)
    arq, tr = module(sesion, 'architectural_v10'), module(sesion, 'transactions')
    ctx = sesion.tool('MURO').ctx
    c, s = math.cos(math.radians(grados)), math.sin(math.radians(grados))
    p = lambda x, y: (origen[0] + c * x - s * y, origen[1] + s * x + c * y)
    muros = {}
    for nombre, a, b, e in (('sur', (0, 0), (6, 0), .2), ('norte', (0, 4), (6, 4), .2), ('oeste', (0, 0), (0, 4), .2),
                            ('este', (6, 0), (6, 4), .2), ('tabique', (3, 0), (3, 4), .1)):
        cambio = arq.create_wall(p(*a), p(*b), e, 3, 0, 'eje')
        tr.apply_architectural_change(ctx, cambio)
        muros[nombre] = cambio.entity
    return sesion, ctx, muros, p


def _cotas(plugin, ctx, muro):
    cotas = modulo(plugin, 'cotas_seleccion_modelo')
    return cotas.seleccion(ctx, cotas.representantes(ctx, muro))


def _local(sesion, p, entidad, indice):
    """Coordenadas del punto ``indice`` del muro en el sistema de la habitación."""
    x, y = sesion.meta(entidad)['ab'[indice]]
    o = p(0, 0)
    ux, uy = p(1, 0)[0] - o[0], p(1, 0)[1] - o[1]
    return ((x - o[0]) * ux + (y - o[1]) * uy, -(x - o[0]) * uy + (y - o[1]) * ux)


@pytest.mark.parametrize('grados, origen', ((0.0, (0.0, 0.0)), (27.0, (702345.1, 4301234.5))))
def test_la_cota_al_vecino_mueve_el_muro_con_sus_encuentros(plugin, grados, origen):
    sesion, ctx, m, p = _habitacion(plugin, grados, origen)
    d = _cotas(plugin, ctx, m['sur'])
    assert d['valores']['vecino_a'] == pytest.approx(3.8) and 'vecino_b' not in d['valores']
    assert 'vecino_a' in d['editables']
    antes = {n: dict(sesion.meta(e)) for n, e in m.items()}
    modulo(plugin, 'cotas_seleccion_modelo').aplicar(ctx, d, 'vecino_a', '350cm')
    assert _local(sesion, p, m['sur'], 0) == pytest.approx((0.0, 0.3), abs=1e-6)
    assert _local(sesion, p, m['sur'], 1) == pytest.approx((6.0, 0.3), abs=1e-6)
    for nombre in ('oeste', 'este', 'tabique'):              # esquinas y T le siguen
        assert _local(sesion, p, m[nombre], 0)[1] == pytest.approx(0.3, abs=1e-6)
        assert _local(sesion, p, m[nombre], 1)[1] == pytest.approx(4.0, abs=1e-6)
    assert _cotas(plugin, ctx, m['sur'])['valores']['vecino_a'] == pytest.approx(3.5)
    sesion.history.undo()
    assert {n: dict(sesion.meta(e)) for n, e in m.items()} == antes


def test_el_candado_hace_que_el_muro_siga_a_su_vecino(plugin):
    sesion, ctx, m, p = _habitacion(plugin)
    cotas = modulo(plugin, 'cotas_seleccion_modelo')
    vecinos = modulo(plugin, 'cotas_muro_modelo')
    d = _cotas(plugin, ctx, m['tabique'])
    assert d['valores']['vecino_a'] == pytest.approx(2.85) and d['valores']['vecino_b'] == pytest.approx(2.85)
    # El tabique va de sur a norte: su lado «a» (a la izquierda) es el muro oeste.
    assert d['vecinos']['vecino_a']['id'] == sesion.meta(m['oeste'])['id']
    assert vecinos.alternar_candado(ctx, d, 'vecino_a') is True        # el tabique sigue al muro oeste
    d = _cotas(plugin, ctx, m['tabique'])
    assert d['candados']['vecino_a'] and 'vecino_a' not in d['editables']
    with pytest.raises(ValueError, match='candado'):
        cotas.aplicar(ctx, d, 'vecino_a', '2')
    with pytest.raises(ValueError, match='otro lado'):
        cotas.aplicar(ctx, d, 'vecino_b', '2')
    # El muro oeste se aleja 0,5 m del tabique: el tabique le sigue en el mismo Deshacer.
    antes = {n: dict(sesion.meta(e)) for n, e in m.items()}
    cotas.aplicar(ctx, _cotas(plugin, ctx, m['oeste']), 'vecino_b', '3,35')
    assert sesion.meta(m['oeste'])['a'][0] == pytest.approx(-0.5)
    assert sesion.meta(m['tabique'])['a'][0] == pytest.approx(2.5)
    assert sesion.meta(m['tabique'])['b'] == pytest.approx([2.5, 4.0])
    assert _cotas(plugin, ctx, m['tabique'])['valores']['vecino_a'] == pytest.approx(2.85)
    sesion.history.undo()
    assert {n: dict(sesion.meta(e)) for n, e in m.items()} == antes
    # Moverlo con la paleta (propiedades de la selección) también lo arrastra.
    modulo(plugin, 'paleta_arq').aplicar(ctx, [m['oeste']], 'centro_x', -1.0)
    assert sesion.meta(m['oeste'])['a'][0] == pytest.approx(-1.0)
    assert sesion.meta(m['tabique'])['a'][0] == pytest.approx(2.0)
    sesion.history.undo()
    # Si se mueven juntos no cambia nada: el muro este no está bloqueado y se mueve solo.
    modulo(plugin, 'paleta_arq').aplicar(ctx, [m['este']], 'centro_x', 7.0)
    assert sesion.meta(m['tabique'])['a'][0] == pytest.approx(3.0)
    # Quitar el candado.
    assert vecinos.alternar_candado(ctx, _cotas(plugin, ctx, m['tabique']), 'vecino_a') is False
    assert 'candados' not in sesion.meta(m['tabique'])


def test_las_copias_no_heredan_el_candado():
    from arquitectura_ingecad.esquemas_modelo import CAMPOS_CLONADO_MURO, ESQUEMAS

    assert 'candados' not in CAMPOS_CLONADO_MURO and 'candados' in ESQUEMAS['wall'].opcionales
    from arquitectura_ingecad import muros_vecinos as MV

    registro = {'id': 'w', 'candados': [{'vecino': 'x', 'lado': 1, 'distancia': 2.0}, {'vecino': 3, 'lado': 2}]}
    assert MV.candados(registro) == [{'vecino': 'x', 'lado': 1, 'distancia': 2.0}]
    assert 'candados' not in MV.quitar_candado(registro, 'vecino_a')


def test_la_orden_cotavecino_por_texto(plugin):
    sesion, ctx, m, _p = _habitacion(plugin)
    herramienta = sesion.tool('COTAVECINO')
    cotas = modulo(plugin, 'cotas_seleccion_modelo')
    herramienta.on_selection(cotas.representantes(ctx, m['tabique']))
    assert herramienta.on_option('a') and herramienta.rol == 'vecino_a'
    assert herramienta.on_option('C')
    assert sesion.meta(m['tabique'])['candados'][0]['vecino'] == sesion.meta(m['oeste'])['id']
    herramienta = sesion.tool('COTAVECINO')
    herramienta.on_selection(cotas.representantes(ctx, m['sur']))
    assert herramienta.rol == 'vecino_a'                     # un solo vecino: no pregunta el lado
    herramienta.on_option('3,5')
    assert sesion.meta(m['sur'])['a'][1] == pytest.approx(0.3)
