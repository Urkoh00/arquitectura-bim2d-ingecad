# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: rechaza peldaños fraccionarios y estados ambiguos sin reinterpretar el modelo.
import pytest
from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo

plugin = integracion.plugin


@pytest.mark.parametrize('valores', [{'risers': 16.5}, {'public': 'no'}, {'lift': 1}, {'mirrored': 'False'}, {'risers': 10001}, {'risers': 10**9}])
def test_datos_ambiguos_no_se_convierten_en_otra_escalera(plugin, valores):
    with pytest.raises(ValueError):
        modulo(plugin, 'escaleras').normalizar(valores)

