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



@pytest.mark.parametrize('ascensor,lados', [(False, 'ambos lados'), (True, 'un lado')])
def test_pasamanos_conforme_a_sua_424(plugin, ascensor, lados):
    modelo = modulo(plugin, 'escaleras')
    filas = modelo.comprobaciones(modelo.normalizar({'width': 1.0, 'lift': ascensor}))
    fila = next(f for f in filas if f[0] == 'Pasamanos')
    assert lados in fila[2]
    assert fila[3] == 'REVISAR'


def test_anchura_general_sin_uso_y_ocupacion_no_certifica_tabla_41(plugin):
    modelo = modulo(plugin, 'escaleras')
    filas = modelo.comprobaciones(modelo.normalizar({'width': 1.0, 'public': True}))
    assert next(f for f in filas if f[0] == 'Anchura del tramo')[3] == 'REVISAR'
