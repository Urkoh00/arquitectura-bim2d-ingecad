# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la protección del maletero no impide editar la altura de puertas por texto.
from copy import deepcopy

import pytest

from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo
from tests.test_auditoria3_p2_maletero import caso

plugin = integracion.plugin


def test_altura_de_puertas_editada_por_texto_no_se_confunde_con_total_resuelto(plugin):
    sesion, armario = caso(plugin, 'adosado')
    contexto = sesion.tool('MURO').ctx
    modulo(plugin, 'cabinets').aplicar_tabla(contexto, [(armario, {'maletero': True})])
    datos = deepcopy(sesion.meta(armario))
    assert datos['height'] == pytest.approx(2.8)
    datos['height'] = 2.2
    cambios = modulo(plugin, 'transactions')
    cambio = modulo(plugin, 'arq_properties').opening_change(armario, datos)
    cambios.apply_architectural_change(contexto, cambio, kind='opening')
    assert sesion.meta(armario)['altura_puertas'] == 2.2
    assert sesion.meta(armario)['height'] == pytest.approx(2.8)
    modulo(plugin, 'cabinets').aplicar_tabla(contexto, [(armario, {'maletero': False})])
    assert sesion.meta(armario)['height'] == 2.2
