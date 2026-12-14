# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la manilla vertical conserva los 12 mm de sección y cabe entera en la hoja.
import pytest

from arquitectura_ingecad import manillas
from arquitectura_ingecad.geom.soldadura import TOLERANCIA


@pytest.mark.parametrize('sobrante', [TOLERANCIA * 2, .002, .005])
def test_no_sale_por_arriba_de_la_hoja(sobrante):
    with pytest.raises(ValueError, match='hoja'):
        manillas.piezas((0, .8, 0, .04, 0, 1), 0,
            1 - manillas.GRUESO / 2 + sobrante, nombre='Manilla',
            material='Acero', ambas=False, lado=1, separacion=.001, vertical=True)


def test_se_admite_el_contacto_con_la_hoja():
    piezas = manillas.piezas((0, .8, 0, .04, 0, 1), 0,
        1 - manillas.GRUESO / 2, nombre='Manilla',
        material='Acero', ambas=False, lado=1, separacion=.001, vertical=True)
    assert max(caja[5] for pieza in piezas for caja in pieza['boxes']) == pytest.approx(1)
    assert piezas[0]['axis3'][1][2] - piezas[0]['axis3'][0][2] == pytest.approx(.12)
