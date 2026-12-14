# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la paleta y las cotas protegen los mismos encuentros, sin cambios parciales.
from copy import deepcopy

import pytest

from tests import test_ingecad_integration as integracion
from tests.test_usabilidad1_agarres import escenario
from tests.test_usabilidad1_paleta import filas
from tests.test_usabilidad7_cotas_muros import crear

plugin = integracion.plugin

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


def test_cambiar_planta_de_forma_expresa_sigue_siendo_posible(plugin):
    from tests.escenarios_r27 import modulo
    sesion, contexto, muro, _ = escenario(plugin)
    crear(plugin, sesion, contexto, (4.5, 0), (4.5, 2), thickness=.1)
    niveles = modulo(plugin, 'levels')
    catalogo = niveles.load(sesion.document)
    catalogo['levels'].append({'id': 'alta', 'name': 'Alta', 'elevation': 3})
    niveles.apply(contexto, catalogo)
    antes = deepcopy(sesion.meta(muro))
    propiedades = filas(plugin, contexto, [muro])
    assert propiedades['Planta'].apply('alta')
    assert sesion.meta(muro)['level_id'] == 'alta'
    assert sesion.meta(muro)['base'] == 3
    sesion.history.undo()
    assert sesion.meta(muro) == antes
    sesion.history.redo()
    assert sesion.meta(muro)['level_id'] == 'alta'


def test_cambio_expreso_de_altura_no_se_trata_como_acortar_el_eje(plugin):
    sesion, contexto, muro, _ = escenario(plugin)
    crear(plugin, sesion, contexto, (4.5, 0), (4.5, 2), thickness=.1, height=1, base=2.9)
    antes = deepcopy(sesion.meta(muro))
    propiedades = filas(plugin, contexto, [muro])
    assert propiedades['Altura (m)'].apply(2.8)
    assert sesion.meta(muro)['height'] == 2.8
    sesion.history.undo()
    assert sesion.meta(muro) == antes
    sesion.history.redo()
    assert sesion.meta(muro)['height'] == 2.8
