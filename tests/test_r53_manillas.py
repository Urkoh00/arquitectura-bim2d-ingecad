# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: el vástago de cada manilla llega a su hoja junto al cierre, también sobre cuerda.
import math

import pytest

from tests.aceptacion_planos2d import cargar_perfil, modulo


@pytest.mark.parametrize("curvo", [False, True])
@pytest.mark.parametrize("mano", [0, 1])
@pytest.mark.parametrize("lado", [-1, 1])
@pytest.mark.parametrize("angulo", [37, 90])
def test_vastagos_llegan_a_la_hoja_junto_al_cierre(curvo, mano, lado, angulo):
    cargar_perfil()
    aberturas = modulo("openings")
    muro = modulo("geom.junctions").Wall("muro", (12, 9), (18, 12), 0.3, bulge=0.1 if curvo else 0)
    registro = {
        "type": "door",
        "offset": 1,
        "width": 0.915,
        "height": 2.1,
        "sill": 0,
        "frame_width": 0.045,
        "frame_depth": 0.12,
        "hinge": mano,
        "side": lado,
        "angle": angulo,
    }
    figuras = aberturas.plan_symbol(muro, registro)
    tableros = [f[1] for f in figuras if f[0] == "poly" and f[2] and len(f[1]) == 4]
    hoja = max(tableros, key=lambda puntos: math.dist(puntos[0], puntos[1]))
    manillas = [f[1] for f in figuras if f[0] == "poly" and not f[2] and len(f[1]) == 3]
    assert len(manillas) == 2
    largo = math.dist(hoja[0], hoja[1])
    direccion = [(hoja[1][i] - hoja[0][i]) / largo for i in range(2)]
    normal = [(hoja[3][i] - hoja[0][i]) / math.dist(hoja[3], hoja[0]) for i in range(2)]
    espesor = math.dist(hoja[3], hoja[0])
    for primero, segundo, extremo in manillas:
        fondo = sum((extremo[i] - hoja[0][i]) * normal[i] for i in range(2))
        # El vástago llega a la piel; su holgura es la misma que la pieza física.
        assert min(abs(fondo), abs(fondo - espesor)) <= aberturas.PART_GAP + 1e-9
        distancia_cierre = largo - sum((extremo[i] - hoja[0][i]) * direccion[i] for i in range(2))
        assert 0 < distancia_cierre <= 0.06 + 2 * aberturas.PART_GAP
        assert math.dist(primero, segundo) > 0
        assert math.dist(segundo, extremo) > 0
