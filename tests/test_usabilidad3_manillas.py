# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: manillas en L de 5 y 12 cm, caras simétricas y volumen de la geometría real.
import math

import pytest
from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo
from tests.test_r28_oscilobatiente import ventana

plugin = integracion.plugin


def modelo(plugin, tipo='door', mano=0, lado=1, **cambios):
    api = modulo(plugin, 'openings')
    muro = modulo(plugin, 'geom.junctions').Wall('m', (0, 0), (6, 0), .2)
    registro = ventana(type=tipo, hinge=mano, side=lado, operation='SWINGING',
                       width=1.2, height=2.1, sill=0, **cambios)
    registro.update(id='carpinteria', wall_id='m')
    registro.setdefault('angle', 90)  # Estos casos miden la L proyectada de una hoja abierta.
    return api, muro, registro


@pytest.mark.parametrize('tipo', ['door', 'window'])
@pytest.mark.parametrize('mano', [0, 1])
@pytest.mark.parametrize('lado', [-1, 1])
def test_piezas_conservan_dos_brazos_ortogonales_de_medida_real(plugin, tipo, mano, lado):
    api, muro, registro = modelo(plugin, tipo, mano, lado)
    piezas = [p for p in api.carpentry_parts(muro, registro, 0) if p['role'] == 'handle']
    assert len(piezas) == (2 if tipo == 'door' else 1)
    for pieza in piezas:
        a, b, c = pieza['axis']
        assert math.dist(a, b) == pytest.approx(.12)
        assert math.dist(b, c) == pytest.approx(.05)
        assert sum((b[i] - a[i]) * (c[i] - b[i]) for i in range(2)) == pytest.approx(0)
        assert len(pieza['boxes']) == 2
        volumen_caja = math.prod(pieza['box'][i + 1] - pieza['box'][i] for i in (0, 2, 4))
        volumen_real = sum(math.prod(caja[i + 1] - caja[i] for i in (0, 2, 4))
                           for caja in pieza['boxes'])
        assert volumen_real < volumen_caja


@pytest.mark.parametrize('tipo', ['door', 'window'])
@pytest.mark.parametrize('operacion', ['SWINGING', 'SLIDING'])
def test_planta_dibuja_la_L_con_las_mismas_medidas(plugin, tipo, operacion):
    api, muro, registro = modelo(plugin, tipo)
    registro['operation'] = operacion
    lineas = [g[1] for g in api.plan_symbol(muro, registro)
              if g[0] == 'poly' and not g[2] and len(g[1]) == 3]
    assert len(lineas) == (2 if tipo == 'door' and operacion == 'SWINGING' else 1)
    for a, b, c in lineas:
        assert math.dist(a, b) == pytest.approx(.12)
        assert math.dist(b, c) == pytest.approx(.05)


@pytest.mark.parametrize('tipo', ['door', 'window'])
def test_contrato_usa_L_cerrada_sin_medicion_por_caja_envolvente(plugin, tipo):
    api, muro, registro = modelo(plugin, tipo)
    piezas = [p for p in api.carpentry_parts(muro, registro, 0) if p['role'] == 'handle']
    elemento = modulo(plugin, 'exchange')._filling(registro, muro, {'base': 0}, 'PB', 'v', 'm')
    manillas = [(i, p) for i, p in enumerate(elemento['parts']) if p['role'] == 'handle']
    solidos = modulo(plugin, 'geom.solids')
    for pieza, (indice, medida) in zip(piezas, manillas):
        esperado = sum(math.prod(caja[i + 1] - caja[i] for i in (0, 2, 4))
                       for caja in pieza['boxes'])
        caras = [(f['outer'], f.get('holes', [])) for f in elemento['faces'] if f['part'] == indice]
        assert medida['volume'] == pytest.approx(esperado)
        assert abs(solidos.face_volume(caras)) == pytest.approx(esperado)
    assert elemento['volume'] == pytest.approx(
        sum(p['volume'] for p in elemento['parts']))


def test_plano_v4_avisa_y_actualiza_las_manillas_sin_moverse(plugin):
    from copy import deepcopy
    from tests.test_r28_marcas_dibujo import modelo as modelo_memoria
    from tests.test_r28a_plano import generar

    sesion, _, _ = modelo_memoria(plugin)
    plano = generar(sesion, plugin)
    assert plano.VERSION >= 5
    entidad, datos = plano.planos(sesion.document.doc)[0]
    antiguo = deepcopy(datos)
    antiguo['version'] = 4
    modulo(plugin, 'architectural')._xdata(sesion.document.doc.modelspace(), entidad, antiguo)
    antes = deepcopy(sesion.meta(entidad))
    assert any('desactualizada' in aviso for aviso in plano.avisos(sesion.document.doc))
    assert sesion.meta(entidad) == antes
    plano.actualizar(sesion.tool('MURO').ctx)
    _, actualizado = plano.planos(sesion.document.doc)[0]
    assert actualizado['id'] == datos['id'] and actualizado['insert'] == datos['insert']
    assert actualizado['version'] == plano.VERSION
    assert not plano.avisos(sesion.document.doc)


@pytest.mark.parametrize('lado', [-1, 1])
@pytest.mark.parametrize('radio', [1.5, 8.0])
def test_hoja_curva_no_dobla_los_brazos_de_la_manilla(plugin, lado, radio):
    api, _, registro = modelo(plugin, 'window', lado=lado)
    registro.update(operation='SLIDING', curve_mode='curva', width_reference='eje')
    muro = modulo(plugin, 'geom.junctions').Wall(
        'm', (radio, 0), (0, radio), .2, bulge=math.tan(math.pi / 8))
    piezas = [p for p in api.carpentry_parts(muro, registro, 0) if p['role'] == 'handle']
    assert piezas
    for pieza in piezas:
        a, b, c = pieza['axis']
        assert math.dist(a, b) == pytest.approx(.12)
        assert math.dist(b, c) == pytest.approx(.05)
        assert sum((b[i] - a[i]) * (c[i] - b[i]) for i in range(2)) == pytest.approx(0)
        assert abs(modulo(plugin, 'geom.solids').face_volume(pieza['faces'])) == pytest.approx(
            pieza['volume'])
