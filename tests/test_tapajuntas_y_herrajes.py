# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: tapajuntas y herrajes se comprueban sin dependencias del front-end.
import pytest
from tests.aceptacion_planos2d import cargar_perfil, modulo


@pytest.mark.parametrize('caras,esperadas', [('ambas', 6), ('interior', 3), ('exterior', 3), ('ninguna', 0)])
def test_tapajuntas_y_volumen_proceden_de_las_piezas(caras, esperadas):
    cargar_perfil()
    aberturas = modulo('openings')
    muro = modulo('geom.junctions').Wall('muro', (0, 0), (4, 0), .12)
    registro = {'type': 'door', 'offset': 1, 'width': .915, 'height': 2.1, 'sill': 0,
                'frame_width': .045, 'frame_depth': .12, 'side': -1, 'hinge': 1,
                'tapajuntas_ancho': .07, 'tapajuntas_espesor': .018, 'tapajuntas_caras': caras}
    piezas = aberturas.carpentry_parts(muro, registro, 0)
    tapajuntas = [p for p in piezas if p['role'] == 'trim']
    assert len(tapajuntas) == esperadas
    volumen = sum((p['box'][1] - p['box'][0]) * (p['box'][3] - p['box'][2])
                  * (p['box'][5] - p['box'][4]) for p in tapajuntas)
    por_cara = (2 * .07 * (2.1 - aberturas.PART_GAP) + (.915 - 2 * .045 + 2 * .07) * .07) * .018
    assert volumen == pytest.approx(por_cara * esperadas / 3)
    simbolo = aberturas.plan_symbol(muro, registro)
    assert sum(1 for g in simbolo if g[0] == 'poly' and not g[2] and len(g[1]) == 3) == 2

