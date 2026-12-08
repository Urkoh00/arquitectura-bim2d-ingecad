# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: arranques distintos con nodos analíticos y rechazo de restricciones incompatibles.
import math
from copy import deepcopy

import pytest

from arquitectura_ingecad import cubiertas as C
from tests.test_r28b_b0_cubiertas import cargar


@pytest.mark.parametrize('angulo', [0, 30])
def test_dos_aleros_a_distinta_cota_cierran_con_cumbrera_y_volumen_analiticos(angulo):
    modelo = cargar(6)['model']
    modelo['mode'] = 'automatic'
    modelo['solution'] = None
    a = math.radians(angulo)
    coseno, seno = math.cos(a), math.sin(a)
    for vertice in modelo['outer']['vertices']:
        x, y = vertice['xy']
        vertice['xy'] = [x * coseno - y * seno, x * seno + y * coseno]
    original = deepcopy(modelo)
    resuelto = C.resolver(modelo)
    assert modelo == original
    medidas = C.medir(resuelto)
    assert medidas['area_planta'] == pytest.approx(48)
    assert medidas['volumen_bajo_cota_cero_local'] == pytest.approx(56)
    assert len(resuelto['solution']['facets']) == 2
    for x, y, z in [(4, 0, 2), (4, 8, 2)]:
        esperado = [x * coseno - y * seno, x * seno + y * coseno]
        assert any(math.dist(p, esperado) < C.TOLERANCIA
                   and C.cota(f['plane'], p) == pytest.approx(z)
                   for f in resuelto['solution']['facets'] for p in f['outer'])
    caras, volumen = C.solido(resuelto)
    assert volumen == pytest.approx(48 * resuelto['thickness']['value'])
    from arquitectura_ingecad.geom.solids import face_volume
    assert face_volume(caras) == pytest.approx(volumen)


def test_arranque_excesivo_rechaza_el_alero_sin_pano_y_conserva_la_fuente():
    modelo = cargar(6)['model']
    modelo['mode'] = 'automatic'
    modelo['solution'] = None
    modelo['edges'][1]['start_offset'] = 10
    original = deepcopy(modelo)
    with pytest.raises(ValueError, match='[Aa]rranque|[Aa]lero|[Dd]esnivel'):
        C.resolver(modelo)
    assert modelo == original


def test_aleros_adyacentes_con_cotas_incompatibles_no_generan_un_hueco():
    modelo = C.crear_fuente([(0, 0), (6, 0), (6, 8), (0, 8)], nivel_id='planta')
    modelo['edges'][1]['start_offset'] = 1
    original = deepcopy(modelo)
    with pytest.raises(ValueError, match='[Aa]rranque|[Cc]ota|[Aa]lero'):
        C.resolver(modelo)
    assert modelo == original
