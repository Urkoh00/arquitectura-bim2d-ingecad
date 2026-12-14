# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la paleta y las cotas protegen los mismos encuentros, sin cambios parciales.
from copy import deepcopy

import pytest

from tests import test_ingecad_integration as integracion
from tests.test_usabilidad1_agarres import escenario
from tests.test_usabilidad1_paleta import filas
from tests.test_usabilidad7_cotas_muros import crear


@pytest.mark.parametrize('tipo', ['T_eje', 'T_cara', 'cruce'])
def test_paleta_no_rompe_el_encuentro_que_protege_la_cota(plugin, tipo):
    sesion, contexto, muro, _ = escenario(plugin)
    arranque = (4.5, -2) if tipo == 'cruce' else (4.5, .1 if tipo == 'T_cara' else 0)
    crear(plugin, sesion, contexto, arranque, (4.5, 2), thickness=.1)
    propiedades = filas(plugin, contexto, [muro])
    antes = deepcopy(sesion.meta(muro))
    profundidad = sesion.history.depth
    assert propiedades['Longitud (m)'].apply(4) is False
    assert sesion.meta(muro) == antes
    assert sesion.history.depth == profundidad
    assert any('encuentro' in texto for texto in sesion.out)
    assert propiedades['Longitud (m)'].apply(7)
    sesion.history.undo()
    assert sesion.meta(muro) == antes
    sesion.history.redo()
    assert sesion.meta(muro)['b'] == [7, 0]


plugin = integracion.plugin
