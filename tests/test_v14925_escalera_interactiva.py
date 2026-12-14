# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: la variante interactiva conserva la herramienta y sus datos ante un desnivel inválido.
from copy import deepcopy

import pytest

from tests import test_ingecad_integration as integracion
from tests.test_wall_tools import Session

plugin = integracion.plugin


@pytest.mark.parametrize('texto', ['-2', '0', '1800', '1e308', 'nan', 'inf'])
def test_desnivel_invalido_se_informa_sin_perder_arranque(plugin, texto):
    sesion = Session(plugin)
    herramienta = sesion.tool('ESCALERAARQ')
    herramienta.on_point((3, 5))
    antes = deepcopy(herramienta.values)
    herramienta.ctx.ask_text = lambda *_args: texto
    assert herramienta.on_option('Desnivel')
    assert herramienta.values == antes
    assert herramienta.arranque == (3, 5)
    assert any('Escalera:' in mensaje for mensaje in sesion.out)
    herramienta.ctx.ask_text = lambda *_args: '3,15'
    assert herramienta.on_option('Desnivel')
    assert herramienta.values['rise'] == pytest.approx(3.15)
    assert herramienta.values['risers'] == 18
    herramienta.on_point((8, 5))
    escaleras = [e for e in sesion.document.doc.modelspace()
                 if (sesion.meta(e) or {}).get('kind') == 'stair']
    assert len(escaleras) == 1
    assert sesion.meta(escaleras[0])['rise'] == pytest.approx(3.15)
