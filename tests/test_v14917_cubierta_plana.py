# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: el espesor y vuelo de cubierta plana se convierten sin alterar el origen.
from copy import deepcopy

import pytest

from tests.aceptacion_planos2d import modulo


def test_espesor_y_vuelo_son_longitudes_en_copia_escalada():
    unidades = modulo('unidades_exportacion')
    origen = {'roof': {'flat_thickness': 300.0, 'flat_overhang': 500.0,
                       'slope': 0.02, 'type': 'flat'}}
    antes = deepcopy(origen)
    metros = unidades.escalar_datos(origen)
    assert metros['roof']['flat_thickness'] == pytest.approx(0.3)
    assert metros['roof']['flat_overhang'] == pytest.approx(0.5)
    assert metros['roof']['slope'] == 0.02
    assert origen == antes
    vuelta = unidades.escalar_datos(metros, 1000.0)
    assert vuelta['roof']['flat_thickness'] == pytest.approx(300.0)
    assert vuelta['roof']['flat_overhang'] == pytest.approx(500.0)
