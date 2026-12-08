# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: el automático conserva el patio vacío, con ocho paños estancos y volúmenes analíticos.
import math
from copy import deepcopy

import pytest

from arquitectura_ingecad import cubiertas as C
from tests.test_r28b_b0_cubiertas import cargar, comprobador


def test_patio_b0_se_resuelve_en_automatico_con_el_volumen_analitico():
    modelo = cargar(4)['model']
    modelo['mode'] = 'automatic'
    modelo['solution'] = None
    resuelto = C.resolver(modelo)
    medicion = comprobador.validar(resuelto)
    assert medicion['area_planta'] == pytest.approx(84)
    assert medicion['volumen_bajo_cota_cero_local'] == pytest.approx(31.5)
    assert len(resuelto['solution']['facets']) == 8
    caras, volumen = C.solido(resuelto)
    assert volumen == pytest.approx(84 * resuelto['thickness']['value'])
    from arquitectura_ingecad.geom.solids import face_volume
    assert face_volume(caras) == pytest.approx(volumen)


@pytest.mark.parametrize('angulo', [0, 30, 90])
def test_patio_rectangular_con_fusion_parcial_conserva_area_cotas_e_identidades(angulo):
    radianes = math.radians(angulo)
    coseno, seno = math.cos(radianes), math.sin(radianes)
    girar = lambda puntos: [(x * coseno - y * seno, x * seno + y * coseno) for x, y in puntos]
    modelo = C.crear_fuente(
        girar([(0, 0), (10, 0), (10, 8), (0, 8)]),
        patios=[girar([(4, 3), (4, 5), (6, 5), (6, 3)])],
        nivel_id='planta', pendiente=.32,
    )
    original = deepcopy(modelo)
    resuelto = C.resolver(modelo)
    assert modelo == original
    medidas = C.medir(resuelto)
    assert medidas['area_planta'] == pytest.approx(76)
    assert medidas['area_faldones'] == pytest.approx(76 * math.hypot(1, .32))
    # Integral exacta de A(t): 76-44t hasta t=1.5; 64-48t+8t² hasta t=2.
    assert medidas['volumen_bajo_cota_cero_local'] == pytest.approx((64.5 + 7 / 3) * .32)
    identidades = {frozenset(f['source_edge_ids']): f['id'] for f in resuelto['solution']['facets']}
    for lado in resuelto['edges']:
        lado['slope'] = .4
    siguiente = C.resolver(resuelto)
    assert {frozenset(f['source_edge_ids']): f['id'] for f in siguiente['solution']['facets']
            } == identidades
