# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: los valores inválidos de escalera no aceptan booleanos ni cierran la orden textual.
import pytest

from tests import test_ingecad_integration as integracion
from tests.escenarios_r27 import modulo
from tests.test_wall_tools import Session

plugin = integracion.plugin

@pytest.mark.parametrize('campo', ['width', 'rise', 'going', 'waist', 'gap', 'landing', 'base', 'rotation'])
@pytest.mark.parametrize('valor', [True, False])
def test_una_medida_no_es_un_booleano(plugin, campo, valor):
    with pytest.raises(ValueError, match='número'):
        modulo(plugin, 'escaleras').normalizar({campo: valor})


@pytest.mark.parametrize('opcion,entrada,correcta,campo', [
    ('Anchura', '-2', '1.2', 'width'),
    ('Huella', '0', '.3', 'going'),
    ('Desnivel', '1e308', '3', 'rise'),
    ('Tipo', 'l', 'recta', 'stair_type'),
])
def test_error_repetible_conserva_la_herramienta(plugin, opcion, entrada, correcta, campo):
    sesion = Session(plugin)
    herramienta = sesion.tool('-ESCALERAARQ')
    if opcion == 'Tipo':
        herramienta.values['risers'] = 2
    antes = dict(herramienta.values)
    assert herramienta.on_option(opcion)
    assert herramienta.on_option(entrada)
    assert herramienta._campos_texto is not None
    assert herramienta.values == antes
    assert herramienta.on_option(correcta)
    assert herramienta._campos_texto is None
    assert herramienta.values[campo] == (correcta if campo == 'stair_type' else float(correcta))
    herramienta.on_point((0, 0))
    herramienta.on_point((3, 0))
    assert any((sesion.meta(e) or {}).get('kind') == 'stair'
               for e in sesion.document.doc.modelspace())
